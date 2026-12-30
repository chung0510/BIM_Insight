# BIM Insight Add-in — Revit 2027

Add-in mới, namespace và AddInId riêng. Bộ 65 tiêu chí **đã chốt V1.0 cho phạm vi nghiên cứu theo ủy quyền người dùng ngày 21/11/2026**: 31 bản vẽ/60 điểm, 34 mô hình/40 điểm; 52 tự động/76,5 điểm và 13 rà soát/23,5 điểm. **Cập nhật 22/11: AI tự rà soát và duyệt theo ủy quyền, không chờ giảng viên.** Chính sách này tách khỏi rubric V1 bất biến. Nhận xét/điểm cần căn cứ, thiếu dữ kiện giữ null; tự kiểm cá nhân và điểm công bố của lớp được ghi riêng. Add-in không thay DLL BIM Grader cũ, không đổi hình học hoặc gọi cloud/Qwen. Cập nhật 14/12/2026: tự kiểm dùng chính RVT đang mở và xuất JSON gắn với tệp đó. Nếu cần lưu thay đổi, Add-in hỏi “Lưu vào tệp hiện tại và tiếp tục”; Hủy thì không ghi RVT hoặc xuất JSON. Lệnh tự kiểm không tự chuyển sang RVT khác.

## Chạy ngay

1. Đóng Revit. Trong PowerShell tại thư mục gốc BIM_Insight, build và cài:

   ```powershell
   powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Build.ps1
   powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Install.ps1
   ```

   `RemoteSigned` chỉ áp dụng cho tiến trình con, không đổi execution policy của tài khoản/máy. Nếu Revit cài nơi khác, truyền `-RevitInstallDir 'đường dẫn'` vào Build.ps1. Máy này có Revit tại `D:\dowload\revit\Revit 2027`.

2. Mở đúng RVT cần kiểm tra trong Revit 2027. Với thay đổi chưa lưu hoặc phiên bản chưa khớp, Add-in hỏi lưu vào chính tệp đang mở; chọn tiếp tục chỉ khi muốn lưu các thay đổi đó. Dự án chưa có đường dẫn RVT cần được bạn lưu bằng Revit trước.
3. Chọn **BIM Insight → Tự kiểm 65 tiêu chí**. Add-in đọc/chấm RVT hiện tại, lưu JSON rồi hiện bảng. Chọn **Mở thư mục kết quả** để lấy JSON, hoặc **Xuất JSON** để lưu sang nơi khác. Trong app, chọn **chính RVT bạn đã mở** và JSON vừa xuất. Không lưu thêm thay đổi vào RVT sau khi xuất JSON; nếu có, tự kiểm lại để lấy JSON mới. Bảng vẫn đủ 65 mục và bộ lọc trạng thái.
4. Chọn một mục có minh chứng rồi **Mở minh chứng (đóng bảng)** để tìm đối tượng trong Revit. Khi đóng bảng thành công, view được yêu cầu mở bằng API bất đồng bộ sau khi trả quyền điều khiển về Revit. Nhận xét chưa xuất sẽ được hỏi trước khi đóng. Mỗi metric kèm tối đa 200 đối tượng minh chứng; số đếm dùng toàn bộ quần thể đã đọc.
5. Chọn một trong 13 mục rồi **Rà soát mục thủ công**. Đọc mô tả và nhập đúng mốc 0/50/100% (mục 1,5 điểm tương ứng 0/0,75/1,5), kèm người/AI rà soát và căn cứ view/element/tờ. Nhận xét hợp lệ được dùng trong tự kiểm cá nhân theo ủy quyền; không phải chờ giảng viên. Thiếu minh chứng thì ghi lý do và giữ null.
6. JSON chứa nguồn/fingerprint/phiên bản/dữ kiện/65 kết quả đã tự lưu trước khi bảng hiện ra. **Xuất JSON** cho lưu thêm sang thư mục khác; **Xuất HTML** để đọc hoặc in PDF từ trình duyệt. Chọn tên mới khi báo cáo đã tồn tại; chương trình không ghi đè tệp cũ.

Manifest được cài ở `%APPDATA%\Autodesk\Revit\Addins\2027\BIMInsight.addin`. Mỗi phiên bản payload nằm riêng trong `%APPDATA%\BIMInsight\Revit2027\<package-id>`. Trước khi cập nhật manifest cũ của BIM Insight, installer giữ bản `.bak`; không chỉnh `BIMGrader.addin`.

## Bộ tiêu chí đã chốt

Nguồn duy nhất dùng build: [bim-insight-arch-65-v1.json](rubric/bim-insight-arch-65-v1.json), ID `BIM_INSIGHT_ARCH_RVT2027_65_V1`, version `1.0.0`, status `project_baseline`. Đây là bộ mới của BIM Insight. Bản `bim-insight-arch-65-draft-v1.json` cùng Excel/ZIP dự thảo giữ nguyên để đối chiếu lịch sử; không phải cấu hình đang build.

