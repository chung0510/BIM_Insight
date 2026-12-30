import {useEffect,useState} from 'react';
import {ArrowRight,Bell,Check,Clock3,RefreshCw} from 'lucide-react';
import {accountRequest,type Account} from './account-api';
import type {Connection} from './inspection-api';
import {type NotificationsData,type PracticeNotification,practiceDate} from './practice-api';
import {revitHref} from './revit-navigation';
import ClassWorkspace from './ClassWorkspace';
import PracticeWorkspace from './PracticeWorkspace';

export default function PracticeNotifications({user,connection,onNavigate}:{user:Account;connection:Connection;onNavigate:(view:string)=>void}){
 const [data,setData]=useState<NotificationsData|null>(null),[offset,setOffset]=useState(0),[reload,setReload]=useState(0),[loading,setLoading]=useState(true),[error,setError]=useState(''),[busy,setBusy]=useState(''),[target,setTarget]=useState<{kind:'class'|'submission';id:string}|null>(null);
 useEffect(()=>{const abort=new AbortController();setLoading(true);setError('');accountRequest<NotificationsData>(connection,`/api/practice/notifications?offset=${offset}&limit=20`,undefined,abort.signal).then(value=>{if(!abort.signal.aborted)setData(value);}).catch(reason=>{if(!abort.signal.aborted)setError(reason.message);}).finally(()=>{if(!abort.signal.aborted)setLoading(false);});return()=>abort.abort();},[connection.base_url,connection.token,offset,reload]);
 async function read(id:string){if(busy)return;setBusy(id);setError('');try{await accountRequest(connection,`/api/practice/notifications/${encodeURIComponent(id)}/read`,{});setReload(value=>value+1);}catch(reason){setError(reason instanceof Error?reason.message:'Chưa đánh dấu được thông báo.');}finally{setBusy('');}}
 function close(){setTarget(null);setReload(value=>value+1);}
 function openNotice(item:PracticeNotification){
  if(item.kind.startsWith('revit_')&&item.assignment_id){location.hash=revitHref({tab:'classes',assignmentId:item.assignment_id,classId:item.class_id??undefined});return;}
  if(item.submission_id)setTarget({kind:'submission',id:item.submission_id});
  else if(item.class_id)setTarget({kind:'class',id:item.class_id});
  else onNavigate('assignments');
 }
 if(target?.kind==='class')return <ClassWorkspace key={target.id} user={user} connection={connection} initialClassId={target.id} onClose={close} onNavigate={onNavigate}/>;
 if(target?.kind==='submission')return <PracticeWorkspace key={target.id} user={user} connection={connection} view="submissions" initialSubmissionId={target.id} onCloseSubmission={close} onNavigate={onNavigate}/>;
 return <section className="role-space" aria-label="Thông báo thực hành"><div className="role-lead"><div><h2>Thông báo và hạn sắp tới</h2><p className="role-muted">{data?`${data.unread} thông báo chưa đọc. `:''}Chỉ hiện hoạt động liên quan tới tài khoản của bạn. Thông báo nằm trong app.</p></div><button className="button" disabled={loading} onClick={()=>setReload(value=>value+1)}><RefreshCw size={16}/>Tải lại thông báo</button></div>{error&&<p className="role-error" role="alert">{error}</p>}{loading&&<p role="status">Đang tải thông báo…</p>}
  {!!data?.upcoming.length&&<section className="role-panel"><h3><Clock3 size={18}/> Hạn nộp trong 7 ngày tới</h3><div className="role-queue">{data.upcoming.map(item=><div className="role-queue-item" key={item.assignment_id}><div><strong>{item.title}</strong><small>{practiceDate(item.due_at)}</small></div><button className="button" onClick={()=>item.class_id?setTarget({kind:'class',id:item.class_id}):onNavigate('assignments')}>Mở bài trong lớp<ArrowRight size={16}/></button></div>)}</div></section>}
  <section className="role-panel"><div className="role-queue">{data?.items.map(item=><article className="role-queue-item" key={item.id}><div><span className={`role-tag ${item.read_at?'neutral':''}`}>{item.read_at?'Đã đọc':'Chưa đọc'}</span><strong>{item.title}</strong><p>{item.body}</p><small>{practiceDate(item.created_at)}</small></div><div className="role-actions">{!item.read_at&&<button className="button" disabled={!!busy} aria-label={`Đánh dấu đã đọc ${item.title}`} onClick={()=>void read(item.id)}><Check size={15}/>Đã đọc</button>}{(item.submission_id||item.class_id||item.assignment_id)&&<button className="button" onClick={()=>openNotice(item)}>Mở nội dung<ArrowRight size={16}/></button>}</div></article>)}</div>{!loading&&!data?.items.length&&<div className="role-empty"><Bell size={30}/><h3>Chưa có thông báo.</h3><p>Hoạt động thêm lớp, giao bài, nộp bài và công bố kết quả sẽ xuất hiện tại đây.</p></div>}</section>
  {data&&data.total>20&&<div className="role-pagination"><button className="button" disabled={!offset||loading} onClick={()=>setOffset(value=>value-20)}>20 thông báo trước</button><span>{offset+1}–{Math.min(offset+20,data.total)} / {data.total}</span><button className="button" disabled={offset+20>=data.total||loading} onClick={()=>setOffset(value=>value+20)}>20 thông báo tiếp</button></div>}
 </section>;
}
