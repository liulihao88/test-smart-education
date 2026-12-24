import os
os.environ.update(APP_ENV='test', PUBLIC_ORIGIN='http://localhost:5173', ENABLE_QUICK_LOGIN='false', SEED_DEMO_USER='false')
import asyncio
import uuid
from types import SimpleNamespace
import pytest
from httpx import ASGITransport, AsyncClient
from fakeredis.aioredis import FakeRedis
from app import main
from app.services import auth, captcha
from app.core.config import Settings

class FakeDB:
    def __init__(self):
        self.user = SimpleNamespace(id=uuid.uuid4(),username='teacher_demo',display_name='演示教师',role='teacher',is_active=True,password_hash=auth.password_hash.hash('test-password-123'))
    async def execute(self, query):
        # Query-sensitive stand-in for the SQLAlchemy repository, not a bypass of API authentication.
        params = query.compile().params
        found = self.user if (not params or params.get('username_1')==self.user.username) else None
        return SimpleNamespace(scalar_one_or_none=lambda:found)
    async def get(self, model, key):
        return self.user if key==self.user.id else None

@pytest.fixture
async def ctx(monkeypatch):
    redis = FakeRedis()
    db = FakeDB()
    monkeypatch.setattr(main,'redis',redis)
    async def get_db(): yield db
    main.app.dependency_overrides[main.get_db] = get_db
    async with AsyncClient(transport=ASGITransport(app=main.app),base_url='http://test',headers={'Origin':'http://localhost:5173'}) as client:
        yield client, redis, db
    main.app.dependency_overrides.clear()
    await redis.aclose()

async def challenge(client,redis):
    response = await client.get('/api/v1/auth/captcha')
    assert response.status_code==200
    data=response.json()['data']
    assert data['image_data_url'].startswith('data:image/png;base64,')
    client_id=client.cookies['se_captcha_client']
    raw=await redis.get(f'captcha:{client_id}')
    answer=raw.decode().split(':')[1]
    assert len(answer) == 4
    assert set(answer) <= set('ABCDEFGHJKLMNPQRSTUVWXYZ23456789')
    assert data['expires_in'] == 120
    assert 119 <= await redis.ttl(f'captcha:{client_id}') <= 120
    assert answer not in response.text
    return {'username':'teacher_demo','password':'test-password-123','captcha_id':data['captcha_id'],'captcha_code':answer}

@pytest.mark.asyncio
async def test_login_restore_logout_and_rotation(ctx):
    client,redis,db=ctx
    body=await challenge(client,redis)
    response=await client.post('/api/v1/auth/login',json=body)
    assert response.status_code==200,response.text
    assert response.json()['request_id']==response.headers['x-request-id']
    assert response.headers['cache-control']=='no-store'
    assert 'HttpOnly' in response.headers['set-cookie'] and 'Max-Age=7200' in response.headers['set-cookie']
    old=client.cookies['se_session']
    assert await redis.get(auth.token_key(old))
    assert (await client.get('/api/v1/auth/me')).status_code==200
    body=await challenge(client,redis)
    assert (await client.post('/api/v1/auth/login',json=body)).status_code==200
    assert not await redis.get(auth.token_key(old))
    token=client.cookies['se_session']
    assert (await client.post('/api/v1/auth/logout')).json()['data'] is None
    assert not await redis.get(auth.token_key(token))
    response=await client.get('/api/v1/auth/me')
    assert response.status_code==401 and 'Max-Age=0' in response.headers['set-cookie']
    assert (await client.post('/api/v1/auth/logout')).status_code==200

@pytest.mark.asyncio
async def test_challenge_lifecycle(ctx):
    client,redis,db=ctx
    old=await challenge(client,redis)
    current=await challenge(client,redis)
    assert (await client.post('/api/v1/auth/login',json=old)).json()['code']=='CAPTCHA_EXPIRED'
    assert (await client.post('/api/v1/auth/login',json=current)).status_code==200
    assert (await client.post('/api/v1/auth/login',json=current)).json()['code']=='CAPTCHA_EXPIRED'
    body=await challenge(client,redis); body['captcha_code']='0000' if body['captcha_code']!='0000' else '1111'
    assert (await client.post('/api/v1/auth/login',json=body)).json()['code']=='CAPTCHA_INVALID'
    assert (await client.post('/api/v1/auth/login',json=body)).json()['code']=='CAPTCHA_EXPIRED'
    body=await challenge(client,redis)
    await redis.delete('captcha:'+client.cookies['se_captcha_client'])
    assert (await client.post('/api/v1/auth/login',json=body)).json()['code']=='CAPTCHA_EXPIRED'

@pytest.mark.asyncio
async def test_atomic_consumption(ctx):
    _,redis,_=ctx
    cid,_=await captcha.create(redis,'client')
    answer=(await redis.get('captcha:client')).decode().split(':')[1]
    results=await asyncio.gather(*(captcha.consume(redis,'client',cid,answer) for _ in range(10)))
    assert results.count('ok')==1
    assert results.count('expired')==9

@pytest.mark.asyncio
async def test_validation_origin_and_no_consumption(ctx):
    client,redis,db=ctx
    body=await challenge(client,redis)
    bad=dict(body,unexpected=True)
    assert (await client.post('/api/v1/auth/login',json=bad)).status_code==422
    assert (await client.post('/api/v1/auth/login',json={},headers={'Origin':'http://evil'})).status_code==403
    response=await client.post('/api/v1/auth/login',json=dict(body,username=' teacher_demo ',captcha_code=' '+body['captcha_code'].lower()+' '))
    assert response.status_code==200,response.text
    response=await client.post('/api/v1/auth/quick-login',headers={'Origin':'http://evil'})
    assert response.status_code==404
    client.headers.pop('Origin')
    assert (await client.post('/api/v1/auth/logout')).status_code==403

