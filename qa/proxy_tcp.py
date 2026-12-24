import json,time,urllib.request,urllib.error
out=[]
# all requests originate from this container's configured real TCP address
remaining=60-int(time.time())%60
if remaining<12:time.sleep(remaining+0.2)
start=int(time.time())//60
for i in range(32):
 headers={'X-Real-IP':f'198.51.100.{i+1}','X-Forwarded-For':f'203.0.113.{i+1}, 192.0.2.1','Forwarded':f'for=192.0.2.{i+1}'}
 req=urllib.request.Request(__import__('os').environ['TARGET']+'/api/v1/auth/captcha',headers=headers)
 try:r=urllib.request.urlopen(req)
 except urllib.error.HTTPError as e:r=e
 payload=json.load(r);out.append({'status':r.status,'code':payload['code'],'retry':r.headers.get('Retry-After')})
assert int(time.time())//60==start,'crossed window'
assert [x['status'] for x in out]==[200]*30+[429]*2,out
assert all(int(x['retry'])>0 for x in out[30:])
print(json.dumps({'passed':True,'window':start,'results':out}))
