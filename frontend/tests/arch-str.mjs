import {chromium, expect} from '@playwright/test';
import assert from 'node:assert/strict';
import {spawn, execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {mkdir, readFile, writeFile, realpath, rm, mkdtemp} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve, join} from 'node:path';
import {createInterface} from 'node:readline';
import {createServer} from 'vite';
import {signIn, openTestProject, TEST_PASSWORD, cleanLocalTestDatabase} from './account-helper.mjs';

// Browser plugin not available: isolated Playwright, localhost database and synthetic IFC only.
const output=await mkdtemp(join(tmpdir(),'bim-insight-arch-str-'));
const database=`bim_insight_test_archstr_${Date.now()}`,directory=resolve('.local',database);
await mkdir(directory);process.env.BIM_UI_TEST='1';
const fixture=resolve(directory,'fixtures');
await promisify(execFile)(resolve('.venv/Scripts/python.exe'),['-c','import sys; from pathlib import Path; from backend.research.arch_str import create_analytic_fixture; create_analytic_fixture(Path(sys.argv[1]))',fixture],{windowsHide:true,env:{...process.env,PYTHONPATH:resolve('backend')}});
const backend=spawn(resolve('.venv/Scripts/python.exe'),['-m','app','--desktop','--parent-pid',String(process.pid)],{windowsHide:true,stdio:['ignore','pipe','pipe'],env:{...process.env,PYTHONPATH:resolve('backend'),BIM_MONGODB_URI:'mongodb://127.0.0.1:27017',BIM_DATABASE:database,BIM_DATA_DIR:resolve(directory,'data')}});
backend.stderr.on('data',()=>{});
let server,browser,page;
const result={status:'running',output,browser_plugin:'not_available',production_atlas_r2_used:false,ai_ui:'controlled_fixture',console_errors:[],checks:[]};
try{
 const connection=await new Promise((done,reject)=>{const lines=createInterface({input:backend.stdout}),timer=setTimeout(()=>reject(new Error('Backend startup timeout')),30000);lines.once('line',line=>{clearTimeout(timer);try{done(JSON.parse(line));}catch{reject(new Error('Invalid backend response'));}});});
 const boot=await fetch(connection.base_url+'/api/auth/bootstrap',{method:'POST',headers:{Authorization:`Bearer ${connection.token}`,'Content-Type':'application/json'},body:JSON.stringify({username:'uiadmin',display_name:'ARCH STR test admin',password:TEST_PASSWORD})});assert.ok(boot.ok);
 server=await createServer({root:resolve('frontend'),configFile:resolve('frontend/vite.config.ts'),cacheDir:resolve(directory,'vite-cache'),server:{host:'127.0.0.1',port:0,strictPort:false,proxy:{'/api':{target:connection.base_url,changeOrigin:true,headers:{Authorization:`Bearer ${connection.token}`,Origin:'http://127.0.0.1:1420'}}}}});await server.listen();
 result.url=`http://127.0.0.1:${server.httpServer.address().port}/#inspection`;
 browser=await chromium.launch({headless:true,executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE||resolve(process.env.LOCALAPPDATA,'ms-playwright/chromium-1234/chrome-win64/chrome.exe')});
 page=await browser.newPage({viewport:{width:1536,height:1000}});page.setDefaultTimeout(30000);
 page.on('pageerror',e=>result.console_errors.push(e.message));page.on('console',m=>{if(m.type()==='error')result.console_errors.push(m.text());});
 await page.goto(result.url);await signIn(page);await openTestProject(page,'ARCH STR analytic validation');
 await page.getByLabel('Chọn tệp IFC, PDF, DXF hoặc DWG').setInputFiles(['ARCH','STR'].map(r=>resolve(fixture,r+'.ifc')));
 await page.getByRole('button',{name:'Bắt đầu kiểm tra',exact:true}).click();await page.getByText('Đã xử lý 2/2 tệp',{exact:true}).waitFor({timeout:60000});
 const workspace=page.getByRole('region',{name:'Kiểm tra va chạm 3D'}),coordination=page.getByRole('region',{name:'Phối hợp bản vẽ và mô hình'});
 await coordination.getByText('Đã hiển thị 2/2 mô hình',{exact:true}).waitFor();
 await workspace.getByLabel('Tôi đã kiểm tra các IFC cùng công trình và hệ tọa độ').check();
 await workspace.getByRole('button',{name:'Chạy kiểm tra va chạm',exact:true}).click();await workspace.getByTestId('clash-row').first().waitFor({timeout:60000});
 assert.equal(await workspace.getByTestId('clash-row').count(),24);
 await expect(workspace.locator('.clash-metrics > div').nth(1)).toContainText('2');
 await expect(workspace.locator('.clash-metrics > div').nth(1)).toContainText('Nguồn IFC trong lượt kiểm tra');
 assert.equal(await workspace.getByText(/Không có tuyến ống|Ống \/ gió \/ cáp/).count(),0);
 await workspace.getByRole('button',{name:'Xem va chạm 1 trong 3D',exact:true}).click();await coordination.getByTestId('clash-selection').waitFor();
 await page.route('**/api/projects/ai/runtime',route=>route.fulfill({json:{configured:true,files_present:true}}));
 const bundle=JSON.parse(await readFile(resolve('backend/app/arch_str_knowledge.json'),'utf8')),rule=bundle.rules.find(r=>r.id==='AS-K06');
 const reference={id:`knowledge:AS-K06:v${bundle.version}`,title:rule.title,version:bundle.version,text:rule.text,scope:'source_grounded_advisory_not_a_standard',status:rule.status,source_urls:rule.sources.map(s=>bundle.sources[s].url)};
 let fixtureAdapter=false;
 await page.route('**/api/projects/*/runs/*/issues/*/advice*',route=>route.fulfill({json:route.request().method()==='GET'?{items:[],total:0}:{id:fixtureAdapter?'fixture-adapter':'fixture-base',created_at:'2026-11-13T00:00:00Z',model:{id:'Qwen/Qwen3-4B',revision:'ui-fixture',fine_tuned:fixtureAdapter,quantization:'NF4',adapter:fixtureAdapter?{name:'ui-adapter-fixture',scope:'pair_feedback_pilot',files:{}}:null},proposal:{summary:'Đối chiếu ý đồ kiến trúc và kết cấu trước khi sửa.',options:[{action:'review_design_intent',target:'pair',rationale:'Rà soát hồ sơ đã duyệt và vị trí cửa với người phụ trách.',checks:['design_intent','opening_relationship','recheck_geometry'],references:[]}],missing_data:['design_intent'],citations:[reference.id],requires_review:true},references:[reference],feedback:{state:'unreviewed',revision:0,reviewer:'',note:''},metrics:{elapsed_seconds:1,input_tokens:1,output_tokens:1}}}));
 await workspace.getByRole('button',{name:'Rà soát cặp 1',exact:true}).click();
 await page.route('**/api/projects/*/runs/*/issues/*/review',route=>route.continue({postData:JSON.stringify({...route.request().postDataJSON(),origin:'assistant'})}));
 const review=workspace.getByRole('region',{name:'Rà soát xung đột',exact:true});
 await review.getByLabel('Trạng thái rà soát',{exact:true}).selectOption('insufficient_data');
 await review.getByLabel('Nhận xét',{exact:true}).fill('Assistant technical pre-review; expert confirmation pending.');
 await review.getByRole('button',{name:'Lưu rà soát',exact:true}).click();
 await review.getByText('Trợ lý rà soát sơ bộ · Chưa được chuyên gia xác nhận.',{exact:true}).waitFor();
 await workspace.getByRole('button',{name:'Tạo đề xuất bằng Qwen',exact:true}).click();
 await workspace.getByText('Đối chiếu ý đồ Kiến trúc–Kết cấu',{exact:true}).waitFor();
 await workspace.getByText('Kiểm quan hệ lỗ mở và cấu kiện chủ',{exact:true}).waitFor();
 await workspace.getByText('Nguồn tham chiếu và lần chạy',{exact:true}).click();
 await workspace.getByText('Đã đối chiếu nguồn; chờ chuyên gia duyệt phạm vi áp dụng.',{exact:true}).waitFor();
 await expect(workspace.getByRole('link',{name:'Đọc nguồn gốc 1',exact:true})).toHaveAttribute('href',reference.source_urls[0]);
 await workspace.getByText('Model gốc · chưa fine-tune chuyên ngành',{exact:true}).waitFor();
 fixtureAdapter=true;
 await workspace.getByRole('button',{name:'Tạo đề xuất bằng Qwen',exact:true}).click();
 await workspace.getByText('Adapter pilot · ui-adapter-fixture · đang thử nghiệm phản hồi kỹ thuật',{exact:true}).waitFor();
 assert.equal(await workspace.getByText('Model gốc · chưa fine-tune chuyên ngành',{exact:true}).count(),0);
 result.checks.push('Base and adapter provenance remain distinct in saved advice UI');
 result.checks.push('Real analytic IFC import: two sources; 24 hard pairs','No MEP-required warning','3D selection','Assistant review provenance saved and visible','Advisory action and primary-source link, expert status visible');
 for(const [name,width,height]of [['desktop',1536,1000],['mobile',390,844]]){await page.setViewportSize({width,height});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);await workspace.getByRole('region',{name:'Đề xuất Qwen cho xung đột',exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:resolve(output,name+'.png'),animations:'disabled'});}
 assert.deepEqual(result.console_errors,[]);result.status='passed';
}catch(error){result.error=error.message;result.status='failed';await page?.screenshot({path:resolve(output,'failure.png')}).catch(()=>{});throw error;}
finally{
 await browser?.close();await server?.close();
 if(backend.exitCode===null){await promisify(execFile)(resolve('.venv/Scripts/python.exe'),['-c','import psutil,sys\np=psutil.Process(int(sys.argv[1])); assert "--desktop" in p.cmdline() and sys.argv[2] in p.cmdline()\nfor c in reversed(p.children(recursive=True)):\n try: c.kill()\n except psutil.NoSuchProcess: pass\np.kill()',String(backend.pid),String(process.pid)],{windowsHide:true});await new Promise(done=>{if(backend.exitCode!==null)done();else backend.once('exit',done);});}
 await cleanLocalTestDatabase(database);result.isolated_database_removed=true;
 const target=await realpath(directory);assert.equal(target,resolve(await realpath('.local'),database));await rm(target,{recursive:true,force:true,maxRetries:3});
 await writeFile(resolve(output,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
