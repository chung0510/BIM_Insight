import {useEffect,useRef,useState,type FormEvent,type ReactNode} from 'react';
import {ArrowDownToLine,ArrowLeft,CheckCheck,ChevronLeft,ChevronRight,ClipboardCheck,CloudUpload,FileJson,Files,LoaderCircle,RefreshCw,ShieldCheck,Sparkles,Upload,X} from 'lucide-react';
import {accountRequest,type Account} from './account-api';
import type {Connection} from './inspection-api';
import type {PracticeClass} from './practice-api';
import {downloadRevitFile,extractRevitReview,importRevitReview,revitBase,revitDate,revitError,revitIntentId,revitNativeMessages,revitNumber,revitRequest} from './revit-api';
import type {RevitAnalysis,RevitAssignment,RevitAutomaticOverride,RevitCriterionGuidance,RevitGrade,RevitManualScore,RevitNativeStatus,RevitOverview,RevitPage,RevitProfile,RevitResult,RevitReview,RevitRuleFeedback,RevitStatus,RevitSubmission,RevitSubmissionDetail} from './revit-types';
import './RevitWorkspace.css';
import {readRevitLocation,revitHref,type RevitLocation,type RevitTab} from './revit-navigation';

function useResource<T>(connection:Connection,path:string|null,reload=0) {
  const key=`${connection.base_url}:${connection.token}:${path}:${reload}`;
  const [state,setState]=useState<{key:string;data?:T;error?:string}>({key:''});
  useEffect(()=>{
    if(!path)return;
    const abort=new AbortController();setState({key});
    accountRequest<T>(connection,path,undefined,abort.signal).then(data=>{if(!abort.signal.aborted)setState({key,data});}).catch(reason=>{if(!abort.signal.aborted)setState({key,error:revitError(reason)});});
    return()=>abort.abort();
  },[connection.base_url,connection.token,path,reload]);
  return state.key===key?state:{key};
}

function useAction() {
  const active=useRef<AbortController|null>(null);
  const [busy,setBusy]=useState(''),[error,setError]=useState(''),[message,setMessage]=useState('');
  useEffect(()=>()=>active.current?.abort(),[]);
  async function run<T>(label:string,work:(signal:AbortSignal)=>Promise<T>,done?:(value:T)=>void) {
    active.current?.abort();const abort=new AbortController();active.current=abort;
    setBusy(label);setError('');setMessage('');
    try{const value=await work(abort.signal);if(!abort.signal.aborted)done?.(value);}
    catch(reason){if(!abort.signal.aborted)setError(revitError(reason));}
    finally{if(active.current===abort&&!abort.signal.aborted){active.current=null;setBusy('');}}
  }
  function cancel(){active.current?.abort();active.current=null;setBusy('');setError('');setMessage('Đã dừng chờ. Tải lại để xác nhận trạng thái nếu thao tác đã tới máy chủ.');}
  return {busy,error,message,run,cancel,setMessage,setError};
}
type Action=ReturnType<typeof useAction>;
function ActionStatus({action,cancelLabel='Hủy thao tác'}:{action:Action;cancelLabel?:string}) {
  return <>{action.busy&&<p className="revit-action-status" role="status"><LoaderCircle size={17} className="revit-spinner" aria-hidden="true"/>{action.busy}<button type="button" className="button" onClick={action.cancel}><X size={15} aria-hidden="true"/>{cancelLabel}</button></p>}{action.error&&<p className="revit-error" role="alert">{action.error}</p>}{action.message&&<p className="revit-success" role="status">{action.message}</p>}</>;
}
function Pager({offset,total,limit,onChange,label}:{offset:number;total:number;limit:number;onChange:(offset:number)=>void;label:string}) {
  if(total<=limit)return null;
  return <nav className="revit-pagination" aria-label={label}><span>{offset+1}–{Math.min(offset+limit,total)} / {total}</span><button type="button" className="button" disabled={!offset} aria-label={`Trang trước ${label}`} onClick={()=>onChange(Math.max(0,offset-limit))}><ChevronLeft size={16} aria-hidden="true"/>Trước</button><button type="button" className="button" disabled={offset+limit>=total} aria-label={`Trang sau ${label}`} onClick={()=>onChange(offset+limit)} >Sau<ChevronRight size={16} aria-hidden="true"/></button></nav>;
}
function ResourceError({error,onRetry}:{error:string;onRetry:()=>void}) {
  return <div className="revit-error" role="alert"><p>{error}</p><button className="button" onClick={onRetry}><RefreshCw size={16} aria-hidden="true"/>Tải lại dữ liệu Revit</button></div>;
}
function Loading({text='Đang tải hồ sơ Revit…'}:{text?:string}){return <p className="revit-muted" role="status"><LoaderCircle size={16} className="revit-spinner" aria-hidden="true"/> {text}</p>;}

function useAnalysisHistory(connection:Connection,path:string,mode:'criteria'|'overall') {
  const key=`${connection.base_url}:${connection.token}:${path}:${mode}`;
  const [state,setState]=useState<{key:string;data?:RevitAnalysis;error?:string}>({key:''});
  useEffect(()=>{
    const abort=new AbortController();setState({key});
    async function load(){
      for(let offset=0;!abort.signal.aborted;offset+=20){
        const page=await revitRequest<RevitPage<RevitAnalysis>>(connection,`${path}/analysis?offset=${offset}&limit=20`,undefined,abort.signal);
        if(abort.signal.aborted)return;
        const found=page.items.find(item=>(item.analysis_type??'criteria')===mode);
        if(found||offset+page.items.length>=page.total||!page.items.length){setState({key,data:found});return;}
      }
    }
    void load().catch(reason=>{if(!abort.signal.aborted)setState({key,error:revitError(reason)});});
    return()=>abort.abort();
  },[connection.base_url,connection.token,path,mode,key]);
  return state.key===key?state:{key};
}

function ServiceStatus({connection,admin}:{connection:Connection;admin:boolean}) {
  const [reload,setReload]=useState(0),state=useResource<RevitStatus>(connection,`${revitBase}/status`,reload);
  return <section className="revit-service" aria-label="Trạng thái dịch vụ Revit"><div className="revit-section-heading"><div><span className="revit-kicker">{admin?'VẬN HÀNH / QUYỀN RIÊNG THEO HỒ SƠ':'KẾT NỐI / REVIT 2027'}</span><h2><ShieldCheck size={21} aria-hidden="true"/>{state.data?state.data.configured?state.data.available?'Dịch vụ Revit sẵn sàng':'Dịch vụ Revit chưa sẵn sàng':'Chưa cấu hình dịch vụ Revit':'Đang kiểm tra dịch vụ Revit…'}</h2></div><button type="button" className="button" onClick={()=>setReload(v=>v+1)}><RefreshCw size={16} aria-hidden="true"/>Tải lại trạng thái Revit</button></div>{state.error&&<p className="revit-error" role="alert">{state.error}</p>}<p>Tài khoản và lớp dùng chung với BIM Insight. Mỗi lượt tự kiểm và bài nộp có quyền truy cập riêng.</p>{(admin||state.data&&!state.data.available)&&<details><summary>Hướng dẫn cấu hình máy chủ</summary><p>Nhờ người vận hành cấu hình Supabase private trên máy chủ tin cậy, áp dụng migration Revit và khởi động lại dịch vụ. Với bản phát triển từ source, cấu hình kín qua terminal của backend; không nhập khóa Supabase, R2 hoặc khóa quản trị vào giao diện này. Tệp nguồn R2 và Qwen cần cấu hình riêng trước khi sử dụng.</p><p>Trạng thái cấu hình không thay thế kiểm thử nhập hồ sơ, đồng bộ tệp hoặc chạy Qwen thật.</p></details>}</section>;
}

export default function RevitWorkspace({user,connection}:{user:Account;connection:Connection}) {
  const [route,setRoute]=useState(readRevitLocation),[reload,setReload]=useState(0);
  useEffect(()=>{const change=()=>setRoute(readRevitLocation());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change);},[]);
  const {tab,assignmentId,classId,reviewId}=route;
  function navigate(next:RevitLocation){location.hash=revitHref(next);setRoute(next);}
  function changeTab(next:RevitTab){navigate({tab:next,...(next==='checks'||next==='classes'?{assignmentId,classId}: {})});}
  const profile=useResource<RevitProfile>(connection,`${revitBase}/profile`,reload);
  const task=useResource<RevitAssignment>(connection,assignmentId?`${revitBase}/assignments/${assignmentId}`:null,reload);
  const hasClasses=user.role==='teacher'||user.role==='student';
  return <section className="revit-workspace" aria-label="Không gian Revit 65">
    <div className="revit-intro"><ClipboardCheck size={27} aria-hidden="true"/><div><h2>Từ RVT đến 65 tiêu chí.</h2><p>Kiểm tra mô hình → xem điểm và minh chứng → nộp kết quả vào đúng bài tập của lớp.</p></div></div>
    <ServiceStatus connection={connection} admin={user.role==='admin'}/>
    <nav className="revit-tabs" aria-label="Nội dung Revit 65">
      <button type="button" aria-pressed={tab==='checks'} onClick={()=>changeTab('checks')}><FileJson size={18} aria-hidden="true"/>Tự kiểm Revit</button>
      {hasClasses&&<><button type="button" aria-pressed={tab==='classes'} onClick={()=>changeTab('classes')}><Files size={18} aria-hidden="true"/>{user.role==='teacher'?'Lớp và bài Revit':'Bài Revit của tôi'}</button><button type="button" aria-pressed={tab==='submissions'} onClick={()=>changeTab('submissions')}>Bài đã nộp</button></>}
    </nav>
    {profile.error?<ResourceError error={profile.error} onRetry={()=>setReload(v=>v+1)}/>:!profile.data?<Loading text="Đang tải bộ 65 tiêu chí…"/>:<>
      <details className="revit-profile"><summary>{profile.data.title}</summary><p>{profile.data.scope}</p><p>{profile.data.disclaimer}</p><p>{profile.data.id} · v{profile.data.version}</p><code>SHA-256: {profile.data.sha256}</code></details>
      {assignmentId&&task.error?<ResourceError error={task.error} onRetry={()=>setReload(v=>v+1)}/>:assignmentId&&!task.data?<Loading text="Đang mở bài được giao…"/>:tab==='checks'?<>
        {task.data&&<section className="revit-panel revit-task-context" aria-label="Bài tập đang kiểm tra"><span className="revit-kicker">KIỂM TRA MÔ HÌNH ĐỂ NỘP BÀI</span><h3>{task.data.title}</h3><p>{task.data.class_context?.name} · Hạn: {revitDate(task.data.due_at)}</p><p>Nhập JSON cùng RVT hoặc đọc RVT trực tiếp. Xem điểm ở dưới, sau đó chọn kết quả để nộp về bài này.</p><button className="button" onClick={()=>changeTab('classes')}>Về nộp bài</button></section>}
        <SelfChecks key={assignmentId??'personal'} connection={connection} profile={profile.data} assignment={task.data} onSubmitReview={id=>navigate({tab:'classes',assignmentId,classId:task.data?.class_id,reviewId:id})}/>
      </>:tab==='classes'&&task.data?<AssignmentSubmissions key={`${task.data.id}:${reviewId??''}`} connection={connection} user={user} profile={profile.data} assignment={task.data} initialReviewId={reviewId} onClose={()=>navigate({tab:'classes',classId})}/>:tab==='classes'?<ClassAssignments connection={connection} user={user} profile={profile.data} initialClassId={classId}/>:<SubmissionInbox connection={connection} user={user} profile={profile.data} publishedOnly={tab==='grades'} classId={classId}/>}</>}
  </section>;
}