@pytest.mark.asyncio
async def test_invalid_credentials_and_disabled(ctx):
    client,redis,db=ctx
    for username, password,active in [('missing','test-password-123',True),('teacher_demo','bad',True),('teacher_demo','test-password-123',False)]:
        body=await challenge(client,redis); body.update(username=username,password=password); db.user.is_active=active
        response=await client.post('/api/v1/auth/login',json=body)
        assert response.status_code==401 and response.json()['code']=='AUTH_INVALID_CREDENTIALS'
        assert 'se_session' not in client.cookies

@pytest.mark.asyncio
async def test_rate_limit_preserves_challenge(ctx):
    client,redis,db=ctx
    body=await challenge(client,redis)
    from app.services.rate import check
    for _ in range(10): await check(redis,'login','127.0.0.1')
    response=await client.post('/api/v1/auth/login',json=body)
    assert response.status_code==429 and int(response.headers['retry-after'])>0
    assert await redis.get('captcha:'+client.cookies['se_captcha_client'])

@pytest.mark.asyncio
async def test_quick_login_environments(ctx,monkeypatch):
    client,redis,db=ctx
    for env in ['test','production']:
        monkeypatch.setattr(main.settings,'app_env',env)
        assert (await client.post('/api/v1/auth/quick-login')).status_code==404
    monkeypatch.setattr(main.settings,'app_env','development')
    monkeypatch.setattr(main.settings,'enable_quick_login',True)
    assert (await client.post('/api/v1/auth/quick-login')).status_code==200
    db.user.username='absent'
    assert (await client.post('/api/v1/auth/quick-login')).json()['code']=='DEMO_USER_UNAVAILABLE'

@pytest.mark.asyncio
async def test_dependency_outage(ctx,monkeypatch):
    client,redis,db=ctx
    from redis.exceptions import ConnectionError
    async def broken(*args,**kwargs): raise ConnectionError('private')
    monkeypatch.setattr(redis,'ping',broken)
    for path in ['/api/v1/ready','/api/v1/auth/logout']:
        response=await (client.get(path) if path.endswith('ready') else client.post(path))
        assert response.status_code==503 and response.json()['code']=='SERVICE_UNAVAILABLE'
        assert 'private' not in response.text
    assert (await client.get('/api/v1/health')).status_code==200

def test_production_settings():
    for override in [dict(enable_quick_login=True),dict(seed_demo_user=True),dict(public_origin='http://example.com')]:
        with pytest.raises(ValueError):
            Settings(_env_file=None,app_env='production',public_origin=override.pop('public_origin','https://example.com'),**override)

@pytest.mark.asyncio
async def test_captcha_generation_alphabet(ctx, monkeypatch):
    _, redis, _ = ctx
    expected = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    selected = []

    def choose(alphabet):
        # Check the entire population deterministically, without sampling luck.
        assert len(alphabet) == len(expected)
        assert set(alphabet) == set(expected)
        char = expected[len(selected) % len(expected)]
        selected.append(char)
        return char

    monkeypatch.setattr(captcha, 'secrets', SimpleNamespace(
        choice=choose, token_urlsafe=captcha.secrets.token_urlsafe))
    for offset in range(0, len(expected), 4):
        cid, image = await captcha.create(redis, 'alphabet-test')
        raw = await redis.get('captcha:alphabet-test')
        assert raw.decode() == f'{cid}:{expected[offset:offset + 4]}'
        assert image.startswith('data:image/png;base64,')
        assert 119 <= await redis.ttl('captcha:alphabet-test') <= 120
    assert ''.join(selected) == expected

@pytest.mark.asyncio
async def test_trusted_proxy_boundary_and_spoofing(ctx,monkeypatch):
    from app.services import rate
    client,redis,db=ctx
    monkeypatch.setattr(main.settings,'trusted_proxy_ips','172.30.0.10')
    seen=[]
    async def record(redis_arg,operation,ip): seen.append(ip)
    monkeypatch.setattr(rate,'check',record)
    # Direct/untrusted peer cannot select a different bucket with spoofed headers.
    await client.get('/api/v1/auth/captcha',headers={'X-Real-IP':'198.51.100.8','X-Forwarded-For':'198.51.100.8, 10.0.0.1'})
    assert seen[-1]=='127.0.0.1'
    # Even if an untrusted peer provides the proxy header, the real peer wins.
    scope={'type':'http','http_version':'1.1','method':'GET','scheme':'http','path':'/api/v1/auth/captcha','raw_path':b'/api/v1/auth/captcha','query_string':b'','headers':[(b'x-real-ip',b'198.51.100.77')], 'client':('172.30.0.99',1234),'server':('test',80)}
    transport=ASGITransport(app=main.app,client=('172.30.0.99',1234))
    async with AsyncClient(transport=transport,base_url='http://test') as untrusted:
        await untrusted.get('/api/v1/auth/captcha',headers={'X-Real-IP':'198.51.100.77'})
    assert seen[-1]=='172.30.0.99'
    # Only configured nginx peer is allowed to set the bucket identity.
    trusted_transport=ASGITransport(app=main.app,client=('172.30.0.10',1234))
    async with AsyncClient(transport=trusted_transport,base_url='http://test') as trusted:
        await trusted.get('/api/v1/auth/captcha',headers={'X-Real-IP':'198.51.100.23','X-Forwarded-For':'203.0.113.55, 198.51.100.23'})
    assert seen[-1]=='198.51.100.23'
    assert seen[-1] not in {'203.0.113.55','172.30.0.10'}
