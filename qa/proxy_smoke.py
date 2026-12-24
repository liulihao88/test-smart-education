import http.cookiejar,urllib.request,json,subprocess,os
jar=http.cookiejar.CookieJar();c=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar));base='http://172.30.0.10/api/v1';out=[]
def req(path,body=None):
 r=c.open(urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Origin':'http://localhost:8080','Content-Type':'application/json'}));d=json.load(r);assert d['code']=='OK',d;out.append({'path':path,'status':r.status,'code':d['code']});return d['data']
d=req('/auth/captcha');client=next(x.value for x in jar if x.name=='se_captcha_client')
# Read a real Redis challenge through its protocol from the QA client attached to both test networks.
import socket
s=socket.create_connection(('redis',6379));key='captcha:'+client;s.sendall(f'*2\r\n$3\r\nGET\r\n${len(key)}\r\n{key}\r\n'.encode());f=s.makefile('rb');size=int(f.readline()[1:]);answer=f.read(size).decode().split(':')[1];s.close()
req('/auth/login',dict(username='teacher_demo',password='change-this-demo-password',captcha_id=d['captcha_id'],captcha_code=answer));req('/auth/me');req('/auth/logout',{});print(json.dumps({'passed':True,'results':out}))
