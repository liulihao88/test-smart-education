import secrets
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, Depends, Cookie
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import from_url
from redis.exceptions import RedisError
from .core.config import settings
from .core.errors import ApiException
from .db import get_db, engine
from .models.user import User
from .schemas.auth import LoginRequest
from .services import captcha, auth, rate

redis = from_url(settings.redis_url, socket_connect_timeout=3, socket_timeout=3)
@asynccontextmanager
async def lifespan(app):
    yield
    await redis.aclose()
    await engine.dispose()
app = FastAPI(lifespan=lifespan)

def ok(data):
    return {'code':'OK', 'message':'成功', 'data':data, 'request_id':''}
def user_data(user):
    return {'id':str(user.id), 'username':user.username, 'display_name':user.display_name, 'role':user.role}
def failure(request, exc):
    response = JSONResponse({'code':exc.code, 'message':exc.message, 'data':None, 'request_id':request.state.request_id}, status_code=exc.status, headers=exc.headers)
    if exc.code == 'AUTH_UNAUTHENTICATED':
        clear_session(response)
    return response
@app.exception_handler(ApiException)
async def api_error(request, exc):
    return failure(request, exc)
@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return failure(request, ApiException(422,'VALIDATION_ERROR','输入格式不正确'))
@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return failure(request, ApiException(404 if exc.status_code==404 else exc.status_code,'NOT_FOUND','接口不存在'))
@app.middleware('http')
async def envelope(request, call_next):
    request.state.request_id = str(uuid.uuid4())
    try:
        if request.url.path == '/api/v1/auth/quick-login' and not (settings.app_env=='development' and settings.enable_quick_login):
            raise ApiException(404,'NOT_FOUND','接口不存在')
        if request.method=='POST' and request.headers.get('origin') != settings.public_origin:
            raise ApiException(403,'ORIGIN_FORBIDDEN','请求来源不允许')
        response = await call_next(request)
    except ApiException as exc:
        response = failure(request, exc)
    except (RedisError, SQLAlchemyError, OSError):
        response = failure(request, ApiException(503,'SERVICE_UNAVAILABLE','服务暂不可用，请重试'))
    except Exception:
        response = failure(request, ApiException(500,'INTERNAL_ERROR','服务异常，请稍后重试'))
    # Assign the same server-generated ID to every JSON envelope and header.
    if response.headers.get('content-type','').startswith('application/json'):
        import json
        chunks = [chunk async for chunk in response.body_iterator] if hasattr(response,'body_iterator') else [response.body]
        payload = json.loads(b''.join(chunks))
        if isinstance(payload, dict) and 'request_id' in payload:
            payload['request_id'] = request.state.request_id
        headers = dict(response.headers)
        headers.pop('content-length',None)
        replacement = JSONResponse(payload, status_code=response.status_code, headers=headers)
        replacement.raw_headers = [(k,v) for k,v in replacement.raw_headers if k != b'set-cookie'] + [(k,v) for k,v in response.raw_headers if k == b'set-cookie']
        response = replacement
    response.headers['X-Request-ID'] = request.state.request_id
    response.headers['Cache-Control'] = 'no-store'
    return response

def set_cookie(response, name, value, max_age):
    response.set_cookie(name, value, max_age=max_age, httponly=True, samesite='lax', secure=settings.app_env=='production', path='/')
def clear_session(response):
    response.delete_cookie('se_session',path='/',httponly=True,samesite='lax',secure=settings.app_env=='production')
async def throttle(request, operation):
    # Only the Docker frontend nginx subnet is trusted to supply X-Real-IP.
    # Uvicorn runs with --no-proxy-headers, so client-supplied forwarding headers
    # are ignored unless the direct TCP peer is the explicitly configured proxy.
    peer = request.client.host if request.client else 'unknown'
    forwarded = request.headers.get('x-real-ip') if peer in settings.trusted_proxy_set else None
    await rate.check(redis, operation, forwarded.strip() if forwarded else peer)
async def establish(response, user, old):
    await auth.revoke(redis, old)
    token, expires = await auth.create_session(redis, str(user.id))
    set_cookie(response,'se_session',token,7200)
    return ok({'user':user_data(user),'expires_at':expires.isoformat()})
@app.get('/api/v1/health')
async def health():
    return ok({'status':'ok'})
@app.get('/api/v1/ready')
async def ready(db:AsyncSession=Depends(get_db)):
    await db.execute(text('SELECT 1'))
    await redis.ping()
    return ok({'status':'ready'})
@app.get('/api/v1/auth/captcha')
async def get_captcha(request:Request,response:Response,client:str|None=Cookie(None,alias='se_captcha_client')):
    await throttle(request,'captcha')
    client = client if client and len(client)==43 and all(c.isascii() and (c.isalnum() or c in '-_') for c in client) else secrets.token_urlsafe(32)
    cid,image = await captcha.create(redis,client)
    set_cookie(response,'se_captcha_client',client,86400)
    return ok({'captcha_id':cid,'image_data_url':image,'expires_in':120})
@app.post('/api/v1/auth/login')
async def login(body:LoginRequest,request:Request,response:Response,db:AsyncSession=Depends(get_db),client:str|None=Cookie(None,alias='se_captcha_client'),old:str|None=Cookie(None,alias='se_session')):
    await throttle(request,'login')
    result = await captcha.consume(redis,client,body.captcha_id,body.captcha_code) if client else 'expired'
    if result!='ok':
        raise ApiException(400,'CAPTCHA_INVALID' if result=='invalid' else 'CAPTCHA_EXPIRED','验证码错误，请重新获取' if result=='invalid' else '验证码已失效，请重新获取')
    user = (await db.execute(select(User).where(User.username==body.username))).scalar_one_or_none()
    valid = auth.password_hash.verify(body.password,user.password_hash if user else auth.dummy_hash)
    if not user or not user.is_active or not valid:
        raise ApiException(401,'AUTH_INVALID_CREDENTIALS','账号或密码错误')
    return await establish(response,user,old)
@app.post('/api/v1/auth/quick-login')
async def quick(request:Request,response:Response,db:AsyncSession=Depends(get_db),old:str|None=Cookie(None,alias='se_session')):
    await throttle(request,'quick-login')
    user = (await db.execute(select(User).where(User.username==settings.demo_username,User.is_active.is_(True),User.role=='teacher'))).scalar_one_or_none()
    if not user:
        raise ApiException(503,'DEMO_USER_UNAVAILABLE','测试账号未初始化')
    return await establish(response,user,old)
@app.get('/api/v1/auth/me')
async def me(response:Response,db:AsyncSession=Depends(get_db),token:str|None=Cookie(None,alias='se_session')):
    session = await auth.get_session(redis,token)
    if not session:
        raise ApiException(401,'AUTH_UNAUTHENTICATED','请重新登录')
    user = await db.get(User,uuid.UUID(session[0]))
    if not user or not user.is_active:
        raise ApiException(401,'AUTH_UNAUTHENTICATED','请重新登录')
    return ok({'user':user_data(user),'expires_at':session[1]})
@app.post('/api/v1/auth/logout')
async def logout(request:Request,response:Response,token:str|None=Cookie(None,alias='se_session')):
    # Even an anonymous logout must report a Redis outage.
    await redis.ping()
    await auth.revoke(redis,token)
    clear_session(response)
    return ok(None)