function SelfChecks({connection,profile,assignment,onSubmitReview}:{connection:Connection;profile:RevitProfile;assignment?:RevitAssignment;onSubmitReview?:(id:string)=>void}) {
  const [offset,setOffset]=useState(0),[reload,setReload]=useState(0),[selected,setSelected]=useState('');
  const reviews=useResource<RevitPage<RevitReview>>(connection,`${revitBase}/reviews?offset=${offset}&limit=20`,reload);
  const action=useAction(),[report,setReport]=useState<File|null>(null),[source,setSource]=useState<File|null>(null),[pdfs,setPdfs]=useState<File[]>([]);
  const [inputMode,setInputMode]=useState<'json'|'rvt'>('json'),[nativeReload,setNativeReload]=useState(0);
  const native=useResource<RevitNativeStatus>(connection,inputMode==='rvt'?`${revitBase}/native/status`:null,nativeReload);
  function changeInputMode(next:'json'|'rvt'){if(next!==inputMode){setReport(null);setInputMode(next);action.setError('');}}
  function importReport(event:FormEvent){event.preventDefault();if(action.busy||inputMode==='json'&&!report||inputMode==='rvt'&&(!source||!native.data?.available))return;void action.run(inputMode==='rvt'?'Revit đang mở bản sao, trích xuất và chấm 65 tiêu chí…':'Đang nhập và kiểm tra nguồn…',signal=>inputMode==='rvt'?extractRevitReview(connection,source!,pdfs,signal):importRevitReview(connection,report!,source,pdfs,signal),review=>{setSelected(review.id);setReload(v=>v+1);action.setMessage('Đã nhập lượt tự kiểm.');});}
  return <><div className="revit-check-grid"><section className="revit-panel" aria-label="Nhập lượt tự kiểm Revit"><span className="revit-kicker">RVT / ADD-IN REVIT 2027</span><h2><Upload size={21} aria-hidden="true"/>Nhập lượt tự kiểm</h2><nav className="revit-tabs revit-input-tabs" aria-label="Cách nhập hồ sơ Revit"><button type="button" disabled={!!action.busy} aria-pressed={inputMode==='json'} onClick={()=>changeInputMode('json')}>Nhập JSON Add-in</button><button type="button" disabled={!!action.busy} aria-pressed={inputMode==='rvt'} onClick={()=>changeInputMode('rvt')}>Đọc RVT trực tiếp</button></nav>{inputMode==='json'?<p>Mở RVT trong Revit, tự kiểm bằng Add-in và xuất JSON. Chọn chính RVT đó cùng JSON vừa xuất ở đây. Nếu cần lưu thay đổi, chọn “Lưu vào tệp hiện tại và tiếp tục” trong Add-in. JSON đơn lẻ có thể xem nhưng chưa đủ điều kiện nộp bài.</p>:<div className="revit-native-status"><p>Chọn RVT để app gọi Revit 2027 trên máy xử lý, chấm và lưu JSON cùng bản RVT đã khớp nguồn. Lần đầu mở mô hình có thể mất vài phút.</p>{native.error?<p className="revit-error" role="alert">{native.error}</p>:native.data?<p className={`revit-badge ${native.data.available?'':'warn'}`}>{revitNativeMessages[native.data.code]??'Bộ trích xuất chưa sẵn sàng. Kiểm tra máy xử lý rồi thử lại.'}</p>:<Loading text="Đang kiểm tra bộ đọc RVT…"/>}<button type="button" className="button" disabled={!!action.busy} onClick={()=>setNativeReload(v=>v+1)}><RefreshCw size={16} aria-hidden="true"/>Kiểm tra bộ đọc RVT</button></div>}<form className="revit-form" onSubmit={importReport}>{inputMode==='json'&&<label>Báo cáo Add-in JSON<input type="file" accept=".json,application/json" required disabled={!!action.busy} onChange={e=>setReport(e.target.files?.[0]??null)}/></label>}<label>{inputMode==='rvt'?'Mô hình RVT để tự kiểm':'Tệp nguồn RVT (khuyến nghị)'}<input type="file" accept=".rvt" required={inputMode==='rvt'} disabled={!!action.busy} onChange={e=>setSource(e.target.files?.[0]??null)}/></label><label>Hồ sơ PDF (tùy chọn)<input type="file" accept=".pdf,application/pdf" multiple disabled={!!action.busy} onChange={e=>setPdfs(Array.from(e.target.files??[]))}/></label><p className="revit-hint">{inputMode==='rvt'?'RVT tối đa 512 MiB; tối đa 12 PDF, 100 MiB mỗi tệp. Không chỉnh sửa RVT tải lên. Máy phải đủ RAM và không có phiên Revit đang mở.':'App kiểm tra JSON trước khi tải RVT/PDF, tính lại điểm máy và đối chiếu nguồn. Nhận xét theo ủy quyền được dùng trong tự kiểm cá nhân.'}</p><button type="submit" className="button primary" disabled={!!action.busy||(inputMode==='json'?!report:!source||!native.data?.available)}><Upload size={17} aria-hidden="true"/>{inputMode==='rvt'?'Tự kiểm từ RVT':'Nhập lượt tự kiểm'}</button></form><ActionStatus action={action} cancelLabel="Hủy thao tác nhập"/></section>
    <section className="revit-panel" aria-label="Lịch sử tự kiểm Revit"><div className="revit-section-heading"><h2>Lượt tự kiểm của bạn</h2><button className="button" onClick={()=>setReload(v=>v+1)} aria-label="Tải lại lượt tự kiểm"><RefreshCw size={17} aria-hidden="true"/></button></div>{reviews.error?<ResourceError error={reviews.error} onRetry={()=>setReload(v=>v+1)}/>:!reviews.data?<Loading/>:!reviews.data.items.length?<p className="revit-empty">Chưa có lượt tự kiểm. Nhập báo cáo Add-in để bắt đầu.</p>:<><div className="revit-list">{reviews.data.items.map(review=><button type="button" key={review.id} className={`revit-list-item ${selected===review.id?'selected':''}`} aria-label={`Mở lượt ${review.file_name}`} aria-pressed={selected===review.id} onClick={()=>setSelected(review.id)}><strong>{review.file_name}</strong><span>{revitDate(review.created_at)}</span><small>{review.source_matched?'Đã đối chiếu SHA-256 RVT':'Chưa đối chiếu tệp RVT'}</small></button>)}</div><Pager offset={offset} total={reviews.data.total} limit={20} onChange={setOffset} label="lượt tự kiểm"/></>}</section></div>
    {selected&&<ReviewDetail key={selected} connection={connection} id={selected} profile={profile} onClose={()=>setSelected('')} assignment={assignment} onSubmitReview={onSubmitReview}/>}
  </>;
}

function ReviewDetail({connection,id,profile,onClose,assignment,onSubmitReview}:{connection:Connection;id:string;profile:RevitProfile;onClose:()=>void;assignment?:RevitAssignment;onSubmitReview?:(id:string)=>void}) {
  const [reload,setReload]=useState(0),state=useResource<RevitReview>(connection,`${revitBase}/reviews/${id}`,reload);
  return <section className="revit-panel revit-detail" aria-label="Kết quả tự kiểm Revit"><div className="revit-section-heading"><h2>Chi tiết lượt tự kiểm</h2><button className="button" onClick={onClose}><X size={16} aria-hidden="true"/>Đóng lượt tự kiểm</button></div>
    {state.error?<ResourceError error={state.error} onRetry={()=>setReload(v=>v+1)}/>:!state.data?<Loading/>:<>
      <ReviewContent key={`${id}:${reload}`} connection={connection} review={state.data} profile={profile} canAnalyze/>
      {assignment&&onSubmitReview&&<div className="revit-submit-next"><h3>Nộp về bài: {assignment.title}</h3><p>Kết quả kiểm tra được lưu riêng. Bấm tiếp tục rồi xác nhận để gửi đúng lượt này vào lớp.</p><button className="button primary" disabled={!state.data.source_matched||!!assignment.class_context?.archived} onClick={()=>onSubmitReview(id)}>Dùng kết quả này để nộp bài</button>{!state.data.source_matched&&<p className="revit-note">Cần nhập lại JSON cùng RVT khớp nguồn trước khi nộp.</p>}</div>}
    </>}
  </section>;
}

