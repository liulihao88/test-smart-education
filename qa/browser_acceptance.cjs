const {chromium}=require('./browser-tools/node_modules/playwright');
const {execFileSync}=require('node:child_process');
const fs=require('node:fs');
const results=[], errors=[];
function record(name,detail){results.push({name,passed:true,detail});console.log('PASS',name,detail||'');}
function requireTrue(ok,msg){if(!ok)throw Error(msg);}
const docker=(args)=>execFileSync('docker',args,{encoding:'utf8'}).trim();
(async()=>{
 let browser; let redisStopped=false;
 try{
 browser=await chromium.launch({headless:true,executablePath:'/Users/liulihao/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell'});
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://localhost:5173/result');await page.waitForURL('**/login');
 await page.locator('img[alt="图形验证码"]').waitFor();record('anonymous route redirects');
 for(const width of [1440,375]){
  await page.setViewportSize({width,height:1000});
  const geometry=await page.evaluate(()=>{
   const form=document.querySelector('form'),aside=document.querySelector('aside'),main=document.querySelector('main');
   const box=e=>{const b=e.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height,right:b.right,bottom:b.bottom}};
   return {width:innerWidth,scroll:document.documentElement.scrollWidth,form:box(form),aside:box(aside),main:box(main),inputs:[...form.querySelectorAll('input,button')].map(box)};
  });
  requireTrue(geometry.scroll<=width,'horizontal overflow '+JSON.stringify(geometry));
  requireTrue(geometry.inputs.every(b=>b.x>=0&&b.right<=width),'form outside viewport');
  const a=geometry.aside;requireTrue(geometry.inputs.every(b=>!(b.x<a.right&&b.right>a.x&&b.y<a.bottom&&b.bottom>a.y)),'floating controls cover input');
  await page.screenshot({path:`qa/browser-${width}.png`,fullPage:true});record('layout '+width,geometry);
 }
 await page.getByRole('button',{name:'翻译',exact:true}).click();await page.getByText('暂未配置',{exact:true}).waitFor();record('floating control feedback');
 await page.getByRole('button',{name:'登录',exact:true}).click();await page.getByRole('alert').filter({hasText:'账号需为'}).waitFor();record('empty account validation');
 await page.getByPlaceholder('请输入教师账号').fill('teacher_demo');await page.getByPlaceholder('请输入登录密码').fill('wrong-password');
 requireTrue(await page.getByPlaceholder('请输入登录密码').getAttribute('type')==='password','password visible');
 async function answer(){
  await page.locator('img[alt="图形验证码"]').waitFor();
  const cookie=(await context.cookies()).find(c=>c.name==='se_captcha_client');
  const raw=docker(['exec','smarteducation-qa-redis-1','redis-cli','--raw','GET','captcha:'+cookie.value]);
  requireTrue(raw.includes(':'),'challenge not stored');await page.getByPlaceholder('请输入验证码').fill(raw.split(':')[1]);
 }
 await answer();await page.getByRole('button',{name:'登录',exact:true}).click();
 await page.getByRole('alert').filter({hasText:'账号或密码错误'}).waitFor();
 requireTrue((await context.cookies()).every(c=>c.name!=='se_session'),'wrong login established session');
 await page.screenshot({path:'qa/browser-wrong-password.png',fullPage:true});record('wrong password feedback');
 await page.getByPlaceholder('请输入登录密码').fill('change-this-demo-password');await answer();
 await page.getByPlaceholder('请输入验证码').press('Enter');await page.waitForURL('**/result');
 await page.getByText('账号：teacher_demo',{exact:true}).waitFor();record('normal login via keyboard');
 await page.reload();await page.getByRole('heading',{name:'登录成功'}).waitFor();record('reload restores session');
 await page.goto('http://localhost:5173/login');await page.waitForURL('**/result');record('authenticated login redirects');
 await page.screenshot({path:'qa/browser-result.png',fullPage:true});
 docker(['stop','smarteducation-qa-redis-1']);redisStopped=true;
 await page.getByRole('button',{name:'退出登录',exact:true}).click();await page.getByRole('alert').filter({hasText:'退出失败'}).waitFor();
 requireTrue(page.url().endsWith('/result'),'outage claimed logout success');
 await page.screenshot({path:'qa/browser-logout-outage.png',fullPage:true});record('logout outage preserves result and reports failure');
 await page.reload();await page.getByRole('alert').filter({hasText:'服务暂不可用'}).waitFor();
 await page.screenshot({path:'qa/browser-session-outage.png',fullPage:true});record('session restore outage shows retry');
 docker(['start','smarteducation-qa-redis-1']);redisStopped=false;
 await page.getByRole('button',{name:'重试',exact:true}).click();
 // Redis restart may revoke ephemeral sessions; both documented outcomes must return a usable page.
 await page.waitForFunction(()=>document.querySelector('h1')&& !document.querySelector('main > section > [role="alert"]'));
 if(page.url().endsWith('/result')){await page.getByRole('button',{name:'退出登录',exact:true}).click();await page.waitForURL('**/login');}
 await page.locator('img[alt="图形验证码"]').waitFor();
 await page.getByRole('button',{name:'快速登录（快速调试，上线前移除）',exact:true}).click();await page.waitForURL('**/result');record('development quick login');
 const token=(await context.cookies()).find(c=>c.name==='se_session').value;
 await page.getByRole('button',{name:'退出登录',exact:true}).click();await page.waitForURL('**/login');
 const revoked=await context.request.get('http://localhost:5173/api/v1/auth/me',{headers:{Cookie:'se_session='+token}});requireTrue(revoked.status()===401,'session not revoked');record('browser logout revokes session');
 await page.goto('http://localhost:5173/result');await page.waitForURL('**/login');record('logout route guard');
 await page.locator('img[alt="图形验证码"]').waitFor();
 const src=await page.locator('img[alt="图形验证码"]').getAttribute('src');
 await page.getByTitle('刷新验证码',{exact:true}).click();await page.waitForFunction(old=>document.querySelector('img[alt="图形验证码"]')?.getAttribute('src')!==old&&!!document.querySelector('img[alt="图形验证码"]'),src);record('captcha refresh changes image');
 docker(['stop','smarteducation-qa-redis-1']);redisStopped=true;
 await page.getByTitle('刷新验证码',{exact:true}).click();await page.getByRole('alert').filter({hasText:'服务暂不可用'}).waitFor();
 await page.screenshot({path:'qa/browser-captcha-outage.png',fullPage:true});record('captcha outage feedback');
 docker(['start','smarteducation-qa-redis-1']);redisStopped=false;
 await page.getByTitle('刷新验证码',{exact:true}).click();await page.locator('img[alt="图形验证码"]').waitFor();record('captcha outage recovery');
 const prod=await browser.newContext({viewport:{width:1440,height:1000}});const pp=await prod.newPage();
 await pp.goto('http://localhost:4173/login');await pp.locator('form').waitFor();
 requireTrue(await pp.getByRole('button',{name:/快速登录/}).count()===0,'production quick login visible');
 await pp.screenshot({path:'qa/browser-production.png',fullPage:true});record('production bundle hides quick login');
 requireTrue(errors.length===0,'page errors '+errors.join(','));record('no uncaught browser errors');
 }catch(e){results.push({name:'test run',passed:false,error:e.stack});console.error(e);process.exitCode=1;}
 finally{if(redisStopped)docker(['start','smarteducation-qa-redis-1']);if(browser)await browser.close();fs.writeFileSync('qa/browser-results.json',JSON.stringify({results,errors},null,2));}
})();
