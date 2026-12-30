# Dàn ý báo cáo luận văn — BIM_Insight

**Đề tài:** Phát triển phần mềm BIM_Insight hỗ trợ chấm điểm và phản hồi bài thực hành phần mềm ứng dụng BIM/Revit dựa trên nền tảng mô hình ngôn ngữ lớn Qwen3-4B phục vụ công tác đào tạo.

**Phạm vi đã thống nhất với giảng viên hướng dẫn (27/12/2026):**
- Bộ luật 65 tiêu chí chấm điểm.
- Qwen3-4B chỉ hỗ trợ diễn giải, không tạo hay đổi điểm.
- Phần train LoRA là thử nghiệm.

Mọi con số dưới đây lấy từ biên bản trong repo. Đường dẫn được ghi kèm để bạn kiểm lại trước khi đưa vào báo cáo.

## Việc cần làm với bản báo cáo ngày 24/12/2026
Đã có [bản Word tổng hợp](../data/exports/bao_cao_do_an_2026-12-24/BIM_Insight_Bao_cao_do_an_tong_hop.docx). Bản này đã trình bày trung thực:
- MAE/F1/ICC chuyên môn còn null;
- chưa chứng minh ưu thế của adapter;
- tỷ lệ hợp lệ 99,69% / 99,40% không phải độ chính xác chuyên môn.

Nên sửa trên bản này thay vì viết lại. Cần bổ sung bốn chỗ:
1. **Tuyên bố phạm vi đã thống nhất với giảng viên hướng dẫn,** ở phần Mở đầu và Kết luận.
2. **Mục mới "Kiểm luật bằng lỗi cài sẵn"** (5.1 bên dưới). Đây là bằng chứng mạnh nhất cho phần chấm điểm, và bản 24/12 chưa có.
3. **App mặc định dùng Qwen gốc;** adapter chỉ chạy khi chọn "Adapter thử nghiệm".
4. **Đối chứng luật** (12/12, nhãn mâu thuẫn ở mục "chưa đạt"), và công cụ nhãn do người viết làm hướng tiếp theo.

---

## Mở đầu
- **Lý do chọn đề tài:**
  - Chấm bài Revit thủ công tốn thời gian và dễ lệch giữa các lần chấm.
  - Sinh viên thiếu phản hồi cụ thể về chỗ sai trong mô hình.
- **Mục tiêu:**
  - Tự động kiểm 52 mục đo được từ mô hình.
  - Hỗ trợ giảng viên chấm 13 mục rà soát.
  - Sinh phản hồi tiếng Việt có căn cứ: số đo, ngưỡng, ID minh chứng.
- **Đối tượng và phạm vi:**
  - Bài thực hành kiến trúc nhà hai tầng trên Revit 2027.
  - Bộ tiêu chí `BIM_INSIGHT_ARCH_RVT2027_65_V1`.
  - Chạy trên laptop có GPU 4 GB.
  - Nêu ngay ở đây: Qwen không chấm điểm.
- **Phương pháp:**
  - Thiết kế bộ tiêu chí.
  - Trích xuất dữ kiện bằng Add-in.
  - Chấm bằng luật.
  - Diễn giải bằng mô hình ngôn ngữ có kiểm soát (RAG cộng validator).
  - Thử nghiệm tinh chỉnh LoRA.
- **Đóng góp:** liệt kê 4–5 ý, viết đúng những gì đã làm (xem Chương 5).

## Chương 1. Tổng quan
- BIM, Revit và việc đánh giá bài thực hành BIM trong đào tạo.
- Các hướng tự động kiểm tra mô hình: kiểm theo luật (model checking) và dùng AI.
- Mô hình ngôn ngữ lớn trong giáo dục: lợi ích, và rủi ro bịa thông tin (hallucination).
  - Đây là lý do đề tài chọn hướng **luật chấm, LLM diễn giải**.
- Khoảng trống mà đề tài giải quyết.

## Chương 2. Cơ sở lý thuyết và công nghệ
- **Revit API, Add-in, các đối tượng chính:** View, Sheet, Level, Grid, Room, Dimension.
- **Mô hình Qwen3-4B:**
  - pin revision `1cfa9a72…`;
  - lượng tử hóa NF4 (bitsandbytes);
  - chế độ non-thinking cho đầu ra có cấu trúc.
- **LoRA/QLoRA:** cơ chế low-rank adapter, completion-only loss. Trích dẫn:
  - Hu et al., *LoRA*, arXiv:2106.09685;
  - Dettmers et al., *QLoRA*, arXiv:2305.14314.
- **RAG:** truy xuất tri thức bổ sung vào prompt. Trích dẫn Lewis et al., arXiv:2005.11401.
- **Chỉ số đánh giá:**
  - Định nghĩa MAE, F1, ICC ([kế hoạch](KE_HOACH_TRIEN_KHAI_12_TUAN.md), mục 4).
  - Nói rõ ba chỉ số này **cần người chấm độc lập** và đề tài chưa đo được (xem Chương 5).
