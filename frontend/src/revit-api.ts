import {accountRequest, downloadAccountFile} from './account-api';
import {processorFetch, type Connection} from './inspection-api';
import type {RevitReview} from './revit-types';

export const revitBase='/api/revit';
export function revitRequest<T>(connection:Connection,path:string,body?:unknown,signal?:AbortSignal) {
  return accountRequest<T>(connection,`${revitBase}${path}`,body,signal);
}
export function revitUploadError(report:Pick<File,'name'|'size'>,source:Pick<File,'name'|'size'>|null,pdfs:Pick<File,'name'|'size'>[]):string|null {
  if(!/\.json$/i.test(report.name)||report.size<=0||report.size>16*1024**2)return 'Báo cáo Add-in phải là JSON, tối đa 16 MiB.';
  return revitSourceUploadError(source,pdfs);
}
export function revitSourceUploadError(source:Pick<File,'name'|'size'>|null,pdfs:Pick<File,'name'|'size'>[]):string|null {
  if(source&&(!/\.rvt$/i.test(source.name)||source.size<=0||source.size>512*1024**2))return 'Mô hình nguồn phải là RVT, tối đa 512 MiB.';
  if(pdfs.length>12)return 'Mỗi lượt đính kèm tối đa 12 PDF.';
  if(pdfs.some(pdf=>!/\.pdf$/i.test(pdf.name)||pdf.size<=0||pdf.size>100*1024**2))return 'Mỗi bản vẽ PDF tối đa 100 MiB.';
  return null;
}
export async function extractRevitReview(connection:Connection,source:File,pdfs:File[],signal:AbortSignal):Promise<RevitReview> {
  const error=revitSourceUploadError(source,pdfs);if(error)throw new Error(error);
  const body=new FormData();body.append('source',source);for(const pdf of pdfs)body.append('pdfs',pdf);
  const response=await processorFetch(connection,`${revitBase}/reviews/extract`,{method:'POST',body,signal});
  return response.json();
}
export async function importRevitReview(connection:Connection,report:File,source:File|null,pdfs:File[],signal:AbortSignal):Promise<RevitReview> {
  const error=revitUploadError(report,source,pdfs);if(error)throw new Error(error);
  const preflight=new FormData();preflight.append('report',report);
  await processorFetch(connection,`${revitBase}/reviews/validate`,{method:'POST',body:preflight,signal});
  const body=new FormData();body.append('report',report);
  if(source)body.append('source',source);
  for(const pdf of pdfs)body.append('pdfs',pdf);
  const response=await processorFetch(connection,`${revitBase}/reviews/import`,{method:'POST',body,signal});
  return response.json();
}
export function downloadRevitFile(connection:Connection,path:string,name:string,signal:AbortSignal) {
  return downloadAccountFile(connection,`${revitBase}${path}`,name,signal);
}
export function revitError(reason:unknown) {
  const status=(reason as {status?:number})?.status;
  const code=(reason as {code?:string})?.code;if(code&&revitNativeMessages[code])return revitNativeMessages[code];
  const message=reason instanceof Error?reason.message:'';
  const native=Object.entries(revitNativeMessages).find(([code])=>message.includes(code));if(native)return native[1];
  if(status===403)return 'Bạn không còn quyền truy cập hồ sơ này. Kiểm tra vai trò hoặc thành viên lớp rồi tải lại.';
  if(status===409&&['revit_grade_conflict','revit_submission_conflict','revit_review_changed'].includes(code??''))return reason instanceof Error?`${reason.message} Tải lại bài nộp trước khi lưu tiếp.`:'Dữ liệu đã thay đổi. Tải lại bài nộp trước khi lưu tiếp.';
  return reason instanceof Error?reason.message:'Chưa hoàn tất thao tác Revit. Hãy thử lại.';
}
export const revitNativeMessages:Record<string,string>={
  ready:'Máy Windows đã có Revit 2027 và bộ trích xuất. App xử lý trên bản sao riêng, giữ nguyên RVT tải lên.',
  revit_native_windows_required:'Đọc RVT trực tiếp cần backend chạy trên Windows có Revit 2027. Bạn vẫn có thể nhập JSON từ Add-in.',
  revit_native_not_installed:'Chưa tìm thấy Revit 2027 trên máy xử lý. Dùng JSON Add-in hoặc cấu hình Revit tại máy chủ Windows.',
  revit_native_helper_unavailable:'Chưa có bộ trích xuất Revit trên máy xử lý. Người vận hành cần cài bộ hỗ trợ native.',
  revit_native_sdk_unavailable:'Đọc RVT trực tiếp cần .NET SDK 10 trở lên trên máy cài Revit. Cài SDK rồi tải lại trạng thái; vẫn có thể nhập JSON từ Add-in.',
  revit_native_path_unavailable:'Đường dẫn tác vụ Windows quá dài. Cấu hình thư mục TEMP ngắn hơn rồi thử lại; tệp nguồn được giữ nguyên.',
  revit_native_busy:'Revit đang mở trên máy xử lý. Đóng Revit trước khi đọc RVT trực tiếp, hoặc xuất JSON bằng Add-in trong Revit đang mở.',
  revit_native_process_status_unavailable:'Chưa xác minh được trạng thái Revit. Kiểm tra quyền của dịch vụ rồi tải lại trạng thái.',
  revit_native_memory_unavailable:'Chưa đủ bộ nhớ trống để mở Revit an toàn. Đóng bớt ứng dụng rồi thử lại; bạn vẫn có thể xuất JSON từ Add-in.',
  revit_native_cleanup_unverified:'Chưa xác minh được việc đóng tiến trình trích xuất. Kiểm tra trạng thái Revit trước khi thử lại.',
  revit_native_source_mismatch:'Bản RVT và báo cáo trích xuất chưa khớp. Lượt này chưa được lưu; hãy chạy lại từ nguồn RVT.',
  revit_native_invalid_receipt:'Kết quả trích xuất không đủ bằng chứng nguồn. Lượt này chưa được lưu; người vận hành cần kiểm tra bộ native.',
  revit_template_required:'Bài này yêu cầu template nhà hai tầng. Mở bản sao trong Revit, dùng lệnh chuẩn bị template rồi tự kiểm và nhập lại JSON cùng RVT.',
  revit_automatic_override_invalid:'Điều chỉnh điểm chưa hợp lệ. Chọn tiêu chí tự động, mốc 0 hoặc toàn bộ điểm, lý do từ 12 ký tự và căn cứ của đúng nguồn RVT.',
};
export const revitIntentId=()=>crypto.randomUUID().replace(/-/g,'');
export const revitNumber=(value:number)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:2}).format(value);
export const revitDate=(value:string|null)=>value?new Date(value).toLocaleString('vi-VN'):'Không đặt hạn nộp';