function ResultSummary({review,grade,personal=false}:{review:RevitReview;grade?:RevitGrade|null;personal?:boolean}) {
  const delegated=personal?review.delegated_assessment:undefined;
  const summary=grade?.summary??delegated?.summary,complete=summary?.complete&&summary.assessed_count===65&&summary.total_points!==null;
  return <><div className="revit-metrics" aria-label="Phạm vi điểm Revit"><div><span>{grade||delegated?'Phần đã đánh giá':'Điểm máy đã đánh giá'}</span><strong>{revitNumber(summary?.earned??review.summary.automatic_earned)} / {revitNumber(summary?.assessed_max??review.summary.automatic_assessed_max)}</strong><small>{summary?.assessed_count??review.summary.automatic_assessed} / 65 mục có điểm</small></div><div><span>Tổng điểm</span><strong className="revit-total" data-testid="revit-total">{complete?`${revitNumber(summary.total_points!)} / 100`:'Chưa có tổng /100'}</strong><small>{complete?'Đủ căn cứ cho 65 mục':'Mục thiếu dữ kiện giữ null; không quy thành 0'}</small></div><div><span>{grade?'Trạng thái phản hồi':'Rà soát theo ủy quyền'}</span><strong>{grade?grade.published?'Đã công bố':'Bản nháp':`${delegated?delegated.manual_scores.filter(score=>score.points===null).length:review.summary.manual_pending} mục thiếu căn cứ`}</strong><small>{grade?`Lần sửa ${grade.revision} · ${grade.reviewer_name}`:'Tự duyệt theo minh chứng; không chờ giảng viên'}</small></div></div>{grade?.published&&!complete&&<p className="revit-note">Phản hồi đã công bố từng phần. Những mục chưa đủ căn cứ vẫn chưa có điểm tổng /100.</p>}</>;
}
function SourceInfo({review}:{review:RevitReview}) {
  const conformance=review.assignment_conformance;
  const issues:Record<string,string>={template_marker_missing:'Chưa có dấu template trong RVT.',template_marker_mismatch:'Dấu template hoặc nguồn RVT chưa khớp.',template_profile_unavailable:'Chưa tải được định nghĩa template.',building_story_flags_not_two:'Cờ Building Story chưa ghi nhận đúng hai tầng sử dụng.',level_scope_unverified:'Chưa xác minh đủ Level sử dụng và mái.'};
  return <div className="revit-source"><h3>{review.file_name}</h3><p className={`revit-badge ${review.source_matched?'':'warn'}`}>{review.source_matched?'Đã đối chiếu SHA-256 RVT':'Chưa đối chiếu tệp RVT'}</p>{conformance&&<details className="revit-template"><summary>{conformance.template_verified?'Đã khớp dấu template nhà hai tầng':'Chưa khớp template bài thực hành'}</summary><p>Template ghi nhận hai Level sử dụng và một Level mái trong bản RVT. Dấu template không tự xác nhận số tầng thực tế hoặc chất lượng thiết kế.</p>{conformance.issues.length>0&&<ul>{conformance.issues.map((issue,index)=>{const code=issue;return <li key={`${code}:${index}`}>{issues[code]??code}</li>;})}</ul>}<p>Hồ sơ có lỗi tiêu chí vẫn được chấm; điểm thiếu minh chứng tiếp tục để trống.</p></details>}<details><summary>Nguồn và phiên bản bộ tiêu chí</summary>{review.input_schema_version&&<p>Định dạng JSON đầu vào: {review.input_schema_version}</p>}<p>RVT SHA-256: <code>{review.source_sha256}</code></p><p>{review.rubric_id} · v{review.rubric_version}</p><p>Rubric SHA-256: <code>{review.rubric_sha256}</code></p><p>Báo cáo được backend kiểm theo contract; không tự trở thành phê duyệt chuyên gia.</p></details></div>;
}
function ReviewContent({connection,review,profile,grade,submissionId,canAnalyze,children}:{connection:Connection;review:RevitReview;profile:RevitProfile;grade?:RevitGrade|null;submissionId?:string;canAnalyze:boolean;children?:ReactNode}) {
  const [selected,setSelected]=useState<string[]>([]);
  const path=submissionId?`/submissions/${submissionId}`:`/reviews/${review.id}`;
  const assessment=!submissionId?review.delegated_assessment:undefined;
  const results=(grade?.criteria.length?grade.criteria:assessment?.criteria??review.criteria).map(row=>({...row,review_note:(grade?.manual_scores??assessment?.manual_scores)?.find(score=>score.id===row.id)?.note??row.review_note}));
  return <><SourceInfo review={review}/><ResultSummary review={review} grade={grade} personal={!submissionId}/>{grade&&<section className="revit-feedback" aria-label={grade.published?'Phản hồi đã công bố':'Phản hồi nháp'}><h3>{grade.published?'Phản hồi đã công bố':'Phản hồi nháp'}</h3><p>{grade.feedback||'Chưa có lời nhận xét tổng hợp.'}</p><small>{revitDate(grade.created_at)}</small></section>}<ReviewFiles connection={connection} path={path} review={review} canSync={!submissionId}/><CriteriaResults criteria={results} profile={profile} selected={selected} onSelect={canAnalyze?setSelected:undefined}/>{review.local_manual_reviews?.length>0&&<details className="revit-local"><summary>Nhận xét từ JSON/local</summary><p>Các nhận xét có điểm đúng mốc và căn cứ được dùng cho tự kiểm cá nhân theo ủy quyền. Nguồn người/AI rà soát được ghi bên dưới; điểm máy và kết quả của lớp được lưu riêng.</p><pre>{JSON.stringify(review.local_manual_reviews,null,2)}</pre></details>}{children}{canAnalyze&&<RevitFeedback connection={connection} path={path} selected={selected}/>}</>;
}

function ReviewFiles({connection,path,review,canSync}:{connection:Connection;path:string;review:RevitReview;canSync:boolean}) {
  const action=useAction(),[files,setFiles]=useState(review.files??[]);
  const exportInterchange=canSync?<button className="button" disabled={!!action.busy} onClick={()=>void action.run('Đang xuất JSON 2.1…',signal=>downloadRevitFile(connection,`/reviews/${review.id}/export-report?version=2.1.0`,'revit65-2.1.0.json',signal))}><FileJson size={16} aria-hidden="true"/>Xuất JSON 2.1</button>:null;
  return <section className="revit-files" aria-label="Tệp minh chứng Revit"><div className="revit-section-heading"><h3>Tệp nguồn và xuất kết quả</h3><div className="revit-actions"><button className="button" disabled={!!action.busy} onClick={()=>void action.run('Đang tải kết quả…',signal=>downloadRevitFile(connection,`${path}/export`,'revit65-result.json',signal))}><ArrowDownToLine size={16} aria-hidden="true"/>Tải kết quả JSON</button>{exportInterchange}{canSync&&files.length>0&&<button className="button" disabled={!!action.busy} onClick={()=>void action.run('Đang đồng bộ tệp…',signal=>revitRequest<{files:{sha256:string;status?:string;size_bytes:number}[];synced:number}>(connection,`${path}/sync`,{},signal),value=>{setFiles(previous=>previous.map(file=>value.files.some(receipt=>receipt.sha256===file.sha256&&receipt.size_bytes===file.size_bytes&&receipt.status==="verified")?{...file,storage:"r2",sync_status:"synced"}:file));action.setMessage(`Đã đồng bộ ${value.synced} tệp lên R2.`);})}><CloudUpload size={16} aria-hidden="true"/>Đồng bộ tệp lên R2</button>}</div></div>{files.length?<ul>{files.map(file=><li key={file.id}><div><strong>{file.name}</strong><small>{file.kind.toUpperCase()} · {revitNumber(file.size_bytes/1024)} KB · {file.sync_status==='synced'||file.storage==='r2'?'Đã đồng bộ R2':'Tệp được backend quản lý'}</small></div><button className="button" disabled={!!action.busy} onClick={()=>void action.run('Đang tải tệp nguồn…',signal=>downloadRevitFile(connection,`${path}/files/${file.id}`,file.name,signal))}><ArrowDownToLine size={16} aria-hidden="true"/>Tải {file.kind.toUpperCase()}</button></li>)}</ul>:<p className="revit-muted">Lượt này chưa đính kèm tệp RVT hoặc PDF.</p>}<ActionStatus action={action}/></section>;
}