[Bảng Excel đủ 65 mục](../data/exports/rubric65_v1_2026-11-21/BIM_Insight_65_TIEU_CHI_V1.xlsx) có năm sheet: phạm vi/cách chấm; 65 điều kiện với metric, lý do và giới hạn; 13 mô tả chấm chuyên môn; 25 nguồn với URL/ngày truy cập; việc cần kiểm chứng tiếp theo. [Bản đọc trên trình duyệt](../data/exports/rubric65_v1_2026-11-21/BIM_Insight_65_TIEU_CHI_V1.html) dùng cùng JSON. Chỉnh Excel không thay cấu hình Add-in.

| Nhóm | Nội dung | Điểm |
|---|---|---:|
| D01–D06 | Tạo mặt bằng, trần, mặt đứng, mặt cắt, 3D, chi tiết | 12 |
| D07–D14 | Sheet, khung tên, định danh và đặt view lên tờ | 16 |
| D15–D18 | Bảng cửa đi, cửa sổ, phòng và đặt bảng lên tờ | 8 |
| D19–D24 | Dimension, TextNote, Tag, tham chiếu và tỷ lệ view | 10,5 |
| D25–D31 | Bố cục, kích thước, chú thích, cấu tạo và chất lượng bộ tờ (thủ công) | 13,5 |
| M01–M04 | Building Story, đơn vị, Level và Grid | 6 |
| M05–M12 | Các loại cấu kiện/Room native cần có | 8 |
| M13–M23 | Datum tường, số đo, Room, host cửa và MaterialId | 11 |
| M24–M28 | Link/CAD, warning, instance in-place và Level trùng cốt | 5 |
| M29–M34 | Công năng, tiếp giáp, cửa, thang, type và giải trình nguồn (thủ công) | 10 |

**Yêu cầu riêng của bài:** nhà hai tầng sử dụng, có mái, trần và cầu thang; ít nhất ba Level (trệt/lầu/mái), đúng hai cờ Building Story và ít nhất bốn Grid. Cùng một phase/phương án, không chứa Room/cấu kiện của phương án khác. Hồ sơ có hai FloorPlan, hai CeilingPlan, bốn Elevation, hai Section (một qua thang), một 3D, một Detail view; tối thiểu ba loại schedule cửa đi/cửa sổ/phòng. Các ngưỡng tự động chỉ đếm/kiểm thuộc tính; phần thủ công kiểm tầng, phương, nội dung và vị trí cắt thực tế. Hình chi tiết ở V1 là `ViewType.Detail`, không tính DraftingView/Legend.

Danh sách tỷ lệ chốt: 1:5, 1:10, 1:20, 1:25, 1:50, 1:100, 1:200. Khác bản nháp: M03 giảm 4 xuống 3 Level, thêm 1:5/1:10, M14 ghi đúng là độ mở rộng đứng bounding box, M27 chỉ kiểm instance in-place; M34 tập trung truy xuất/giải trình mô hình nguồn. Các mục còn lại giữ mã/điểm và làm rõ phạm vi đo.

Không Revit link/CAD/in-place và mục tiêu 0 warning là ràng buộc bài native độc lập này. Autodesk hướng dẫn CAD/link và in-place có những mục đích hợp lệ; không suy chúng luôn là lỗi trong dự án thực tế. Xem [CAD import/link](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-Model/files/GUID-630EC38E-37FE-41BC-8369-2238825BF4F6.htm), [in-place](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-Model/files/GUID-B63B71A6-E8F2-40C9-9CAC-FFB738C431E4.htm). Dung sai Level 1 mm là ngưỡng tìm datum gần trùng, không phải dung sai thi công. Mọi số lượng, trọng số và các mốc điểm trên là thiết kế của đề tài, **không phải quy định ISO/TCVN**.

