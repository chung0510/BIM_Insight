import {chromium,expect} from '@playwright/test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {mkdtemp,readFile,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';

// Browser plugin not available. UI fixtures prove navigation/wiring, not live Revit or Supabase.
const output=await mkdtemp(join(tmpdir(),'bim-revit-classroom-'));
const profile={...JSON.parse(await readFile('revit-addin/rubric/bim-insight-arch-65-v1.json','utf8')),sha256:'f'.repeat(64)};
const hex=n=>n.toString(16).padStart(32,'0'),now='2026-12-24T10:00:00Z';
const room={id:hex(1),code:'REVIT-TEST',name:'TEST',term:'2027',teacher_name:'Giáo viên A',teacher_id:hex(22),archived:false,revision:1,student_count:1,assignment_count:1,submission_count:0,pending_count:0,published_count:0};
const task={id:hex(2),title:'TEST-1',instructions:'Nộp mô hình và kết quả 65 tiêu chí.',class_id:room.id,class_context:room,due_at:'2026-12-25T11:26:00Z',rubric_id:profile.id,rubric_version:profile.version,require_template:false,origin:'practice'};
const reviews=[],submissions=[],requests=[],errors=[],unknown=[],consoleLogs=[],httpFailures=[];
let failingSubmit=false,denyTask=false;
const pageOf=(items,url)=>{const offset=+(url.searchParams.get('offset')??0),limit=+(url.searchParams.get('limit')??20);return {items:items.slice(offset,offset+limit),total:items.length,offset,limit};};
function review(id,matched=true){
 const criteria=profile.criteria.map(c=>({...c,status:c.mode==='manual'?'manual_pending':'passed',points:c.mode==='manual'?null:c.max_points,evidence:[],measured:c.mode==='automatic'?1:null}));
 return {id,file_name:'Project1.rvt',created_at:now,source_sha256:'a'.repeat(64),source_matched:matched,rubric_id:profile.id,rubric_version:profile.version,rubric_sha256:profile.sha256,
 criteria,summary:{automatic_earned:76.5,automatic_assessed_max:76.5,automatic_assessed:52,manual_pending:13,total_points:null},local_manual_reviews:[],files:[],owner_id:hex(21),trust:'client_report_validated_not_expert_approved'};
}
async function fixture(route,role){
 const req=route.request(),url=new URL(req.url()),path=url.pathname,method=req.method(),send=(json,status=200)=>route.fulfill({status,json});
 requests.push({path,method,role});
 const user={id:role==='teacher'?hex(22):hex(21),realm_id:'classroom-ui',role,username:role,display_name:role==='teacher'?'Giáo viên A':'Sinh viên B',must_change_password:false,disabled:false,revision:1};
 if(path==='/api/health')return send({capabilities:{file_inspection:true},processing_limits:{},file_limits:{},deployment:'web'});
 if(path==='/api/auth/state')return send({setup_required:false});
 if(path==='/api/auth/login')return send({session_token:`test-${role}`,user,expires_in:3600});
 if(path==='/api/auth/me')return send(user);
 if(path==='/api/auth/logout')return send({ok:true});
 if(path.startsWith('/api/revit/')||path.startsWith('/api/practice/'))assert.equal(req.headers()['x-bim-session'],`test-${role}`);
 if(path==='/api/practice/classes')return send(pageOf([room],url));
 if(path===`/api/practice/classes/${room.id}`)return send(room);
 if(path==='/api/practice/summary')return send({classes:1,assignments:1,submissions:submissions.length,pending:submissions.length,published:0,unread:0});
 if(path==='/api/practice/submissions')return send(pageOf([],url));
 if(path==='/api/practice/notifications')return send({items:[{id:'revit-grade-notice',kind:'revit_grade_published',title:'Đã có phản hồi bài Revit',body:task.title,assignment_id:task.id,class_id:room.id,submission_id:submissions[0]?.id,created_at:now,read_at:now}],total:1,offset:0,limit:20,unread:0,upcoming:[]});
 if(path==='/api/revit/status')return send({configured:true,available:true,mode:'backend_service',profile_id:profile.id,profile_version:profile.version});
 if(path==='/api/revit/profile')return send(profile);
 if(path==='/api/revit/assignments')return send(pageOf([task],url));
 if(path===`/api/revit/assignments/${task.id}`)return denyTask?send({detail:'revit_assignment_not_found'},404):send(task);
 if(path==='/api/revit/native/status')return send({available:false,local_only:true,code:'revit_native_busy'});
 if(path==='/api/revit/reviews')return send(pageOf(reviews,url));
 if(path==='/api/revit/reviews/validate')return send({valid:true,file_name:'Project1.rvt',sha256:'a'.repeat(64)});
 if(path==='/api/revit/reviews/import'){
  const body=req.postDataBuffer().toString();assert.match(body,/name="report"/);
  const value=review(hex(40+reviews.length),body.includes('name="source"'));reviews.unshift(value);return send(value,201);
 }
 if(path===`/api/revit/assignments/${task.id}/submissions`){
  const data=req.postDataJSON();assert.equal(role,'student');
  if(failingSubmit){failingSubmit=false;return send({detail:'revit_cloud_unavailable'},503);}
  const r=reviews.find(r=>r.id===data.review_id);assert.equal(r?.source_matched,true);
  let saved=submissions.find(s=>s.id===data.id);
  if(!saved){saved={id:data.id,review_id:r.id,file_name:r.file_name,assignment_id:task.id,assignment_title:task.title,class_id:room.id,student_id:hex(21),student_name:'Sinh viên B',attempt:submissions.length+1,late:false,created_at:now,grade:null};submissions.unshift(saved);}
  return send(saved,201);
 }
 if(path==='/api/revit/submissions')return send(pageOf(url.searchParams.get('published')==='true'?submissions.filter(s=>s.grade?.published):submissions,url));
 const match=path.match(/^\/api\/revit\/(reviews|submissions)\/([a-f0-9]{32})(.*)$/);
 if(match){
  const [,kind,id,suffix]=match,s=submissions.find(r=>r.id===id),r=reviews.find(r=>r.id===(kind==='reviews'?id:s?.review_id));
  if(!r)return send({detail:'revit_review_not_found'},404);
  if(suffix==='/analysis')return send(pageOf([],url));
  if(suffix==='/grade'){
   assert.equal(role,'teacher');const data=req.postDataJSON();
   const criteria=r.criteria,grade={...data,revision:data.expected_revision+1,criteria,summary:{earned:76.5,assessed_max:76.5,assessed_count:52,complete:false,total_points:null},reviewer_name:'Giáo viên A',created_at:now};s.grade=grade;return send(grade);
  }
  return send(kind==='reviews'?r:{submission:s,review:r,grade:role==='student'&&!s.grade?.published?null:s.grade});
 }
 unknown.push(`${role} ${method} ${path}`);return send({detail:'unexpected_fixture_endpoint'},404);
}
let server,browser;
async function open(role){
 const page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))consoleLogs.push({type:m.type(),text:m.text()});});
 page.on('response',r=>{if(r.status()>=400)httpFailures.push({path:new URL(r.url()).pathname,status:r.status()});});
 await page.route('**/api/**',r=>fixture(r,role));await page.goto(url);
 await login(page,role);
 await expect(page.getByRole('button',{name:role==='teacher'?'Lớp giảng dạy':'Lớp của tôi',exact:true})).toBeVisible();return page;
}
async function login(page,role){
 await page.getByLabel('Tên đăng nhập',{exact:true}).fill(role);await page.getByLabel('Mật khẩu',{exact:true}).fill('fixture-password');await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
}
let url;
const checks=[];
try{
 server=await createServer({root:resolve('frontend'),configFile:resolve('frontend/vite.config.ts'),cacheDir:join(output,'vite-cache'),server:{host:'127.0.0.1',port:0,strictPort:false}});await server.listen();url=`http://127.0.0.1:${server.httpServer.address().port}/#classes`;
 browser=await chromium.launch({headless:true,args:['--disable-gpu'],executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE||resolve(process.env.LOCALAPPDATA,'ms-playwright/chromium-1234/chrome-win64/chrome.exe')});
 const student=await open('student');
 assert.match(await student.title(),/BIM Insight|Xưởng Học/);await expect(student.locator('vite-error-overlay')).toHaveCount(0);
 await student.getByRole('button',{name:'Mở lớp REVIT-TEST',exact:true}).click();await student.getByRole('button',{name:'Bài thực hành',exact:true}).click();
 await expect(student.getByRole('heading',{name:'TEST-1',exact:true})).toBeVisible();
 await student.screenshot({path:join(output,'01-class-assignment.png'),animations:'disabled'});
 await student.getByRole('button',{name:'Nộp bài TEST-1',exact:true}).click();
 await expect(student.getByLabel('Dự án để nộp',{exact:true})).toHaveCount(0);await expect(student.getByRole('button',{name:'Xác nhận nộp Revit',exact:true})).toBeDisabled();
 await expect(student.getByText(/Chưa có kết quả phù hợp để nộp/)).toBeVisible();checks.push('Class task opens Revit submission with actionable empty state, no IFC project requirement.');
 await student.getByRole('link',{name:'Kiểm tra mô hình',exact:true}).click();
 await expect(student).toHaveURL(new RegExp(`#revit65\\?tab=checks&assignment=${task.id}&class=${room.id}`));
 await expect(student.getByRole('region',{name:'Bài tập đang kiểm tra',exact:true})).toContainText('TEST-1');
 await student.reload();await login(student,'student');await expect(student.getByRole('region',{name:'Bài tập đang kiểm tra',exact:true})).toContainText('TEST-1',{timeout:20000});
 checks.push('Assignment/class context survives navigation and reload.');
 await student.getByLabel('Báo cáo Add-in JSON',{exact:true}).setInputFiles({name:'report.json',mimeType:'application/json',buffer:Buffer.from('{}')});
 await student.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();
 await expect(student.getByRole('button',{name:'Dùng kết quả này để nộp bài',exact:true})).toBeDisabled();
 await student.getByLabel('Tệp nguồn RVT (khuyến nghị)',{exact:true}).setInputFiles({name:'Project1.rvt',mimeType:'application/octet-stream',buffer:Buffer.from('fixture-source')});
 await student.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();
 await expect(student.getByTestId('revit-total')).toHaveText('Chưa có tổng /100');
 await student.screenshot({path:join(output,'02-score-and-submit.png'),animations:'disabled'});
 await student.getByRole('button',{name:'Dùng kết quả này để nộp bài',exact:true}).click();
 await expect(student.getByLabel('Lượt tự kiểm để nộp',{exact:true})).toHaveValue(reviews[0].id);
 failingSubmit=true;await student.getByRole('button',{name:'Xác nhận nộp Revit',exact:true}).click();
 await expect(student.getByRole('alert')).toBeVisible();assert.equal(submissions.length,0);
 await student.getByRole('button',{name:'Xác nhận nộp Revit',exact:true}).click();
 await expect(student.getByRole('status').filter({hasText:'Đã nộp bài TEST-1'})).toBeVisible();assert.equal(submissions.length,1);
 checks.push('Matched RVT result preselected; failed save never claims success; retry creates exactly one submission.');
 await student.getByRole('button',{name:'Bài nộp của tôi',exact:true}).click();await expect(student.getByRole('heading',{name:'Bài nộp Revit của tôi',exact:true})).toBeVisible();await student.getByRole('button',{name:'Xem kết quả',exact:true}).click();await expect(student.getByTestId('revit-total')).toHaveText('Chưa có tổng /100');
 const teacher=await open('teacher');await teacher.getByRole('button',{name:'Bài nộp cần chấm',exact:true}).click();await teacher.getByRole('button',{name:'Mở đánh giá',exact:true}).click();
 await expect(teacher.getByLabel('Mức điểm D25',{exact:true})).toBeVisible();await teacher.getByRole('button',{name:'Công bố phản hồi',exact:true}).click();await expect(teacher.getByText('Đã công bố',{exact:true}).first()).toBeVisible();
 await student.getByRole('button',{name:'Điểm và phản hồi',exact:true}).click();await student.getByRole('button',{name:'Xem kết quả',exact:true}).click();await expect(student.getByText('Đã công bố',{exact:true}).first()).toBeVisible();await expect(student.getByLabel('Mức điểm D25',{exact:true})).toHaveCount(0);checks.push('Submission reaches teacher inbox and published feedback reaches student results without student grading controls.');
 await student.getByRole('button',{name:'Thông báo',exact:true}).click();await student.getByRole('button',{name:'Mở nội dung',exact:true}).click();await expect(student.getByRole('region',{name:'Bài nộp Revit',exact:true})).toContainText(task.title);checks.push('Revit publication notification opens the correct Revit assignment, not the IFC submission screen.');
 await student.getByRole('button',{name:'Kiểm tra mô hình',exact:true}).click();await expect(student).toHaveURL(/#revit65$/);await expect(student.getByRole('region',{name:'Nhập lượt tự kiểm Revit',exact:true})).toBeVisible();
 await student.getByRole('button',{name:'Bài Revit của tôi',exact:true}).click();await expect(student.getByRole('heading',{name:'TEST-1',exact:true})).toBeVisible();checks.push('Check-model sidebar routes to Revit65; assigned task is actionable in My Revit tasks.');
 await student.setViewportSize({width:390,height:844});await student.screenshot({path:join(output,'03-mobile-assignments.png'),animations:'disabled'});assert.ok(await student.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 await student.getByRole('button',{name:'Nộp bài TEST-1',exact:true}).click();await student.screenshot({path:join(output,'04-mobile-submission.png'),animations:'disabled'});assert.ok(await student.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 task.class_context={...room,archived:true};await student.reload();await login(student,'student');await student.getByRole('button',{name:'Bài Revit của tôi',exact:true}).click();await student.getByRole('button',{name:'Nộp bài TEST-1',exact:true}).click();await expect(student.getByLabel('Lượt tự kiểm để nộp',{exact:true})).toBeDisabled();checks.push('Mobile has no horizontal overflow; archived class cannot submit.');
 assert.deepEqual(unknown,[]);assert.deepEqual(errors,[]);
 assert.deepEqual(httpFailures,[{path:`/api/revit/assignments/${task.id}/submissions`,status:503}]);
 assert.equal(consoleLogs.filter(m=>m.type==='error'&&!m.text.includes('503')).length,0);
 assert.equal(requests.some(r=>r.path==='/api/projects'),false);
 await writeFile(join(output,'checks.json'),JSON.stringify({passed:true,url,checks,errors,unknown,requests,consoleLogs,httpFailures,viewports:[[1440,1000],[390,844]],live_revit_or_cloud:false},null,2));
 console.log(JSON.stringify({passed:true,checks:checks.length,output,browser_plugin:'not_available',live_revit_or_cloud:false}));
}catch(error){for(const [i,page] of (browser?.contexts().flatMap(c=>c.pages())??[]).entries())await page.screenshot({path:join(output,`failure-${i}.png`)}).catch(()=>{});await writeFile(join(output,'failure.json'),JSON.stringify({error:String(error),checks,unknown,errors,requests},null,2));console.error(output);throw error;}
finally{await browser?.close();await server?.close();}