const resultStatus=(row:RevitResult)=>row.status==='automatic_overridden'?'Đã điều chỉnh':row.points===null?row.mode==='manual'?'Chưa đủ minh chứng':'Chưa đánh giá':row.status==='passed'?'Đạt':row.status==='failed'?'Chưa đạt':'Đã đánh giá';
function CriteriaResults({criteria,profile,selected,onSelect}:{criteria:RevitResult[];profile:RevitProfile;selected:string[];onSelect?:(ids:string[])=>void}) {
  const [query,setQuery]=useState(''),[group,setGroup]=useState(''),[mode,setMode]=useState(''),[status,setStatus]=useState(''),[offset,setOffset]=useState(0);
  const rows=criteria.filter(row=>(!query||`${row.id} ${row.title}`.toLocaleLowerCase('vi').includes(query.toLocaleLowerCase('vi')))&&(!group||row.group===group)&&(!mode||row.mode===mode)&&(!status||(status==='pending'?row.points===null:status==='assessed'?row.points!==null:row.status===status)));
  const pageOffset=Math.min(offset,Math.max(0,Math.ceil(rows.length/15)-1)*15);
  function toggle(id:string){onSelect?.(selected.includes(id)?selected.filter(value=>value!==id):[...selected,id]);}
  return <section className="revit-results" aria-label="Kết quả 65 tiêu chí"><div className="revit-section-heading"><div><h3>Kết quả 65 tiêu chí</h3><p>{rows.length} / {criteria.length} mục phù hợp bộ lọc{onSelect?` · ${selected.length}/8 mục chọn cho Qwen`:''}</p></div>{onSelect&&selected.length>0&&<button className="button" onClick={()=>onSelect([])}>Bỏ chọn Qwen</button>}</div><div className="revit-filters"><label>Tìm tiêu chí<input value={query} onChange={e=>{setQuery(e.target.value);setOffset(0);}} placeholder="Mã hoặc tên tiêu chí"/></label><label>Nhóm tiêu chí<select aria-label="Nhóm tiêu chí" value={group} onChange={e=>{setGroup(e.target.value);setOffset(0);}}><option value="">Tất cả nhóm</option><option value="drawing">Bản vẽ</option><option value="model">Mô hình</option></select></label><label>Cách đánh giá<select aria-label="Cách đánh giá" value={mode} onChange={e=>{setMode(e.target.value);setOffset(0);}}><option value="">Tất cả cách</option><option value="automatic">Tự động</option><option value="manual">Thủ công</option></select></label><label>Trạng thái tiêu chí<select aria-label="Trạng thái tiêu chí" value={status} onChange={e=>{setStatus(e.target.value);setOffset(0);}}><option value="">Tất cả trạng thái</option><option value="passed">Đạt</option><option value="failed">Chưa đạt</option><option value="pending">Chưa có điểm</option><option value="assessed">Đã có điểm</option></select></label></div><div className="revit-table-wrap"><table><caption className="revit-sr-only">Điểm và minh chứng từng tiêu chí; giá trị trống chưa được đánh giá</caption><thead><tr>{onSelect&&<th scope="col">Qwen</th>}<th scope="col">Tiêu chí</th><th scope="col">Trạng thái</th><th scope="col">Điểm</th><th scope="col">Minh chứng</th></tr></thead><tbody>{rows.slice(pageOffset,pageOffset+15).map(row=>{const definition=profile.criteria.find(c=>c.id===row.id);return <tr key={row.id}>{onSelect&&<td><input type="checkbox" aria-label={`Chọn ${row.id} cho Qwen`} checked={selected.includes(row.id)} disabled={!selected.includes(row.id)&&selected.length>=8} onChange={()=>toggle(row.id)}/></td>}<th scope="row"><span className="revit-criterion-id">{row.id} · {row.group==='drawing'?'Bản vẽ':'Mô hình'}</span><strong>{row.title}</strong><small>{row.mode==='automatic'?'Tự động':'Thủ công'}</small></th><td><span className={`revit-badge ${row.points===null?'warn':''}`}>{resultStatus(row)}</span></td><td><strong>{row.points===null?'—':revitNumber(row.points)}</strong> / {revitNumber(row.max_points)}{row.points===null&&<small>Chưa có điểm</small>}</td><td><details><summary>Minh chứng {row.id}</summary>{definition?.requirement&&<p>{definition.requirement}</p>}{row.assessment_note&&<p>{row.assessment_note}</p>}<p>Số đo: {row.measured===null||row.measured===undefined?'Không có số đo':typeof row.measured==='object'?JSON.stringify(row.measured):String(row.measured)}</p>{row.evidence?.length?<pre>{JSON.stringify(row.evidence,null,2)}</pre>:<p>Chưa có minh chứng đính kèm.</p>}{row.override&&<div className="revit-override-record"><p><strong>Điểm máy gốc:</strong> {row.override.original_points===null?"Chưa đánh giá":revitNumber(row.override.original_points)} / {revitNumber(row.max_points)}</p><p><strong>Lý do điều chỉnh:</strong> {row.override.note}</p><small>Căn cứ: {row.override.evidence_ids.join(", ")}</small></div>}{row.review_note&&<p className="revit-grade-note">Nhận xét: {row.review_note}</p>}{definition?.limitation&&<p className="revit-muted">Giới hạn: {definition.limitation}</p>}</details></td></tr>;})}</tbody></table></div>{!rows.length&&<p className="revit-empty">Không có tiêu chí phù hợp bộ lọc.</p>}<Pager offset={pageOffset} total={rows.length} limit={15} onChange={setOffset} label="tiêu chí"/></section>;
}

function revitModelLabel(model:RevitAnalysis['model']) {
  if(!model.fine_tuned)return 'Qwen gốc';
  const adapter=model.adapter;
  if(adapter?.scope!=='revit65_feedback_v1')return 'Adapter chưa xác định';
  const total=adapter.training_examples,seen=adapter.selected_training_examples??total;
  const samples=typeof seen==='number'&&Number.isInteger(seen)&&seen>0
    ?` · ${seen}${typeof total==='number'&&Number.isInteger(total)&&total>seen?`/${total}`:''} mẫu`:'';
  return `Adapter Revit thử nghiệm${samples} · ${adapter.name}`;
}

function RuleFeedback({connection,path,selected}:{connection:Connection;path:string;selected:string[]}) {
  const ids=selected.join(',');
  const [state,setState]=useState<{ids:string;data?:RevitRuleFeedback;error?:string}>({ids:''});
  useEffect(()=>{
    if(!ids)return;
    const abort=new AbortController();
    const timer=setTimeout(()=>{void revitRequest<RevitRuleFeedback>(connection,`${path}/rule-feedback`,{criterion_ids:ids.split(',')},abort.signal)
      .then(data=>{if(!abort.signal.aborted)setState({ids,data});})
      .catch(reason=>{if(!abort.signal.aborted)setState({ids,error:revitError(reason)});});},250);
    return()=>{clearTimeout(timer);abort.abort();};
  },[connection,path,ids]);
  if(!ids)return null;
  const current=state.ids===ids?state:{ids};
  return <article className="revit-ai-proposal revit-rule-feedback" data-testid="revit-rule-feedback" aria-label="Nhận xét theo luật">
    <span className="revit-kicker">THEO LUẬT · TỨC THÌ · KHÔNG DÙNG AI</span>
    {current.error?<p className="revit-error" role="alert">{current.error}</p>:!current.data?<Loading text="Đang lập nhận xét theo luật…"/>:<>
      <strong>{current.data.proposal.summary}</strong>
      {current.data.proposal.findings.map((finding,index)=>{
        const detail=current.data!.guidance.criteria.find(row=>row.id===finding.criterion_id);
        return <section className="revit-ai-finding" key={`${finding.criterion_id}:${index}`} aria-label={`Nhận xét luật ${finding.criterion_id}`}>
          <h4>{finding.criterion_id}{detail&&` · ${detail.title}`}</h4>
          {detail&&<RevitGuidance detail={detail} testId="revit-rule-guidance"/>}
          <p><strong>Nhận xét:</strong> {finding.observation}</p>
          <p><strong>Đề xuất:</strong> {finding.suggestion}</p>
          <small>Minh chứng: {finding.evidence_ids.join(', ')||'Chưa có ID minh chứng'}</small>
        </section>;
      })}
      <p className="revit-note">Lập từ số đo và yêu cầu của bộ tiêu chí; không lưu, không đổi điểm. Bấm Phân tích bằng Qwen nếu cần diễn đạt bằng AI.</p>
    </>}
  </article>;
}

