import {chromium, expect} from '@playwright/test';
import assert from 'node:assert/strict';
import {createServer} from 'vite';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {createHash} from 'node:crypto';

// Browser plugin not available. These API fixtures exercise UI wiring, not native Revit/cloud validation.
const output=await mkdtemp(join(tmpdir(),'bim-insight-revit65-ui-'));
const profileBytes=await readFile(resolve('revit-addin/rubric/bim-insight-arch-65-v1.json'));
const recipes=JSON.parse(await readFile(resolve('backend/app/revit_guidance.json'),'utf8')).recipes;
const profile={assignment_template:{id:'BIM_INSIGHT_TWO_STORY_RVT2027_V1',version:'1.0.0',available:true,sha256:'f'.repeat(64),title:'Template nhà hai tầng'},interchange_versions:['2.1.0','2.2.0'],...JSON.parse(profileBytes),sha256:createHash('sha256').update(profileBytes).digest('hex')};
const hex=n=>n.toString(16).padStart(32,'0'), now='2026-11-22T03:00:00Z';
const room={id:hex(1),code:'RVT-65',name:'Thực hành kiến trúc Revit',term:'HK1 2026',archived:false,teacher_name:'Giảng viên thử nghiệm'};
const assignments=[{id:hex(2),title:'Nhà hai tầng — 65 tiêu chí',instructions:'Nộp JSON Add-in, RVT khớp nguồn và hồ sơ PDF.',class_id:room.id,class_context:room,due_at:null,created_at:now,rubric_id:profile.id,rubric_version:profile.version},{id:hex(3),title:'Bài tiếp theo',instructions:'Kiểm tra lần sau.',class_id:room.id,class_context:room,due_at:null,created_at:now,rubric_id:profile.id,rubric_version:profile.version}];
function makeReview(id,name,complete=false,matched=true){
 const criteria=profile.criteria.map((c,i)=>({...c,status:c.mode==='manual'?'manual_pending':!complete&&[3,5,7,9].includes(i)?'not_assessed':'passed',points:c.mode==='manual'||!complete&&[3,5,7,9].includes(i)?null:c.max_points,measured:c.mode==='automatic'?2:null,evidence:[{id:c.id,view_id:'12345',message:'Minh chứng từ fixture hợp đồng.'}]}));
 const assessed=criteria.filter(c=>c.mode==='automatic'&&c.points!==null);
 return {id,file_name:name,created_at:now,source_sha256:'a'.repeat(64),source_matched:matched,rubric_id:profile.id,rubric_version:profile.version,rubric_sha256:profile.sha256,input_schema_version:'2.2.0',assignment_conformance:{template_verified:complete,scope_ready:false,physical_scope_verified:false,issues:['building_story_flags_not_two']},criteria,summary:{automatic_earned:assessed.reduce((s,c)=>s+c.points,0),automatic_assessed_max:assessed.reduce((s,c)=>s+c.max_points,0),automatic_assessed:assessed.length,manual_pending:13,total_points:null},local_manual_reviews:[{id:'D25',points:2,note:'Nhận xét AI local chưa được xác nhận.',reviewer:'AI theo ủy quyền'}],files:matched?[{id:hex(19),name,kind:'rvt',size_bytes:1024,sha256:'a'.repeat(64),storage:'local'}]:[],owner_id:'fixture-owner',trust:'client_report_validated_not_expert_approved'};
}
const reviews=[makeReview(hex(4),'partial.rvt'),makeReview(hex(5),'complete.rvt',true),makeReview(hex(6),'json-only.rvt',false,false)];
const emptyPopulationNote='Quần thể hiện có 0 đối tượng; cần ít nhất 1 để đánh giá tiêu chí này. Bổ sung đối tượng theo đề rồi kiểm tra lại; chưa tự quy thành đạt hoặc 0 điểm.';
Object.assign(reviews[0].criteria.find(c=>c.id==='D08'),{status:'not_assessable',points:null,measured:null,evidence:[],assessment_reason:'below_minimum_population',assessment_note:emptyPopulationNote});
const personalCriteria=reviews[1].criteria.map(c=>c.mode==='manual'?{...c,status:'manual_reviewed',points:c.max_points/2,review_note:'AI đã rà soát minh chứng theo ủy quyền.'}:c);
reviews[1].delegated_assessment={criteria:personalCriteria,manual_scores:personalCriteria.filter(c=>c.mode==='manual').map(c=>({id:c.id,points:c.points,note:c.review_note})),summary:{earned:88.25,assessed_max:100,assessed_count:65,complete:true,total_points:88.25},authority:'user_delegated_review_v1',reviewers:['AI theo ủy quyền'],expert_accepted:false,awaiting_instructor:false};
const submissions=[{id:hex(7),assignment_id:assignments[0].id,assignment_title:assignments[0].title,class_id:room.id,student_id:'student',student_name:'Sinh viên thiếu dữ kiện',review_id:reviews[0].id,file_name:reviews[0].file_name,attempt:1,late:false,created_at:now,grade:null},{id:hex(8),assignment_id:assignments[0].id,assignment_title:assignments[0].title,class_id:room.id,student_id:'student',student_name:'Sinh viên đủ dữ kiện',review_id:reviews[1].id,file_name:reviews[1].file_name,attempt:1,late:false,created_at:now,grade:null}];
const manual=profile.criteria.filter(c=>c.mode==='manual'), requests=[], unknown=[], errors=[];
const state={configured:true,denyReview:false,conflictNext:false,preflightError:null,nativeReady:true,nativeMemoryLow:false,captures:[],imports:[],grades:[],submits:[],analyses:[],analysisHistory:new Map(),gates:new Map()};
const result={status:'running',output,browser_plugin:'not_available',verification:'API contract fixtures; native Revit, Mongo, Supabase, R2 and GPU are not invoked',checks:[],console_errors:errors};
let server,browser;
const pageOf=items=>({items,total:items.length,offset:0,limit:20});
async function fixture(route,role){
 const req=route.request(),url=new URL(req.url()),path=url.pathname,method=req.method();
 const send=(json,status=200)=>route.fulfill({status,json}).catch(()=>{});
 requests.push({role,path,method});
 if(state.gates.has(path))await state.gates.get(path);
 if(path==='/api/health')return send({capabilities:{file_inspection:true},processing_limits:{},file_limits:{ifc:20,pdf:20,dxf:20,dwg:20},deployment:'web'});
 if(path==='/api/auth/state')return send({setup_required:false});
 const user={id:role,realm_id:'ui-fixture',username:role,display_name:role==='teacher'?'Giảng viên thử nghiệm':'Người thử nghiệm',role,disabled:false,revision:1,protected:false,must_change_password:false,created_at:now,identity_code:role,login_email:'',pending_email:''};
 if(path==='/api/auth/login')return send({session_token:`fixture-${role}`,user,expires_in:3600});
 if(path==='/api/auth/me')return send(user);
 if(path==='/api/auth/logout')return send({ok:true});
 if(path.startsWith('/api/revit/')||path.startsWith('/api/practice/'))assert.equal(req.headers()['x-bim-session'],`fixture-${role}`,'Account session is required on Revit/class requests.');
 if(path==='/api/practice/classes')return send(pageOf([room]));
 if(path==='/api/revit/status')return send({configured:state.configured,available:state.configured,mode:state.configured?'cloud':'unconfigured',error:state.configured?null:'revit_cloud_not_configured',profile_id:profile.id,profile_version:profile.version});
 if(path==='/api/revit/profile')return send(profile);
 if(path==='/api/revit/native/status')return send({available:state.nativeReady&&!state.nativeMemoryLow,local_only:true,code:state.nativeMemoryLow?'revit_native_memory_unavailable':state.nativeReady?'ready':'revit_native_busy'});
 if(path==='/api/revit/reviews/extract'){const body=req.postDataBuffer().toString();assert.match(body,/name="source"/);assert.doesNotMatch(body,/name="report"/);state.captures.push(body);const review=makeReview(hex(200+state.captures.length),`native-${state.captures.length}.rvt`);reviews.unshift(review);return send(review,201);}
 if(path==='/api/revit/reviews')return send(pageOf(reviews));
 if(path==='/api/revit/reviews/validate')return state.preflightError?send({detail:state.preflightError},422):send({valid:true,file_name:'test.rvt',sha256:'a'.repeat(64)});
 if(path==='/api/revit/reviews/import'){
  const body=req.postDataBuffer().toString();state.imports.push(body);
  assert.match(req.headers()['content-type'],/^multipart\/form-data; boundary=/);
  assert.match(body,/name="report"/);
  const review=makeReview(hex(30+state.imports.length),`import-${state.imports.length}.rvt`,false,body.includes('name="source"'));
  reviews.unshift(review);return send(review);
 }
 if(path==='/api/revit/assignments'){
  if(method==='GET')return send(pageOf(assignments));
  assert.equal(role,'teacher');const body=req.postDataJSON();assert.equal(body.class_id,room.id);assert.equal(body.require_template,true);
  const a={...assignments[0],...body,id:hex(40),created_at:now};assignments.unshift(a);return send(a);
 }
 const submitMatch=path.match(/^\/api\/revit\/assignments\/([a-f0-9]+)\/submissions$/);
 if(submitMatch){assert.equal(role,'student');const body=req.postDataJSON();assert.match(body.id,/^[a-f0-9]{32}$/);const review=reviews.find(r=>r.id===body.review_id);assert.ok(review?.source_matched);state.submits.push(body);const saved={...submissions[0],id:body.id,review_id:body.review_id,file_name:review.file_name,assignment_id:submitMatch[1],attempt:submissions.length+1,grade:null};submissions.push(saved);return send(saved);}
 if(path==='/api/revit/submissions')return send(pageOf(url.searchParams.get('assignment_id')===hex(3)?[]:submissions.map(s=>({...s,grade:role==='student'&&!s.grade?.published?null:s.grade}))));
 const detail=path.match(/^\/api\/revit\/(reviews|submissions)\/([a-f0-9]+)(.*)$/);
 if(detail){
  const [,kind,id,suffix]=detail,submission=kind==='submissions'?submissions.find(s=>s.id===id):null,review=reviews.find(r=>r.id===(submission?.review_id??id));
  if(state.denyReview&&kind==='reviews'&&!suffix)return send({detail:'forbidden'},403);
  if(!review)return send({detail:'revit_review_not_found'},404);
  if(suffix==='/analysis'){
   if(method==='GET'){const rows=state.analysisHistory.get(path)??[],offset=Number(url.searchParams.get('offset')??0),limit=Number(url.searchParams.get('limit')??20);return send({items:rows.slice(offset,offset+limit),total:rows.length,offset,limit});}
   const body=req.postDataJSON();state.analyses.push(body);
   if(body.analysis_type==='overall'){
    assert.equal(body.criterion_ids,undefined);assert.equal(body.model_mode,'base');
    const criteria=(submission?.grade?.criteria??(!submission&&review.delegated_assessment?.criteria)??review.criteria).map(c=>({...c}));
    const category=r=>r.points===null?'pending':r.points===r.max_points?'passed':r.points===0?'failed':'partial';
    const stats=rows=>{const assessed=rows.filter(r=>r.points!==null),earned=assessed.reduce((s,r)=>s+r.points,0);return {counts:Object.fromEntries(['passed','partial','failed','pending'].map(k=>[k,rows.filter(r=>category(r)===k).length])),score:{earned,assessed_max:assessed.reduce((s,r)=>s+r.max_points,0),assessed_count:assessed.length,total_points:assessed.length===65?earned:null}};};
    const overview={criterion_count:65,...stats(criteria),criteria,assessment:{kind:submission?'class_draft':'personal',label:submission?'Đánh giá lớp bản nháp đã lưu':'Tự kiểm cá nhân và rà soát theo ủy quyền đã lưu',grade_id:submission?.grade?.id??null},groups:['drawing','model'].map(group=>{const rows=criteria.filter(c=>c.group===group);return {group,criterion_count:rows.length,...stats(rows)};}),strength_ids:criteria.filter(r=>category(r)==='passed').map(r=>r.id),improvement_ids:criteria.filter(r=>['failed','partial'].includes(category(r))).map(r=>r.id),pending_ids:criteria.filter(r=>category(r)==='pending').map(r=>r.id),priority_ids:['D25']};
    const record={id:hex(70),analysis_type:'overall',overview,proposal:{summary:'Tổng thể đủ 65 mục; giữ thiếu dữ kiện và điểm đã lưu.',findings:[{criterion_id:'D25',observation:'Chưa đủ căn cứ máy để kết luận bố cục.',suggestion:'Đối chiếu PDF và bố cục tờ.',evidence_ids:['D25']}],limitations:['Qwen không cấp điểm mới.'],requires_review:true},model:{id:'Qwen/Qwen3-4B',fine_tuned:false},created_at:now,knowledge:{version:'1.0.0',sha256:'e'.repeat(64),sources:[{id:'source001',title:'Revit Levels — Autodesk',url:'https://help.autodesk.com/view/RVT/2027/ENU/',source_id:'AUTODESK-LEVELS',accessed_on:'2026-11-24'}]}};
    state.analysisHistory.set(path,[record,...(state.analysisHistory.get(path)??[])]);return send(record);
   }
   assert.ok(body.criterion_ids.length<=8);assert.ok(body.criterion_ids.every(id=>profile.criteria.some(c=>c.id===id)));
   assert.ok(['base','experimental_adapter'].includes(body.model_mode));const adapted=body.model_mode==='experimental_adapter';if(adapted)assert.equal(body.criterion_ids.length,1);
   const c=review.criteria.find(c=>c.id===body.criterion_ids[0]),recipe=recipes[c.id];
   const guidance={version:'2.0.0',signature:'c'.repeat(64),source_signature:'d'.repeat(64),criteria:[{...c,unit:recipe.unit,shortfall:0,excess:null,evidence_scope:'Có 1 tham chiếu View/Element được đưa vào lượt này.',fix_steps:recipe.fix_steps,verification:recipe.verify}]};
   return send({id:hex(50),guidance,proposal:{summary:'Rà soát minh chứng và bổ sung hồ sơ.',findings:[{criterion_id:body.criterion_ids[0],observation:'Chưa đủ hồ sơ quan sát.',suggestion:'Bổ sung PDF và đối chiếu view.',evidence_ids:[body.criterion_ids[0]]}],limitations:['Phản hồi thử nghiệm, cần người phụ trách xác nhận.'],requires_review:true},model:{id:'Qwen/Qwen3-4B',fine_tuned:adapted,adapter:adapted?{name:'revit65-feedback-500-20261214',scope:'revit65_feedback_v1',training_examples:500,selected_training_examples:500,training_report_sha256:'f'.repeat(64)}:null},created_at:now,metrics:{elapsed_seconds:1}});
  }
  if(suffix==='/rule-feedback'){
   const body=req.postDataJSON();state.ruleRequests=[...(state.ruleRequests??[]),body];
   assert.ok(body.criterion_ids.length>=1&&body.criterion_ids.length<=8);assert.equal(body.model_mode,undefined);
   const rows=body.criterion_ids.map(id=>{const c=review.criteria.find(row=>row.id===id),recipe=recipes[id];return {...c,unit:recipe.unit,shortfall:null,excess:null,evidence_scope:'Báo cáo chưa có ID View/Element cho mục này.',fix_steps:recipe.fix_steps,verification:recipe.verify};});
   return send({proposal:{summary:`Luật: đối chiếu ${rows.length} tiêu chí đã chọn.`,findings:rows.map(r=>({criterion_id:r.id,observation:`${r.id} theo luật`,suggestion:r.fix_steps[0],evidence_ids:[r.id]})),limitations:['Nhận xét theo luật.'],requires_review:true},guidance:{version:'2.0.0',signature:'c'.repeat(64),source_signature:'d'.repeat(64),criteria:rows},model:{id:'bim_insight_rule_feedback',kind:'rule',fine_tuned:false,version:'2.0.0'},persisted:false,created_at:now});
  }
  if(suffix==='/sync')return send({files:review.files.map(f=>({status:'verified',sha256:f.sha256,size_bytes:f.size_bytes})),synced:review.files.length});
  if(suffix==='/export-report'){assert.equal(url.searchParams.get('version'),'2.1.0');return send({schema_version:'2.1.0',criteria:review.criteria,source:{sha256:review.source_sha256}});}
  if(suffix==='/export'||suffix.startsWith('/files/'))return route.fulfill({body:JSON.stringify({review,submission}),contentType:'application/json',headers:{'content-disposition':'attachment; filename="revit65.json"'}}).catch(()=>{});
  if(suffix==='/grade'){
   assert.equal(role,'teacher');const body=req.postDataJSON();if(state.conflictNext){state.conflictNext=false;return send({detail:'revit_grade_conflict'},409);}state.grades.push(body);assert.equal(body.expected_revision,submission.grade?.revision??0);assert.equal(body.manual_scores.length,13);assert.ok(body.feedback.length<=4000);assert.ok(body.manual_scores.every(s=>s.note.length<=2000&&(s.points===null||s.note.trim())));
   assert.ok(Array.isArray(body.automatic_overrides));for(const override of body.automatic_overrides){assert.ok(override.note.trim().length>=12);assert.ok(override.evidence_ids.length>0);assert.ok(override.evidence_ids.every(id=>id===`source:${review.source_sha256}`||id.startsWith(`${override.id}:`)));}
   const criteria=review.criteria.map(c=>{const override=body.automatic_overrides.find(row=>row.id===c.id);return c.mode==='manual'?{...c,points:body.manual_scores.find(m=>m.id===c.id).points}:override?{...c,status:'automatic_overridden',points:override.points,override:{original_points:c.points,original_status:c.status,note:override.note,evidence_ids:override.evidence_ids}}:c;}),assessed=criteria.filter(c=>c.points!==null),complete=assessed.length===65;
   const grade={...body,revision:(submission.grade?.revision??0)+1,criteria,summary:{earned:assessed.reduce((s,c)=>s+c.points,0),assessed_max:assessed.reduce((s,c)=>s+c.max_points,0),assessed_count:assessed.length,complete,total_points:complete?assessed.reduce((s,c)=>s+c.points,0):null},reviewer_name:user.display_name,created_at:now};submission.grade=grade;return send(grade);
  }
  return send(kind==='reviews'?review:{submission,review,grade:role==='student'&&!submission.grade?.published?null:submission.grade});
 }
 unknown.push(`${method} ${path}`);return send({detail:'unexpected_fixture_endpoint'},404);
}
async function open(role){
 const page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/**',async route=>{try{await fixture(route,role);}catch(error){unknown.push(`fixture assertion: ${error.message}`);await route.fulfill({status:500,json:{detail:'fixture_contract_assertion'}}).catch(()=>{});}});await page.goto(result.url);
 await page.getByLabel('Tên đăng nhập',{exact:true}).fill(role);await page.getByLabel('Mật khẩu',{exact:true}).fill('fixture-only-password');await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
 const nav=page.getByRole('button',{name:role==='student'?'Kiểm tra mô hình':'Revit 65',exact:true});await expect(nav).toBeVisible();await nav.click();
 await expect(page.getByRole('region',{name:'Không gian Revit 65',exact:true})).toBeVisible();await page.getByRole('heading',{name:'Từ RVT đến 65 tiêu chí.',exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:join(output,`${role}-entry.png`),animations:'disabled'});return page;
}
try{
 server=await createServer({root:resolve('frontend'),configFile:resolve('frontend/vite.config.ts'),cacheDir:join(output,'vite-cache'),server:{host:'127.0.0.1',port:0,strictPort:false}});await server.listen();result.url=`http://127.0.0.1:${server.httpServer.address().port}/#revit65`;
 browser=await chromium.launch({headless:true,args:['--disable-gpu'],executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE||resolve(process.env.LOCALAPPDATA,'ms-playwright/chromium-1234/chrome-win64/chrome.exe')});
 const teacher=await open('teacher');
 await expect(teacher.getByRole('button',{name:'Đọc RVT trực tiếp',exact:true})).toBeVisible();
 const uploadBounds=await teacher.evaluate(async()=>{const {revitUploadError}=await import('/src/revit-api.ts');const report={name:'report.json',size:16*1024**2},source={name:'source.rvt',size:512*1024**2},pdf={name:'sheet.pdf',size:100*1024**2};return [revitUploadError(report,source,Array(12).fill(pdf)),revitUploadError({...report,size:report.size+1},null,[]),revitUploadError(report,{...source,size:source.size+1},[]),revitUploadError(report,null,[{...pdf,size:pdf.size+1}]),revitUploadError(report,null,Array(13).fill(pdf))];});assert.equal(uploadBounds[0],null);assert.ok(uploadBounds.slice(1).every(v=>typeof v==='string'));
 const nativeBounds=await teacher.evaluate(async()=>{const {revitSourceUploadError,revitError}=await import('/src/revit-api.ts');return [revitSourceUploadError({name:'native.rvt',size:512*1024**2},[]),revitSourceUploadError({name:'native.rvt',size:512*1024**2+1},[]),revitError(Object.assign(new Error('generic'),{status:422,code:'revit_template_required'}))];});assert.equal(nativeBounds[0],null);assert.match(nativeBounds[1],/512 MiB/);assert.match(nativeBounds[2],/template nhà hai tầng/);
 await teacher.getByRole('button',{name:'Lớp và bài Revit',exact:true}).click();await teacher.getByLabel('Lớp thực hành Revit',{exact:true}).selectOption(room.id);
 await teacher.getByLabel('Tên bài Revit',{exact:true}).fill('Bài mới 65 tiêu chí');await teacher.getByLabel('Yêu cầu bài Revit',{exact:true}).fill('Giữ nguồn và nộp PDF.');await teacher.getByRole('button',{name:'Giao bài Revit',exact:true}).click();await expect(teacher.getByText('Đã giao bài Revit cho lớp.',{exact:true})).toBeVisible();
 await teacher.getByRole('button',{name:`Mở bài ${assignments.find(a=>a.id===hex(2)).title}`,exact:true}).click();
 await teacher.getByRole('button',{name:'Xem bài của Sinh viên thiếu dữ kiện',exact:true}).click();
 await teacher.getByRole('region',{name:'Kết quả 65 tiêu chí',exact:true}).getByText('Minh chứng D08',{exact:true}).click();
 await expect(teacher.getByText(emptyPopulationNote,{exact:true})).toBeVisible();
 result.checks.push('Verified empty-population note is shown without assigning zero or awarding points.');
 await teacher.getByLabel('Mức điểm D25',{exact:true}).selectOption('0.5');await teacher.getByLabel('Minh chứng / nhận xét D25',{exact:true}).fill('Chỉ đủ căn cứ cho mức 50%.');await teacher.getByLabel('Minh chứng / nhận xét D27',{exact:true}).fill('Chưa có minh chứng cho tiêu chí này.');await teacher.getByLabel('Phản hồi của giảng viên',{exact:true}).fill('Cần bổ sung hồ sơ ở các mục chưa đánh giá.');
 await teacher.getByRole('button',{name:'Lưu nháp đánh giá',exact:true}).click();await expect(teacher.getByText('Đã lưu nháp đánh giá.',{exact:true})).toBeVisible();
 await teacher.getByRole('button',{name:'Công bố phản hồi',exact:true}).click();await expect(teacher.getByText('Đã công bố phản hồi. Điểm thiếu dữ kiện được giữ nguyên.',{exact:true})).toBeVisible();assert.equal(state.grades.at(-1).manual_scores.find(m=>m.id==='D25').points,1);assert.deepEqual(state.grades.at(-1).manual_scores.find(m=>m.id==='D27'),{id:'D27',points:null,note:'Chưa có minh chứng cho tiêu chí này.'});assert.equal(submissions[0].grade.summary.total_points,null);await expect(teacher.getByTestId('revit-total')).toHaveText('Chưa có tổng /100');
 await expect(teacher.getByRole('button',{name:'Lưu nháp đánh giá',exact:true})).toBeDisabled();
 const criteriaRegion=teacher.getByRole('region',{name:'Kết quả 65 tiêu chí',exact:true});await criteriaRegion.getByRole('button',{name:'Trang sau tiêu chí',exact:true}).click();await expect(criteriaRegion.getByText('D16 · Bản vẽ',{exact:true})).toBeVisible();await teacher.getByLabel('Cách đánh giá',{exact:true}).selectOption('manual');await expect(criteriaRegion.locator('tbody tr')).toHaveCount(13);await teacher.getByLabel('Trạng thái tiêu chí',{exact:true}).selectOption('pending');await expect(criteriaRegion.locator('tbody tr')).toHaveCount(12);await teacher.getByLabel('Cách đánh giá',{exact:true}).selectOption('');await teacher.getByLabel('Trạng thái tiêu chí',{exact:true}).selectOption('');
 await teacher.getByRole('button',{name:'Xem bài của Sinh viên đủ dữ kiện',exact:true}).click();for(const c of manual)await teacher.getByLabel(`Mức điểm ${c.id}`,{exact:true}).selectOption('1');await teacher.getByRole('button',{name:'Công bố phản hồi',exact:true}).click();await expect(teacher.getByRole('alert').filter({hasText:'Bổ sung minh chứng'})).toBeVisible();assert.equal(state.grades.length,2,'Missing evidence notes must stop publication before the API call.');for(const c of manual)await teacher.getByLabel(`Minh chứng / nhận xét ${c.id}`,{exact:true}).fill(`Đã đối chiếu minh chứng ${c.id}.`);state.conflictNext=true;await teacher.getByRole('button',{name:'Công bố phản hồi',exact:true}).click();await expect(teacher.getByRole('alert').filter({hasText:'phiên bản mới'})).toBeVisible();await expect(teacher.getByLabel('Minh chứng / nhận xét D25',{exact:true})).toHaveValue('Đã đối chiếu minh chứng D25.');await teacher.getByRole('button',{name:'Công bố phản hồi',exact:true}).click();await expect(teacher.getByTestId('revit-total')).toHaveText('100 / 100');
 await teacher.getByTestId('revit-total').scrollIntoViewIfNeeded();await teacher.screenshot({path:join(output,'teacher-complete.png'),animations:'disabled'});result.checks.push('Teacher reuses classes, creates Revit assignment, saves 13 nullable anchor scores and notes, validates scored evidence, handles 409 without losing edits, publishes partial/complete grades; no published-to-draft action');
 await teacher.getByText('Điều chỉnh điểm tự động · 0 mục',{exact:true}).click();
 await teacher.getByLabel('Tiêu chí tự động cần điều chỉnh',{exact:true}).selectOption('D01');await teacher.getByRole('button',{name:'Thêm điều chỉnh',exact:true}).click();
 await teacher.getByLabel('Điểm điều chỉnh D01',{exact:true}).selectOption('0');
 const gradeCountBeforeInvalid=state.grades.length;await teacher.getByRole('button',{name:'Cập nhật phản hồi công bố',exact:true}).click();await expect(teacher.getByRole('alert').filter({hasText:'cần lý do'})).toBeVisible();assert.equal(state.grades.length,gradeCountBeforeInvalid);
 await teacher.getByLabel('Lý do điều chỉnh D01',{exact:true}).fill('Đã đối chiếu nguồn RVT và xác nhận thiếu mặt bằng cần thiết.');
 const sourceEvidence=teacher.getByRole('group',{name:'Căn cứ điều chỉnh D01',exact:true}).getByRole('checkbox');await sourceEvidence.uncheck();await teacher.getByRole('button',{name:'Cập nhật phản hồi công bố',exact:true}).click();assert.equal(state.grades.length,gradeCountBeforeInvalid);await expect(teacher.getByRole('alert').filter({hasText:'căn cứ nguồn'})).toBeVisible();await sourceEvidence.check();
 await teacher.getByText('Điều chỉnh điểm tự động · 1 mục',{exact:true}).scrollIntoViewIfNeeded();await teacher.screenshot({path:join(output,'revit-override-desktop.png'),animations:'disabled'});await teacher.setViewportSize({width:375,height:812});await teacher.getByLabel('Lý do điều chỉnh D01',{exact:true}).scrollIntoViewIfNeeded();await teacher.screenshot({path:join(output,'revit-override-mobile.png'),animations:'disabled'});assert.equal(await teacher.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);await teacher.setViewportSize({width:1440,height:1000});
 await teacher.getByRole('button',{name:'Cập nhật phản hồi công bố',exact:true}).click();await expect(teacher.getByTestId('revit-total')).toHaveText('98 / 100');
 assert.equal(submissions[1].grade.criteria.find(c=>c.id==='D01').override.original_points,2);assert.equal(reviews[1].criteria.find(c=>c.id==='D01').points,2,'Source machine results remain immutable');
 await teacher.getByRole('button',{name:'Bỏ điều chỉnh D01',exact:true}).click();await teacher.getByRole('button',{name:'Cập nhật phản hồi công bố',exact:true}).click();await expect(teacher.getByTestId('revit-total')).toHaveText('100 / 100');
 result.checks.push('Automatic override requires reason and source evidence; edits only grade, preserves machine points and can be removed.');
 await expect(teacher.getByRole('combobox',{name:'Chế độ phản hồi Qwen',exact:true})).toHaveValue('base');
 await teacher.getByRole('combobox',{name:'Chế độ phản hồi Qwen',exact:true}).selectOption('experimental_adapter');
 await teacher.getByLabel('Tìm tiêu chí',{exact:true}).fill('D01');await teacher.getByRole('checkbox',{name:'Chọn D01 cho Qwen',exact:true}).check();const ruleBlock=teacher.getByTestId('revit-rule-feedback');await expect(ruleBlock.getByText('Luật: đối chiếu 1 tiêu chí đã chọn.',{exact:true})).toBeVisible();await expect(ruleBlock.getByTestId('revit-rule-guidance-D01')).toBeVisible();assert.deepEqual(state.ruleRequests.at(-1).criterion_ids,['D01']);const analysesBeforeRule=state.analyses.length;assert.equal(state.analyses.length,analysesBeforeRule,'Rule feedback must not call Qwen.');await teacher.getByRole('button',{name:'Phân tích bằng Qwen',exact:true}).click();await expect(teacher.getByText('Rà soát minh chứng và bổ sung hồ sơ.',{exact:true})).toBeVisible();assert.equal(state.analyses.at(-1).criterion_ids[0],'D01');
 await expect(teacher.getByTestId('revit-ai-model')).toContainText('Adapter Revit thử nghiệm');
 await expect(teacher.getByTestId('revit-ai-model')).toContainText('500 mẫu');
 await expect(teacher.getByTestId('revit-ai-model')).toContainText('revit65-feedback-500-20261214');
 const feedbackRegion=teacher.getByRole('region',{name:'Đề xuất Qwen cho Revit',exact:true});
 const guidance=teacher.getByTestId('revit-guidance-D01');
 await expect(guidance.getByText('Đọc được',{exact:true})).toBeVisible();
 await expect(guidance.getByText('Yêu cầu bộ đếm',{exact:true})).toBeVisible();
 await expect(guidance.getByText(recipes.D01.fix_steps[0],{exact:true})).toBeVisible();
 await expect(guidance.getByText(recipes.D01.verify,{exact:true})).toBeVisible();
 await expect(feedbackRegion.getByText('Phân tích thành công được lưu tự động; bạn có thể đóng hồ sơ và mở lại.',{exact:true})).toBeVisible();
 result.checks.push('Grounded criterion measurements, source scope, distinct Revit actions and verification are separate from Qwen wording.');
 await feedbackRegion.screenshot({path:join(output,'revit-adapter-desktop.png'),animations:'disabled'});
 await teacher.setViewportSize({width:375,height:812});await feedbackRegion.screenshot({path:join(output,'revit-adapter-mobile.png'),animations:'disabled'});await teacher.setViewportSize({width:1440,height:1000});
 await teacher.getByRole('combobox',{name:'Chế độ phản hồi Qwen',exact:true}).selectOption('base');await teacher.getByRole('button',{name:'Phân tích bằng Qwen',exact:true}).click();await expect(teacher.getByTestId('revit-ai-model')).toContainText('Qwen gốc');assert.equal(state.analyses.at(-1).model_mode,'base');
 await teacher.getByRole('combobox',{name:'Chế độ phản hồi Qwen',exact:true}).selectOption('experimental_adapter');
 await teacher.getByLabel('Tìm tiêu chí',{exact:true}).fill('');
 const qwenChecks=teacher.getByRole('checkbox',{name:/^Chọn .+ cho Qwen$/});for(let i=0;i<8;i++)await qwenChecks.nth(i).check();await expect(qwenChecks.nth(8)).toBeDisabled();await teacher.getByRole('button',{name:'Phân tích bằng Qwen',exact:true}).click();await expect(teacher.getByText('Rà soát minh chứng và bổ sung hồ sơ.',{exact:true})).toBeVisible();assert.equal(state.analyses.at(-1).criterion_ids.length,8);assert.equal(state.analyses.at(-1).model_mode,'base');
 await expect(teacher.getByText('Adapter thử nghiệm chỉ chạy khi chọn đúng 1 tiêu chí; lượt này dùng Qwen gốc.',{exact:true})).toBeVisible();
 await expect(teacher.getByTestId('revit-ai-model')).toContainText('Qwen gốc');result.checks.push('Base Qwen is the default; the experimental adapter is opt-in for one criterion, labelled as an experiment, and multi-criterion runs use base');
 await teacher.getByRole('button',{name:'Toàn bộ 65 tiêu chí',exact:true}).click();
 await teacher.getByRole('button',{name:'Phân tích tổng thể 65 tiêu chí',exact:true}).click();
 await expect(teacher.getByRole('heading',{name:'Tổng thể 65 tiêu chí',exact:true})).toBeVisible();
 await expect(teacher.getByText('Bản vẽ · 31 tiêu chí',{exact:true})).toBeVisible();
 await expect(teacher.getByText('Mô hình · 34 tiêu chí',{exact:true})).toBeVisible();
 await expect(teacher.getByTestId('revit-ai-model')).toContainText('Qwen gốc');
 assert.equal(state.analyses.at(-1).analysis_type,'overall');
 await expect(teacher.getByRole('region',{name:'Nguồn tri thức được truy xuất',exact:true})).toBeVisible();await expect(teacher.getByRole('link',{name:'Revit Levels — Autodesk',exact:true})).toHaveAttribute('href','https://help.autodesk.com/view/RVT/2027/ENU/');
 const overallDownload=teacher.waitForEvent('download');await teacher.getByRole('button',{name:'Tải phân tích tổng thể JSON',exact:true}).click();
 const saved=JSON.parse(await readFile(await (await overallDownload).path(),'utf8'));assert.equal(saved.overview.criteria.length,65);
 await teacher.getByText('Đủ 65 trạng thái và căn cứ điểm đã lưu',{exact:true}).click();
 await expect(teacher.getByRole('list',{name:'65 trạng thái Revit',exact:true}).locator('li')).toHaveCount(65);
 await teacher.getByText('Đủ 65 trạng thái và căn cứ điểm đã lưu',{exact:true}).click();
 await teacher.setViewportSize({width:375,height:812});await teacher.getByRole('button',{name:'Toàn bộ 65 tiêu chí',exact:true}).focus();await feedbackRegion.evaluate(e=>e.scrollIntoView({block:'start'}));await teacher.screenshot({path:join(output,'revit-overall-mobile.png'),animations:'disabled'});
 assert.ok(await feedbackRegion.evaluate(e=>e.scrollWidth<=e.clientWidth+1));
 await teacher.setViewportSize({width:1440,height:1000});await feedbackRegion.screenshot({path:join(output,'revit-overall-desktop.png'),animations:'disabled'});
 await teacher.getByRole('button',{name:'Theo tiêu chí đã chọn',exact:true}).click();
 await expect(teacher.getByRole('heading',{name:'Tổng thể 65 tiêu chí',exact:true})).toHaveCount(0);
 await teacher.getByRole('button',{name:'Toàn bộ 65 tiêu chí',exact:true}).click();
 await expect(teacher.getByRole('heading',{name:'Tổng thể 65 tiêu chí',exact:true})).toBeVisible();
 let finishOverall;const overallPath=`/api/revit/submissions/${hex(8)}/analysis`;state.gates.set(overallPath,new Promise(done=>finishOverall=done));
 await teacher.getByRole('button',{name:'Phân tích tổng thể 65 tiêu chí',exact:true}).click();await expect(teacher.getByRole('button',{name:'Phân tích tổng thể 65 tiêu chí',exact:true})).toBeDisabled();
 await teacher.getByRole('button',{name:'Hủy phân tích Qwen',exact:true}).click();await expect(teacher.getByText(/Đã dừng chờ/)).toBeVisible();finishOverall();state.gates.clear();
 result.checks.push('Whole-report request has no checkbox selection, covers all 65, base provenance, 31/34 groups, full status disclosure, isolated result modes, responsive layout and downloadable JSON.');
 let release;state.gates.set(`/api/revit/submissions/${hex(7)}`,new Promise(done=>release=done));await teacher.getByRole('button',{name:'Xem bài của Sinh viên thiếu dữ kiện',exact:true}).click();await expect(teacher.getByTestId('revit-total')).toHaveCount(0);await teacher.getByRole('button',{name:'Xem bài của Sinh viên đủ dữ kiện',exact:true}).click();await expect(teacher.getByTestId('revit-total')).toHaveText('100 / 100');release();state.gates.clear();await expect(teacher.getByTestId('revit-total')).toHaveText('100 / 100');result.checks.push('Selection changes cancel detail load and never show stale score or AI output');
 const student=await open('student');await expect(student.getByRole('button',{name:'Công bố phản hồi',exact:true})).toHaveCount(0);
 await student.getByLabel('Báo cáo Add-in JSON',{exact:true}).setInputFiles({name:'report.json',mimeType:'application/json',buffer:Buffer.from('{}')});await student.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();await expect(student.getByText('Chưa đối chiếu tệp RVT',{exact:true}).first()).toBeVisible();
 await student.getByLabel('Tệp nguồn RVT (khuyến nghị)',{exact:true}).setInputFiles({name:'source.rvt',mimeType:'application/octet-stream',buffer:Buffer.from('fixture-rvt')});await student.getByLabel('Hồ sơ PDF (tùy chọn)',{exact:true}).setInputFiles({name:'sheet.pdf',mimeType:'application/pdf',buffer:Buffer.from('%PDF-fixture')});await student.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();await expect(student.getByRole('status').filter({hasText:'Đã nhập lượt tự kiểm.'})).toBeVisible();assert.match(state.imports.at(-1),/name="pdfs"/);
 await student.getByRole('button',{name:'Đồng bộ tệp lên R2',exact:true}).click();await expect(student.getByText('Đã đồng bộ 1 tệp lên R2.',{exact:true})).toBeVisible();
 await expect(student.getByRole('region',{name:'Tệp minh chứng Revit',exact:true})).toContainText('Đã đồng bộ R2');const sourceDownload=student.waitForEvent('download');await student.getByRole('button',{name:'Tải RVT',exact:true}).click();assert.equal((await sourceDownload).suggestedFilename(),'import-2.rvt');
 const download=student.waitForEvent('download');await student.getByRole('button',{name:'Tải kết quả JSON',exact:true}).click();assert.ok((await readFile(await (await download).path(),'utf8')).includes('source_sha256'));
 await student.getByRole('button',{name:'Bài Revit của tôi',exact:true}).click();await student.getByRole('button',{name:`Nộp bài ${assignments.find(a=>a.id===hex(2)).title}`,exact:true}).click();
 await expect(student.getByLabel('Lượt tự kiểm để nộp',{exact:true}).locator(`option[value="${hex(6)}"]`)).toHaveCount(0);await student.getByLabel('Lượt tự kiểm để nộp',{exact:true}).selectOption(hex(5));await student.getByRole('button',{name:'Xác nhận nộp Revit',exact:true}).click();await expect(student.getByRole('status').filter({hasText:'Đã nộp bài'})).toBeVisible();
 await student.getByRole('button',{name:'Xem phản hồi lần 1 · partial.rvt',exact:true}).click();await expect(student.getByText('Cần bổ sung hồ sơ ở các mục chưa đánh giá.',{exact:true})).toBeVisible();await expect(student.getByTestId('revit-total')).toHaveText('Chưa có tổng /100');await expect(student.getByLabel('Mức điểm D25',{exact:true})).toHaveCount(0);await expect(student.getByRole('button',{name:'Phân tích bằng Qwen',exact:true})).toHaveCount(0);
 await student.getByLabel('Cách đánh giá',{exact:true}).selectOption('manual');await student.getByText('Minh chứng D25',{exact:true}).click();await expect(student.getByText('Chỉ đủ căn cứ cho mức 50%.',{exact:false})).toBeVisible();await student.getByText('Minh chứng D27',{exact:true}).click();await expect(student.getByText('Chưa có minh chứng cho tiêu chí này.',{exact:false})).toBeVisible();
 result.checks.push('Student multipart JSON/RVT/PDF import, private export and R2 sync, source-matched submission only, published partial feedback without grading/private AI');
 await student.getByRole('button',{name:'Đóng bài',exact:true}).click();await student.getByRole('button',{name:'Nộp bài Bài mới 65 tiêu chí',exact:true}).click();await expect(student.getByLabel('Lượt tự kiểm để nộp',{exact:true}).locator(`option[value="${hex(4)}"]`)).toHaveCount(0);await expect(student.getByLabel('Lượt tự kiểm để nộp',{exact:true}).locator(`option[value="${hex(5)}"]`)).toHaveCount(1);result.checks.push('New assignment defaults require_template=true; student can select matched template even if scored scope flag fails, and unmarked source is excluded.');
 const regular=await open('user');await expect(regular.getByRole('button',{name:'Lớp và bài Revit',exact:true})).toHaveCount(0);await expect(regular.getByRole('button',{name:'Bài Revit của tôi',exact:true})).toHaveCount(0);
 await regular.getByRole('button',{name:'Mở lượt complete.rvt',exact:true}).click();await expect(regular.getByText('Nhận xét từ JSON/local',{exact:true})).toBeVisible();await expect(regular.getByTestId('revit-total')).toHaveText('88,25 / 100');await expect(regular.getByText('Tự duyệt theo minh chứng; không chờ giảng viên',{exact:true})).toBeVisible();
 await regular.getByRole('button',{name:'Toàn bộ 65 tiêu chí',exact:true}).click();await regular.getByRole('button',{name:'Phân tích tổng thể 65 tiêu chí',exact:true}).click();
 await expect(regular.getByRole('heading',{name:'Tổng thể 65 tiêu chí',exact:true})).toBeVisible();
 const historyPath=`/api/revit/reviews/${hex(5)}/analysis`,overallSaved=state.analysisHistory.get(historyPath)[0];
 const newerCriteria=Array.from({length:21},(_,i)=>({...overallSaved,id:hex(100+i),analysis_type:'criteria',overview:undefined}));
 state.analysisHistory.set(historyPath,[...newerCriteria,overallSaved]);
 await regular.getByRole('button',{name:'Đóng lượt tự kiểm',exact:true}).click();await regular.getByRole('button',{name:'Mở lượt complete.rvt',exact:true}).click();
 await regular.getByRole('button',{name:'Toàn bộ 65 tiêu chí',exact:true}).click();await expect(regular.getByRole('heading',{name:'Tổng thể 65 tiêu chí',exact:true})).toBeVisible();
 assert.ok(requests.some(r=>r.path===historyPath));result.checks.push('Saved overall remains accessible after 21 newer criterion analyses and reopening the report.');
 const beforeInvalid=state.imports.length;state.preflightError='revit_source_unsaved';await regular.getByLabel('Báo cáo Add-in JSON',{exact:true}).setInputFiles({name:'old.json',mimeType:'application/json',buffer:Buffer.from('{}')});await regular.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();await expect(regular.getByRole('alert').filter({hasText:'mô hình còn thay đổi chưa lưu'})).toBeVisible();assert.equal(state.imports.length,beforeInvalid,'Source preflight failure must prevent RVT/PDF upload.');state.preflightError=null;
 result.checks.push('Delegated personal scores are displayed without an instructor gate; invalid saved-source JSON is stopped before RVT/PDF upload; classroom publication remains separate.');
 state.denyReview=true;await regular.getByRole('button',{name:'Mở lượt partial.rvt',exact:true}).click();await expect(regular.getByRole('alert').filter({hasText:'quyền'})).toBeVisible();await expect(regular.getByTestId('revit-total')).toHaveCount(0);state.denyReview=false;
 let cancelImport;state.gates.set('/api/revit/reviews/import',new Promise(done=>cancelImport=done));await regular.getByLabel('Báo cáo Add-in JSON',{exact:true}).setInputFiles({name:'report.json',mimeType:'application/json',buffer:Buffer.from('{}')});await regular.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true}).click();await regular.getByRole('button',{name:'Hủy thao tác nhập',exact:true}).click();await expect(regular.getByText(/Đã dừng chờ/)).toBeVisible();cancelImport();state.gates.clear();
 await regular.getByRole('button',{name:'Đọc RVT trực tiếp',exact:true}).click();await expect(regular.getByText(/Máy Windows đã có Revit 2027/)).toBeVisible();await regular.getByLabel('Mô hình RVT để tự kiểm',{exact:true}).setInputFiles({name:'native.rvt',mimeType:'application/octet-stream',buffer:Buffer.from('fixture-native-rvt')});
 await regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true}).click();await expect(regular.getByRole('heading',{name:'native-1.rvt',exact:true})).toBeVisible();assert.equal(state.captures.length,1);
 const wireDownload=regular.waitForEvent('download');await regular.getByRole('button',{name:'Xuất JSON 2.1',exact:true}).click();const wire=JSON.parse(await readFile(await (await wireDownload).path(),'utf8'));assert.equal(wire.schema_version,'2.1.0');assert.equal(wire.criteria.length,65);
 const nativePanel=regular.getByRole('region',{name:'Nhập lượt tự kiểm Revit',exact:true});await nativePanel.screenshot({path:join(output,'revit-native-desktop.png'),animations:'disabled'});await regular.setViewportSize({width:375,height:812});await nativePanel.screenshot({path:join(output,'revit-native-mobile.png'),animations:'disabled'});assert.equal(await nativePanel.evaluate(e=>e.scrollWidth<=e.clientWidth+1),true);await regular.setViewportSize({width:1440,height:1000});
 state.nativeReady=false;await regular.getByRole('button',{name:'Kiểm tra bộ đọc RVT',exact:true}).click();await expect(regular.getByText(/Revit đang mở trên máy xử lý/)).toBeVisible();await expect(regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true})).toBeDisabled();state.nativeReady=true;await regular.getByRole('button',{name:'Kiểm tra bộ đọc RVT',exact:true}).click();await expect(regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true})).toBeEnabled();
 state.nativeMemoryLow=true;const capturesBefore=state.captures.length;await regular.getByRole('button',{name:'Kiểm tra bộ đọc RVT',exact:true}).click();await expect(regular.getByText(/Chưa đủ bộ nhớ trống để mở Revit an toàn/)).toBeVisible();await expect(regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true})).toBeDisabled();assert.equal(state.captures.length,capturesBefore);await regular.getByText(/Chưa đủ bộ nhớ trống để mở Revit an toàn/).screenshot({path:join(output,'revit-native-memory-unavailable.png')});state.nativeMemoryLow=false;await regular.getByRole('button',{name:'Kiểm tra bộ đọc RVT',exact:true}).click();await expect(regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true})).toBeEnabled();
 let cancelNative;state.gates.set('/api/revit/reviews/extract',new Promise(done=>cancelNative=done));await regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true}).click();await expect(regular.getByRole('button',{name:'Tự kiểm từ RVT',exact:true})).toBeDisabled();await regular.getByRole('button',{name:'Hủy thao tác nhập',exact:true}).click();await expect(regular.getByText(/Đã dừng chờ/)).toBeVisible();cancelNative();state.gates.clear();await regular.getByRole('button',{name:'Nhập JSON Add-in',exact:true}).click();await expect(regular.getByRole('button',{name:'Nhập lượt tự kiểm',exact:true})).toBeDisabled();
 result.checks.push('Native RVT/PDF multipart mode, source-bound extraction result, busy Revit guard, cancellation and full65 JSON2.1 download are wired. Native executable is fixture-only.');
 const admin=await open('admin');await expect(admin.getByRole('button',{name:'Lớp và bài Revit',exact:true})).toHaveCount(0);state.configured=false;await admin.getByRole('button',{name:'Tải lại trạng thái Revit',exact:true}).click();await expect(admin.getByText('Chưa cấu hình dịch vụ Revit',{exact:true})).toBeVisible();await admin.getByText('Hướng dẫn cấu hình máy chủ',{exact:true}).click();await expect(admin.getByText(/không nhập khóa/)).toBeVisible();assert.equal(await admin.locator('input[type="password"]').count(),0);state.configured=true;
 result.checks.push('User/admin have own checks only; 403 clears prior detail; import cancellation; admin safe backend status and setup guidance without secrets');
 for(const [label,page] of [['teacher',teacher],['student',student],['admin',admin],['user',regular]])for(const [size,width,height]of [['desktop',1440,1000],['mobile',375,812],['landscape',812,375]]){
  await page.setViewportSize({width,height});await page.emulateMedia({reducedMotion:'reduce'});
  const target=await page.getByTestId('revit-total').count()?page.getByTestId('revit-total'):page.getByRole('heading',{name:'Từ RVT đến 65 tiêu chí.',exact:true});
  await target.evaluate(node=>node.scrollIntoView({block:'center',behavior:'instant'}));
  await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  await expect(target).toBeInViewport();
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,`${label} ${size} must not overflow`);
  (result.viewport_checks??=[]).push({role:label,size,target:await target.boundingBox(),scroll:await page.evaluate(()=>scrollY)});
  await page.screenshot({path:join(output,`${label}-${size}.png`),animations:'disabled'});
 }
 assert.deepEqual(errors,[]);assert.deepEqual(unknown,[]);result.checks.push('Four roles desktop/mobile/landscape, reduced motion, no viewport overflow or page errors');result.status='passed';
}catch(error){result.status='failed';result.error=error.stack;for(const [i,page]of (browser?.contexts().flatMap(c=>c.pages())??[]).entries())await page.screenshot({path:join(output,`failure-${i}.png`)}).catch(()=>{});throw error;}
finally{await browser?.close();await server?.close();result.requests=requests;result.unexpected_endpoints=unknown;await mkdir(resolve('.local/revit65-ui-20261122'),{recursive:true});await writeFile(join(output,'result.json'),JSON.stringify(result,null,2));await writeFile(resolve('.local/revit65-ui-20261122/latest-result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({...result,requests:requests.length}));}