- **Công nghệ ứng dụng:** FastAPI, React/Vite, Tauri, MongoDB, Supabase, R2.

## Chương 3. Phân tích và thiết kế hệ thống
- **Yêu cầu và vai trò:** quản trị viên, giảng viên, sinh viên, người dùng ([README](../README.md#phạm-vi-và-vai-trò)).
- **Kiến trúc tổng thể:**
  - Luồng: RVT → Add-in Revit 2027 → JSON và minh chứng → backend → luật chấm → Qwen + RAG → giao diện.
  - Hình gợi ý: chép sơ đồ mermaid trong README.
- **Thiết kế bộ 65 tiêu chí:**
  - 31 mục bản vẽ / 60 điểm và 34 mục mô hình / 40 điểm.
  - 52 mục tự động / 76,5 điểm và 13 mục rà soát / 23,5 điểm.
  - Mỗi mục có metric, ngưỡng, giới hạn ([rubric](../revit-addin/rubric/bim-insight-arch-65-v1.json)).
  - Bảng gợi ý: trích 8–10 tiêu chí tiêu biểu.
- **Thiết kế lớp phản hồi có căn cứ:**
  - Dữ kiện đã ký (chữ ký SHA-256).
  - Prompt chỉ chứa dữ kiện.
  - Validator kiểm:
    - con số phải có trong dữ kiện;
    - mục tự động phải nêu số đo và ngưỡng;
    - ID minh chứng và câu giới hạn đúng y nguyên;
    - cấm câu tự cho điểm, "đạt quy chuẩn", "an toàn kết cấu".
  - Nguồn: [revit_guidance.py](../backend/app/revit_guidance.py).
- **Hai đường phản hồi:**
  - Nhận xét theo luật: tức thì, không dùng AI.
  - Phân tích bằng Qwen: mặc định Qwen gốc; adapter chỉ chạy khi chọn "Adapter thử nghiệm".
- **Thiết kế dữ liệu, phân quyền, lưu trữ:** README, mục "Cấu hình dịch vụ".

## Chương 4. Xây dựng và triển khai
- **Add-in Revit 2027:** đọc dữ kiện, chấm 65 mục, xuất JSON và PDF.
- **Backend:** API nộp bài, lớp học, chấm và công bố, phản hồi theo luật, phân tích bằng Qwen.
- **Giao diện:**
  - bảng 65 tiêu chí;
  - khối "Theo luật · tức thì · không dùng AI";
  - khối phân tích Qwen kèm nhãn mô hình.
  - Chụp hình màn hình cho cả bốn vai trò.
- **Chạy Qwen local trên RTX 3050 Laptop 4 GB:** NF4, giới hạn token, watchdog bộ nhớ.
- **Đóng gói:** bản Windows (Tauri) và bản demo web trên Render.

## Chương 5. Thử nghiệm và đánh giá
Chia làm các thử nghiệm độc lập. Mỗi thử nghiệm nêu: mục đích, dữ liệu, cách đo, kết quả, giới hạn.

### 5.1 Độ tin cậy của luật: kiểm bằng lỗi cài sẵn
- **Dữ liệu:** 10 công trình train. Mỗi công trình có 2 trạng thái RVT thật: bài luyện bản vẽ, và bản có lỗi cố ý.
- **Đáp án:** suy ra từ danh sách thao tác của code tạo lỗi, độc lập với luật.
- **Kết quả** ([biên bản](../data/artifacts/revit65-fault-oracle-20261226.json)):

| Phép kiểm | Kết quả |
|---|---|
| Lỗi cố ý được luật báo "chưa đạt" | 139/139 (lỗi mới phát sinh: 132/132) |
| Số đo khớp giá trị mong đợi | 160/160 lần kiểm, 16 tiêu chí |
| Tiêu chí không bị đụng tới giữ nguyên | 340/340, 0 báo động giả |

- **Nêu trung thực:** đáp án được sửa 2 lần sau lượt chạy đầu (M18; M28 ở TRAIN-07, nơi Level "trùng" thực tế lệch 50 mm). Cả hai lần đều có căn cứ độc lập.
- **Giới hạn:**
  - lỗi tổng hợp, cùng một bộ lỗi;
  - chỉ kiểm 16/52 tiêu chí tự động;
  - không kiểm 13 mục rà soát;
  - không phải bài nộp thật.

### 5.2 Bộ kiểm tra phản hồi (validator)
- Mô tả các luật kiểm và ví dụ câu bị loại.
- Kết quả kiểm thử tự động (route, UI, guidance).
- Số liệu benchmark đã có trong bản báo cáo 24/12; đối chiếu lại [summary.json](../data/exports/revit65_finish_2026-12-17/summary.json) trước khi dùng:
  - 32 ca × 5 phương án = 160 đầu ra. Luật, Qwen3 gốc, Qwen3+RAG và Qwen3+adapter đều đạt hợp đồng 32/32; Qwen2.5-3B+RAG không đạt đủ.
  - Lượt primary 20 TEST × 65 = 1.300 vị trí: 1.296/1.300 = 99,69% theo vị trí, 660/664 = 99,40% theo prompt khác nhau.
  - Đây là tỷ lệ qua hợp đồng đầu ra (cấu trúc, ID, căn cứ), **không phải** độ chính xác chuyên môn.

### 5.3 Thử nghiệm tinh chỉnh LoRA
- **Cấu hình** ([biên bản train](../data/artifacts/revit65-train500-20261214.json)):
  - LoRA r=4, 2 lớp cuối (34–35), 81.920 tham số train;
  - lr 1e-4, 500 bước, ngữ cảnh 3.072 token;
  - 500 mẫu train / 117 validation, từ 18 công trình.
- **Tài nguyên:**
  - train 1.260 giây (khoảng 21 phút); cả lượt khoảng 36 phút;
  - VRAM đỉnh khoảng 3,27 GB trên GPU 4 GB.
- **Loss validation:** 0,0573 → 0,00043.
- **12 mẫu test giữ riêng:**

| | Qua validator | Khớp nhãn | Thời gian/mẫu |
|---|---|---|---|
| Qwen gốc | 11/12 | 10/12 | ~25,6 giây |
| Adapter | 12/12 | 12/12 | ~23,0 giây |
| Luật "chọn gợi ý đầu" | 12/12 | 12/12 | tức thì |

- **Phân tích** ([đối chứng](../data/artifacts/revit65-rule-baseline-20261225.json)):
  - Nhãn train do AI sinh từ luật. Luật đơn giản khớp 117/117 mẫu validation và 126/126 mẫu test.
  - Nhãn mâu thuẫn ở mục "chưa đạt": mẫu gốc chọn gợi ý 1, mẫu lỗi cố ý chọn gợi ý 2.
  - **Kết luận:** adapter học được định dạng nhưng chưa thêm giá trị so với luật. Loss rất thấp phản ánh nhãn dễ đoán, không phải năng lực chuyên môn.
- **Bài học:** muốn adapter có giá trị cần nhãn do người viết, đa dạng và nhất quán. Đã chuẩn bị công cụ [revit65_human_labels.py](../backend/research/revit65_human_labels.py).

### 5.4 Những gì chưa đánh giá được
- Chưa có MAE/F1/ICC so với giảng viên và chưa có đánh giá mù phản hồi A/B, vì không bố trí được người chấm độc lập.
- Bộ chấm và phiếu Excel đã chuẩn bị sẵn, chờ người chấm.
- Câu gợi ý cho báo cáo: *"Độ chính xác chuyên môn của phản hồi chưa được đo bằng người chấm độc lập; kết quả ở 5.1–5.3 là đánh giá kỹ thuật."*

## Kết luận và hướng phát triển
- **Kết quả đạt được:**
  - hệ thống chạy đủ luồng;
  - luật đáng tin trên phép thử lỗi cài sẵn;
  - phản hồi Qwen có kiểm soát, không bịa số;
  - thử nghiệm LoRA có kết luận rõ.
- **Hạn chế:**
  - chưa có người chấm độc lập;
  - lỗi thử là lỗi tổng hợp;
  - 13 mục rà soát vẫn cần giảng viên;
  - adapter chưa vượt luật;
  - phạm vi chỉ nhà hai tầng trên Revit 2027.
- **Hướng phát triển:**
  - thu nhãn của giảng viên (≥500 cặp như kế hoạch gốc);
  - đánh giá trên bài nộp thật của sinh viên;
  - mở rộng loại công trình;
  - train lại khi có nhãn tốt.

## Phụ lục
- Danh sách 65 tiêu chí.
- Ví dụ JSON dữ kiện và phản hồi đã qua validator.
- Hướng dẫn cài đặt (README).
- Bảng chi tiết 16 tiêu chí của phép thử lỗi cài sẵn.

---

## Không nên viết
- ❌ "AI chấm điểm bài Revit." Viết: "Luật chấm 52 mục tự động; Qwen diễn giải kết quả."
- ❌ "Mô hình đạt độ chính xác 100%." Con số 12/12 là mức khớp với nhãn AI sinh từ luật, trên 12 mẫu.
- ❌ "Đã được hai giảng viên đánh giá độc lập." Chưa có.
- ❌ "Đạt quy chuẩn / bảo đảm chất lượng thiết kế." Bộ tiêu chí chỉ đo yêu cầu của bài thực hành.