function RevitFeedback({connection,path,selected}:{connection:Connection;path:string;selected:string[]}) {
  const action=useAction(),[latest,setLatest]=useState<Partial<Record<'criteria'|'overall',RevitAnalysis>>>({}),[modelMode,setModelMode]=useState<'base'|'experimental_adapter'>('base');
  const [mode,setMode]=useState<'criteria'|'overall'>('criteria');
  const history=useAnalysisHistory(connection,path,mode);
  const analysis=latest[mode]??history.data;
  const useAdapter=modelMode==='experimental_adapter'&&selected.length===1;
  function analyze(){void action.run(mode==='overall'?'Qwen đang đọc tổng thể 65 tiêu chí…':'Qwen đang đọc minh chứng…',signal=>revitRequest<RevitAnalysis>(connection,`${path}/analysis`,mode==='overall'?{analysis_type:'overall',model_mode:'base'}:{criterion_ids:selected,model_mode:useAdapter?'experimental_adapter':'base'},signal),value=>{setLatest(previous=>({...previous,[mode]:value}));action.setMessage(mode==='overall'?'Đã lưu phân tích tổng thể đủ 65 tiêu chí.':'Đã lưu phản hồi Qwen theo minh chứng.');});}
  return <section className="revit-ai" aria-label="Đề xuất Qwen cho Revit">
    <div className="revit-section-heading"><div><span className="revit-kicker">QWEN3-4B</span><h3><Sparkles size={19} aria-hidden="true"/>Phản hồi dựa trên minh chứng</h3></div>
      <button className="button primary" disabled={!!action.busy||(mode==='criteria'&&!selected.length)} onClick={analyze}><Sparkles size={16} aria-hidden="true"/>{mode==='overall'?'Phân tích tổng thể 65 tiêu chí':'Phân tích bằng Qwen'}</button>
    </div>
    <nav className="revit-tabs" aria-label="Phạm vi phản hồi Qwen"><button type="button" disabled={!!action.busy} aria-pressed={mode==='criteria'} onClick={()=>setMode('criteria')}>Theo tiêu chí đã chọn</button><button type="button" disabled={!!action.busy} aria-pressed={mode==='overall'} onClick={()=>setMode('overall')}>Toàn bộ 65 tiêu chí</button></nav>
    {mode==='overall'?<p className="revit-hint">Không cần chọn ô trong bảng. Qwen gốc đọc bản tóm tắt đủ 65 mục và giải thích tối đa 4 mục ưu tiên. Thống kê, điểm đã lưu và mục thiếu minh chứng được giữ riêng; Qwen không thay đổi điểm.</p>:<><p>Chọn từ 1 đến 8 tiêu chí trong bảng. Qwen nêu nhận xét, hướng sửa và ID minh chứng; không quyết định hoặc thay đổi điểm.</p>
    <label className="revit-field revit-ai-mode">Chế độ phản hồi Qwen<select value={modelMode} disabled={!!action.busy} onChange={event=>setModelMode(event.target.value as 'base'|'experimental_adapter')}><option value="base">Qwen gốc (mặc định)</option><option value="experimental_adapter">Adapter thử nghiệm (1 tiêu chí)</option></select></label>
    <p className="revit-hint">{modelMode==='experimental_adapter'
      ?(useAdapter?'Adapter là bản train thử nghiệm, chưa vượt nhận xét theo luật; chỉ dùng để đối chiếu.':'Adapter thử nghiệm chỉ chạy khi chọn đúng 1 tiêu chí; lượt này dùng Qwen gốc.')
      :'Điểm do luật và người chấm quyết định; Qwen chỉ diễn giải.'}</p></>}
    {mode==='criteria'&&<RuleFeedback connection={connection} path={path} selected={selected}/>}
    <p className="revit-hint">Phân tích thành công được lưu tự động; bạn có thể đóng hồ sơ và mở lại.</p>
    <ActionStatus action={action} cancelLabel="Hủy phân tích Qwen"/>{history.error&&<p className="revit-error" role="alert">{history.error}</p>}
    {analysis&&!action.busy&&<article className="revit-ai-proposal">
      {analysis.overview&&<div className="revit-section-heading"><h3>Tổng thể 65 tiêu chí</h3><button className="button" onClick={()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(analysis,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=`revit65-overall-${analysis.id}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}}><ArrowDownToLine size={16} aria-hidden="true"/>Tải phân tích tổng thể JSON</button></div>}
      <strong>{analysis.proposal.summary}</strong>
      {!analysis.guidance&&<p className="revit-hint">Phản hồi được lưu theo định dạng cũ. Phân tích lại để xem số đo và cách xử lý chi tiết.</p>}
      {analysis.overview&&<RevitOverallSummary overview={analysis.overview}/>}
      {analysis.overview&&<h4>Đối chiếu minh chứng và việc nên làm trước</h4>}
      {analysis.proposal.findings.map((finding,index)=>{
        const detail=analysis.guidance?.criteria.find(row=>row.id===finding.criterion_id);
        return <section className="revit-ai-finding" key={`${finding.criterion_id}:${index}`} aria-label={`Phân tích ${finding.criterion_id}`}>
          <h4>{analysis.overview?`${index+1}. `:''}{finding.criterion_id}{detail&&` · ${detail.title}`}</h4>
          {detail&&<RevitGuidance detail={detail}/>}
          <p><strong>Nhận xét Qwen:</strong> {finding.observation}</p>
          <p><strong>Đề xuất Qwen:</strong> {finding.suggestion}</p>
          <small>Minh chứng: {finding.evidence_ids.join(', ')||'Chưa có ID minh chứng'}</small>
        </section>;
      })}
      {analysis.proposal.limitations.length>0&&<><h4>Giới hạn</h4><ul>{analysis.proposal.limitations.map((text,index)=><li key={index}>{text}</li>)}</ul></>}
      {analysis.knowledge&&analysis.knowledge.sources.length>0&&<section className="revit-knowledge" aria-label="Nguồn tri thức được truy xuất"><h4>Nguồn tri thức được truy xuất</h4><p className="revit-hint">Hướng dẫn tham khảo được đưa vào ngữ cảnh Qwen, tách riêng minh chứng của RVT và không tạo điểm.</p><ul>{analysis.knowledge.sources.filter(source=>/^https:\/\//i.test(source.url)).map(source=><li key={source.id}><a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a><small>{source.source_id} · Truy cập {source.accessed_on}</small></li>)}</ul><details><summary>Phiên bản bộ tri thức</summary><p>Phiên bản {analysis.knowledge.version}</p><code>SHA-256: {analysis.knowledge.sha256}</code></details></section>}<p className="revit-note" data-testid="revit-ai-model">Rà soát theo minh chứng · {analysis.model.id} · {revitModelLabel(analysis.model)} · {revitDate(analysis.created_at)}</p>
    </article>}
  </section>;
}

function RevitGuidance({detail,testId='revit-guidance'}:{detail:RevitCriterionGuidance;testId?:string}) {
  const required={minimum:'Ít nhất',maximum:'Không quá',equal:'Đúng'}[detail.comparison];
  return <div className="revit-guidance" data-testid={`${testId}-${detail.id}`}>
    {detail.mode==='automatic'&&<dl className="revit-guidance-measures">
      <div><dt>Đọc được</dt><dd>{detail.measured===null?'Chưa xác định':`${revitNumber(detail.measured)} ${detail.unit}`}</dd></div>
      <div><dt>Yêu cầu bộ đếm</dt><dd>{required} {revitNumber(detail.threshold)}</dd></div>
      {detail.shortfall!==null&&detail.shortfall>0&&<div><dt>Còn thiếu</dt><dd>{revitNumber(detail.shortfall)}</dd></div>}
      {detail.excess!==null&&detail.excess>0&&<div><dt>Vượt ngưỡng</dt><dd>{revitNumber(detail.excess)}</dd></div>}
    </dl>}
    <p className="revit-hint"><strong>Yêu cầu:</strong> {detail.requirement}</p>
    <p className="revit-hint"><strong>Phạm vi minh chứng:</strong> {detail.evidence_scope}</p>
    <h5>Cách xử lý trong Revit</h5><ol>{detail.fix_steps.map((step,index)=><li key={index}>{step}</li>)}</ol>
    <p><strong>Kiểm tra sau khi sửa:</strong> <span>{detail.verification}</span></p>
    <small>Số liệu và hướng kiểm tra lấy từ báo cáo, bộ tiêu chí và hướng dẫn Revit; Qwen diễn giải bên dưới.</small>
  </div>;
}

function RevitOverallSummary({overview}:{overview:RevitOverview}) {
  const {counts,score}=overview;
  const names=new Map(overview.criteria.map(row=>[row.id,row.title]));
  const sets:[string,string[]][]=[['Điểm mạnh theo dữ kiện đã lưu',overview.strength_ids],['Mục cần cải thiện',overview.improvement_ids],['Cần bổ sung minh chứng',overview.pending_ids]];
  return <section className="revit-overall" aria-label="Thống kê tổng thể Revit">
    <p className="revit-note">{overview.assessment.label}. Phần đã đánh giá: <strong>{revitNumber(score.earned)} / {revitNumber(score.assessed_max)}</strong> · {score.assessed_count}/65 mục có điểm. {score.total_points===null?'Chưa có tổng /100.':`Tổng đã lưu: ${revitNumber(score.total_points)} / 100.`}</p>
    <div className="revit-overall-counts">{([['Đạt',counts.passed],['Đạt một phần',counts.partial],['Chưa đạt',counts.failed],['Thiếu dữ kiện',counts.pending]] as const).map(([label,count])=><div key={label}><strong>{count}</strong><span>{label}</span></div>)}</div>
    <div className="revit-overall-groups">{overview.groups.map(group=><article key={group.group}><h4>{group.group==='drawing'?'Bản vẽ':'Mô hình'} · {group.criterion_count} tiêu chí</h4><p>{revitNumber(group.score.earned)} / {revitNumber(group.score.assessed_max)} điểm đã đánh giá</p><small>{group.counts.passed} đạt · {group.counts.partial} một phần · {group.counts.failed} chưa đạt · {group.counts.pending} thiếu dữ kiện</small></article>)}</div>
    <p className="revit-hint">Mức đạt/chưa đạt là kết quả theo bộ tiêu chí và đánh giá đã lưu; chưa xác nhận chất lượng thiết kế hoặc tuân thủ quy chuẩn.</p>
    {sets.map(([title,ids])=><details key={title}><summary>{title} · {ids.length} mục</summary>{ids.length?<ul>{ids.map(id=><li key={id}><strong>{id}</strong> · {names.get(id)}</li>)}</ul>:<p>Không có mục trong nhóm này.</p>}</details>)}
    <details><summary>Đủ 65 trạng thái và căn cứ điểm đã lưu</summary><ul aria-label="65 trạng thái Revit">{overview.criteria.map(row=><li key={row.id}><strong>{row.id}</strong> · {row.title} — {row.points===null?'Thiếu dữ kiện, chưa có điểm':`${revitNumber(row.points)} / ${revitNumber(row.max_points)} điểm`} · {row.override?'Điều chỉnh đã lưu':row.mode==='automatic'?'Luật tự động':'Rà soát đã lưu'}{row.override&&<p className="revit-hint">Điểm máy gốc: {row.override.original_points===null?'Chưa đánh giá':revitNumber(row.override.original_points)}. Lý do: {row.override.note}</p>}</li>)}</ul></details>
  </section>;
}

export function RevitClassroom({connection,user,classInfo}:{connection:Connection;user:Account;classInfo:PracticeClass}) {
  const [reload,setReload]=useState(0),profile=useResource<RevitProfile>(connection,`${revitBase}/profile`,reload);
  return <section className="revit-workspace" aria-label="Bài Revit trong lớp">{profile.error?<ResourceError error={profile.error} onRetry={()=>setReload(v=>v+1)}/>:profile.data?<ClassAssignments connection={connection} user={user} profile={profile.data} classInfo={classInfo}/>:<Loading text="Đang mở bài tập Revit của lớp…"/>}</section>;
}

function ClassAssignments({connection,user,profile,classInfo,initialClassId}:{connection:Connection;user:Account;profile:RevitProfile;classInfo?:PracticeClass;initialClassId?:string}) {
  const teacher=user.role==='teacher';
  const [classId,setClassId]=useState(classInfo?.id??initialClassId??''),[offset,setOffset]=useState(0),[reload,setReload]=useState(0),[selected,setSelected]=useState<RevitAssignment|null>(null);
  const classes=useResource<RevitPage<PracticeClass>>(connection,classInfo?null:'/api/practice/classes?limit=100');
  const assignments=useResource<RevitPage<RevitAssignment>>(connection,`${revitBase}/assignments?offset=${offset}&limit=20${classId?`&class_id=${encodeURIComponent(classId)}`:''}`,reload);
  const action=useAction(),[title,setTitle]=useState(''),[instructions,setInstructions]=useState(''),[due,setDue]=useState(''),[requireTemplate,setRequireTemplate]=useState(true);
  const archived=!!classInfo?.archived||!!classes.data?.items.find(c=>c.id===classId)?.archived;
  function create(event:FormEvent){event.preventDefault();if(!classId||!title.trim()||action.busy||archived)return;void action.run('Đang giao bài Revit…',signal=>revitRequest<RevitAssignment>(connection,'/assignments',{title:title.trim(),instructions:instructions.trim(),class_id:classId,require_template:requireTemplate,...(due?{due_at:new Date(due).toISOString()}: {})},signal),()=>{setTitle('');setInstructions('');setDue('');setReload(v=>v+1);action.setMessage('Đã giao bài Revit cho lớp.');});}
  if(selected)return <AssignmentSubmissions connection={connection} user={user} profile={profile} assignment={selected} onClose={()=>{setSelected(null);setReload(v=>v+1);}}/>;
  return <section className="revit-panel" aria-label={teacher?'Giao bài Revit cho lớp':'Bài Revit được giao'}>
    <div className="revit-section-heading"><div><h2>{teacher?'Lớp và bài Revit':'Bài Revit của tôi'}</h2><p>Mở bài được giao, kiểm tra mô hình theo 65 tiêu chí và nộp kết quả về đúng lớp.</p></div><button className="button" onClick={()=>setReload(v=>v+1)}><RefreshCw size={16} aria-hidden="true"/>Tải lại bài Revit</button></div>
    {classInfo?<p className="revit-note">{classInfo.code} · {classInfo.name} · {classInfo.term}</p>:<label className="revit-field">Lớp thực hành Revit<select aria-label="Lớp thực hành Revit" value={classId} onChange={e=>{setClassId(e.target.value);setOffset(0);setSelected(null);if(action.busy)action.cancel();}}><option value="">Tất cả lớp</option>{classes.data?.items.map(room=><option value={room.id} key={room.id}>{room.code} · {room.name} · {room.term}{room.archived?' · Đã lưu trữ':''}</option>)}</select></label>}
    {classes.error&&<p className="revit-error" role="alert">{classes.error}</p>}
    {classes.data&&!classes.data.items.length&&<p className="revit-note">{teacher?'Chưa có lớp. Mở Lớp giảng dạy để tạo lớp và thêm thành viên.':'Bạn chưa tham gia lớp. Nhờ giảng viên thêm tài khoản hiện tại vào lớp.'}</p>}
    {teacher&&<form className="revit-form revit-assignment-form" onSubmit={create}>
      <label>Tên bài Revit<input required minLength={2} maxLength={160} value={title} disabled={!!action.busy||archived} onChange={e=>setTitle(e.target.value)}/></label>
      <label>Yêu cầu bài Revit<textarea required minLength={2} maxLength={10000} rows={3} value={instructions} disabled={!!action.busy||archived} onChange={e=>setInstructions(e.target.value)}/></label>
      <label>Hạn nộp Revit (tùy chọn)<input type="datetime-local" value={due} disabled={!!action.busy||archived} onChange={e=>setDue(e.target.value)}/></label>
      <label className="revit-checkbox-label"><input type="checkbox" checked={requireTemplate} disabled={!!action.busy||archived} onChange={e=>setRequireTemplate(e.target.checked)}/>Yêu cầu template nhà hai tầng</label>
      <p className="revit-hint">Bật yêu cầu template khi lớp sử dụng đúng mẫu thực hành. Tắt nếu nhận RVT khác để kiểm tra theo cùng bộ 65 tiêu chí. Mục thiếu căn cứ vẫn được ghi rõ.</p>
      <p className="revit-hint">{classId?'Giao bộ 65 tiêu chí hiện hành cho thành viên của lớp đã chọn.':'Chọn một lớp trước khi giao bài.'}</p>
      <button className="button primary" type="submit" disabled={!classId||!title.trim()||!instructions.trim()||!!action.busy||archived}><ClipboardCheck size={17} aria-hidden="true"/>Giao bài Revit</button>
    </form>}
    <ActionStatus action={action}/>
    {assignments.error?<ResourceError error={assignments.error} onRetry={()=>setReload(v=>v+1)}/>:!assignments.data?<Loading text="Đang tải bài Revit…"/>:<>
      <div className="revit-assignment-list">{assignments.data.items.map(assignment=><article key={assignment.id}>
        <span className="revit-kicker">{assignment.class_context?.code??'LỚP THỰC HÀNH'} · REVIT 65</span><h3>{assignment.title}</h3><p>{assignment.instructions}</p><small>Hạn nộp: {revitDate(assignment.due_at)}</small><small>{assignment.require_template?'Yêu cầu template nhà hai tầng':'Nhận RVT để kiểm tra theo 65 tiêu chí'}</small>
        <details><summary>Tiêu chí đánh giá · 100 điểm</summary><p>31 tiêu chí bản vẽ / 60 điểm và 34 tiêu chí mô hình / 40 điểm. Chỉ có tổng khi đủ căn cứ cho cả 65 mục.</p></details>
        <div className="revit-actions"><button className={`button ${teacher?'':'primary'}`} onClick={()=>setSelected(assignment)} aria-label={`${teacher?'Mở bài':'Nộp bài'} ${assignment.title}`}><Upload size={16} aria-hidden="true"/>{teacher?'Mở bài nộp':'Nộp bài'}</button>{!teacher&&<a className="button" href={revitHref({tab:'checks',assignmentId:assignment.id,classId:assignment.class_id})}>Kiểm tra mô hình</a>}</div>
      </article>)}</div>
      {!assignments.data.items.length&&<div className="revit-empty"><p>Chưa có bài Revit trong phạm vi lớp đang chọn.</p>{!teacher&&<a className="button" href={revitHref({tab:'checks'})}>Kiểm tra mô hình cá nhân</a>}</div>}
      <Pager offset={offset} total={assignments.data.total} limit={20} onChange={setOffset} label="bài Revit"/>
    </>}
  </section>;
}

function eligibleReview(review:RevitReview,assignment:RevitAssignment) {
  return review.source_matched&&review.rubric_id===assignment.rubric_id&&review.rubric_version===assignment.rubric_version&&(!assignment.require_template||review.assignment_conformance?.template_verified);
}

function AssignmentSubmissions({connection,user,profile,assignment,onClose,initialReviewId}:{connection:Connection;user:Account;profile:RevitProfile;assignment:RevitAssignment;onClose:()=>void;initialReviewId?:string}) {
  const teacher=user.role==='teacher',action=useAction(),archived=!!assignment.class_context?.archived;
  const [selected,setSelected]=useState(''),[offset,setOffset]=useState(0),[reload,setReload]=useState(0),[reviewId,setReviewId]=useState(initialReviewId??'');
  const [reviewOffset,setReviewOffset]=useState(0),[reviewRows,setReviewRows]=useState<RevitReview[]>([]);
  const reviews=useResource<RevitPage<RevitReview>>(connection,teacher?null:`${revitBase}/reviews?offset=${reviewOffset}&limit=100`,reload);
  const chosen=useResource<RevitReview>(connection,initialReviewId?`${revitBase}/reviews/${initialReviewId}`:null,reload);
  useEffect(()=>{if(reviews.data)setReviewRows(previous=>reviewOffset?[...previous.filter(r=>!reviews.data!.items.some(n=>n.id===r.id)),...reviews.data!.items]:reviews.data!.items);},[reviews.data,reviewOffset]);
  const available=chosen.data?[chosen.data,...reviewRows.filter(r=>r.id!==chosen.data!.id)]:reviewRows;
  const eligible=available.filter(review=>eligibleReview(review,assignment));
  const selectedReview=eligible.find(review=>review.id===reviewId);
  const submissions=useResource<RevitPage<RevitSubmission>>(connection,`${revitBase}/submissions?offset=${offset}&limit=20&assignment_id=${assignment.id}`,reload);
  const intent=useRef<{key:string;id:string}|null>(null);
  function submit(event:FormEvent){event.preventDefault();if(!selectedReview||action.busy||archived)return;const key=`${assignment.id}:${reviewId}`;if(intent.current?.key!==key)intent.current={key,id:revitIntentId()};void action.run('Đang nộp hồ sơ Revit…',signal=>revitRequest<RevitSubmission>(connection,`/assignments/${assignment.id}/submissions`,{id:intent.current!.id,review_id:reviewId},signal),saved=>{intent.current=null;setSelected(saved.id);setOffset(0);setReload(v=>v+1);action.setMessage(`Đã nộp bài ${assignment.title}. Lần nộp ${saved.attempt} được lưu cùng mô hình và kết quả kiểm tra.`);});}
  return <section className="revit-panel" aria-label="Bài nộp Revit">
    <div className="revit-section-heading"><div><h2>{assignment.title}</h2><p>{assignment.class_context?.name} · Hạn: {revitDate(assignment.due_at)}</p></div><button className="button" onClick={onClose}><ArrowLeft size={16} aria-hidden="true"/>Đóng bài</button></div>
    <p className="revit-instructions">{assignment.instructions}</p>
    {assignment.require_template&&<p className="revit-note">Bài này yêu cầu dấu template nhà hai tầng đã khớp nguồn. Nếu chưa có dấu, dùng lệnh chuẩn bị template trong Revit rồi tự kiểm lại. Lỗi tiêu chí vẫn được nhận để chấm.</p>}
    {archived&&<p className="revit-note">Lớp đã lưu trữ. Bạn có thể xem lịch sử; không nộp hoặc sửa đánh giá.</p>}
    {!teacher&&<>
      <div className="revit-submit-steps" aria-label="Các bước nộp bài"><p><strong>1. Kiểm tra mô hình</strong> · Nhập RVT và JSON, xem điểm theo 65 tiêu chí.</p><p><strong>2. Chọn kết quả</strong> · Dùng lượt của bạn đã đối chiếu đúng RVT.</p><p><strong>3. Xác nhận nộp</strong> · Gửi về bài {assignment.title} trong lớp {assignment.class_context?.code}.</p></div>
      <a className="button" href={revitHref({tab:'checks',assignmentId:assignment.id,classId:assignment.class_id})}>Kiểm tra mô hình</a>
      <form className="revit-form revit-submit-form" onSubmit={submit}>
        <label>Lượt tự kiểm để nộp<select aria-label="Lượt tự kiểm để nộp" required value={selectedReview?reviewId:''} disabled={!!action.busy||archived} onChange={e=>setReviewId(e.target.value)}><option value="">Chọn lượt đã đối chiếu RVT</option>{eligible.map(review=><option key={review.id} value={review.id}>{review.file_name} · {revitDate(review.created_at)}</option>)}</select></label>
        {reviews.error&&<ResourceError error={reviews.error} onRetry={()=>setReload(v=>v+1)}/>}{chosen.error&&<p className="revit-error" role="alert">{chosen.error}</p>}
        {!reviews.data&&!reviews.error&&<Loading text="Đang tải kết quả kiểm tra có thể nộp…"/>}
        {reviews.data&&!eligible.length&&<p className="revit-note">Chưa có kết quả phù hợp để nộp. Chọn “Kiểm tra mô hình”, nhập JSON cùng RVT khớp nguồn rồi bấm “Dùng kết quả này để nộp bài”.{assignment.require_template?' Kết quả cần có dấu template theo yêu cầu của bài.':''}</p>}
        {reviews.data&&reviewOffset+100<reviews.data.total&&<button type="button" className="button" onClick={()=>setReviewOffset(v=>v+100)}>Tải thêm kết quả kiểm tra</button>}
        {selectedReview&&<p className="revit-note">Sẽ nộp: <strong>{selectedReview.file_name}</strong> · Đã đối chiếu RVT. Kết quả tự kiểm và phản hồi công bố của lớp được lưu riêng.</p>}
        <button className="button primary" type="submit" disabled={!selectedReview||!!action.busy||archived}><Upload size={16} aria-hidden="true"/>Xác nhận nộp Revit</button>
      </form>
    </>}
    <ActionStatus action={action}/>
    <div className="revit-section-heading"><h3>{teacher?'Các lần nộp trong bài':'Các lần nộp của tôi'}</h3><button className="button" onClick={()=>{setReload(v=>v+1);setSelected('');}}><RefreshCw size={16} aria-hidden="true"/>Tải lại bài nộp</button></div>
    {submissions.error?<ResourceError error={submissions.error} onRetry={()=>setReload(v=>v+1)}/>:!submissions.data?<Loading text="Đang tải bài nộp…"/>:<>
      <div className="revit-submission-list">{submissions.data.items.map(submission=><article key={submission.id}><div><h4>{teacher?submission.student_name:submission.file_name}</h4><p>Lần {submission.attempt} · {revitDate(submission.created_at)}{submission.late?' · Nộp muộn':''}</p><small>{submission.grade?.published?submission.grade.summary.complete&&submission.grade.summary.total_points!==null?`${revitNumber(submission.grade.summary.total_points)} / 100`:'Đã công bố phản hồi từng phần':teacher&&submission.grade?'Đánh giá nháp':'Chờ phản hồi'}</small></div><button className="button" onClick={()=>setSelected(submission.id)} aria-label={teacher?`Xem bài của ${submission.student_name}`:`Xem phản hồi lần ${submission.attempt} · ${submission.file_name}`}>Xem {teacher?'bài nộp':'phản hồi'}<ChevronRight size={16} aria-hidden="true"/></button></article>)}</div>
      {!submissions.data.items.length&&<p className="revit-empty">Chưa có bài nộp trong bài Revit này.</p>}<Pager offset={offset} total={submissions.data.total} limit={20} onChange={setOffset} label="bài nộp Revit"/>
    </>}
    {selected&&<SubmissionDetail key={selected} connection={connection} id={selected} profile={profile} teacher={teacher} readOnly={archived}/>}
  </section>;
}

export function RevitSubmissionInbox({connection,user,classInfo,publishedOnly=false}:{connection:Connection;user:Account;classInfo?:PracticeClass;publishedOnly?:boolean}) {
  const [reload,setReload]=useState(0),profile=useResource<RevitProfile>(connection,`${revitBase}/profile`,reload);
  return <section className="revit-workspace" aria-label="Bài nộp và kết quả Revit">{profile.error?<ResourceError error={profile.error} onRetry={()=>setReload(v=>v+1)}/>:profile.data?<SubmissionInbox connection={connection} user={user} profile={profile.data} classId={classInfo?.id} archived={classInfo?.archived} publishedOnly={publishedOnly}/>:<Loading/>}</section>;
}

function SubmissionInbox({connection,user,profile,classId,archived=false,publishedOnly=false}:{connection:Connection;user:Account;profile:RevitProfile;classId?:string;archived?:boolean;publishedOnly?:boolean}) {
  const [offset,setOffset]=useState(0),[reload,setReload]=useState(0),[selected,setSelected]=useState('');
  const state=useResource<RevitPage<RevitSubmission>>(connection,`${revitBase}/submissions?offset=${offset}&limit=20${classId?`&class_id=${classId}`:''}${publishedOnly?'&published=true':''}`,reload);
  const teacher=user.role==='teacher';
  return <section className="revit-panel" aria-label="Danh sách bài nộp Revit"><div className="revit-section-heading"><div><h2>{publishedOnly?'Điểm và phản hồi Revit':teacher?'Bài Revit cần chấm':'Bài nộp Revit của tôi'}</h2><p>Mỗi lần nộp giữ đúng mô hình, bộ tiêu chí và kết quả đã lưu.</p></div><button className="button" onClick={()=>setReload(v=>v+1)}>Tải lại bài nộp Revit</button></div>
    {state.error?<ResourceError error={state.error} onRetry={()=>setReload(v=>v+1)}/>:!state.data?<Loading/>:<><div className="revit-submission-list">{state.data.items.map(row=><article key={row.id}><div><h3>{row.assignment_title}</h3><p>{teacher?row.student_name:row.file_name} · Lần {row.attempt} · {revitDate(row.created_at)}</p><small>{row.grade?.published?row.grade.summary.complete?`${revitNumber(row.grade.summary.total_points!)} / 100`:'Đã công bố phản hồi từng phần':teacher&&row.grade?'Đánh giá nháp':'Đã nộp, chưa công bố phản hồi'}</small></div><button className="button" onClick={()=>setSelected(row.id)}>{teacher?'Mở đánh giá':'Xem kết quả'}</button></article>)}</div>{!state.data.items.length&&<div className="revit-empty"><p>{publishedOnly?'Chưa có phản hồi Revit được công bố.':'Chưa có bài nộp Revit. Mở bài được giao để kiểm tra mô hình và nộp kết quả.'}</p><a className="button" href={revitHref({tab:'classes',classId})}>Mở bài Revit được giao</a></div>}<Pager offset={offset} total={state.data.total} limit={20} onChange={setOffset} label="bài nộp Revit"/></>}
    {selected&&<SubmissionDetail key={selected} connection={connection} id={selected} profile={profile} teacher={teacher} readOnly={archived}/>}
  </section>;
}

function SubmissionDetail({connection,id,profile,teacher,readOnly=false}:{connection:Connection;id:string;profile:RevitProfile;teacher:boolean;readOnly?:boolean}) {
  const [reload,setReload]=useState(0),state=useResource<RevitSubmissionDetail>(connection,`${revitBase}/submissions/${id}`,reload);
  return <section className="revit-detail" aria-label="Chi tiết bài nộp Revit"><div className="revit-section-heading"><h3>Hồ sơ và phản hồi bài nộp</h3><button className="button" onClick={()=>setReload(v=>v+1)}><RefreshCw size={16} aria-hidden="true"/>Tải lại hồ sơ bài nộp</button></div>{state.error?<ResourceError error={state.error} onRetry={()=>setReload(v=>v+1)}/>:!state.data?<Loading/>:<LoadedSubmission key={`${id}:${reload}`} connection={connection} detail={state.data} profile={profile} teacher={teacher} readOnly={readOnly}/>}</section>;
}
function LoadedSubmission({connection,detail,profile,teacher,readOnly}:{connection:Connection;detail:RevitSubmissionDetail;profile:RevitProfile;teacher:boolean;readOnly:boolean}) {
  const [grade,setGrade]=useState(detail.grade);
  const visibleGrade=teacher||grade?.published?grade:null;
  return <ReviewContent connection={connection} review={detail.review} profile={profile} grade={visibleGrade} submissionId={detail.submission.id} canAnalyze={teacher&&!readOnly}>{teacher&&!readOnly?<GradeEditor connection={connection} submissionId={detail.submission.id} profile={profile} review={detail.review} grade={grade} onSaved={setGrade}/>:readOnly?<p className="revit-note">Lớp đã lưu trữ. Hồ sơ và đánh giá được giữ để xem lại.</p>:!visibleGrade?<p className="revit-note">Lần nộp này chưa có phản hồi công bố của lớp. Kết quả tự duyệt theo ủy quyền vẫn có trong Tự kiểm Revit.</p>:null}</ReviewContent>;
}

function overrideReferences(review:RevitReview,row:RevitResult) {
  const values=[{id:`source:${review.source_sha256}`,label:'Nguồn RVT đã đối chiếu SHA-256'}];
  for(const value of row.evidence){
    if(value&&typeof value==='object'&&'kind' in value&&'element_id' in value&&typeof value.kind==='string'&&typeof value.element_id==='string'){
      const id=`${row.id}:${value.kind}:${value.element_id}`;if(!values.some(ref=>ref.id===id))values.push({id,label:id});
    }
  }
  return values;
}
function AutomaticOverrides({submissionId,review,overrides,disabled,onChange}:{submissionId:string;review:RevitReview;overrides:RevitAutomaticOverride[];disabled:boolean;onChange:(rows:RevitAutomaticOverride[])=>void}) {
  const [selected,setSelected]=useState('');
  const automatic=review.criteria.filter(row=>row.mode==='automatic'),available=automatic.filter(row=>!overrides.some(override=>override.id===row.id));
  function update(id:string,patch:Partial<RevitAutomaticOverride>){onChange(overrides.map(row=>row.id===id?{...row,...patch}:row));}
  function add(){const row=available.find(row=>row.id===selected);if(!row)return;onChange([...overrides,{id:row.id,points:row.points===0?0:row.max_points,note:'',evidence_ids:[`source:${review.source_sha256}`]}]);setSelected('');}
  return <details className="revit-overrides"><summary>Điều chỉnh điểm tự động · {overrides.length} mục</summary><p>Chỉ điều chỉnh mốc 0 hoặc toàn bộ điểm của tiêu chí. Ghi lý do và chọn minh chứng của đúng nguồn; điểm máy gốc, số đo và bằng chứng vẫn được giữ. Qwen không thực hiện thao tác này.</p><div className="revit-override-add"><label className="revit-field">Tiêu chí tự động cần điều chỉnh<select aria-label="Tiêu chí tự động cần điều chỉnh" value={selected} disabled={disabled} onChange={e=>setSelected(e.target.value)}><option value="">Chọn tiêu chí</option>{available.map(row=><option key={row.id} value={row.id}>{row.id} · {row.title}</option>)}</select></label><button type="button" className="button" disabled={disabled||!selected} onClick={add}>Thêm điều chỉnh</button></div><div className="revit-override-list">{overrides.map(override=>{const row=automatic.find(row=>row.id===override.id);if(!row)return null;const references=overrideReferences(review,row);return <fieldset key={row.id}><legend>{row.id} · {row.title}</legend><p>Điểm máy gốc: {row.points===null?'Chưa đánh giá':revitNumber(row.points)} / {revitNumber(row.max_points)}</p><label className="revit-field">Điểm điều chỉnh {row.id}<select aria-label={`Điểm điều chỉnh ${row.id}`} value={override.points} disabled={disabled} onChange={e=>update(row.id,{points:Number(e.target.value)})}><option value={0}>0 / {revitNumber(row.max_points)}</option><option value={row.max_points}>{revitNumber(row.max_points)} / {revitNumber(row.max_points)}</option></select></label><label className="revit-field">Lý do điều chỉnh {row.id}<textarea id={`revit-override-note-${submissionId}-${row.id}`} aria-label={`Lý do điều chỉnh ${row.id}`} rows={2} minLength={12} maxLength={2000} value={override.note} disabled={disabled} onChange={e=>update(row.id,{note:e.target.value})}/></label><div className="revit-override-references" role="group" aria-label={`Căn cứ điều chỉnh ${row.id}`}><p>Chọn 1–9 căn cứ</p>{references.map(ref=><label key={ref.id} className="revit-checkbox-label"><input type="checkbox" checked={override.evidence_ids.includes(ref.id)} disabled={disabled||(!override.evidence_ids.includes(ref.id)&&override.evidence_ids.length>=9)} onChange={e=>update(row.id,{evidence_ids:e.target.checked?[...override.evidence_ids,ref.id]:override.evidence_ids.filter(id=>id!==ref.id)})}/>{ref.label}</label>)}</div><button type="button" className="button" disabled={disabled} onClick={()=>onChange(overrides.filter(value=>value.id!==row.id))}><X size={15} aria-hidden="true"/>Bỏ điều chỉnh {row.id}</button></fieldset>;})}</div></details>;
}

function GradeEditor({connection,submissionId,profile,review,grade,onSaved}:{connection:Connection;submissionId:string;profile:RevitProfile;review:RevitReview;grade:RevitGrade|null;onSaved:(grade:RevitGrade)=>void}) {
  const criteria=profile.criteria.filter(c=>c.mode==='manual'),action=useAction();
  const [scores,setScores]=useState<RevitManualScore[]>(()=>criteria.map(c=>grade?.manual_scores.find(s=>s.id===c.id)??{id:c.id,points:null,note:''})),[feedback,setFeedback]=useState(grade?.feedback??''),[changed,setChanged]=useState(false),[invalid,setInvalid]=useState<string[]>([]);
  const [overrides,setOverrides]=useState<RevitAutomaticOverride[]>(()=>grade?.automatic_overrides??[]);
  const intent=useRef<{key:string;id:string}|null>(null);
  function update(id:string,patch:Partial<RevitManualScore>){setScores(previous=>previous.map(score=>score.id===id?{...score,...patch}:score));setInvalid(previous=>previous.filter(value=>value!==id));setChanged(true);}
  function save(published:boolean){
    if(action.busy||grade?.published&&!published)return;
    const missing=scores.filter(score=>score.points!==null&&!score.note.trim()).map(score=>score.id);setInvalid(missing);
    if(missing.length){action.setError(`Bổ sung minh chứng / nhận xét cho ${missing.join(', ')} trước khi lưu điểm.`);requestAnimationFrame(()=>document.getElementById(`revit-note-${submissionId}-${missing[0]}`)?.focus());return;}
    const missingOverride=overrides.find(row=>row.note.trim().length<12||row.note.trim().length>2000||!row.evidence_ids.length||row.evidence_ids.length>9);
    if(missingOverride){action.setError(`Điều chỉnh ${missingOverride.id} cần lý do từ 12 đến 2.000 ký tự và ít nhất một căn cứ nguồn.`);requestAnimationFrame(()=>document.getElementById(`revit-override-note-${submissionId}-${missingOverride.id}`)?.focus());return;}
    const payload={expected_revision:grade?.revision??0,published,feedback,manual_scores:scores,automatic_overrides:overrides.map(row=>({...row,note:row.note.trim()}))},key=JSON.stringify(payload);
    if(intent.current?.key!==key)intent.current={key,id:revitIntentId()};
    void action.run(published?'Đang công bố phản hồi…':'Đang lưu nháp…',signal=>revitRequest<RevitGrade>(connection,`/submissions/${submissionId}/grade`,{id:intent.current!.id,...payload},signal),next=>{onSaved(next);setScores(next.manual_scores);setOverrides(next.automatic_overrides??[]);setChanged(false);intent.current=null;action.setMessage(published?'Đã công bố phản hồi. Điểm thiếu dữ kiện được giữ nguyên.':'Đã lưu nháp đánh giá.');});
  }
  return <section className="revit-grading" aria-label="Đánh giá 13 tiêu chí thủ công"><div className="revit-section-heading"><div><span className="revit-kicker">GIẢNG VIÊN PHỤ TRÁCH / 13 MỤC</span><h3>Đánh giá bằng minh chứng</h3><p>Chọn chưa đủ căn cứ hoặc mốc 0 / 50 / 100% theo từng tiêu chí. Điểm máy gốc được giữ riêng; mọi điều chỉnh cần lý do và căn cứ nguồn.</p></div>{changed&&<span className="revit-badge warn">Thay đổi chưa lưu</span>}</div><div className="revit-manual-grid">{criteria.map(criterion=>{const score=scores.find(s=>s.id===criterion.id)!;return <article key={criterion.id}><h4>{criterion.id} · {criterion.title}</h4><p>{criterion.requirement}</p><label>Mức điểm {criterion.id}<select aria-label={`Mức điểm ${criterion.id}`} value={score.points===null?'':String(score.points/criterion.max_points)} disabled={!!action.busy} onChange={e=>update(criterion.id,{points:e.target.value===''?null:Number(e.target.value)*criterion.max_points})}><option value="">Chưa đủ căn cứ — chưa có điểm</option>{[0,0.5,1].map(fraction=><option key={fraction} value={fraction}>{fraction*100}% · {revitNumber(fraction*criterion.max_points)} / {revitNumber(criterion.max_points)}</option>)}</select></label><details><summary>Mốc đánh giá {criterion.id}</summary><ul>{criterion.scoring_levels?.map(level=><li key={level.fraction}><strong>{level.fraction*100}%:</strong> {level.description}</li>)}</ul>{criterion.limitation&&<p>{criterion.limitation}</p>}</details><label>Minh chứng / nhận xét {criterion.id}<textarea id={`revit-note-${submissionId}-${criterion.id}`} aria-label={`Minh chứng / nhận xét ${criterion.id}`} aria-invalid={invalid.includes(criterion.id)||undefined} aria-describedby={invalid.includes(criterion.id)?`revit-error-${criterion.id}`:undefined} required={score.points!==null} rows={2} maxLength={2000} value={score.note} disabled={!!action.busy} onChange={e=>update(criterion.id,{note:e.target.value})}/></label>{invalid.includes(criterion.id)&&<p className="revit-field-error" id={`revit-error-${criterion.id}`}>Ghi tờ, view hoặc ID minh chứng và lý do chọn mức điểm.</p>}</article>;})}</div><AutomaticOverrides submissionId={submissionId} review={review} overrides={overrides} disabled={!!action.busy} onChange={rows=>{setOverrides(rows);setChanged(true);}}/><label className="revit-field">Phản hồi của giảng viên<textarea rows={4} maxLength={4000} value={feedback} disabled={!!action.busy} onChange={e=>{setFeedback(e.target.value);setChanged(true);}}/></label><p className="revit-note">Có thể công bố phản hồi từng phần. Chưa đủ 65 điểm thành phần thì tổng /100 vẫn trống; phản hồi đã công bố không chuyển về nháp.</p><div className="revit-actions"><button type="button" className="button" disabled={!!action.busy||grade?.published} onClick={()=>save(false)}>Lưu nháp đánh giá</button><button type="button" className="button primary" disabled={!!action.busy} onClick={()=>save(true)}><CheckCheck size={17} aria-hidden="true"/>{grade?.published?'Cập nhật phản hồi công bố':'Công bố phản hồi'}</button></div><ActionStatus action={action} cancelLabel="Hủy chờ lưu đánh giá"/></section>;
}
