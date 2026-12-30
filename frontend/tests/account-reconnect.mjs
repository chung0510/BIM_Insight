import {chromium,expect} from '@playwright/test';
import {createServer} from 'vite';
import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';

// All API calls are intercepted; this test never creates users or writes to MongoDB/R2.
const output=resolve(process.env.BIM_RECONNECT_ARTIFACTS||'.local/mongodb-reconnect-20261203/ui');
await mkdir(output,{recursive:true});
const server=await createServer({root:resolve('frontend'),configFile:resolve('frontend/vite.config.ts'),cacheDir:resolve(output,'vite-cache'),server:{host:'127.0.0.1',port:0,strictPort:false}});
let browser,page;
const result={browser_plugin:'not_available',scope:'rendered_app_with_controlled_API_faults_no_database_writes',checks:[],page_errors:[]};
try{
 await server.listen();
 const origin=`http://127.0.0.1:${server.httpServer.address().port}`;
 browser=await chromium.launch({channel:'chrome',headless:true});
 const context=await browser.newContext({viewport:{width:1440,height:1000}});
 page=await context.newPage();
 page.on('pageerror',e=>result.page_errors.push(e.message));
 let stateCalls=0,posts=0,failure={detail:'database_unavailable',reason:'database_tls_rejected',retryable:true},recovered=false;
 let disconnect=false,invalid=false,hold;
 await page.route('**/api/**',async route=>{
  const request=route.request(),path=new URL(request.url()).pathname;
  if(request.method()!=='GET'){posts++;return route.fulfill({status:405,json:{detail:'unexpected_test_write'}});}
  if(path==='/api/health')return route.fulfill({json:{capabilities:{file_inspection:true},processing_limits:{queue_files:200},file_limits:{pdf:100000},deployment:'desktop'}});
  assert.equal(path,'/api/auth/state','Only safe startup reads are allowed');
  stateCalls++;
  if(hold)await hold;
  if(disconnect){disconnect=false;return route.abort('failed');}
  await route.fulfill(recovered?{json:invalid?{}:{setup_required:false}}:{status:503,json:failure});
 });
 await page.clock.install();
 await page.goto(origin,{waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toBeVisible();
 await page.screenshot({path:resolve(output,'network-rejected.png')});
 recovered=true;
 await page.clock.fastForward(6000);
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible({timeout:2500});
 assert.ok(stateCalls>=2,'Account state must retry after temporary database rejection');
 await page.getByLabel('Tên đăng nhập',{exact:true}).fill('unsent-user');
 const settled=stateCalls;
 await page.evaluate(()=>{window.dispatchEvent(new Event('focus'));window.dispatchEvent(new Event('online'));});
 await page.clock.fastForward(30000);
 assert.equal(stateCalls,settled,'Successful startup must stop retrying and preserve the form');
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toHaveValue('unsent-user');
 result.checks.push('Temporary503 automatically recovers without click/reload; successful startup stops polling and preserves input.');
 await page.screenshot({path:resolve(output,'recovered-login.png')});

 recovered=false;failure={detail:'database_unavailable',reason:'database_authentication_failed',retryable:false};
 await page.reload({waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toBeVisible();
 const permanent=stateCalls;
 await page.clock.fastForward(60000);
 assert.equal(stateCalls,permanent,'Permanent configuration/authentication failures must not hammer Atlas');
 recovered=true;
 await page.getByRole('button',{name:'Kết nối lại',exact:true}).click();
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible();
 result.checks.push('Permanent database authentication failure stops automatic retries; manual retry works after repair.');

 recovered=false;failure={detail:'database_unavailable',reason:'database_tls_rejected',retryable:true};
 await page.reload({waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toContainText('Atlas');
 await expect(page.getByRole('status')).toContainText('tự kết nối lại');
 recovered=true;
 await page.evaluate(()=>window.dispatchEvent(new Event('online')));
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible();
 result.checks.push('Online event immediately retries; transport rejection gives a specific Atlas explanation.');
 await page.setViewportSize({width:390,height:844});
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
 await page.screenshot({path:resolve(output,'recovered-mobile.png')});

 disconnect=true;
 await page.reload({waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toContainText('mạng');
 await page.clock.fastForward(6000);
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible();
 result.checks.push('A dropped network request automatically recovers with a Vietnamese explanation.');

 let release;
 hold=new Promise(done=>{release=done;});
 const beforeHold=stateCalls;
 await page.reload({waitUntil:'domcontentloaded'});
 await expect.poll(()=>stateCalls).toBeGreaterThan(beforeHold);
 const pendingCalls=stateCalls;
 await page.evaluate(()=>{for(let i=0;i<5;i++){window.dispatchEvent(new Event('online'));window.dispatchEvent(new Event('focus'));}});
 await page.clock.fastForward(1000);
 assert.equal(stateCalls,pendingCalls,'Network/focus events must not start overlapping requests');
 hold=undefined;release();
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible();
 result.checks.push('Concurrent online/focus events do not duplicate a pending startup request.');

 invalid=true;
 await page.reload({waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toContainText('chưa hợp lệ');
 const malformed=stateCalls;
 await page.clock.fastForward(30000);
 assert.equal(stateCalls,malformed);
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toHaveCount(0);
 await expect(page.getByRole('heading',{name:'Tạo tài khoản quản trị đầu tiên',exact:true})).toHaveCount(0);
 result.checks.push('Malformed account state never opens bootstrap/login or starts a retry loop.');
 await page.clock.resume();
 invalid=false;recovered=true;
 hold=new Promise(done=>{release=done;});
 const timeoutStarted=Date.now();
 await page.reload({waitUntil:'domcontentloaded'});
 await expect(page.getByRole('alert')).toContainText('mạng',{timeout:25000});
 result.timeout_elapsed_ms=Date.now()-timeoutStarted;
 assert.ok(result.timeout_elapsed_ms>=14000&&result.timeout_elapsed_ms<26000,'Pending state read must time out near15seconds');
 hold=undefined;release();
 await expect(page.getByLabel('Tên đăng nhập',{exact:true})).toBeVisible({timeout:10000});
 result.checks.push('Actual15-second request deadline aborts a stalled read, ignores its late response and automatically retries successfully.');
 await expect(page.locator('vite-error-overlay')).toHaveCount(0);
 assert.equal(posts,0,'No automatic login/registration or other writes');
 assert.deepEqual(result.page_errors,[]);
 result.status='passed';result.state_calls=stateCalls;result.write_requests=posts;
}catch(error){result.status='failed';result.error=String(error.message).slice(0,700);result.screen=await page?.locator('.account-form-panel').innerText().catch(()=>null);await page?.screenshot({path:resolve(output,'failure.png')}).catch(()=>{});process.exitCode=1;}
finally{await browser?.close();await server.close();await writeFile(resolve(output,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));}