**Căn cứ phương pháp:** [CMU](https://www.cmu.edu/teaching/assessment/assesslearning/rubrics.html) hướng dẫn tách tiêu chí, biểu hiện và mức thực hiện; [Cornell](https://teaching.cornell.edu/teaching-resources/assessing-student-learning/using-rubrics) nhấn mạnh mô tả quan sát được và hiệu chỉnh qua phản hồi. Vì vậy 13 mục không tự động có mô tả 0/50/100% riêng. Việc chuyển điều kiện thông tin rõ ràng thành Rule được tham khảo từ [UK BIM Framework Part D, Edition 2 (2021), mục 1.5.8](https://www.ukbimframework.org/wp-content/uploads/2021/02/Guidance-Part-D_Developing-information-requirements_Edition-2.pdf). Đây là căn cứ thiết kế phương pháp; các nguồn không ban hành bộ 65 hay bảo đảm độ chính xác của Add-in.

**Cách chấm:** tự động đạt thì toàn điểm, không đạt đã xác minh thì 0; lỗi/thiếu dữ liệu thì `null`. Thủ công chỉ nhận đúng mốc đã mô tả; batch có một điểm không hợp lệ bị từ chối toàn bộ. Không có tổng /100 khi còn mục chưa chấm, không tự quy đổi điểm phần đã chấm thành điểm toàn bài. Thay đổi profile đã dùng cần phiên bản mới, hash mới và hiệu chỉnh lại; không sửa đè hoặc gắn `teacher_approved` để bỏ bước thẩm định.

## Dữ liệu và giới hạn

- Add-in đọc document đang mở và ghim nguồn vào chính RVT local đó. Khi có thay đổi hoặc phiên bản chưa khớp, cần người dùng xác nhận lưu tại chỗ. Không hỗ trợ family RFA hoặc RVT cloud chưa có tệp local.
- Lệnh tự kiểm không gọi SaveAs. Với tệp chỉ đọc hoặc chưa có đường dẫn, người dùng cần xử lý/lưu bằng Revit trước. Save tại chỗ chỉ chạy sau khi chọn tiếp tục trong hộp thoại. Revit có thể tạo backup `.0001.rvt` theo thiết lập lưu; nguồn của JSON vẫn là tệp chính. Nút chuẩn bị template là một lệnh riêng, có chủ đích tạo bản làm bài mới.
- Thiếu metric, trích xuất lỗi, quần thể rỗng hoặc nguồn chưa lưu/khớp hash → **Chưa đánh giá được**, điểm `null`, không tự thành 0. Khi còn mục chưa chấm, không có tổng điểm 100.
- Chỉ lấy tên tệp nguồn, hash và Element/View ID phục vụ minh chứng; không xuất đường dẫn đầy đủ, tài khoản Revit hoặc địa chỉ cloud.
- JSON native có `schema_version=2.2.0` cùng `format=bim_insight_revit_review_v1`. App có bridge trao đổi `2.1.0` cho đúng định dạng BIM Insight và vẫn kiểm đầy đủ nguồn/rubric/65 mục; không suy ra tương thích mọi JSON BIM Grader cũ. Mã kế hoạch `BIM-ARCH-RVT2027-v1` ánh xạ sang mã source `BIM_INSIGHT_ARCH_RVT2027_65_V1`, không đổi rubric/hash để đổi tên. [Đặc tả tuần 1–2](../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md#chốt-đặc-tả-kỹ-thuật-tuần-12--30112026) ghi đầy đủ phạm vi, quy ước, quyền và schema.
- `is_official=false` cho báo cáo Add-in. Luồng app Revit 65 đã nối JSON/RVT/PDF, Supabase private và R2; tự kiểm cá nhân hiển thị nhận xét theo ủy quyền từ JSON mà không cần tài khoản giảng viên duyệt lại. Lớp/bài nộp và công bố có quyền riêng; không thay rubric 20 mục của luồng IFC.

## Kiểm chứng

```powershell
$env:DOTNET_CLI_HOME = Join-Path (Get-Location) '.local/dotnet'
dotnet run --project revit-addin/BimInsight.Revit.Core.Tests -c Release
dotnet run --project revit-addin/BimInsight.Revit.Source.Tests -c Release
.venv/Scripts/python.exe -m pytest revit-addin/tests -q -p no:cacheprovider
```

Core checks dùng dữ kiện tổng hợp để kiểm logic/biên; installer tests ghi vào thư mục test riêng. Build sử dụng API Revit 2027 thật và .NET 10; không đóng gói DLL Autodesk. Các kiểm tra này không thay kiểm chứng trên RVT thật, xác nhận giảng viên hoặc benchmark độ chính xác thiết kế. Kết quả native nếu có được ghi riêng trong biên bản bàn giao.

V1 đã đạt 63 core checks/9 pytest; gói `1f18e19ba0c66da7` đã cài và component smoke trong Revit thật trên bản sao Autodesk sample: 52/52 metric được đọc, cửa sổ đủ 65 mục, minh chứng mở đúng view. Phần tự động mẫu có 42 đạt/10 chưa đạt, 13 mục chờ rà soát; chưa có tổng điểm. Đây không phải phép đo độ chính xác, click ribbon thực hoặc kiểm đầy đủ dialog nhập điểm. [Gói V1](../data/exports/rubric65_v1_2026-11-21/BIMInsight_Revit2027_65_V1.zip), [biên bản và checksum](../data/exports/rubric65_v1_2026-11-21/delivery.json).

**Bước nghiên cứu tiếp theo:** bổ sung mô hình độc lập, hiệu chỉnh và khóa tập test; đo F1/coverage/MAE phần Rule và chất lượng phản hồi. Mục tiêu số cũ trong Excel là mục tiêu đặt trước, chưa là kết quả đã đo. Rà soát và duyệt dữ liệu phát triển do AI thực hiện theo ủy quyền, không dùng việc chờ giảng viên làm điều kiện chặn. Giữ rõ nguồn nhãn AI; không coi tự duyệt là một phép kiểm định độc lập hay tự công bố độ chính xác khi chưa có dữ liệu đo.

**Kiểm chứng luồng RVT gốc · 14/12/2026:** [kết quả](../data/exports/revit65_original_source_2026-12-14/README.md). Đã kiểm native hộp thoại Hủy/Lưu, cùng đường dẫn RVT, JSON khớp hash, chặn xuất khi nguồn đổi và giữ 65 kết quả sau mở lại; app nhập/tải/mở lại bằng đăng nhập mới đạt. Đây là kiểm tra kỹ thuật một mô hình thử riêng, không phải đánh giá độ chính xác chuyên môn độc lập.
