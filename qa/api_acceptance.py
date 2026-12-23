import asyncio,json,time
from pathlib import Path
import httpx
from redis.asyncio import Redis
BASE='http://127.0.0.1:8000/api/v1'
results=[]
def check(name,r,status,code):
    ok=r.status_code==status and r.json()['code']==code and r.json()['request_id']==r.headers.get('x-request-id') and r.headers.get('cache-control')=='no-store'
    results.append(dict(name=name,passed=ok,status=r.status_code,code=r.json()['code']))
    print(json.dumps(results[-1],ensure_ascii=False),flush=True)
    assert ok,r.text
async def main():
    redis=Redis.from_url('redis://127.0.0.1:56379/0',decode_responses=True)
    async with httpx.AsyncClient(base_url=BASE,headers={'Origin':'http://localhost:5173'}) as c:
        async def challenge():
            r=await c.get('/auth/captcha'); check('captcha PNG',r,200,'OK')
            d=r.json()['data']; assert d['image_data_url'].startswith('data:image/png;base64,') and d['expires_in']==120
            raw=await redis.get('captcha:'+c.cookies['se_captcha_client']); answer=raw.split(':')[1]
            return dict(username='teacher_demo',password='change-this-demo-password',captcha_id=d['captcha_id'],captcha_code=answer)
        check('readiness',await c.get('/ready'),200,'OK')
        check('anonymous me',await c.get('/auth/me'),401,'AUTH_UNAUTHENTICATED')
        old=await challenge(); body=await challenge()
        check('refresh invalidates old',await c.post('/auth/login',json=old),400,'CAPTCHA_EXPIRED')
        check('extra field rejected',await c.post('/auth/login',json=dict(body,extra=1)),422,'VALIDATION_ERROR')
        check('missing origin',await c.post('/auth/login',json=body,headers={'Origin':''}),403,'ORIGIN_FORBIDDEN')
        r=await c.post('/auth/login',json=dict(body,username=' teacher_demo ',captcha_code=' '+body['captcha_code'].lower()+' '));check('normal login normalization',r,200,'OK')
        cookie=r.headers['set-cookie']; assert 'HttpOnly' in cookie and 'Max-Age=7200' in cookie and 'SameSite=lax' in cookie and 'Domain=' not in cookie
        check('single consumption',await c.post('/auth/login',json=body),400,'CAPTCHA_EXPIRED')
        check('session restore',await c.get('/auth/me'),200,'OK')
        token=c.cookies['se_session']
        check('logout',await c.post('/auth/logout'),200,'OK')
        check('revoked session',await c.get('/auth/me',headers={'Cookie':'se_session='+token}),401,'AUTH_UNAUTHENTICATED')
        check('idempotent logout',await c.post('/auth/logout'),200,'OK')
        body=await challenge(); wrong=dict(body,captcha_code='AAAA' if body['captcha_code']!='AAAA' else 'BBBB')
        check('wrong captcha',await c.post('/auth/login',json=wrong),400,'CAPTCHA_INVALID')
        check('wrong captcha consumed',await c.post('/auth/login',json=body),400,'CAPTCHA_EXPIRED')
        body=await challenge(); body['password']='wrong-password'
        check('wrong password',await c.post('/auth/login',json=body),401,'AUTH_INVALID_CREDENTIALS')
        # Independent fixed windows: wait only when the actual limit is reached; no mutation of rate keys.
        check('development quick login',await c.post('/auth/quick-login'),200,'OK')
        check('quick login restore',await c.get('/auth/me'),200,'OK')
        body=await challenge(); key='captcha:'+c.cookies['se_captcha_client']; ttl=await redis.ttl(key)
        print('Waiting for natural captcha expiry, TTL='+str(ttl),flush=True)
        await asyncio.sleep(ttl+1)
        check('natural 120s expiry',await c.post('/auth/login',json=body),400,'CAPTCHA_EXPIRED')
    await redis.aclose()
try: asyncio.run(main())
finally: Path('qa/api_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
