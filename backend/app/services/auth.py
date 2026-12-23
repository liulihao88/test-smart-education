import hashlib,secrets
from datetime import datetime,timezone,timedelta
from pwdlib import PasswordHash
from redis.asyncio import Redis
password_hash=PasswordHash.recommended(); SESSION_TTL=7200
dummy_hash=password_hash.hash(secrets.token_urlsafe(32))
def token_key(token): return 'session:'+hashlib.sha256(token.encode()).hexdigest()
async def create_session(redis,user_id):
 token=secrets.token_urlsafe(32); expires=datetime.now(timezone.utc)+timedelta(seconds=SESSION_TTL)
 await redis.set(token_key(token),f'{user_id}|{expires.isoformat()}',ex=SESSION_TTL); return token,expires
async def revoke(redis,token):
 if token: await redis.delete(token_key(token))
async def get_session(redis,token):
 if not token:return None
 value=await redis.get(token_key(token)); return value.decode().split('|',1) if value else None
