import asyncio,json
import httpx
from redis.asyncio import Redis
async def main():
 r=Redis.from_url('redis://127.0.0.1:56379',decode_responses=True)
 async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1',headers={'Origin':'http://localhost:5173'}) as c:
  for i in range(20):
   d=(await c.get('/auth/captcha')).json()['data']; raw=await r.get('captcha:'+c.cookies['se_captcha_client']); code=raw.split(':')[1]
   if set(code)&set('0O1I'):
    print('FAIL captcha forbidden characters: '+code);break
  else: print('No forbidden characters in sample; source still includes them')
  body=dict(username='teacher_demo',password='change-this-demo-password',captcha_id=d['captcha_id'],captcha_code=code)
  rs=await asyncio.gather(*(c.post('/auth/login',json=body) for _ in range(3)))
  codes=[x.json()['code'] for x in rs];print('Concurrent API results:',codes);assert codes.count('OK')==1 and codes.count('CAPTCHA_EXPIRED')==2
  for i in range(12):
   resp=await c.post('/auth/login',json=body)
   if resp.status_code==429:
    print('Rate limit:',resp.status_code,resp.json()['code'],'Retry-After',resp.headers.get('retry-after'));break
  else: raise AssertionError('No rate limit')
 await r.aclose()
asyncio.run(main())
