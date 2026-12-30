# BIM Insight — Kế hoạch triển khai và nghiệm thu theo lộ trình 15 tuần

## Điều chỉnh phạm vi · 27/12/2026 — thống nhất với giảng viên hướng dẫn

**Quyết định.** Giảng viên hướng dẫn chọn phương án thu hẹp phạm vi. Phần chấm điểm dùng bộ luật 65 tiêu chí. Qwen3-4B chỉ hỗ trợ diễn giải. Phần train LoRA được báo cáo trung thực ở mức thử nghiệm.

**Lý do.** Mục 5 (bên dưới) đặt điều kiện cho đợt QLoRA chính thức: có ≥500 cặp phản hồi được giảng viên duyệt. Mục 4 đặt mục tiêu MAE/F1/ICC cần hai người chấm độc lập. Đến ngày 27/12/2026, không bố trí được người chấm nên cả hai điều kiện đều **chưa đạt**. Kết quả và mục tiêu ở mục 4–5 được giữ nguyên làm hồ sơ, không sửa ngược.

| Hạng mục | Kế hoạch gốc | Phạm vi điều chỉnh | Bằng chứng hiện có |
|---|---|---|---|
| Chấm 52 mục tự động | Rule Engine quyết định | Giữ nguyên | [Kiểm luật bằng lỗi cài sẵn](../data/artifacts/revit65-fault-oracle-20261226.json): báo đúng 139/139 lỗi cố ý, khớp số đo 160/160 lần kiểm, 0 báo động giả trên 340 lần kiểm (10 công trình train, lỗi tổng hợp) |
| 13 mục rà soát | Giảng viên chấm, có căn cứ | Giữ nguyên; Qwen không chấm | Luồng chấm và công bố trong app |
| Phản hồi Qwen | Diễn giải, không đổi điểm | Giữ nguyên. App mặc định dùng Qwen gốc; adapter chỉ chạy khi chủ động chọn "Adapter thử nghiệm" với 1 tiêu chí | Validator kiểm số, ID và câu cấm; có kiểm thử route và UI |
| QLoRA | Chính thức sau gate ≥500 cặp giảng viên duyệt | Chỉ là thử nghiệm với nhãn AI sinh từ luật | [Đối chứng với luật](../data/artifacts/revit65-rule-baseline-20261225.json): adapter 12/12, luật 12/12; nhãn train mâu thuẫn ở mục "chưa đạt" |
| MAE/F1/ICC chuyên môn | Hai người chấm độc lập | Không thực hiện; ghi vào phần hạn chế | Bộ chấm và phiếu Excel đã sẵn, chưa có người chấm. Không tự chấm thay và không ghi tên người chấm khi không có |

**Không làm.**
- Không dùng nhãn hoặc điểm do AI viết để thay cho người chấm.
- Không gọi bước AI tự rà soát là đánh giá độc lập.
- Không train lại adapter chỉ để đóng tiến độ.

Ngày 26/12/2026 đã có một lượt thử sinh nhãn phản hồi bằng mô hình ngoài. Lượt này đã dừng, và toàn bộ 20 nhãn tạo ra đã xóa, không dùng.

**Phần còn mở được.** Có thể bổ sung nhãn do người viết bằng [revit65_human_labels.py](../backend/research/revit65_human_labels.py). Mỗi nhãn phải ghi đúng người viết và vai trò. Nếu sau này có người chấm thật, dùng [bộ chấm 23/12/2026](../data/exports/revit65_domain_adapter_audit_2026-12-23/expert-kit/HUONG_DAN.md).

<!-- FINISH20261217:START -->
## Bảng tiến độ hiện hành · 19/12/2026 — native đã mở lại đủ, đóng gói và đánh giá Qwen

**Đã mở lại 7/7 phương án mới và 13/13 bản Room; đã tự rà soát 10/10 mục của phương án mới.** Ảnh native đủ khungTEST-012 đã được xem và chốt hai mục còn lại. Bộ có chú thích đạt990/1040=95,19% bao phủ; bộ gốc giữ341/351 nhãn AI,10null và951/1040 hàng máy. Không đổi train/adapter.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đã chốt đặc tả, rubric65 và trọng số60/40. | Giữ nguyên contract; không tạo tiêu chí nhỏ hơn. |
| 3–4 | 5 CAL / 20 TEST / 2 EXT; 7/7 phương án mới mở lại; 10/10 nhận xét mới. | Bộ phương án mới đã rà soát đủ. Bộ gốc giữ 341/351 và 10 null; TEST-003 còn ngoại lệ phase/điều kiện nhập; chưa có người chấm độc lập. |
| 5–7 | 7/7 phương án và 13/13 bản Room mở lại bằng bộ đọc65 tiêu chí; sửa lỗi transaction, mái, Level/phase và yêu cầu ảnh tùy chọn. | Bộ native bổ sung đã khép;65 trạng thái giữ nguyên sau mở lại, không thay nhãn nguồn. |
| 8–9 | Đã có audit1040 hàng. Bản gốc951/1040=91,44%; bản đối chiếu có chú thích đã kiểm13/13 nguồn. | Bản có chú thích: 990/1040, tách khỏi TEST gốc. TEST gốc chưa đạt mục tiêu95%; chưa có tham chiếu chuyên môn độc lập. |
| 10–11 | Giữ adapter500 train /117 validation; dữ liệu weak-test được ghi riêng. | Không đưa bản sao TEST/nhận xét mới vào train; không tuyên bố vượt mô hình gốc nếu chưa có bằng chứng. |
| 12–13 | 160 đầu ra benchmark đã lưu. Đã xử lý đủ 664 prompt / 1.300 vị trí; 660/664 phản hồi khác nhau và 1296/1.300 vị trí qua validator cuối. Giữ toàn bộ lỗi. | Đã khép đánh giá kỹ thuật đầy đủ; MAE/F1/ICC chuyên môn còn null, chưa có đánh giá mù độc lập. |
| 14–15 | Bộ chạy revision 6, 39 tệp; JSON/PDF và Word chỉnh sửa được. Đã dựng bộ cài Windows x64 và kiểm tra cấu trúc, 35 tệp nguồn native có manifest. Add-in đã biên dịch và cài thử cô lập. | Chưa nghiệm thu cài đặt trên Windows sạch, native từ bản cài, thử tải lớn, slide và bàn giao. |

**Minh chứng:** [báo cáo](../data/exports/revit65_finish_2026-12-17/KET_QUA.html), [Word chỉnh sửa được](../data/exports/revit65_finish_2026-12-17/BAO_CAO_TIEN_DO_BIM_INSIGHT.docx), [số liệu](../data/exports/revit65_finish_2026-12-17/summary.json). Hai bước tự rà soát AI không được gọi là hai người chấm độc lập; MAE/F1/ICC chuyên môn vẫn chưa có căn cứ độc lập.
<!-- FINISH20261217:END -->

<!-- CAL004FIX20261217:START -->
## Lịch sử · 17/12/2026 — hoàn tất mục1: lỗi CAL-004

**Mục1 đã hoàn tất trên Revit2027 thật:** CAL-004 capture thành công và mở lại bằng bộ đọc của app;65/65 tiêu chí không đổi,9 vùng có Room riêng, diện tích dương và đúng phase. Bếp/khách trước cùng Room385359; sau commit bếp là385382(7,2681m²), khách/ăn là385359(28,1249m²), tổng35,393m² giữ nguyên. RVT/JSON/PDF native hai trang đã xuất; đã xem cả hai trang PDF.

**Sửa nguyên nhân:** commit các bước chuẩn bị/từng đường chia trước khi đọc lại và gán Room; đặt trong TransactionGroup có rollback. Giữ kiểm điểm nằm trong phòng, diện tích, phase và Room trùng. Sửa thêm lỗi bộ lọc nhật ký ModelCurve bằng lọc CurveElement rồi lấy ModelCurve. Các lần lỗi giữ trong lịch sử, bản thành công mới nhất là `n1217133815-design-cal004`.

**Kiểm chứng:**27 nguồn và369 tệp bảo vệ không đổi;91core/11source-export/18corpus/12phân vùng/4workflow C# đạt, DLL0lỗi/0cảnhbáo. Backend không sửa trong mục1; giữ kết quả phiên trước1.040đạt/10bỏqua. Mục1 không train, đổi adapter, thêm điểm hoặc khôi phục ý đồ tác giả gốc. Mười ô nguồn vẫn null; phần nghiệm thu chuyên môn và các mô hình khác còn riêng.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đã chốt đặc tả, 65 tiêu chí và trọng số. | Giữ đúng contract. |
| 3–4 | Có 5 CAL / 20 TEST / 2 EXT; 2/7 phương án mới đã capture và mở lại. | Còn 5 phương án mới và 9 nhãn mới; 10 ô gốc thiếu ý đồ đúng nguồn vẫn null. |
| 5–7 | Đã khắc phục và kiểm CAL-004 thật: 9 Room riêng, 65 tiêu chí giữ nguyên sau mở lại. | Các trường hợp khác phải kiểm theo từng nguồn; không suy kết quả CAL-004 thành toàn bộ tập. |
| 8–9 | Đã có audit 1.040 hàng và kế hoạch 13 bản bổ sung Room. | Bộ gốc vẫn 951/1.040 = 91,44%; 13 bản Room chưa chạy xong/đo lại. |
| 10–11 | Giữ adapter 500 train / 117 validation / 126 weak-test. | Không train mới hoặc đổi nguồn nhãn trong công việc này. |
| 12–13 | Giữ 160 đầu ra benchmark; 396 đầu ra cũ bị ngắt được bảo toàn. | Checkpoint mới 0/664; chưa khép 1.300 mục hoặc tham chiếu MAE/F1/ICC chuyên môn. |
| 14–15 | Có bộ chạy 36 tệp, minh chứng native, PDF/JSON và báo cáo lỗi CAL-004. | Chưa hoàn tất bộ cài cuối, Windows sạch, tải lớn, Word/slide và bàn giao. |

**Minh chứng:** [báo cáo CAL-004](../data/exports/revit65_cal004_fix_2026-12-17/KET_QUA.html), [kết quả native](../data/exports/revit65_cal004_fix_2026-12-17/native-verified.json), [PDF hai tầng](../data/exports/revit65_cal004_fix_2026-12-17/CAL-004-phuong-an-moi.pdf), [JSON65 tiêu chí](../data/exports/revit65_cal004_fix_2026-12-17/CAL-004-65-tieu-chi.json). Không sửa Google Docs hoặc phát hành bộ cài.
<!-- CAL004FIX20261217:END -->

<!-- RECOVERY20261217:START -->
## Lịch sử trước sửa CAL-004 · 17/12/2026 — phục hồi thực thi 1–3

**Tuần 11.** Sửa nguyên nhân CAL-004: các vùng công năng dùng chung Room từng bị bỏ qua phân chia. DLL mới tạo đường chia nội bộ, cắt theo biên Room native; giữ kiểm diện tích, phase, nguồn và Room trùng. 12 kiểm thử logic đạt, build 0 lỗi/0 cảnh báo; chưa xác nhận bản sửa chạy thành công trên CAL-004 thật.

**Native:** 1/7 phương án và 0/13 bản Room đã mở lại. Trạng thái batch: stopped_at_failed_model. Lỗi gần nhất: Two authored zones resolve to one native Room; stop instead of faking distinct functions.. Người dùng chạy lệnh Native đã thống nhất; bộ duyệt quyền tự động hết hạn mức nên không tự mở Revit từ công cụ. Giữ các lần lỗi và nguồn gốc; không chạy GPU đồng thời.

**Qwen:** V3 đã ngắt ở 396/664; thiếu kiểm chứng cuối và không được coi là lượt nghiệm thu. Giữ nguyên đầu ra. Lượt mới checkpoint 4.1: 0/664, trạng thái prepared; không trộn kết quả v3 vào primary. Mỗi ca mới lưu checkpoint nguyên tử kèm kiểm tham số không đổi; tiếp tục phần chưa có, giữ cả câu trả lời lỗi. 17 kiểm thử checkpoint và 12 kiểm thử đường dẫn/nguồn Room đạt. Chưa có nghiệm thu CUDA mới hoặc kết luận độ chính xác chuyên môn.

**Kiểm thử backend:** Toàn bộ backend: 1040 đạt, 0 lỗi, 0 lỗi thiết lập, 10 bỏ qua. Dùng khóa mã hóa tạm chỉ trong tiến trình test; không xác nhận DPAPI Windows thật.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí và trọng số đã chốt. | Giữ đúng contract. |
| 3–4 | 5 CAL / 20 TEST / 2 EXT; 341/351 nhãn AI; một phương án mới đã mở lại. | 10 ô gốc thiếu ý đồ nguồn; 6 phương án mới và 9 nhãn mới chưa hoàn tất; chưa có tham chiếu chuyên môn độc lập. |
| 5–7 | Giữ nghiệm thu thật bốn vai trò, lớp/bài, Supabase/R2 và Qwen ngày 16/12. | Lỗi CAL-004 do vùng dùng chung Room đã sửa source; chờ Native thật kiểm lại bản sửa. |
| 8–9 | Audit đủ 1.040 hàng; có kế hoạch 13 bản Room riêng. | TEST gốc 951/1.040 = 91,44%; còn tối thiểu 37 hàng; chưa đo lại bộ có chú thích. |
| 10–11 | Giữ adapter 500 train / 117 validation / 126 weak-test. | Không train mới bằng TEST/bản dẫn xuất; tham chiếu chuyên môn theo kế hoạch gốc vẫn chưa đủ. |
| 12–13 | Giữ benchmark 160 đầu ra và 396 đầu ra v3 đã ngắt; giao thức checkpoint 4.1 có 0/664 prompt mới. | Chờ chạy đủ 1.300 vị trí và kiểm chứng; MAE/F1/ICC chuyên môn vẫn null. |
| 14–15 | Có source, bộ chạy 35 tệp và báo cáo theo bằng chứng. | Chưa hoàn tất Native/GPU, bộ cài cuối, Windows sạch, báo cáo Word/slide và bàn giao. |

**Bằng chứng:** [báo cáo hiện hành](../data/exports/revit65_recovery_2026-12-17/KET_QUA.html), [số liệu](../data/exports/revit65_recovery_2026-12-17/summary.json), [bộ chạy 35 tệp](../data/exports/revit65_recovery_2026-12-17/BO_CHAY_1234.zip). Giữ nguyên rubric, nguồn, nhãn, tập train và trọng số; không sửa Google Docs, không phát hành bộ cài.
<!-- RECOVERY20261217:END -->

<!-- WORK123EXEC20261216:START -->
## Lịch sử thực thi · 16/12/2026 — thực thi công việc 1–3

**Yêu cầu hiện hành:** tiếp tục chạy công việc 1–3, thay cho lựa chọn hoãn ở phiên trước. Giữ nguyên 27 nguồn, rubric 65 tiêu chí, nhãn gốc, tập train và trọng số/adapter. Không train mới trong lượt này.

**Việc 1 — minh chứng của phương án mới:** đã capture và mở lại CAL-001, đủ 65 trạng thái không đổi; có PDF native hai trang đã xem và một nhãn M29 theo AI ủy quyền của phương án mới. Tổng mới 1/7 mô hình mở lại và 1/10 nhãn của phương án. Nhãn gốc giữ 341/351 và 10 null; thiết kế mới không khôi phục ý đồ tác giả gốc. Sửa lỗi đường dẫn báo cáo 264 ký tự bằng thư mục ngắn; bản mở lại thực đã qua. Sửa thêm cách tạo Room theo topology/phase và truy vết Room nguồn/mới; DLL cuối biên dịch được, nhưng helper mới chưa kiểm runtime.

**Việc 2 — độ bao phủ:** TEST gốc vẫn 951/1.040 = 91,44%, còn tối thiểu 37 hàng hợp lệ để đạt 95%. Plan v2 chuẩn bị 13 bản Room native theo topology đúng phase; phải có vị trí, diện tích dương và phase đúng trước commit. Chưa có kết quả đo của bộ có chú thích. 39 hàng và 95,19% chỉ là dự kiến cho bản có phiên bản riêng; giữ TEST-003 và mẫu số 20 công trình, không chuyển bản đã sửa vào train hoặc gọi là test độc lập.

**Việc 3 — thực thi Qwen:** đã ngắt, giữ 396/664 tệp đầu ra; không có kết quả/kiểm chứng cuối nên chưa nghiệm thu lượt đầy đủ. Giao thức v3 khóa case/prompt, 4-bit NF4, adapter 500, seed42, batch1, giới hạn4096/1536 token và tối đa một sửa. Giữ benchmark160 đầu ra của32ca×5phươngán; lượt mới không chạy lại mọi mô hình trên1.300 mục. Kiểm định hợp đồng/nguồn dữ kiện không phải độ chính xác chuyên môn; MAE/F1/ICC chuyên môn vẫn null, không có hai người chấm độc lập.

**Chặn native:** bộ duyệt quyền thực thi tự động hết hạn mức, nên lượt mở Revit tiếp theo không được chạy; đây không phải kết luận thao tác nguy hiểm. Người dùng đã chọn chạy `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Native -Group All` từ thư mục gốc sau khi được báo Qwen kết thúc. Không chạy Revit và GPU đồng thời, không hạ bảo vệ RAM hoặc tìm cách vượt bước duyệt.

**Kiểm chứng source:** 12 kiểm thử đường dẫn/truy vết Room đạt; một review code riêng chỉ ra lỗi nguồn Room và đã sửa với RED/GREEN, không review lặp. C# build0lỗi/0cảnhbáo; năm PowerShell parse0lỗi. Lượt backend thường trong môi trường hạn chế:1.003đạt/16lỗi/10bỏqua (15lỗiDPAPI, một fixtuređườngdẫnsửa saucollection). Lượt toàn bộ mới dùng cơ chế mã hóa tạm được app hỗ trợ: **1.023 đạt/10 bỏ qua/0 lỗi**. Khóa chỉ tồn tại trong tiến trình kiểm thử, không lưu/in, không đổi cấu hình thật; kết quả này không thay nghiệm thu DPAPI Windows. Giữ cả lượt đỏ và giới hạn môi trường.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí và trọng số đã chốt. | Duy trì đúng contract. |
| 3–4 | 5 CAL / 20 TEST / 2 EXT; một bản phương án mới có minh chứng/mở lại và nhãn AI riêng. | 10 ô gốc thiếu ý đồ đúng nguồn; 6 bản phương án và 9 nhãn mới chờ native, chưa có tham chiếu chuyên môn độc lập. |
| 5–7 | Giữ nghiệm thu thật bốn vai trò, lớp/bài, công bố, Qwen và Supabase/R2; thêm sửa đường dẫn đã kiểm lại native. | Helper tạo Room/phase vừa sửa còn runtime; chờ người dùng chạy native. |
| 8–9 | Giải thích 89 null; có plan v2 cho 13 bản Room và bộ audit 1.040 hàng. | TEST gốc vẫn 91,44%; chưa đo bộ có chú thích. |
| 10–11 | Giữ adapter 500 train / 117 validation / 126 weak-test. | Chưa khép tham chiếu chuyên môn của kế hoạch gốc; không train bằng TEST/bản dẫn xuất. |
| 12–13 | Lượt mới đã ngắt, giữ 396/664 tệp đầu ra; không có kết quả/kiểm chứng cuối nên chưa nghiệm thu lượt đầy đủ; giữ phép so sánh160đầu ra trước đó. | MAE/F1/ICC chuyên môn vẫn null; không suy độ chính xác từ tỷ lệ JSON/grounding qua kiểm định. |
| 14–15 | Source, ZIP34tệp, báo cáo/ảnh, kiểm hash và bộ kiểm thử mã hóa tạm đạt. | Native còn mở; bộ cài cuối, Windows sạch, tải lớn, Word/slide và bàn giao chưa hoàn tất. |

**Minh chứng hiện hành:** [báo cáo thực thi](../data/exports/revit65_work123_execution_2026-12-16/KET_QUA.html), [số liệu](../data/exports/revit65_work123_execution_2026-12-16/summary.json), [bộ chạy v2](../data/exports/revit65_work123_execution_2026-12-16/BO_CHAY_1234.zip), [nguồn native](../data/exports/revit65_work123_execution_2026-12-16/native-evidence.json), [plan Room v2](../data/exports/revit65_work123_execution_2026-12-16/room-coverage-plan.v2.json). Không sửa Google Docs hoặc phát hành bộ cài trong lượt này.
<!-- WORK123EXEC20261216:END -->

## Lịch sử trước lượt thực thi 1–3 · 16/12/2026 — công việc 1–4, source và bộ chạy

**Theo lựa chọn mới nhất của người dùng:** hoàn thiện source và bộ chạy trước; các lượt Revit/Qwen đầy đủ còn lại để chạy sau. Không ghi phần chuẩn bị thành kết quả đã nghiệm thu.

**Việc 4 đã nghiệm thu trên app thật:** 116 yêu cầu API có đối chiếu trạng thái, giao diện bốn vai trò trên desktop/mobile, không giả lập API. Admin cấp bốn tài khoản GV/SV bằng Excel và kiểm đổi mật khẩu bắt buộc; thêm một người dùng thường có hồ sơ riêng. Giảng viên tạo lớp, thêm sinh viên, giao bài yêu cầu marker; sinh viên nhập RVT/JSON native CAL-005 khớp SHA, nộp bài; nháp bị ẩn, sau công bố mới thấy. Bài thử còn dữ kiện thiếu nên tổng/100 giữ null. Có kiểm tài khoản ngoài lớp, bỏ thành viên, khóa tài khoản, thu hồi vai trò và lớp lưu trữ; các trạng thái thử đã khôi phục. Đã đồng bộ R2, tải đúng hash, phục hồi tệp khi thiếu cache, đăng xuất/đăng nhập và dừng/mở lại app. Hai phân tích Qwen thật đã lưu/mở lại từ Supabase: tổng thể dùng base, M22 dùng adapter 500, qua policy tóm tắt 1.0.0 ngay lần đầu. Chúng không thuộc bộ đánh giá TEST20 đầy đủ và không phải điểm chuyên gia.

**Việc 1 — giữ căn cứ nguồn:** 10 ô gốc vẫn thiếu công năng hoặc ý đồ mái–sàn; giữ 341/351 điểm AI và không cho điểm mới. Đã sửa hai lỗi của bộ tạo phương án riêng: Regenerate sau khi transaction đóng và đọc hash RVT đang mở không cho chia sẻ ghi. Có RVT/PDF native CAL-001 đã được lưu trước lỗi manifest; PDF hai trang đã kiểm cấu trúc, chưa QA hình ảnh; lượt này chưa đủ 65 mục hoặc kiểm mở lại nên không ghi native đạt. Lượt kiểm lại bị ngưỡng commit chặn. Bảy phương án công năng trên bản sao được đóng gói để chạy tiếp, giữ nguyên source và nhãn gốc.

**Việc 2 — chuẩn bị dữ liệu chú thích có phiên bản:** 20 TEST gốc vẫn 951/1.040 hàng máy có điểm (91,44%); còn thiếu tối thiểu 37 hàng để đạt 95%. Đã chuẩn bị 13 bản sao để tạo Room native trong các biên Level/phase và Room Schedule, không đặt tên công năng giả. Nếu cả 13 thành công có thể thêm 39 hàng M17/M18/M19; 990/1.040 = 95,19% chỉ là mức dự kiến của bộ phiên bản chú thích, chưa đo. Bộ chạy thu lại đủ 65, mở lại/so trạng thái từng tệp trước khi chuyển tệp kế tiếp và tính lại toàn bộ 1.040 hàng của bộ đối chiếu có phiên bản. Giữ TEST-003 và ngoại lệ của nó trong mẫu số; bản dẫn xuất không được gọi là công trình test độc lập chưa xem hoặc chuyển vào train.

**Việc 3 — bộ đánh giá đầy đủ đã khóa:** 65 × 20 = 1.300 mục, 664 prompt khác nhau; 636 lần dùng lại chỉ được áp dụng khi toàn bộ message giống hệt và ghi rõ sự phụ thuộc. Đã kiểm source/physical identity với danh sách train/validation, giữ ngoại lệ nhập/phase. Bộ mới dùng lại worker đã khóa và thêm policy tóm tắt hiện hành trong tiến trình thí nghiệm riêng; không sửa benchmark cũ, model hoặc app config. Kết quả phải khớp run/variant/model, hash prompt/case; validator được tính lại, giới hạn một sửa, không tái sinh câu đã hợp lệ để chọn kết quả đẹp hơn. Chạy lại bước chuẩn bị không xóa tiến độ đã có. Lượt GPU đầy đủ chưa chạy; MAE/F1/ICC chuyên môn vẫn null vì chưa có tham chiếu độc lập phù hợp. Giữ nguyên 160 đầu ra benchmark và lượt rà nội dung trước.

**Bộ chạy:** `scripts/revit65-completion.ps1` có Preflight/Native/Reopen/Qwen/Verify; cách dùng ở cuối README. Có ZIP và manifest để khôi phục công cụ thiếu, không ghi đè tệp khác hash. ZIP không chứa credentials, RVT gốc hoặc trọng số AI; đầu vào chuẩn vẫn cần được giữ. Native nhận việc khi có ít nhất 4 GiB RAM vật lý/5 GiB commit trống, giữ dự phòng 2 GiB; Qwen cần 4 GiB vật lý/commit lúc nhận việc, CUDA tối thiểu 3 GiB VRAM và dự phòng 1 GiB RAM. Người dùng đã chọn chạy các bước nặng sau, không hạ bảo vệ bộ nhớ.

**Kiểm chứng source:** 168 kiểm thử backend liên quan đạt, gồm 15 kiểm thử bộ đánh giá đầy đủ và sửa các lỗi qua một lượt review riêng; C# bộ native biên dịch không lỗi/cảnh báo, PowerShell đã kiểm cú pháp. Đây không thay kiểm thực thi native sau bản sửa. Giữ 27 nguồn, rubric và trọng số, dữ liệu train và adapter đang dùng. Chỉ các bản ghi nghiệm thu mới có nhãn được tạo trên dịch vụ thật; không train mới, phát hành bộ cài, kiểm máy Windows sạch hoặc sửa Google Docs trong lượt này.

| Tuần | Đã có bằng chứng | Còn mở để nghiệm thu đầy đủ |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí, trọng số và hash đã chốt. | Duy trì đúng contract. |
| 3–4 | 5 CAL / 20 TEST / 2 EXT; 27 nguồn; bộ phương án mới có dòng dõi riêng đã chuẩn bị. | 10 ô gốc thiếu ý đồ đúng nguồn; chưa có tham chiếu chuyên môn độc lập. |
| 5–7 | Đã nghiệm thu thật bốn vai trò, lớp/bài, nhập JSON/RVT đã xuất, nháp/công bố, Qwen, Supabase/R2 và khởi động lại. | Bộ native sửa/bổ sung mới và lượt mở lại từng mô hình để chạy sau. |
| 8–9 | Giải thích đủ 89 null; chuẩn bị 13 phiên bản Room và bộ tính lại 1.040 hàng. | Gốc vẫn 91,44%; chưa có kết quả đo cho mức dự kiến 95,19% của phiên bản chú thích. |
| 10–11 | Giữ adapter đã train 500 mẫu, 117 validation, 126 weak-test; adapter đã kiểm thật trên bài lớp. | Điều kiện dữ liệu/tham chiếu chuyên môn theo kế hoạch gốc chưa khép; không train bằng TEST. |
| 12–13 | Có benchmark 160 đầu ra và rà nội dung; đã khóa bộ phản hồi 1.300 mục/664 prompt. | Đợt GPU đầy đủ chờ chạy; MAE/F1/ICC chuyên môn vẫn null. |
| 14–15 | 168 kiểm thử đạt; source, ZIP bộ chạy, tài liệu vận hành và biên bản đã chuẩn bị. | Còn bộ cài cuối, Windows sạch, tải lớn, Word/slide và bàn giao cuối. |

Ngày 16/12/2026 vẫn thuộc tuần 11 của lịch gốc. Không quy số hạng mục đã lập trình hoặc tỷ lệ có điểm thành phần trăm hoàn thành toàn đồ án.

**Minh chứng:** [báo cáo công việc 1–4](../data/exports/revit65_work1234_2026-12-16/KET_QUA.html), [ZIP bộ chạy](../data/exports/revit65_work1234_2026-12-16/BO_CHAY_1234.zip), [giao thức 1.300 mục](../data/exports/revit65_work1234_2026-12-16/full65/protocol.v3.json), [nghiệm thu API](../data/exports/revit65_work1234_2026-12-16/checks/live-api.json), [nghiệm thu bốn giao diện](../data/exports/revit65_work1234_2026-12-16/checks/live-browser.json), [khởi động lại](../data/exports/revit65_work1234_2026-12-16/checks/live-restart.json), [biên bản](../data/artifacts/revit65-work1234-verification-20261216.json).


## Lịch sử trước công việc 1–4 · 16/12/2026 — rà soát 2–3–4

**Đã hoàn tất phần rà soát kỹ thuật và nội dung của ba công việc:** đối chiếu lại 27 nguồn, 36 tệp căn cứ; lập chẩn đoán từng hàng cho 89/89 mục máy chưa chấm trên 20 TEST; rà soát nội dung đủ 160 phản hồi của phép so sánh ngày 15/12. Đã bổ sung kiểm tra tóm tắt AI vào app và có **153 kiểm thử backend liên quan đạt**. Những điều kiện cần dữ liệu nguồn hoặc tham chiếu chuyên môn vẫn được ghi là chưa hoàn tất.

**Việc 2 — căn cứ nguồn:** đã kiểm hash và đọc lại bảy ảnh chẩn đoán đúng nguồn của 10 ô còn thiếu. Quét cả D:\CAL, D:\test, D:\bổ sung, D:\1 và data/inputs chưa tìm được tài liệu phụ trợ mới. Còn thiếu công năng phòng hoặc ý đồ tiếp giáp mái–sàn; **giữ 341/351 điểm rà soát AI, 10 null và không phát sinh điểm mới**. Mỗi ô đã có nguồn, ID đối tượng/view, dữ kiện quan sát và biểu mẫu bổ sung đúng nguồn. Ảnh chẩn đoán không được tính thành bản vẽ nộp; công trình khác hoặc phương án AI tạo không thay ý đồ tác giả của bản gốc.

**Việc 3 — nguyên nhân và độ bao phủ máy:** cả **89/89 null** thuộc quần thể bằng 0 trong metric/phạm vi đang xét: 48 hàng Room, 27 Sheet, 13 IndependentTag và 1 Window. Đã kiểm collector và đối chiếu đủ 1.040 trạng thái với phép tính riêng trên dữ kiện native đã lưu; không thấy sai khác thực thi. Đây là đối chiếu kỹ thuật cùng biên trích xuất, không phải độ chính xác kiến trúc. **951/1.040 hàng có điểm = 91,44%**, chưa đạt 95%; cần tối thiểu **37 hàng có dữ liệu hợp lệ** để đạt 988/1.040. Giữ minimum_population, mẫu số và ngoại lệ phase/import TEST-003. Sửa mô hình TEST sẽ tạo bản dẫn xuất có version riêng, không còn là công trình gốc chưa xem. Toàn 27 nguồn vẫn giữ 119 null máy.

**Việc 4 — chất lượng nội dung:** đã đọc 66 phiếu gồm đầu vào và nội dung khác nhau, ẩn tên phương án trong phiếu; mở rộng kết quả về đúng mẫu số 160 đầu ra. Đây là **AI rà soát theo ủy quyền**, không phải hai người chấm độc lập hay tham chiếu chuyên gia. Năm chiều 0–2 gồm đúng dữ kiện, truy xuất căn cứ, cụ thể thao tác, xử lý bất định và tiếng Việt. Điểm trung bình /10: luật mẫu và ba nhánh Qwen3 cùng **9,34**; Qwen2.5+RAG **6,66**. Chưa chứng minh adapter/RAG có lợi thế nội dung hơn luật trên tập này; không suy điểm AI thành phần trăm độ chính xác chuyên môn hoặc lợi ích đào tạo.

Đã xuất **1.300 hàng = 65 × 20 TEST**, có 1.203 hàng mang điểm, để kiểm nguồn điểm và chuẩn bị đối chiếu toàn rubric. Điểm lấy từ luật và nhãn AI theo ủy quyền đã khóa; **không phải 1.300 dự đoán Qwen mới hoặc tham chiếu chuyên môn độc lập**. MAE/F1/ICC chuyên môn vẫn null. Đầu ra TEST/weak-test không được đưa vào train, tuning prompt hoặc chọn checkpoint.

**Thay đổi app:** `revit_feedback_quality.validate_summary` kiểm các mâu thuẫn tóm tắt rõ về số tiêu chí, trạng thái và một số số đo/điểm không được cấp trước khi lưu phân tích. Tối đa một lần sinh lại; nếu vẫn sai thì không lưu. Phân tích mới ghi `validation.summary_policy=1.0.0` và số lần sinh. 13 kiểm thử riêng tái hiện lỗi lưu tóm tắt sai, kiểm đường sinh lại và chặn lưu; tổng bộ liên quan 153 kiểm thử đạt. Replay hồi cứu 160 văn bản đã lưu phát hiện thêm 12/32 tóm tắt Qwen2.5 cần chặn; các nhánh Qwen3 và luật vẫn qua 32/32. Đây là kiểm hồi quy trên dữ liệu đã có, không thay kết quả benchmark đã khóa hay chứng minh nhận diện mọi lỗi ngôn ngữ.

**Biên kiểm chứng:** không chạy lại Revit, GPU, train hoặc app/cloud trọn luồng trong lượt này. Giữ 324 tệp bảo vệ từ biên bản trước, 27 nguồn, rubric/trọng số, dữ liệu train, model và adapter đang dùng. Không sửa Google Docs hoặc phát hành bộ cài mới. Báo cáo mới được kiểm số hàng, bộ lọc, văn bản phản hồi nguyên trạng, liên kết và hiển thị desktop/mobile; hash và kết quả kiểm thử ghi trong biên bản.

Ngày 16/12/2026 thuộc **tuần 11** của lịch gốc 05/10/2026–17/01/2027. Tiến độ được ghi theo bằng chứng, không quy số hạng mục đã lập trình thành tỷ lệ nghiệm thu toàn đồ án.

| Tuần | Đã có bằng chứng | Còn mở để nghiệm thu đầy đủ |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí, trọng số và hash đã khóa. | Đã chốt; duy trì đúng contract. |
| 3–4 | 5 CAL / 20 TEST / 2 EXT; kiểm 27 nguồn, 36 tệp căn cứ; rà đủ 10 ô và chỉ rõ dữ liệu cần bổ sung. | 341/351 điểm AI; 10 ô còn thiếu công năng/ý đồ đúng nguồn và thiếu tham chiếu chuyên môn độc lập. |
| 5–7 | Giữ bằng chứng Project1 gốc → JSON → app → Qwen → Supabase/R2 → tải/mở lại ngày 15/12; thêm kiểm tra tóm tắt. | Chưa nghiệm thu đủ vai trò/lớp học và máy Windows sạch; lượt này không chạy lại live. |
| 8–9 | Đối chiếu đủ 1.040 hàng máy của 20 TEST, giải thích 89/89 null; không sai khác thực thi trên dữ kiện đã trích. | 951 có điểm (91,44%); cần tối thiểu 37 hàng có dữ liệu hợp lệ để đạt 95%. Giữ 119 null trên toàn 27 nguồn. |
| 10–11 | Adapter thử nghiệm đã train 500 mẫu; giữ 117 validation, 126 weak-test và checkpoint hiện hành. | Chưa khép điều kiện dữ liệu/tham chiếu chuyên môn của kế hoạch gốc; không train mới bằng đầu ra test. |
| 12–13 | Giữ benchmark 32 ca × 5 phương án; đã rà nội dung đủ 160 đầu ra, xuất 1.300 hàng nguồn điểm và kiểm hồi quy tóm tắt. | Chưa có MAE/F1/ICC chuyên môn, người chấm độc lập hoặc suy luận Qwen mới đủ 65 × 20; chưa chứng minh lợi thế nội dung của adapter/RAG. |
| 14–15 | Báo cáo tương tác, CSV/JSON tái lập, biên bản hash và 153 kiểm thử liên quan đạt. | Còn bộ cài mới, Windows sạch, tải lớn, báo cáo/slide và bàn giao cuối. |

**Minh chứng:** [báo cáo tương tác](../data/exports/revit65_work234_2026-12-16/KET_QUA.html), [10 ô đúng nguồn](../data/exports/revit65_work234_2026-12-16/10_MUC_CAN_CU_DUNG_NGUON.csv), [89 mục và dữ liệu cần có](../data/exports/revit65_work234_2026-12-16/TEST20_89_MUC_VA_CACH_BO_SUNG.csv), [160 điểm rà soát AI](../data/exports/revit65_work234_2026-12-16/160_NHAN_XET_VA_DIEM_RASOAT_AI.csv), [1.300 hàng nguồn điểm](../data/exports/revit65_work234_2026-12-16/TEST20_1300_DIEM_VA_NGUON_CHAM.csv), [biên bản kiểm chứng](../data/artifacts/revit65-work234-verification-20261216.json).


## Lịch sử trước công việc 2–3–4 · 15/12/2026 — so sánh phản hồi V2

**Đã hoàn tất phép so sánh kỹ thuật theo guidance 2.0.2:** 32 ca nguồn × 5 phương án = **160 kết quả trong bảng chính**, gồm 128 ca mô hình ngôn ngữ và 32 ca luật mẫu. Có hai mô hình nền (Qwen3-4B và Qwen2.5-3B-Instruct), các đối chứng RAG/adapter 500 và luật. Base/adapter dùng prompt giống hệt; hai nhánh RAG dùng cùng nội dung prompt. Cùng seed, giới hạn token, lượng tử NF4/float16 và tối đa một sửa định dạng; giữ toàn bộ lỗi, không thay bằng phản hồi mẫu.

| Phương án | Qua lần đầu | Qua sau tối đa 1 sửa | Ca sửa | p50 sinh/ca (giây) |
|---|---:|---:|---:|---:|
| Luật mẫu | 32/32 | 32/32 | 0 | 0.00 |
| Qwen3-4B gốc | 32/32 | 32/32 | 0 | 20.27 |
| Qwen3-4B + RAG | 32/32 | 32/32 | 0 | 21.19 |
| Qwen3-4B + adapter 500 | 32/32 | 32/32 | 0 | 18.33 |
| Qwen2.5-3B + RAG | 0/32 | 0/32 | 32 | 29.66 |

**Cách đọc:** “Qua” là mức phù hợp validator JSON/ID/dữ kiện giới hạn, không phải độ chính xác kiến trúc, chấm bài hoặc chất lượng giảng dạy. p50/p95 chỉ đo sinh phản hồi đã nạp model, gồm lần sửa khi có; nạp/kiểm trọng số và bộ nhớ được ghi riêng. Chưa có đánh giá chất lượng phản hồi độc lập, MAE/F1/ICC chuyên môn hoặc kiểm định ưu thế thống kê. Phiếu ẩn tên model có 160 hàng và ngữ cảnh nguồn, các ô điểm/người đánh giá còn trống.

**Giá trị tăng thêm của AI chưa được chứng minh bằng phép đo này:** 30/32 đầu ra base, 32/32 đầu ra RAG và 25/32 đầu ra adapter khớp toàn bộ nội dung JSON luật sau chuẩn hóa. Đầu vào có sẵn observation/suggestion_options từ luật. Đây là kiểm làm theo hướng dẫn có căn cứ, không phải tự phát hiện lỗi RVT hay thiết kế giải pháp mới.

**Dữ liệu và giới hạn:** giữ 12 ID hồi quy cũ thuộc 3 nhóm công trình, bổ sung một tiêu chí mỗi công trình TEST (20 ca); không phải đánh giá Qwen đủ 65 × 20 mục. Mỗi trạng thái có 8 ca; 32 ca nguồn tương ứng 29 prompt khác nhau do bốn nguồn cùng thiếu Room. Không dùng các đầu ra này cho train, tuning prompt hoặc chọn checkpoint. Prompt so sánh compact không có toàn bộ response_template của nhánh base đang phục vụ, nên không thay nghiệm thu tốc độ toàn app. Llama 3.2 chưa chạy; không ghi nhận là mô hình thứ ba đã so sánh.

**Gián đoạn và kiểm chứng:** lượt RAG đầu bị ngắt theo vòng đời phiên thực thi sau 31 ca; giữ hash và kết quả đó, khai báo chạy lại trọn lượt 32 ca trước khi tiếp tục, không chọn câu trả lời tốt hơn giữa hai lượt. Bảng chính có **160 lần sinh AI**, còn 31 ca gián đoạn được lưu riêng và không trộn độ trễ. Các lượt hoàn tất có kiểm hash trọng số trước/sau, trạng thái tham số, tài nguyên và mã nguồn đã khóa. Có 66 kiểm thử backend liên quan; báo cáo được kiểm lọc, dữ liệu gốc và hiển thị desktop/mobile. Không train mới, đổi adapter hoạt động, sửa rubric/điểm/nguồn, cấu hình tài khoản hoặc ghi cloud.

Ngày 15/12/2026 vẫn thuộc **tuần 11** của lịch gốc 05/10/2026–17/01/2027. Phép đo mới bổ sung phần kỹ thuật của tuần 12–13; các điều kiện chuyên môn còn mở được giữ rõ bên dưới.

| Tuần | Đã có bằng chứng | Còn mở để nghiệm thu đầy đủ |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí, trọng số và hash đã khóa. | Duy trì đúng contract đã chốt. |
| 3–4 | Giữ 5 CAL / 20 TEST / 2 EXT; 27 nguồn và 36 tệp căn cứ đã rà lại. | 341/351 điểm rà soát AI; 10 ô thiếu ngữ nghĩa đúng nguồn và thiếu tham chiếu chuyên môn độc lập. |
| 5–7 | Project1 gốc → JSON → app → Qwen → Supabase/R2 → phục hồi tệp/đăng nhập mở lại đã chạy thật ở công việc 1. | Còn nghiệm thu toàn bộ vai trò/lớp học và máy Windows sạch. |
| 8–9 | 20 TEST: 951/1.040 hàng máy có điểm (91,44%), không sai khác thực thi luật trong đối chiếu native. | 89 null, chưa đạt bao phủ 95%; MAE/F1 thực thi luật không thay độ chính xác chuyên môn. Toàn 27 nguồn vẫn có 119 null. |
| 10–11 | Adapter thử nghiệm đã train 500 mẫu, giữ nguyên checkpoint, 117 validation và 126 weak-test. | Nhãn AI chưa thay điều kiện dữ liệu chuyên môn độc lập/phạm vi nguồn theo kế hoạch gốc. |
| 12–13 | Đã chạy benchmark V2 đủ 32 ca × 5 phương án; 2 mô hình nền, adapter/RAG/luật; có thời gian, bộ nhớ, lỗi và bảng đối chiếu từng ca. | Chưa chấm nội dung độc lập, chưa có ICC hoặc độ chính xác chuyên môn; chưa kiểm Qwen đủ 65 × 20 mục. Đối chứng Llama có điều kiện chưa chạy. |
| 14–15 | Giữ bằng chứng build/native/cloud trước; bổ sung báo cáo benchmark, số liệu và biên bản tái lập. | Còn bộ cài mới, Windows sạch, tải lớn, tài liệu và nghiệm thu bàn giao cuối. |

**Minh chứng mới:** [báo cáo tương tác](../data/exports/revit65_work4_benchmark_2026-12-15/KET_QUA.html), [ma trận CSV](../data/exports/revit65_work4_benchmark_2026-12-15/SO_SANH_MO_HINH.csv), [160 kết quả từng ca](../data/exports/revit65_work4_benchmark_2026-12-15/160_KET_QUA_TUNG_CA.csv), [phương pháp/tài liệu tham khảo](../data/exports/revit65_work4_benchmark_2026-12-15/PHUONG_PHAP_DANH_GIA.md), [giao thức đã khóa](../data/exports/revit65_work4_benchmark_2026-12-15/protocol.json), [biên bản kiểm chứng](../data/artifacts/revit65-work4-verification-20261215.json).


## Lịch sử trước công việc 4 · 15/12/2026 — nghiệm thu ba công việc

**Việc 1 đã kiểm chứng bằng app/native thật:** `D:\Project1.rvt` → JSON production khớp tệp gốc, không Save/SaveAs → nhập app HTTP 201 → 13 nhận xét AI theo ủy quyền → Qwen → lưu Supabase, R2 private → tải, phục hồi khi thiếu cache và đăng nhập mới/mở lại. Có 64/65 mục được chấm thành phần, 58,25/98; D22 null, chưa có tổng /100. Đã sửa hướng dẫn M22 để phân biệt Width/Height built-in với Rough Width/Rough Height, và D22 để chỉ định vị khi có ID đối tượng thật. Snapshot phản hồi mới 2.0.2; giữ đúng phiên bản các phân tích cũ, không train lại adapter 500.

**Việc 2 hoàn tất rà soát khả năng cung cấp căn cứ, chưa đủ chốt điểm nguồn:** kiểm lại 27 RVT và 36 tệp minh chứng; giữ 5 CAL / 20 TEST / 2 EXT, 341/351 điểm AI và 10 null. Có 10 ô thuộc 7 nguồn cũ vẫn thiếu công năng/ý đồ cấu tạo; không có PDF/DWG/DXF/thuyết minh gốc mới trong D:\CAL, D:\test, D:\bổ sung. Project1 là công trình khác và không thay căn cứ của các ô này. Không tạo người chấm chuyên môn độc lập giả hoặc tự cho điểm để đóng điều kiện dữ liệu.

**Việc 3 đã đánh giá thực thi luật trên 20 TEST:** 52 × 20 = 1.040 hàng; 951 có điểm / 89 null, bao phủ **91,44%**, chưa đạt mục tiêu 95%. Phép tính riêng trên dữ kiện native khớp đủ trạng thái, phép đo, quần thể và điểm; MAE 0 / F1 macro 1,00 chỉ là **mức khớp thực thi**, không phải độ chính xác chuyên môn. F1 macro có 47 tiêu chí xác định / 5 không có positive. Giữ ngoại lệ TEST-003; bảng phụ 19 nguồn có điều kiện nhập hợp lệ có 902/988 hàng có điểm (91,30%). MAE/F1/ICC chuyên môn vẫn null do chưa có tham chiếu độc lập đúng nguồn. Hai biểu mẫu chấm mù có 1.300 hàng/mẫu được chuẩn bị nhưng chưa có điểm/người chấm thật.

**Kiểm chứng:** 148 bài kiểm thử backend liên quan và TypeScript/Vite build đạt; ba ca phản hồi hiện hành và lịch sử trước được kiểm sau đăng nhập mới, phục hồi đúng hai tệp R2. Giữ rubric, 27 RVT gốc, 56 tệp train/trainer, cấu hình và adapter. Không phát hành bộ cài hoặc sửa Google Docs. Ngày 15/12/2026 thuộc tuần 11 của lịch gốc 05/10/2026–17/01/2027.

| Tuần | Đã kiểm chứng | Còn mở |
|---|---|---|
| 1–2 | Đặc tả, 65 tiêu chí, trọng số và hash giữ nguyên. | Đã chốt; duy trì đúng contract. |
| 3–4 | Đối chiếu lại 27 nguồn, 36 tệp căn cứ cho 10 ô; giữ 5 CAL / 20 TEST / 2 EXT. | 341/351 điểm AI; 10 ô thiếu ngữ nghĩa nguồn và chưa có tham chiếu chuyên môn độc lập. |
| 5–7 | Project1 gốc → JSON → app → Qwen → Supabase/R2 → tải/mở lại đã chạy thật. | Còn toàn bộ vai trò/lớp học và máy Windows sạch; lượt này là tự kiểm cá nhân bằng Admin. |
| 8–9 | Đối chiếu 1.040 hàng của 20 TEST, không có sai khác thực thi luật; sửa giải thích M22/D22. | 951 có điểm, 89 null; bao phủ 91,44%, chưa đạt mục tiêu 95%. |
| 10–11 | Giữ adapter đã train 500 mẫu; kiểm adapter trong app trên Project1. | Thí nghiệm dùng nhãn AI; điều kiện dữ liệu chuyên môn của kế hoạch gốc chưa khép. |
| 12–13 | Có bảng MAE/F1 kiểm thực thi luật, 47 tiêu chí có F1 xác định và bộ biểu mẫu chấm mù. | Chưa có MAE/F1/ICC chuyên môn hoặc benchmark đa mô hình được nghiệm thu. |
| 14–15 | Build frontend đạt; có biên bản native, cloud và kiểm thử liên quan. | Còn bộ cài mới, Windows sạch, tải lớn, tài liệu/bàn giao cuối. |

**Minh chứng hiện hành:** [báo cáo ba việc](../data/exports/revit65_closeout123_2026-12-15/KET_QUA.html), [10 ô đúng nguồn](../data/exports/revit65_closeout123_2026-12-15/10_MUC_CAN_CU_NGUON_GOC.csv), [đánh giá20 TEST](../data/exports/revit65_closeout123_2026-12-15/TEST20-native-rule-audit.json), [biên bản](../data/artifacts/revit65-closeout123-verification-20261215.json).


## Lịch sử trước nghiệm thu ba công việc · 15/12/2026 — Project1 và phản hồi

**Bổ sung Project1, chốt nhãn v2 ngày15/12:** theo xác nhận của người dùng, `D:\Project1.rvt` là công trình mới để bổ sung dữ liệu, không thay các nguồn CAL/TEST đã khóa. Đã trích bằng Revit2027 và kiểm SHA-256 đủ65 trạng thái;51/52 mục máy có điểm, D22 null vì không có IndependentTag. Đã lập10 minh chứng nguồn về công năng/phase/phạm vi, cửa và datum tường–bản; AI rà soát được13/13 mục quan sát. Phần có điểm64/65 mục là58,25/98; chưa có tổng/100. Có14 PNG native gốc và ba ảnh chẩn đoán mới; các section chẩn đoán đã rollback, không được tính là bản vẽ nộp D28/D29. Lượt xuất PDF trước bị chặn bởi dự phòng commit nên không ghi nhận PDF native đạt.

Đã xuất65 bản ghi phản hồi development theo contract v1 và65 bản ghi development v2 riêng, bản dữ liệu hiện hành ở `data/datasets/revit65_project1_supplement_2026-12-14_v2`; giữ một dòng dõi Project1 và bản tạm trước. Chưa thêm vào train/validation/test, không train hoặc đổi adapter. Không thấy trùng fingerprint/geometry hash chính xác với38 report release train hoặc27 report CAL/TEST/EXT đã đối chiếu; Project1 đã dùng trong các thử nghiệm development trước, nên không nhận làm test độc lập mới. **10 ô nguồn cũ vẫn null, 341/351 điểm cũ giữ nguyên**: một công trình khác không cung cấp công năng/ý đồ cho7 nguồn cũ. [Báo cáo Project1](../data/exports/revit65_project1_evidence_2026-12-14/KET_QUA.html), [minh chứng](../data/exports/revit65_project1_evidence_2026-12-14/10_MINH_CHUNG_PROJECT1.json), [nhãn AI v2](../data/exports/revit65_project1_evidence_2026-12-14/NHAN_AI_PROJECT1_v2.json), [biên bản](../data/artifacts/revit65-project1-evidence-verification-20261214.json).

**Đã khép lượt trích bổ sung của Project1:** sau hai lần bộ duyệt quyền tự động hết thời gian, người dùng đã chạy lệnh trên terminal và xác nhận hoàn tất. Receipt native đạt, hai section/một3D xuất đủ, transaction rollback, các bảng dữ kiện và52 kết quả máy khớp lượt trước. Đã đối chiếu mặt ngang thật, thang20/18 bậc, và lỗ mở388289 có Rough Width915mm/Rough Height2134mm dù Width/Height builtin0; giữ điểm máy M22 và ghi ngoại lệ dữ kiện riêng, không gọi đó là lỗ mở vật lý bằng0. M30/M31/M32 có nhãn AI cập nhật, không phát sinh người chấm độc lập mới. [Receipt và căn cứ](../data/exports/revit65_project1_evidence_2026-12-14/targeted-evidence-verification.json). Dữ liệu gốc, cấu hình và56 tệp train/trainer trước được giữ; kiểm cuối có checksum. Đây là hoàn thiện gói Project1, chưa khép toàn bộ điều kiện dữ liệu chuyên môn của kế hoạch.

**Cập nhật phản hồi Qwen:** đã thêm ngữ cảnh `grounded_v2` với số đo/ngưỡng/trạng thái thực và 65 hướng xử lý riêng; UI hiển thị số lượng đọc được, yêu cầu, thiếu/vượt, phạm vi minh chứng, thao tác sửa và cách kiểm lại. D13/D14/D15 trên hồ sơ đã kiểm lần lượt là **0/2 mặt cắt đặt trên tờ, 0/1 Detail view đặt trên tờ, 0/1 bảng thống kê cửa đi**. Giữ dữ kiện native giới hạn cho mục rà soát đơn lẻ, không đưa tên/nhận xét tự do của nguồn thành chỉ thị. Validator kiểm JSON, số liệu, trạng thái và tham chiếu, cho phép diễn đạt lại; chưa chứng minh mọi câu đúng chuyên môn.

**Nghiệm thu bản sửa:** **163 kiểm thử backend**, TypeScript/Vite và UI fixture bốn vai trò/12 kích thước đạt; **3 lượt GPU thật** qua API app đạt (base D13–D15, adapter D15, tổng thể 65 bằng base). Kết quả lưu Supabase, giữ nguyên 65 dòng điểm; đăng nhập mới thấy hướng dẫn đúng trên desktop/mobile và tải lại JSON tổng thể đủ 65 trạng thái. [Minh chứng phản hồi chi tiết](../data/exports/revit65_grounded_feedback_2026-12-14/README.md), [biên bản](../data/artifacts/revit65-grounded-feedback-verification-20261214.json). Không train lại adapter: thí nghiệm 500 mẫu/prompt SFT v1 được giữ riêng; đây là kiểm tích hợp của ngữ cảnh mới, không phải benchmark chuyên môn độc lập hoặc bản cài Windows mới.

**Cập nhật luồng nguồn:** người dùng mở RVT trong Revit → tự kiểm và xuất JSON → vào app chọn chính RVT đó và JSON vừa xuất. Add-in không tự chuyển nguồn bằng SaveAs. Khi cần lưu, hộp thoại hỏi lưu vào tệp hiện tại; Hủy thì không ghi nguồn. Kiểm lại hash ngay trước khi ghi/xuất JSON, chặn nguồn đổi hoặc thay đổi chưa lưu.

Đã cài gói Add-in **79a28accad83e35e**. **91 core check + 11 kiểm tra nguồn + 90 kiểm thử Python** đạt; build Add-in và frontend đạt; UI fixture bốn vai trò đạt. Revit 2027 thật đã kiểm cả Hủy/Lưu bằng hộp thoại của production, giữ đường dẫn nguồn, xuất JSON khớp hash và 65 kết quả không đổi sau mở lại. App nhập cặp mới **HTTP 201**, tải RVT đúng byte và đăng nhập mới mở lại đạt. Lượt thử chỉ dùng tệp riêng trong workspace, giữ nguyên `D:\Project1.rvt` của người dùng và dữ liệu train/nhãn trước. [Minh chứng](../data/exports/revit65_original_source_2026-12-14/README.md), [biên bản](../data/artifacts/revit65-original-source-verification-20261214.json).


Đã hoàn tất công việc ưu tiên số 1: bật **revit65-feedback-500-20261214** trong cấu hình mã hóa của workspace, ghim đúng release **500 train / 117 validation / 12 ca hồi quy** và kiểm phản hồi thật trên GPU. Một tiêu chí ở chế độ tự động dùng adapter mới; một tiêu chí chọn đối chiếu, 2–8 tiêu chí hoặc tổng thể 65 mục dùng **Qwen gốc + RAG**. Kết quả ghi tên adapter, số mẫu checkpoint đã thấy và hash báo cáo train; lịch sử cũ không bị gắn nhầm nhãn 500 mẫu.

Đã gọi và lưu thành công **4 lượt AI thật** qua giao diện trên một hồ sơ native hiện có: một tiêu chí với adapter, một tiêu chí bằng base, hai tiêu chí bằng base và tổng thể 65 mục bằng base. Đóng phiên trình duyệt, đăng nhập mới và mở lại thấy đúng cả bốn phản hồi cùng provenance. 65 dòng điểm, nguồn, đánh giá đã lưu và lịch sử trước đó giữ nguyên. Đã tái hiện và sửa lỗi base bỏ trường JSON `requires_review:true`; validator vẫn từ chối nội dung sai và không tự điền phản hồi AI.

**Kiểm chứng:** 145/145 kiểm thử backend; build TypeScript/Vite đạt; giao diện fixture bốn vai trò trên 12 kích thước/vai trò đạt. Fixture không thay nghiệm thu native/cloud; bốn lượt thật ở trên chỉ kiểm một hồ sơ cá nhân. Adapter ARCH–STR, rubric và bộ train/validation/test giữ nguyên; 56 tệp kết quả train/source trainer trước đó khớp hash. Báo cáo train giữ `activated=false` theo thời điểm khóa; trạng thái bật hiện tại được ghi ở biên bản tích hợp riêng.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đặc tả và 65 tiêu chí đã khóa. | Duy trì đúng rubric/trọng số/hash. |
| 3–4 | Giữ 5 CAL / 20 TEST / 2 EXT, 341/351 điểm cũ; thêm Project1 development, 10 minh chứng và13 nhãn quan sát AI. | 10 điểm nguồn cũ vẫn null; thiếu tham chiếu chuyên môn độc lập. Project1 có64/65 điểm thành phần, D22 null. |
| 5–7 | Luồng RVT gốc–JSON đã kiểm native; thêm phản hồi chi tiết, 3 lượt Qwen thật, lưu/mở lại và UI bốn vai trò. | Chưa nghiệm thu lại mọi vai trò/lớp học, toàn bộ luồng trên máy sạch. |
| 8–9 | Giữ 1.404 hàng máy và giải trình 119 null; kiểm không đổi điểm/nguồn khi tạo AI. | Các null không được suy thành điểm 0 hay kết luận đã đủ dữ kiện. |
| 10–11 | Train 500 mẫu/1 epoch hoàn tất; adapter mới đã bật và chạy thật trong app. | Đây là thử nghiệm nhãn AI; điều kiện dữ liệu chuyên môn độc lập của kế hoạch gốc vẫn mở. |
| 12–13 | Có so sánh kỹ thuật 12 ca weak-test trước; thêm kiểm tích hợp ngữ cảnh phản hồi mới. | Benchmark cũ thuộc prompt v1; chưa thay benchmark đa mô hình/toàn bộ 20 TEST/MAE–F1–ICC chuyên môn độc lập. |
| 14–15 | Build giao diện đạt, có hồ sơ tích hợp và giữ bộ cài trước. | Còn dựng bộ cài mới, Windows sạch, tải lớn và nghiệm thu bàn giao cuối. |

**Minh chứng:** [kết quả tích hợp](../data/exports/revit65_adapter500_integration_2026-12-14/README.md), [biên bản](../data/artifacts/revit65-adapter500-integration-20261214.json), [kết quả app thật](../data/exports/revit65_adapter500_integration_2026-12-14/checks/live/result.json). Đây là trạng thái source chạy local, chưa phát hành bộ cài mới hoặc sửa Google Docs. Theo lịch gốc, ngày 14/12/2026 vẫn thuộc tuần 11.

## Lịch sử trước tích hợp app · 14/12/2026 — hoàn tất lượt QLoRA500 mẫu

Đã chạy thật **500/500 mẫu,1 epoch/500 optimizer updates** trên RTX3050 Laptop, CUDA NF4, LoRA rank4 ở hai lớp cuối. Chọn checkpoint bước **500** bằng117 validation; checkpoint được chọn đã thấy **500/500 mẫu**. Adapter lưu/nạp lại khớp, trọng số nền giữ nguyên; adapter chưa kích hoạt.

Validation token loss **0.05733776 → 0.00042630**. Đã so sánh Qwen gốc/adapter trên cùng **12 ca weak-test cố định** sau khi chọn/lưu adapter. Số đo này là mức phù hợp với nhãn AI và contract phản hồi, không phải độ chính xác kiến trúc hoặc nghiệm thu20 TEST của kế hoạch.31/31 kiểm thử trong môi trường AI đạt; không đổi65 tiêu chí, điểm nguồn, bộ CAL/TEST hoặc hai lượt AI thành người chấm thật.

| Tuần | Đã có bằng chứng | Còn mở |
|---|---|---|
| 1–2 | Đặc tả và 65 tiêu chí đã khóa. | Giữ nguyên rubric/trọng số/hash. |
| 3–4 | Giữ 5 CAL /20 TEST /2 EXT; 341/351 mục nguồn có điểm AI. | 10 điểm nguồn null; chưa đủ tham chiếu chuyên môn độc lập. |
| 5–7 | Giữ minh chứng luồng app/cloud trước và native đã kiểm. | Chưa nghiệm thu mọi vai trò/lớp học và toàn bộ luồng trên máy sạch. |
| 8–9 | Giữ 1.404 hàng máy; đã giải trình 119 null. | Không biến thiếu dữ liệu thành điểm 0 hoặc điểm đầy đủ. |
| 10–11 | Đã train đủ 500 mẫu, 1 epoch/500 bước; checkpoint chọn ở bước 500. | Đây là lượt thử nghiệm nhãn AI; điều kiện 500 cặp do giảng viên thật duyệt/phạm vi nhà hai tầng của kế hoạch gốc vẫn mở. |
| 12–13 | Đã so sánh kỹ thuật Qwen gốc và adapter trên cùng 12 ca weak-test; validation đủ 117 mẫu. | Chưa thay benchmark đa mô hình, toàn bộ 20 TEST hoặc MAE/F1/ICC chuyên môn độc lập. |
| 14–15 | Giữ bộ cài/release và bổ sung adapter, checkpoint, báo cáo kiểm chứng. | Còn Windows sạch, tải lớn và nghiệm thu bàn giao cuối. |


**Kết quả:** [báo cáo](../data/exports/revit65_train500_2026-12-14/KET_QUA.html), [train đầy đủ](../data/artifacts/revit65-train500-20261214.json), [số đo](../data/exports/revit65_train500_2026-12-14/summary.json), [release thử nghiệm](../data/datasets/revit65_train_release_2026-12-14/readiness.json), [kiểm chứng](../data/artifacts/revit65-train500-verification-20261214.json).

`training_ready=true` chỉ trong release mới cho thử nghiệm nhãn AI được người dùng yêu cầu; `original_plan_training_ready=false`. Bộ ứng viên cũ và validation/weak-test nguồn giữ nguyên byte; nội dung messages/evidence trong release mới không đổi. Không ghi database/R2, bật adapter trong app hoặc sửa Google Docs.



## Lịch sử trước lượt train500 ·14/12/2026 — bổ sung148 mẫu train native



Ngày 14/12/2026 thuộc **tuần 11** của lịch gốc 05/10/2026–17/01/2027. Đã chọn **148 mẫu mới**, nâng **352 lên 500 mẫu train ứng viên có nhãn AI**; validation 117 và weak-test 126 giữ nguyên byte. Mẫu mới lấy từ 10 nhóm train cũ, trên 20 trạng thái RVT luyện tập có kiểm soát; **không tăng số công trình độc lập** và không lấy nguồn CAL/TEST/EXT hoặc bản sao của chúng vào train.



Đã mở lại 20/20 trạng thái trong tiến trình Revit khác;1.300 trạng thái tiêu chí/dữ kiện không đổi. Từ 370 ca thay đổi native, loại 41 trùng còn 329; chọn 148 trên 26 mã tiêu chí,78 chưa đạt/70 đạt; còn 181 dự phòng. Tính lại 148 mẫu từ báo cáo/RVT/hash khớp hoàn toàn;743 dòng trên ba tập khớp contract;0 trùng nhóm/prompt giữa tập và 28 kiểm thử bảo vệ đạt.



**Đủ số lượng ứng viên AI, chưa khép điều kiện dữ liệu của kế hoạch gốc.** Giữ `training_ready=false`, chưa train mới/bật adapter. Nhãn AI theo ủy quyền không thay 500 cặp giảng viên thật duyệt hoặc hai người chấm độc lập. Phạm vi nhà hai tầng/phase của corpus train cũ còn cần xác nhận. Bộ 27 nguồn vẫn 341/351 điểm rà soát có số,10 null và 1.404 hàng máy/119 null; bổ sung này không thay tham chiếu nguồn.



| Tuần | Đã có bằng chứng | Còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả, 65 tiêu chí, trọng số và hash. | Giữ nguyên profile đã khóa. |

| 3–4 | Có 5 CAL / 20 TEST / 2 EXT; 341/351 mục rà soát gốc có điểm AI. | 10 điểm nguồn vẫn null; chưa có tham chiếu hai người chấm thật theo kế hoạch gốc. |

| 5–7 | Giữ luồng app đã kiểm trước; thêm 20 trạng thái train lưu/mở lại bằng Revit thật, 1.300 trạng thái tiêu chí không đổi. | Đợt này chưa chạy lại toàn bộ vai trò, lớp học, app/cloud; bố cục bài tập mới không phải nghiệm thu thiết kế. |

| 8–9 | Giữ 1.404 hàng máy; đã giải trình 119 null. Thêm kiểm tra nguồn RVT, thay đổi dữ kiện, chống trùng và rò rỉ dữ liệu. | 119 null giữ theo điều kiện của luật; không suy diễn thành điểm 0 hoặc điểm đầy đủ. |

| 10–11 | Đã bổ sung 148 mẫu, thành 500 mẫu train ứng viên có nhãn AI; 117 validation / 126 weak-test giữ nguyên. | Đủ số lượng ứng viên; chưa khép yêu cầu 500 cặp do giảng viên thật duyệt/phạm vi nhà hai tầng. Chưa train mới/bật adapter. |

| 12–13 | Có dữ liệu, căn cứ native và phép kiểm kỹ thuật để chuẩn bị so sánh. | Chưa có benchmark chuyên môn độc lập MAE/F 1/ICC hoặc so sánh mô hình mới từ bộ 500. |

| 14–15 | Giữ build/cài trước; bổ sung bộ dữ liệu, báo cáo và biên bản kiểm chứng. | Còn Windows sạch, tải lớn, nghiệm thu phát hành và bàn giao cuối. |





**Kết quả đợt này:** [báo cáo 148 mẫu](../data/exports/revit65_train_addition_2026-12-14/KET_QUA.html), [train 500](../data/datasets/revit65_train_augmented_2026-12-14/train.jsonl), [riêng 148](../data/datasets/revit65_train_augmented_2026-12-14/addition148.jsonl), [CSV minh chứng](../data/exports/revit65_train_addition_2026-12-14/148_MAU_BO_SUNG.csv), [trạng thái dữ liệu](../data/datasets/revit65_train_augmented_2026-12-14/readiness.json), [kiểm chứng](../data/artifacts/revit65-train148-verification-20261214.json).



Đã kiểm hash 27 RVT gốc và 95 tệp kết quả trước, không thay đổi. PDF native mới là minh chứng bài tập riêng tư; bố cục thô/chữ chồng không được dùng xác nhận chất lượng trình bày. Luồng app/cloud của đợt 12/12 được giữ như bằng chứng lịch sử, chưa chạy lại trong đợt bổ sung train này. Không ghi database/cloud, sửa Add-in production hoặc Google Docs.



## Lịch sử trước bổ sung148 mẫu train ·12/12/2026 — 7 bản sao native và luồng app thật



Đã tạo và mở lại **7/7 bản sao AI**: **57 Room**, 17 khối nội thất, 88 phần gối kê, 1 mái mới và **13 trang PDF native**. 455 trạng thái/điểm và các dữ kiện máy giữ nguyên sau mở lại. Một luồng nhập JSON/RVT/PDF cá nhân bằng Admin đã lưu Supabase, đồng bộ 3 tệp R2, tải về đúng hash và đăng nhập/mở lại ở trang mới.



Đã giải trình đủ **119 mục máy null**: 118 thiếu quần thể đối tượng, 1 thiếu kích thước built-in. Giữ **341/351** mục rà soát gốc có điểm và **10 null**; bản sao mới không thay ý đồ nguồn, không vào train hoặc test độc lập. Chưa có tổng /100 cho bộ bản sao, chưa train mới/bật adapter hoặc công bố độ chính xác chuyên môn.



| Tuần | Đã có bằng chứng | Còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả và bộ 65 tiêu chí; giữ nguyên trọng số và hash. | Giữ profile đã khóa. |

| 3–4 | Có 5 CAL / 20 TEST / 2 EXT; 341/351 mục rà soát có điểm AI; 10 mục nguồn có quyết định thiếu căn cứ. | 10 điểm nguồn vẫn null; phương án AI mới không thay tham chiếu gốc. |

| 5–7 | Bổ sung 7 bản sao RVT lưu/mở lại; 455 trạng thái không đổi. Một luồng import app → Supabase → R2 → tải về/mở lại đã chạy thật. | Đợt này chưa kiểm lại mọi vai trò/lớp học hoặc luồng upload RVT trực tiếp. Bố cục/công năng đề xuất chưa được nghiệm thu chuyên môn. |

| 8–9 | Rà nguyên nhân đủ 119 mục máy null: 118 thiếu quần thể đối tượng; 1 thiếu kích thước built-in. | Giữ đúng null; không biến dữ kiện thiếu thành điểm hoặc đổi luật. |

| 10–11 | Kiểm lại 352 train / 117 validation / 126 weak-test; không trùng nhóm/hash prompt giữa tập; không thêm bản sao mới. | Chưa đủ điều kiện dữ liệu 500 cặp theo kế hoạch gốc; chưa train mới hoặc bật adapter. |

| 12–13 | Có minh chứng kỹ thuật, hash, log lỗi và bản vẽ native để đối chiếu. | Chưa công bố MAE/F1/ICC chuyên môn độc lập; hai lượt AI không phải hai người chấm thật. |

| 14–15 | Giữ build/cài trước; bổ sung bộ kết quả và hướng dẫn hiện hành. | Còn kiểm Windows sạch, tải lớn, nghiệm thu phát hành và bàn giao cuối. |



**Kết quả hiện hành:** [báo cáo](../data/exports/revit65_native_followup_2026-12-12/KET_QUA.html), [PDF 13 trang](../data/exports/revit65_native_followup_2026-12-12/NATIVE_7_PHUONG_AN.pdf), [biên bản native/hash](../data/exports/revit65_native_followup_2026-12-12/native-acceptance.json), [119 nguyên nhân](../data/exports/revit65_native_followup_2026-12-12/RA_SOAT_119_HANG_MAY.csv), [kiểm dữ liệu train](../data/exports/revit65_native_followup_2026-12-12/training-gate-recheck.json).



Đợt này có chạy Revit và ghi đúng một lượt đánh giá bản sao mới vào Supabase/R2; không xóa dữ liệu, đổi schema/key, sửa nguồn gốc hoặc thay Add-in production. Bộ dữ liệu ứng viên vẫn 352 train / 117 validation / 126 weak-test, chưa đạt điều kiện nghiệm thu của kế hoạch gốc. Google Docs chưa được ghi trong phiên này.



## Lịch sử trước đợt native và kiểm app ·12/12/2026 — khóa quyết định rà soát10 mục nguồn



Đã đối chiếu lại7 RVT nguồn (hash không đổi), hồ sơ native và ảnh nguồn; khóa10 quyết định về khả năng chấm trên phiên bản dữ liệu này. **Cả10 đều không đủ căn cứ chấm điểm:6 M29,3 M31,1 M30. Không chốt thêm điểm số; vẫn341/351 mục có điểm AI và10null.** Việc khóa rà soát không có nghĩa đã bổ sung được công năng hoặc ý đồ tác giả gốc, hoặc đã hoàn tất tham chiếu chuyên môn tuần3–4.



10 ô null được ghi rõ là không dùng tính sai số điểm số; không đổi thành0,50%, điểm đầy đủ hoặc quy đổi phần điểm thành/100. Nhãn từ chối chấm có nguồn AI, không thay hai người chấm thật. Không dùng phương án AI mới của7 bản sao để chấm lại nguồn cũ. Giữ65 tiêu chí/trọng số,27 nguồn,5 CAL/20 TEST/2 EXT,341 điểm rà soát và1.404 hàng máy (119null).



| Tuần | Đã có | Còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả và65 tiêu chí; giữ mã, trọng số, hash. | Không thay profile. |

| 3–4 | Có5 CAL/20 TEST/2 EXT. Đã khóa10 quyết định rà soát nguồn:6 M29,3 M31,1 M30. | Vẫn341/351 mục có điểm AI và10null; chưa đủ điểm tham chiếu, không coi việc khóa rà soát là hoàn tất dữ liệu chấm. |

| 5–7 | Giữ kết quả luồng native/API/UI/R2/Supabase trước. Có bộ chuẩn bị7 phương án mới riêng. | Phương án mới vẫn chưa chạy Revit; chưa kiểm lại trọn luồng trong phiên chốt nguồn. |

| 8–9 | Giữ1.404 hàng máy; thêm danh sách loại10 ô khỏi so sánh điểm số. | 119 hàng máy còn chưa đánh giá. Không đổi giá trị thiếu thành0 hoặc quy đổi phần điểm thành/100. |

| 10–11 | Giữ pilot và352 train/117 validation/126 weak-test staging trước. | Không train mới/bật adapter; CAL/TEST/EXT và các bản sao phát sinh không vào train. |

| 12–13 | Có kết luận thiếu căn cứ theo từng ô và nguồn; có phạm vi so sánh kỹ thuật rõ. | Chưa đủ tham chiếu chuyên môn độc lập để công bố MAE/F1/ICC; nhãn từ chối chấm này cũng là nhãn AI. |

| 14–15 | Giữ build/cài và hồ sơ trước; bổ sung biên bản chốt nguồn local. | Còn Windows sạch, tải lớn, nghiệm thu phát hành và bàn giao cuối. |



**Biên bản chốt nguồn:** [báo cáo](../data/exports/revit65_source10_final_2026-12-12/KET_QUA.html), [bảng10 mục](../data/exports/revit65_source10_final_2026-12-12/CHOT_10_MUC_NGUON.csv), [quyết định/hash](../data/exports/revit65_source10_final_2026-12-12/source10-final-decisions.json), [phạm vi so sánh điểm](../data/exports/revit65_source10_final_2026-12-12/numeric-comparison-scope.json).



Đợt này không chạy Revit, thay RVT, ghi database/cloud, train hoặc bật adapter. Bộ7 phương án mới ở phiên trước vẫn ở trạng thái chuẩn bị, chưa áp dụng native theo lựa chọn chạy sau của người dùng. Google Docs chưa được ghi trong phiên này.



## Lịch sử trước khi khóa rà soát10 mục nguồn ·12/12/2026 — chuẩn bị10 phương án AI mới



Đang ở tuần10 theo lịch gốc05/10/2026–17/01/2027. Người dùng đã chọn **tạo phương án công năng/chi tiết mới trên bản sao**, sau đó chọn **chuẩn bị sẵn để chạy Revit sau** khi chưa thể giải phóng thêm RAM.



Đã chuẩn bị7 phương án riêng cho10 mục,57 vùng công năng,17 khối nội thất minh họa và44 vị trí gối mái–sàn. Có12 sơ đồ mặt bằng+1 chi tiết; bộ PDF13 trang là đề xuất AI trong tọa độ nguồn, chưa phải PDF native.17 khối có85 điểm mẫu đúng mặt sàn nguồn và chưa phát hiện giao trong các nhóm hình học đã kiểm. TEST-015 giữ/ghi rõ sàn bếp+0.300 thấp150mm so với Level trệt+0.450m. Công cụ Revit2027 riêng đã biên dịch; bộ chạy giữ kiểm RAM và quyền sở hữu tiến trình.



**Chưa áp dụng vào RVT, chưa chốt điểm mới:** nguồn gốc vẫn341/351 mục rà soát có điểm và10null;1.404 hàng máy giữ nguyên, gồm119 chưa đánh giá. Phương án AI mới không thay công năng/ý đồ gốc, không thay hai người chấm thật và không được chuyển từ dòng dõi CAL/TEST thành train hoặc test độc lập. Chưa chạy Revit/app/cloud/train trong đợt chuẩn bị này.



| Tuần | Đã có / bổ sung | Điều kiện còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả và65 tiêu chí, giữ mã/trọng số/hash. | Giữ profile; không đổi để hợp thức hóa mô hình. |

| 3–4 | 5 CAL /20 TEST /2 EXT;341/351 mục rà soát có điểm AI. Chuẩn bị10 phương án trên7 bản sao riêng. | 10 mục nguồn vẫnnull; phương án AI mới không thay tham chiếu gốc hoặc hai người chấm thật. |

| 5–7 | Giữ kết quả native/API/UI/R2/Supabase đã kiểm trước. Bộ áp dụng phương án mới đã biên dịch. | Chưa chạy Revit cho7 phương án; chờ chạy, mở lại và xem minh chứng native. |

| 8–9 | Giữ1.404 hàng máy; đã kiểm85 điểm đặt của17 khối nội thất đề xuất trên lưới sàn nguồn. | 119 hàng máy còn chưa đánh giá theo tiền điều kiện. Sơ đồ đề xuất chưa phải kiểm chứng chuyên môn. |

| 10–11 | Giữ pilot và352 train /117 validation /126 weak-test staging trước đây. | Không train mới/bật adapter. Bản sao phát sinh từ CAL/TEST vẫn bị loại khỏi train và test độc lập. |

| 12–13 | Giữ bộ so sánh kỹ thuật và lịch sử hai ngữ cảnh AI trước; thêm sơ đồ/căn cứ đề xuất mới. | Chưa đủ tham chiếu để công bố MAE/F1/ICC chuyên môn độc lập. Không tính đề xuất do AI tự tạo là độ chính xác. |

| 14–15 | Giữ build/cài trước. Có bộ đề xuất local, PDF và công cụ chuẩn bị chạy. | Còn kiểm Windows sạch, tải lớn, nghiệm thu và bàn giao phát hành cuối. |



**Xem phương án:** [báo cáo](../data/exports/revit65_design_variants10_2026-12-12/KET_QUA.html), [PDF13 trang](../data/exports/revit65_design_variants10_2026-12-12/PHUONG_AN_AI_10_MUC.pdf), [10 mục đã chuẩn bị](../data/exports/revit65_design_variants10_2026-12-12/10_MUC_DA_CHUAN_BI.csv), [cách chạy sau](../data/exports/revit65_design_variants10_2026-12-12/README.md).



## Lịch sử trước đợt chuẩn bị phương án AI mới ·12/12/2026 · 12/12/2026



Đang ở **tuần10 theo lịch gốc05/10/2026–17/01/2027**. Đã bổ sung hồ sơ cho **10/10 mục** còn lại bằng7 lượt đọc Revit mới trên7 nguồn. **Không chốt thêm điểm: vẫn341/351 mục có điểm và10 điểm chưa đủ dữ kiện** (6 M29,3 M31,1 M30).10 mục hiện có nhãn `insufficient_evidence`, mã lý do, ID/hash và thông tin cụ thể cần bổ sung; không phải điểm0 hoặc đủ điểm/100.



Đã mở rộng bộ thu minh chứng nghiên cứu để gồm panel/mullion vách kính, cột/dầm, Furniture Systems và ceiling. Kiểm lại population từng category; các category bị loại còn được khai báo. Có12 ảnh mặt cắt ngang,1 mặt cắt mái–sàn và phép dò31 cửa. Nhãn/công năng không được sáng tác thêm vào nguồn. Bộ13 PDF/218 trang của phiên trước vẫn được giữ nguyên,13 D27 vẫn chỉ áp dụng bộ bổ sung mới.



Giữ341 điểm cũ,1.404 hàng máy gồm119 null,27 RVT,65 tiêu chí/trọng số,5 CAL/20 TEST/2 EXT; không đổi cờ TEST-003 hoặc giới hạn TEST-020.10 ca kỳ vọng Qwen từ chối chấm được xuất riêng cho đánh giá, không vào train và chưa phải benchmark đã chạy hay tham chiếu hai người thật.



| Tuần | Đã có minh chứng | Điều kiện còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả và65 tiêu chí. | Giữ nguyên profile/trọng số/hash. |

| 3–4 | 341/351 mục có điểm;10 mục còn lại đã có hồ sơ và nhãn không đủ dữ kiện. | 10 điểm thành phần vẫn null; chưa đáp ứng tham chiếu chuyên môn người thật theo tài liệu gốc. |

| 5–7 | Giữ kết quả luồng trước; thêm7 lượt native chỉ đọc trên7 nguồn. | Phiên này không kiểm lại app/cloud; TEST-003 còn cờ ngoại lệ import/phase. |

| 8–9 | Bổ sung vách kính/mullion/cột/dầm/Furniture Systems vào bộ đọc minh chứng nghiên cứu. Giữ1.404 hàng máy. | 119 hàng máy còn chưa đánh giá; chưa sửa app production hoặc tuyên bố độ chính xác chuyên môn. |

| 10–11 | Có10 ca đánh giá khả năng từ chối chấm khi thiếu dữ kiện; giữ pilot cũ. | Không đưa CAL/TEST/EXT vào train; chưa train mới/bật adapter hoặc đủ500 cặp duyệt theo tài liệu gốc. |

| 12–13 | Có căn cứ, mã lý do và đầu vào cần bổ sung cho từng ca. | Chưa đủ benchmark MAE/F1/ICC chuyên môn độc lập. |

| 14–15 | Có bản build trước và bộ hồ sơ mới có checksum. | Còn Windows sạch, tải và nghiệm thu bàn giao cuối. |



**Hồ sơ hiện hành:** [10 hồ sơ và minh chứng mới](../data/exports/revit65_remaining10_evidence_2026-12-12/KET_QUA.html), [bảng10 mục/RVT](../data/exports/revit65_remaining10_evidence_2026-12-12/10_MUC_VA_CAN_CU.csv), [đầu vào cụ thể cần bổ sung](../data/exports/revit65_remaining10_evidence_2026-12-12/BO_SUNG_DU_KIEN_10_MUC.json), [nhãn có lịch sử](../data/exports/revit65_remaining10_evidence_2026-12-12/delegated-criterion-labels.json), [biên bản kiểm chứng](../data/artifacts/revit65-remaining10-evidence-verification-20261212.json).



**Phạm vi:** kiểm chứng dữ liệu local và bộ đọc minh chứng riêng; không thay app/Add-in production, nhập database/cloud, train/bật adapter hoặc sửa Google Docs. Việc hoàn tất hồ sơ của10 ca không đồng nghĩa đã có đủ thông tin để cho10 điểm số. Khổ giấy lịch sử, tham chiếu người thật và các điều kiện đào tạo/đánh giá của tài liệu gốc vẫn được giữ đúng.





## Lịch sử đợt bổ sung25 mục ·12/12/2026



Đang ở **tuần10 theo lịch gốc05/10/2026–17/01/2027**. Đã rà đủ **25/25 mục**, chốt thêm **15 mục**, đạt **341/351 mục rà soát có điểm**, còn **10 mục thiếu căn cứ**.13 D27 chỉ áp dụng **bộ PDF bổ sung mới** có khổ/tỷ lệ và hash, không xác nhận bản nộp lịch sử. Hai mục TEST-003/M29=0,75/1,5 và M31=1/2 được khép nhờ khôi phục CAD gốc và khớp native3D giữ nguyên tọa độ.



Có30 capture hoàn tất trên17 nguồn.219 view gốc xuất PDF,19 trang vượt A0 có bản đầy đủ qua Sheet tạm rollback;218 trang được chọn trong13 bộ bổ sung. View tổng mặt bằng TEST-009/31394 cần khổ khoảng17,5m được khai báo ngoài bộ này, bản A0 overview cắt được giữ. Không thay View.Scale, chữ/kích thước/vật thể hoặc lưu Sheet mới vào RVT. Tiêu đề viewport mới không phải minh chứng kỹ năng người học.



Bảo toàn326 điểm cũ,1.404 hàng máy gồm119 null,27 RVT,65 tiêu chí/trọng số,5 CAL/20 TEST/2 EXT. Còn6 M29,3 M31,1 M30: chưa đủ định danh phòng hoặc ý đồ nút cấu tạo. Không đặt chức năng phòng mới để ép chấm, không lấy khoảng cách BBox làm lỗi. Cờ TEST-003 và giới hạn TEST-020 giữ nguyên.13 điểm D27 có ngữ cảnh bộ đầu vào mới, không được gộp thành độ chính xác TEST đã khóa trước.



| Tuần | Đã có minh chứng | Điều kiện còn mở |

|---|---|---|

| 1–2 | Đã chốt đặc tả,65 tiêu chí và trọng số. | Giữ profile/hash và đề đã khóa. |

| 3–4 | 5 CAL/20 TEST/2 EXT;341/351 mục rà soát có điểm trong phiên bản bổ sung. | Còn10 mục:6 M29,3 M31,1 M30.13 D27 chấm bộ PDF mới; chưa xác nhận bản nộp lịch sử hoặc tham chiếu người thật. |

| 5–7 | Giữ kết quả native/API/UI/R2/Supabase đã kiểm trước; thêm30 capture hợp lệ trên17 nguồn. | Phiên này làm bằng chứng local; không chạy lại trọn app/cloud. Cờ import/phase TEST-003 còn giữ. |

| 8–9 | Bảo toàn1.404 hàng máy,326 điểm rà soát cũ; thêm đối chiếu CAD–3D và PDF nguyên tỷ lệ. | 119 hàng máy vẫn chưa đánh giá đúng tiền điều kiện; không suy kiểm logic thành độ chính xác chuyên môn. |

| 10–11 | Giữ pilot và352 train/117 validation/126 weak-test staging trước đây. | Không train mới/bật adapter. CAL/TEST/EXT không vào train; chưa đủ500 cặp người dạy thật duyệt theo tài liệu gốc. |

| 12–13 | Có hồ sơ đối chiếu/căn cứ mới; giữ80 kết quả/20 ca kỹ thuật và lịch sử hai lượtAI113 mục. | Chưa đủ tham chiếu để công bố MAE/F1/ICC chuyên môn độc lập; bản PDF bổ sung không phải benchmark TEST đã khóa trước. |

| 14–15 | Giữ bản build/cài trước; thêm bộ PDF,CSV,JSON và báo cáo có checksum. | Còn kiểm Windows sạch, tải và nghiệm thu phát hành cuối. |



**Hồ sơ hiện hành:** [báo cáo25 mục và13 bộ PDF](../data/exports/revit65_remaining25_evidence_2026-12-12/KET_QUA.html), [nhãn341/351 và lịch sử](../data/exports/revit65_remaining25_evidence_2026-12-12/delegated-criterion-labels.json), [10 mục còn thiếu kèm RVT](../data/exports/revit65_remaining25_evidence_2026-12-12/remaining-evidence.csv), [manifest PDF](../data/exports/revit65_remaining25_evidence_2026-12-12/private/drawings/manifest.json), [biên bản kiểm chứng](../data/artifacts/revit65-remaining25-evidence-verification-20261212.json).



**Phạm vi:** bổ sung bằng chứng local; không sửa Add-in/app production, nhập database/cloud, train hoặc bật adapter.26 JSON2.1 trước đó được kiểm lại contract; chưa xuất/nhập JSON mới mất ngữ cảnh PDF. Nhãn AI vẫn ghi nguồn AI, chưa phải hai người chấm thật hoặc500 cặp người dạy thật duyệt theo kế hoạch gốc. Lịch sử bên dưới được giữ nguyên; Google Docs chưa ghi trong phiên này.





## Lịch sử trước đợt bổ sung25 mục ·12/12/2026



Đang ở **tuần 10 theo lịch gốc 05/10/2026–17/01/2027**. Đã rà đủ **28/28 mục** còn mở trong bản11/12, bằng34 phiên đọc Revit2027 trên18 nguồn canonical. Chốt thêm **3 mục**, nâng từ323 lên **326/351 mục rà soát có điểm AI**, còn **25 mục thiếu căn cứ**. Không thay65 tiêu chí/trọng số, không ghi đè323 điểm cũ hoặc1.404 hàng máy.



Ba mục vừa chốt: **TEST-010/M31 = 0/2** (các cửa/phân khu phòng ngủ–WC trong CAD phẳng không có bố trí3D tương ứng, đã kiểm toàn bộ Wall và cả Family Walls); **TEST-010/M33 = 0,75/1,5** (Floor sân mái lộ thiên dùng Function=Interior, cấu tạo/giải trình còn thiếu cục bộ); **EXT-004/M32 = 1/2** (thang legacy nối đúng tầng nhưng mép hở chưa có phần chắn tương ứng). Có2 nguồn đủ65 thành phần để cộng tổng nghiên cứu: TEST-014 =69,75/100 và EXT-004 =70,75/100; EXT vẫn nằm ngoài20 TEST.



Người dùng xác nhận **chưa có PDF bản vẽ/thuyết minh công năng ngoài RVT**.25 mục còn lại gồm **13 D27,7 M29,4 M31 và1 M30**. Đã kiểm cấu hình in lưu và chữ/tag/kích thước thật; cấu hình rời hoặc FitToPage không chứng minh khổ nộp. Chữ ở legend/bản tham chiếu không tự ánh xạ thành công năng của phòng. Không tạo mới Sheet, chức năng phòng hoặc chi tiết cấu tạo để lấp chỗ trống; giữnull khi chưa có căn cứ.



| Tuần | Đã có minh chứng | Điều kiện còn mở |

|---|---|---|

| 1–2 | Đặc tả và65 tiêu chí đã chốt; giữ trọng số, hash và đề bài. | Giữ nguyên profile. |

| 3–4 | 5 CAL/20 TEST,2 EXT; 326/351 mục rà soát có điểmAI. Đợt này rà28, chốt thêm3. | 25 mục còn thiếu căn cứ; TEST-003 còn ngoại lệ phase, TEST-020 còn giới hạn tương đương sau nâng cấp. NhãnAI chưa thay tham chiếu hai người thật theo kế hoạch gốc. |

| 5–7 | Giữ các lượt native/API/UI/R2/Supabase đã kiểm trước. Có26 JSON2.1 mới qua contract, giữ RVT và52 hàng máy. | Đợt này kiểm local và JSON; chưa nhập app/database hoặc chạy lại trọn luồng cloud/UI. |

| 8–9 | Giữ1.404 hàng máy và323 mục rà soát đã có điểm; khôi phục đọc thang legacy, chữ/tag, cấu hình in và hình học chi tiết. | 119 hàng máy chưa đánh giá theo đúng tiền điều kiện. Hai nguồn đủ65 thành phần (1 TEST và1 EXT) để cộng tổng nghiên cứu. Kiểm logic không phải độ chính xác chuyên môn độc lập. |

| 10–11 | Giữ80 kết quả/20 ca so sánh kỹ thuật trước đây; ứng viên352 train/117 validation/126 test chưa thay đổi. | 0/500 cặp người dạy thật duyệt theo tài liệu gốc. CAL/TEST không vào train; chưa train mới hoặc bật adapter. |

| 12–13 | Giữ các phép đo JSON/citation/latency và hai lượtAI113 mục trước. Có hồ sơ đối chiếu nguồn mới. | Chưa đủ tham chiếu để công bố MAE/F1/ICC chuyên môn trên20 TEST. Đợt này không tạo thêm hai người chấm độc lập. |

| 14–15 | Giữ các bản build/cài Add-in trước; thêm báo cáo và trình xem lưới native offline. | Còn Windows sạch, kiểm tải và nghiệm thu phát hành cuối. |



**Kết quả hiện hành:** [báo cáo28 mục và tiến độ](../data/exports/revit65_remaining28_evidence_2026-12-12/KET_QUA.html), [nhãn/căn cứ326 mục có điểm](../data/exports/revit65_remaining28_evidence_2026-12-12/delegated-criterion-labels.json), [25 mục thiếu kèm tên tệp gốc](../data/exports/revit65_remaining28_evidence_2026-12-12/remaining-evidence.csv), [trình xem native offline](../data/exports/revit65_remaining28_evidence_2026-12-12/private/native-viewer/index.html), [26 JSON/RVT qua contract](../data/exports/revit65_remaining28_evidence_2026-12-12/private/imports/manifest.json), [biên bản kiểm chứng](../data/artifacts/revit65-remaining28-evidence-verification-20261212.json).



**Phạm vi phiên này:** bằng chứng local và bộ đọc nghiên cứu, không phải nghiệm thu app/cloud mới; không nhập database, train, bật adapter hoặc thay Add-in production. Hai lượtAI113 mục trước vẫn giữ nguyên trong lịch sử; hỗ trợ phục hồi dữ liệu không được gọi là hai người chấm hoặc hai lượt độc lập mới. Nhãn CAL/TEST không được đưa vào train. Kế hoạch gốc trên Google Docs chưa bị sửa trong phiên này; thông tin đối chiếu gần nhất ở bản10/12 bên dưới.



**Bước tiếp theo:** bổ sung bản xuất/cấu hình giấy gắn nguồn cho13 D27; bổ sung chú dẫn công năng gắn đúng phòng cho7 M29/4 M31; làm rõ chi tiết Roof298080/Floor315819 cho1 M30. Khép phase TEST-003 và giới hạn nâng cấp TEST-020 theo protocol; tiếp tục nguồn train ngoài CAL/TEST và kiểm chứng chuyên môn theo điều kiện của tài liệu gốc. Không suy việc đã rà28 mục thành đã đủ tham chiếu độ chính xác hoặc đủ điều kiệntrain.



Các phần dưới đây là lịch sử tại ngày xuất; không thay số liệu hiện hành.



## Lịch sử đối chiếu kế hoạch 15 tuần · 11/12/2026



Đang là **tuần 10 theo lịch gốc 05/10/2026–17/01/2027**. Đợt này khép một lượt bổ sung minh chứng và hai ngữ cảnh AI riêng cho đủ **113/113 mục** còn mở; chốt được **85 mục mới**, nâng tổng mục rà soát có điểm từ238 lên **323/351**, còn **28 mục thiếu căn cứ**. Đây là nhãn AI theo ủy quyền và đối chiếu nguồn, không phải hai giảng viên thật hoặc độ chính xác chuyên môn độc lập.



Giữ nguyên nội dung [kế hoạch chính thức](https://docs.google.com/document/d/1GvzOaovdgZv5henrB8qdS7eMe9jmrS7M/edit): lần đối chiếu metadata gần nhất ngày10/12 ghi SHA-256 `c42a0fe5fc2630cd924d418187d93517b723ce682cd182fa6dc00109f9bc6bcc`. Phiên11/12 chỉ cập nhật bảng local này, chưa ghi kế hoạch trên Google Drive. Yêu cầu hai người chấm thật và500 cặp được người dạy duyệt vẫn là điều kiện của tài liệu gốc; không đổi tên haiAI thành hai con người để đánh dấu đạt.



| Tuần | Công việc đã có minh chứng | Điều kiện còn mở |

|---|---|---|

| 1–2 | Đặc tả/rubric65 cố định,31 bản vẽ/60 và34 mô hình/40; giữ trọng số/hash và đề bài. | Không đổi profile để hợp thức hóa dữ liệu hiện có. |

| 3–4 | Giữ5CAL/20TEST và2EXT riêng. Thêm27 capture nguồn và8 lượt đọc chi tiết có xác minh,1.113 ảnh; haiAI riêng rà đủ113 mục. **323/351** mục có điểmAI, có căn cứ và lịch sử. | **28** mục thiếu căn cứ; chưa có hai người chấm thật. TEST-003 còn ngoại lệ phase; TEST-020 chưa chứng minh tương đương trọn bản2018 sau nâng cấp. Raw vẫn private, chưa ẩn danh hoàn toàn. |

| 5–7 | Giữ các lượt native/API/UI/R2/Supabase đã kiểm trước. **26 JSON2.1 mới** qua contract, đúng RVT/hash và52 hàng máy; TEST-003 không nhập. | Đợt này không nhậpDB hoặc chạy lại app/cloud; tạo JSON không được gọi là nghiệm thu app mới. |

| 8–9 | Giữ **1.404 hàng máy** và238 mục có điểm trước đợt này nguyên trạng. Bộ công cụ mới đạt **34 test +17 subtest**. Có **1 nguồn đủ65 thành phần** để cộng tổng nghiên cứu. | 119 hàng máy vẫn chưa đánh giá đúng tiền điều kiện; không quy đổi tổng phần thành tổng/100. Kiểm logic chưa chứng minh độ chính xác chuyên môn. |

| 10–11 | Giữ80 kết quả/20ca khóa, gồm60 lượtQwen thật của lần10/12; ứng viên352train/117validation/126test giữ nguyên, CAL/TEST không vào train. | **0/500** cặp được người dạy thật duyệt theo kế hoạch; chưa train mới hoặc bật adapter. Không biến323 nhãnAI của CAL/TEST thành cặp train hợp lệ. |

| 12–13 | HaiAI cùng chấm được84ô, trùng78 và khác6;8ô một bên thiếu,21ô cùng thiếu. Có phép đoJSON/citation/latency kỹ thuật trước đó. | Đồng thuận78/84 chỉ mô tả hai ngữ cảnhAI, không phải độ chính xác/ICC người chấm. Chưa đủ tham chiếu để công bốMAE/F1/ICC chuyên môn trên20TEST. |

| 14–15 | Giữ các bản build/cài Add-in đã kiểm trước; có báo cáo local đọc được và hồ sơ kiểm tra nguồn mới. | Còn Windows sạch, tải lớn, trọn luồng phát hành và bàn giao cuối. |



**Mở kết quả hiện hành:** [báo cáo113 mục và bảng tiến độ](../data/exports/revit65_dual_ai_evidence_review_2026-12-11/KET_QUA.html), [nhãn/căn cứ323 mục có điểm](../data/exports/revit65_dual_ai_evidence_review_2026-12-11/delegated-criterion-labels.json), [28 mục còn thiếu](../data/exports/revit65_dual_ai_evidence_review_2026-12-11/remaining-evidence.csv), [hai lượtAI và thống kê](../data/exports/revit65_dual_ai_evidence_review_2026-12-11/two-ai-comparison.json), [26 JSON/RVT khớp nguồn](../data/exports/revit65_dual_ai_evidence_review_2026-12-11/private/imports/manifest.json). So sánhQwen và điều kiệntrain của lần10/12 vẫn được giữ nguyên, không chạy lại trong đợt này.



**Phần thiếu28 mục:**13D27 cần bản xuất đúng khổ,7M29 chưa xác nhận đủ công năng/phạm vi,5M31 thiếu quan hệ sử dụng cửa/phòng,1M30 và1M33 củaTEST-010 cần giải trình hai bản trên,1M32 củaEXT-004 cần ánh xạ phần chắn/lan can thanglegacy. Điểm0 chỉ được dùng khi có lỗi/vắng nội dung được quan sát đủ, không dùng cho thiếu căn cứ. TEST-011/D27 đã có hai Sheet/PDF gốc đúng khổ khoảng840×594mm nên được chốt mà không yêu cầu tìmPDF ngoài nguồn.



**Hai lượt chấm và đối chiếu:**AI_A có86 ô có điểm/27null,AI_B có90/23null, giữ hai file khóa nguyên bytes và không xem đáp án nhau. Sau đó người đối chiếuAI đọc đủ113 cặp nhận xét, kiểm tiêu chí/căn cứ và mở trực tiếp nhóm ảnh bất đồng; xử lý14 khác biệt và sửa thêm1 ô haiAI cùng đề xuất100% nhưng không đúng yêu cầu categorynative. Không bình quân hoặc bỏ phần chưa biết. Phạm vi root trực tiếp xem ảnh được ghi riêng, không tuyên bố root tự xem mọi1.113 ảnh.



**Bảo toàn và giới hạn:** giữ27 RVT gốc, nguồncanonical,5CAL/20TEST/2EXT,65 tiêu chí,238 nhãn cũ và1.404 hàng máy. EXT-005 có17 cờ truy cập tham chiếu kích thước đổi false→true; capture này chỉ được dùng cho hình họcM30, không nhận là chú thíchcanonical tương đương. ChênhZ của viewport ở hai nguồn được ghi rõ. EXT-004 đã giải quyết nghi vấn20/21bậc bằng mặt hình học: bậc+3400 tới sàn+3570 là170mm; phần lan can chưa rõ vẫn null. Không sửa model để tạo điểm hoặc gọi ảnhdiagnostic là bản vẽ người học nộp.



**Việc tiếp theo:** cung cấp đúng hồ sơ/giải trình theo28dòng còn thiếu; khép phạm vi/phase và kiểm chứng chuyên môn theo protocol; hoàn thiện nguồn train ngoài CAL/TEST cùng điều kiện chấp nhận nhãn; sau đó mới quyết định train mới và so mô hình trên tập độc lập. Bộ595 dòng ứng viên cũ không có nghĩa có595mẫu train đã duyệt. Các phần phía dưới là lịch sử tại ngày xuất, không thay số liệu hiện hành.



## Lịch sử đối chiếu kế hoạch 15 tuần · 10/12/2026



Hiện là **tuần 10 theo lịch gốc 05/10/2026–17/01/2027**, nhưng các điều kiện dữ liệu/chuyên môn của tuần 3–4 chưa khép. Đã kiểm lại metadata [kế hoạch chính thức](https://docs.google.com/document/d/1GvzOaovdgZv5henrB8qdS7eMe9jmrS7M/edit) ngày 10/12: file Office vẫn đúng SHA-256 `c42a0fe5fc2630cd924d418187d93517b723ce682cd182fa6dc00109f9bc6bcc`. Giữ nguyên yêu cầu hai giảng viên thật chấm độc lập và tối thiểu 500 cặp phản hồi được giảng viên duyệt trước QLoRA; không coi AI theo ủy quyền là hai con người.



| Tuần | Công việc đã có minh chứng | Điều kiện còn thiếu |

|---|---|---|

| 1–2 | Giữ đặc tả và đủ 65 tiêu chí, trọng số/hash; 31 bản vẽ/60 và 34 mô hình/40. | Không đổi profile để hợp thức hóa dữ liệu hiện có. |

| 3–4 | Giữ 5 CAL/20 TEST và hai EXT riêng. Bổ sung 17 capture native, 174 ảnh nguyên trạng/chẩn đoán đã xác minh. Rà tiếp 129 ô: chốt thêm **16**, tổng **238/351** mục có điểm AI; có danh sách từng ô và căn cứ. | **113** ô còn thiếu căn cứ; chưa có hai người chấm thật; TEST-003 nhiều phase, TEST-020 còn cảnh báo nâng phiên bản chưa chứng minh tương đương bản gốc. Chưa có tổng /100 đủ 65 thành phần. |

| 5–7 | Giữ các lượt native/API/UI/R2/Supabase đã nghiệm thu trước. 26 JSON 2.1 mới qua contract, nối đúng RVT/hash và giữ 52 hàng máy. | Đợt này chưa nhập dữ liệu mới vào app/database hoặc chạy lại trọn luồng cloud/UI; không gọi việc tạo JSON là nghiệm thu app mới. |

| 8–9 | Giữ đối chiếu kỹ thuật 1.404/1.404 ô máy, gồm 119 chưa đánh giá đúng tiền điều kiện. 90 test nghiên cứu cùng 19 test công cụ minh chứng/so sánh/loại trùng qua. | Đây là kiểm chứng logic, chưa phải độ chính xác chuyên môn độc lập. |

| 10–11 | Hoàn tất phép so sánh kỹ thuật **80 kết quả trên 20 ca đã khóa**, gồm 60 lượt sinh Qwen thật: rule, Qwen gốc+dữ kiện, Qwen+rubric, adapter pilot cũ+rubric. Làm sạch ứng viên thành **352 train/117 validation/126 test**; không đổi nhóm công trình hoặc bộ CAL/TEST. | **0/500** cặp được người dạy thật duyệt; phạm vi nhà hai tầng của 18 nguồn pilot chưa được xác nhận đủ. Bộ ứng viên mới có training_ready=false, trainer từ chối. Chưa train mới hoặc thay adapter app trong đợt này. |

| 12–13 | Có báo cáo JSON/schema/citation/tuân thủ phát biểu cấp sẵn/latency/tài nguyên, đủ đầu ra và lỗi từng ca; phiếu độc lập 1.625 hàng/người vẫn sẵn. | Phép đo mới chỉ một tiêu chí/nguồn, không phải 65×20; chưa có MAE/F1/ICC chuyên môn hoặc benchmark đủ toàn bộ yêu cầu. |

| 14–15 | Giữ bản build/cài Add-in đã kiểm trước. | Còn Windows sạch, tải lớn, trọn luồng phát hành và bàn giao cuối. |



**Mở kết quả hiện hành:** [báo cáo minh chứng và so sánh Qwen](../data/exports/revit65_reference_and_comparison_2026-12-10/KET_QUA.html), [113 ô còn thiếu](../data/exports/revit65_reference_and_comparison_2026-12-10/remaining-evidence-113.csv), [căn cứ/nhãn AI](../data/exports/revit65_reference_and_comparison_2026-12-10/delegated-criterion-labels.json), [điều kiện train/tham chiếu](../data/exports/revit65_reference_and_comparison_2026-12-10/original-plan-gates.json), [so sánh đủ 80 kết quả](../data/exports/revit65_reference_and_comparison_2026-12-10/model-comparison.json).



Đã giữ nguyên 222 hàng rà soát có điểm trước đợt này, 1.945 tệp hồ sơ lịch sử, 27 RVT gốc, README, rubric và bộ khóa. TEST-020 đã xuất thành công khi tách riêng tiến trình sau lần batch chạm dự phòng RAM; ngưỡng bảo vệ không đổi. TEST-009/D28 được rút về null trong hậu kiểm, nên bản chốt là 16 mục mới; bản nháp chưa niêm phong trước đó không dùng cho thống kê hiện hành. Raw RVT/ảnh/PDF vẫn private, chưa phải dữ liệu được ẩn danh hoàn toàn.



Việc tiếp theo theo đúng điều kiện kế hoạch: bổ sung căn cứ của 113 ô; có hai lượt chấm thật độc lập để lập tham chiếu; rà phạm vi/quyền sử dụng và duyệt ít nhất 500 cặp train độc nhất ngoài CAL/TEST; sau đó mới train mới, so validation và đánh giá TEST theo protocol khóa. Bản ứng viên 595 dòng không có nghĩa có 595 mẫu train hoặc 500 cặp đã duyệt. Lượt so sánh 06/12 dở dang 56/80 được giữ riêng; thống kê hiện hành lấy lần chạy đủ 10/12 với cùng ca/prompt đã khóa, không tune từ TEST.



Cập nhật tiến độ lần này ở file local duy nhất này; chỉ đọc metadata Google Drive, chưa ghi lại file kế hoạch trên Drive. Các mục phía dưới là lịch sử theo ngày, không thay số liệu hiện hành phía trên.



## Lịch sử đối chiếu kế hoạch 15 tuần · 05/12/2026



Đối chiếu [kế hoạch chính thức](https://docs.google.com/document/d/1GvzOaovdgZv5henrB8qdS7eMe9jmrS7M/edit). Hiện ở tuần 9 theo lịch gốc 05/10/2026–17/01/2027. Đã khép kiểm chứng logic engine và các luồng kỹ thuật cốt lõi; phần dữ liệu/chuyên môn chưa đủ điều kiện đóng toàn bộ. Không quy đổi số test hoặc số tệp thành phần trăm hoàn thành đồ án.



- [x] Giữ nguyên bộ 65 tiêu chí và trọng số/hash; 31 bản vẽ/60 điểm, 34 mô hình/40 điểm.

- [x] Khóa 5 CAL + 20 TEST; tiếp nhận thêm EXT-004/005 để nghiệm thu, không tự thay tập hoặc đưa TEST vào train.

- [x] Đọc hai nguồn mới bằng Revit 2027 thật trên bản sao, giữ gốc 2023/2019; xuất đủ 70 trang PDF và 147 ảnh native.

- [x] Có audit primitive source-bound cho 27 nguồn; 26 phase đơn, TEST-003 nhiều phase/phá dỡ được ghi ngoại lệ.

- [x] Đối chiếu riêng 1.404/1.404 ô máy, gồm 119 trạng thái chưa đánh giá đúng tiền điều kiện. Đây không phải độ chính xác chuyên môn độc lập.

- [x] Rà soát bổ sung đủ 203 mục tồn đọng: chấm thêm 74, nâng tổng nhãn rà soát AI lên 222/351; 129 mục còn thiếu căn cứ giữ null và có hướng bổ sung cụ thể. Giữ nguyên 148 nhãn có điểm trước đây, rubric và điểm máy.

- [x] Có CSV giảm định danh 1.755 dòng, JSON/căn cứ private và 26 JSON 2.1 AI ủy quyền đã qua contract, kèm đường dẫn RVT khớp hash; TEST-003 vẫn là ngoại lệ phase không nhập. Không thay JSON native gốc hoặc tự công bố điểm lớp.

- [x] Bổ sung 7 lượt capture Revit 2027 đã kiểm cùng hình học/52 kết quả máy; thêm 6 ảnh Legend nguyên trạng và 12 ảnh chẩn đoán thang/nút, các view chẩn đoán đã rollback. Lưu riêng SHA nguồn SaveAs từng ảnh; không coi ảnh chẩn đoán là bản vẽ người học đã nộp.

- [x] Đạt gate native CAL7 liên tục ngày 03/12; lượt app mới nhập native EXT-004, Supabase/R2, khôi phục đúng hash, nộp/chấm/công bố, sinh viên đăng nhập UI và phân quyền đều qua.

- [x] 206 test Python, 91 core checks, build frontend/native và UI fixture 141 request qua; đã sửa ba trường hợp biên sau review.

- [x] Build/cài Add-in 45d7bd0892536aa1, kiểm hash payload và giữ manifest Add-in khác; dọn đúng dữ liệu thử, bảo toàn dữ liệu thật trước–sau.

- [ ] Chốt đủ minh chứng các mục còn mở và phạm vi/template mọi nguồn. Hai EXT còn M32 thang legacy của 4.rvt và M30 tiếp giáp của 5.rvt; TEST-020 chưa chứng minh tương đương trọn nguồn 2018 khi nâng cấp.

- [ ] Đáp ứng nguyên văn điều kiện tham chiếu hai người chấm thực độc lập của kế hoạch. AI được ủy quyền đã làm việc, nhưng hiện 0 người chấm thật và chưa có ICC/độ chính xác độc lập.

- [ ] Kiểm bản cài trên Windows sạch và trọn luồng app sau cập nhật ở giai đoạn bàn giao. Lượt đầu 05/12 bị chặn trước Revit do RAM; đợt bổ sung đã capture được 7 nguồn nhưng lượt TEST-020 vẫn dừng bởi dự phòng RAM và dùng ảnh native lịch sử. Không hạ guard hoặc gọi import JSON là native mới.



| Tuần | Hạng mục theo kế hoạch chính thức | Trạng thái hiện tại |

|---|---|---|

| 1–2 | Đặc tả và rubric | Đã chốt kỹ thuật trước đợt này; giữ nguyên 65 tiêu chí, 31/60 và 34/40. |

| 3–4 | Dữ liệu và nhãn | 5 CAL + 20 TEST khóa, thêm 2 nguồn kiểm tra riêng; 1.755 hàng giảm định danh. Đã rà đủ 203 mục cũ, chấm thêm 74: hiện 222/351 mục có điểm AI, 129 còn cần căn cứ cụ thể. Chưa khép tham chiếu hai người chấm thực độc lập và xác nhận trọn phạm vi mọi nguồn. |

| 5–7 | App, Add-in và luồng bài nộp | Giữ gate CAL7 native thật ngày 03/12 và lượt nhập native EXT-004/Supabase/R2/khôi phục/nộp/chấm/công bố/UI trước đó. Đợt bổ sung có 7 capture mới bằng Revit và 26 JSON qua contract; chưa nhập các JSON mới vào cơ sở dữ liệu hoặc chạy lại toàn luồng app. |

| 8–9 | Engine và truy vết | Khép đối chiếu logic kỹ thuật: 1.404/1.404 ô máy khớp phép tính riêng trên 27 nguồn, gồm 119 trạng thái chưa đánh giá đúng tiền điều kiện. 206 test Python, 91 core checks qua, build qua; UI fixture 141 request/0 lỗi. Chưa là độ chính xác chuyên môn độc lập hoặc đủ tổng /100 trên dữ liệu hiện hành. |

| 10–11 | Qwen/RAG và train có điều kiện | Giữ triển khai/pilot trước; đợt này không train, không bật adapter, không đưa CAL/TEST khóa vào train. |

| 12–13 | Đánh giá độc lập | Còn bộ tham chiếu đủ căn cứ và benchmark MAE/F1/ICC trên TEST; không tính ICC từ các vòng cùng AI. |

| 14–15 | Đóng gói và bàn giao cuối | Đã build/cài Add-in mới và kiểm hash; chưa thử Windows sạch hoặc mở UI Revit mới sau cập nhật. Đây là đợt nghiệm thu source và dữ liệu, chưa phát hành cuối. |



**Minh chứng bổ sung hiện hành:** [báo cáo đủ 203 mục và phần còn thiếu](../data/exports/revit65_week3_4_evidence_supplement_2026-12-05/BO_SUNG_MINH_CHUNG.html), [nhãn/căn cứ AI phiên bản mới](../data/exports/revit65_week3_4_evidence_supplement_2026-12-05/delegated-criterion-labels.json), [26 JSON nhập app và RVT khớp hash](../data/exports/revit65_week3_4_evidence_supplement_2026-12-05/private/imports/manifest.json). Chưa có công trình đủ 65 điểm thành phần để cộng tổng /100. EXT-004/M32 không bị trừ điểm chỉ vì chênh số bậc: cấu hình End with Riser=No có thể dùng mặt sàn làm bước cuối; còn cần chi tiết/lan can/chiếu nghỉ để chốt. EXT-005/M30 đã có 9 ảnh nút và tham số instance/type nhưng chưa rõ ý đồ lớp hoàn thiện/tiếp giáp, nên vẫn null.



**Hồ sơ nghiệm thu trước đợt bổ sung:** [báo cáo liên kết nguồn](../data/exports/revit65_week3_9_acceptance_2026-12-04/KET_QUA.html), [biên bản Word](../data/exports/revit65_week3_9_acceptance_2026-12-04/BIEN_BAN_NGHIEM_THU_TUAN_3_9.docx), [PDF từ HTML](../data/exports/revit65_week3_9_acceptance_2026-12-04/BIEN_BAN_NGHIEM_THU_TUAN_3_9.pdf), [đối chiếu máy](../data/exports/revit65_week3_9_acceptance_2026-12-04/automatic-native-comparison-final.json). Các hồ sơ này giữ nguyên số liệu tại thời điểm xuất, không ghi đè thành số liệu mới. Raw RVT/PDF/ảnh còn PII trong vùng private; không công bố là đã ẩn danh hoàn toàn. Không train/bật adapter/đổi tập khóa. Tiến độ đợt bổ sung cập nhật tại file local này, chưa đồng bộ lại tài liệu Google Drive.



## Khép ưu tiên dữ liệu và luồng native · lượt bổ sung 03/12/2026



Mở [phiếu người chấm 1](../data/exports/revit65_priority_2026-12-03/private-reference-kit-v2/rater-1/index.html) và [phiếu người chấm 2](../data/exports/revit65_priority_2026-12-03/private-reference-kit-v2/rater-2/index.html): mỗi bộ có 1.625 dòng trống, rubric đúng hash và 25 trang liên kết RVT/ảnh/PDF. Bộ phiếu không đưa điểm máy hoặc nhãn AI; danh tính, độc lập thực tế và phân tách quyền truy cập chưa được xác nhận. Ghi nhận thị giác AI để ở vùng operator riêng, không dùng làm nhãn TEST hoặc tham chiếu người thật. Bổ sung ảnh không có nghĩa đã chứng nhận đủ công năng/phase hoặc quan hệ cửa/tiếp giáp/cấu tạo.



Lượt `020ca03532d1406d9957fc9d4fd0ac64` đã khép native mới → nộp chính bài đó; các bước tạo bài, trích xuất, R2 và công bố dùng API có xác thực, sau đó đăng nhập UI sinh viên thật để kiểm mở lại cùng hồ sơ/bài nộp. Native canonical vẫn giữ 13 điểm rà soát null; điểm công bố thử lưu riêng, không sửa report. Một lượt trước chạm dự phòng RAM và một lượt gọi status thiếu phiên 401 đều được giữ làm lịch sử lỗi. Dữ liệu thử cloud đã dọn đúng ID, checksum nghiệp vụ trước–sau khớp; giữ nguyên hai tài khoản và bốn dự án ban đầu, nhật ký bảo mật và cấu hình.



Kiểm lại bản sửa cuối: 155 kiểm thử backend đạt, 11 biên RAM/commit PowerShell và kiểm từ chối tiến trình ngoài quyền đạt; suite UI fixture bốn vai trò/desktop/mobile đạt. Windows đã đo được commit thật sau sửa. Lượt native dương tính chạy trước bổ sung kiểm commit ở admission; kiểm hồi quy xác nhận guard mới, không coi 48 giây là tốc độ mọi mô hình hoặc toàn chuỗi. Không chạy train, không kích hoạt adapter, không nghiệm thu Windows sạch trong lượt này. README có buffer chưa lưu của người dùng nên được giữ nguyên. Các mục lịch sử phía dưới ghi trạng thái tại từng lượt cũ; lấy bảng hiện tại và biên bản mới nhất làm mốc tiến độ.



## Bổ sung và tự duyệt kỹ thuật cho tuần 1–7 · 03/12/2026



[Báo cáo kết quả có checksum và ảnh](../data/exports/revit65_week01_07_2026-12-03/KET_QUA.html), [hồ sơ dữ liệu và căn cứ lựa chọn](../data/exports/revit65_week01_07_2026-12-03/DATASET.md), [bảng phủ từng công trình](../data/exports/revit65_week01_07_2026-12-03/intake-coverage.csv). Giữ nguyên nội dung yêu cầu trong bảng kế hoạch gốc; không thêm điều kiện bắt buộc phải có tệp RTE vào tuần 1–2. Template cố định hiện được đặc tả bằng profile/hash và lệnh chuẩn bị RVT có ba vai trò Level. Chưa coi đây là tệp RTE khởi tạo đã nghiệm thu.



Đã chọn và áp dụng cách lập hồ sơ nguồn theo [Datasheets for Datasets](https://arxiv.org/abs/1803.09010), giảm thông tin định danh theo mô hình truy cập riêng của [NIST SP 800-188](https://csrc.nist.gov/pubs/sp/800/188/final), giữ phép đo đồng thuận đúng thiết kế [Koo và Li](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/). Chỉ xuất trường số và mã thay thế; tên, đường dẫn, văn bản tự do và mapping nguồn ở vùng riêng. Đây không phải chứng nhận toàn bộ RVT đã ẩn danh hoặc quyền phát hành lại. TEST giữ tách biệt khỏi train/hiệu chỉnh/chọn checkpoint. Qwen là mô hình ngôn ngữ giải thích dữ kiện, không thay Revit API hoặc tự suy đoán hình học từ tên tệp.



Lượt mới dùng phiên quản trị fixture tạm thời từ backend tin cậy để cấp quyền thử, không tuyên bố đã kiểm mật khẩu admin trong lượt này; giảng viên/sinh viên đăng nhập qua UI thật. Chỉ tạo ba tài khoản/lớp/bài/review có ID riêng và dọn sau nghiệm thu. MongoDB giữ nguyên hai tài khoản, bốn dự án cùng checksum nghiệp vụ; Supabase giữ nguyên ba review, không grade và hai feedback có sẵn. Tài khoản thử Desktop riêng cũng đã xóa; nhật ký bảo mật/bộ đếm được giữ. Không suy trạng thái người dùng thêm dữ liệu giữa các lượt thành lỗi hay xóa ngoài phạm vi.



Đã chốt riêng TEST-020: nguồn 2018 giữ nguyên, dùng đúng snapshot 2027 đã ghi hash để thử kỹ thuật; giữ cảnh báo mất/sửa phần tử khi upgrade. Theo [Autodesk Audit a Model](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-GetStarted/files/GUID-5A8746C7-0AC9-41EE-BA21-37A386F2EEA2.htm), Audit có thể sửa phần tử nhưng không báo đầy đủ phần tử đã sửa, nên không dùng Audit để khẳng định tương đương nguồn hoặc xóa cảnh báo. Ba lượt xuất bổ sung có kết quả RAM rõ ràng; không hạ ngưỡng hoặc đóng ứng dụng của người dùng.



Tại lượt trước, tuần 1–2 đã khép đặc tả kỹ thuật, tuần 3–4 còn dữ kiện/nhãn độc lập và tuần 5–7 còn native–nộp bài liên tục. Gate native này đã đạt ở lượt bổ sung mới phía trên; phần nghiệm thu chuyên môn dữ liệu vẫn mở. Phê duyệt AI được ghi nguồn AI, không thay hai danh tính giảng viên hoặc tự sinh ICC/độ chính xác. Build EXE và kiểm máy hiện tại không thay nghiệm thu bản cài trên Windows sạch ở tuần 14–15.



## Khắc phục MongoDB tái diễn sau lượt nghiệm thu · 03/12/2026



Đã tái hiện `/api/health` 200 nhưng `/api/auth/state` 503 và Atlas từ chối bắt tay TLS trên ba shard. Phía giao diện chỉ thử một lần rồi đứng chờ là lỗi đã sửa: tự thử GET trạng thái sau 5 giây, phục hồi khi có mạng/focus, hủy lượt đọc treo sau 15 giây, không chồng request và dừng khi đã sẵn sàng. Backend trả mã nguyên nhân an toàn cho TLS/DNS/chứng chỉ/xác thực/quyền/cấu hình, giữ `detail=database_unavailable` tương thích; không lộ thông tin kết nối và không tự gửi lại POST.



Người dùng đã chọn, tự lưu và xác nhận Atlas `0.0.0.0/0` Active, không hết hạn; đây là thay đổi quản trị được ủy quyền rõ ràng để không phụ thuộc IP mạng động. Công cụ quản trị Atlas qua AI vẫn bị tổ chức tắt; không thử vượt chính sách. Cấu hình MongoDB, TLS và dữ liệu giữ nguyên. Sau thay đổi, ping Atlas thật thành công; API tài khoản 200, không yêu cầu tạo admin mới. Trình duyệt gặp một 503 có kiểm soát rồi tự chuyển về form đăng nhập bằng phản hồi Atlas thật; không đăng nhập/ghi dữ liệu trong phép thử này. Các ca kiểm thử lỗi có kiểm soát được phân biệt với kết nối cloud thật. Sửa lỗi này không thay trạng thái nhãn, train, độ chính xác chuyên môn hoặc nghiệm thu Windows sạch.



[Kết quả kiểm chứng](../data/artifacts/mongodb-reconnect-20261203/KET_QUA.html): app đang chạy của người dùng tại `127.0.0.1:1420` trả 200 cho health/tài khoản/readiness; Chrome hiển thị form, không có lỗi JavaScript/request ghi. Bảy ca giao diện đạt, deadline treo đo khoảng 15,8 giây, build đạt. Đối chiếu đủ danh sách 845 ca backend qua hai lượt: 836 đạt, 9 bỏ qua. Một kỳ vọng Revit cũ còn coi Building Story là cổng phạm vi đã được sửa trong kiểm thử, giữ M01 lỗi 0 điểm và phạm vi vật lý chưa xác minh; không thay rule chấm. Giữ nguyên cả báo cáo thô của lượt đầu có lỗi và lượt chạy bù ca lỗi/chưa chạy; không tuyên bố một lần chạy full suite đã xanh. Không dừng phiên dev của người dùng; chưa đóng gói lại installer sau bản sửa.



## Nghiệm thu app CAL7 và rà soát dữ liệu · 03/12/2026



**Nghiệm thu mới nhất:** [báo cáo và ảnh giao diện thật](../data/exports/revit65_live_acceptance_2026-12-03/KET_QUA.html), [biên bản/checksum](../data/artifacts/revit65-live-acceptance-20261203.json). Atlas trả lỗi TLS/503 khi IP hiện tại chưa có trong IP Access List; sau khi người dùng lưu đúng IP và xác nhận Active, ping MongoDB, `auth/state` HTTP 200 và đăng nhập admin thật thành công. Giữ cấu hình/URI và xác minh TLS. Không sửa source để che lỗi mạng hoặc đổi database; hạn chế MCP của tổ chức vẫn giữ nguyên.



Đã chạy UI bằng tài khoản giảng viên/sinh viên/người dùng thử có phân quyền thật: nhập JSON/RVT/PDF; xuất giữ 52 hàng điểm máy; đồng bộ ba tệp R2, xóa riêng cache RVT rồi khôi phục đúng SHA-256; giao/nộp bài, giữ kín bản nháp, công bố phản hồi; chặn chấm/danh sách lớp/hồ sơ ngoài quyền; Qwen tổng thể lưu Supabase rồi hiển thị lại khi tải hồ sơ. Sinh viên đăng nhập ở trang mới mở lại đúng lượt kiểm; không có lỗi `pageerror` trong lượt Chrome. Điểm thiếu căn cứ giữ null, chưa có tổng /100. Lượt native HTTP thật đạt ở lần riêng; lần mở RVT bổ sung bị ngưỡng RAM chặn. Không coi các bước ghép này là một lần native–UI liên tục hoặc bảo đảm mọi RVT.



Đã dọn đúng tài khoản/lớp/bài/điểm/phản hồi/tệp nghiệm thu trên MongoDB, Supabase, R2 và cache. Tám nhóm bản ghi nghiệp vụ MongoDB khớp số lượng/SHA-256 trước–sau, gồm hai tài khoản và bốn dự án có sẵn; ba bảng Supabase khớp số lượng/checksum payload gốc. Nhật ký bảo mật và bộ đếm sử dụng được giữ. Kiểm lại nguyên 25 nguồn gốc, 25 cặp snapshot–report và 39 tệp minh chứng đã khóa. Còn nghiệm thu bản cài trên máy sạch, tải lớn, bộ nhãn và benchmark chuyên môn; kết quả này không công bố độ chính xác trên 20 TEST.



Mở [báo cáo có căn cứ, nhãn và cặp nhập app](../data/exports/revit65_e2e_domain_2026-12-02/KET_QUA_NGHIEM_THU.html), [đối chiếu rule V2](../data/exports/revit65_e2e_domain_2026-12-02/automatic-evidence-comparison-cal-v2.json), [tổng hợp nhãn AI V3](../data/exports/revit65_e2e_domain_2026-12-02/manual-audit-summary-v3.json) và [native helper thật](../data/exports/revit65_e2e_domain_2026-12-02/native-helper-validation-20261203.json). Có 23 nhãn không đạt, 2 nhãn nửa điểm, chưa có mẫu rà soát đạt trọn điểm trong phần này; không dùng tập lệch lớp này để tuyên bố F1 chuyên môn hoặc làm tập train mới. Độ phủ nhãn rà soát trên 5 CAL là 25/65 lượt; phần mềm giữ nguyên bộ 65 tiêu chí. V3 rút nhãn nửa điểm D26/CAL1 về null: khoảng trục 920/859 chưa bao quát gara, hiên và ban công, chưa đủ căn cứ theo phạm vi đề; [bản ghi đính chính](../data/exports/revit65_e2e_domain_2026-12-02/CAL1-D26-review-erratum-v3.json) giữ hash V1/V2 để truy vết. Không sửa nguồn hoặc điểm máy.



JSON 2.1 mới là bản sao thêm nhận xét AI theo ủy quyền, có đúng nguồn RVT/hash và nguyên 52 điểm máy; không sửa báo cáo native hoặc manifest đã khóa. Các mục công năng/phase, nút cấu tạo, quan hệ cửa, compound structure và giải trình thao tác còn thiếu căn cứ giữ null. Hai người chấm độc lập và MAE/F1/ICC vẫn chưa có. TEST không được dùng để hiệu chỉnh hoặc train.



Kiểm thử thành phần trước lượt nghiệm thu mới: helper native chạy thành công ở ngưỡng RAM hiện hành, không hạ ngưỡng, không đóng ứng dụng khác. Lần hậu kiểm đầu gọi nhầm validator 2.2 trực tiếp cho JSON 2.1 nên báo lỗi trong công cụ kiểm thử; đã xác thực lại cùng capture qua bộ chuẩn hóa hiện có. Ở thời điểm này Atlas còn lỗi TLS/503; sau khi cập nhật IP, luồng tài khoản/nhập/nộp/nháp/công bố/R2/Qwen/mở lại đã được kiểm như mục mới nhất phía trên. Các lần lỗi RAM và chọn sai tab trong harness vẫn giữ trong biên bản; không chuyển chúng thành lượt đạt.



**Qwen thành phần trước lượt app:** [phân tích tổng thể](../data/exports/revit65_e2e_domain_2026-12-02/private/qwen-CAL7-overall.json) và [biên bản](../data/exports/revit65_e2e_domain_2026-12-02/qwen-component-20261203.json). Qwen3-4B gốc + hai thẻ RAG local, 2.457 token vào/746 token ra, JSON qua validator lần 1; nạp/kiểm hash khoảng 46,7 giây, sinh khoảng 61,3 giây, tổng khoảng 108 giây, GPU peak reserved khoảng 3,16 GiB. Thống kê 65 mục lấy từ engine/nhãn đã lưu, vẫn không có tổng /100; Qwen giải thích bốn mục ưu tiên. Đây là kiểm thử thành phần lịch sử; lượt qua app mới nhất khoảng 102 giây, 2.336 token vào/641 token ra đã lưu và đọc lại Supabase theo biên bản phía trên. Cả hai đều không phải benchmark chuyên môn trên 20 TEST. Không train hoặc kích hoạt/thay adapter trong đợt này.



## Khóa đủ nguồn 5 CAL/20 TEST sau khi chạy 1.rvt · 02/12/2026



**Hoàn thành tiếp nhận thành viên:** đã đọc xong `D:\bổ sung\1.rvt`, xác thực RVT 2027/JSON native 2.2 và bridge 2.1, inventory định danh đầy đủ, không thấy trùng byte/GUID hợp lệ/UID/hình học thô trong 60 nguồn đã biết. Nguồn nhận TEST-020, hiện **5/5 CAL + 20/20 TEST**, không còn thiếu nguồn ứng viên. Sáu cờ Building Story không tự được tính là sáu tầng ở: 9 cửa tại 400 mm, 12 cửa tại 3900 mm và Stair 830284 nối đúng hai Level 933–1679 là căn cứ tiếp nhận theo API. Đây chưa chứng nhận đầy đủ công năng, phase, không có tầng hầm hoặc khớp toàn đề. Bảy Room đều chưa có diện tích dương được giữ như dữ kiện nguồn, không sửa để tăng điểm.



**Cảnh báo chuyển đổi bắt buộc giữ:** khi nâng nguồn 2018 lên 2027, Revit báo family cửa “Deslizante con cubrejuntas” có `Extrusion is too thin`, đã tự xử lý bằng `Delete Element(s)`. Chưa xác định cấu kiện bị ảnh hưởng và chưa xác minh hình học tương đương bản gốc; điểm chỉ gắn đúng snapshot 2027 đã hash. Nhật ký ghi quan sát, chưa xác định người đóng cảnh báo. Tệp gốc, bộ 19 TEST/17 TEST và các biên bản cũ giữ nguyên; không sửa nội dung JSON native/65 tiêu chí. Lượt đọc cuối thành công sau bốn lần thu bớt working set của riêng Revit bằng API Windows, giữ 4 GiB khởi động/2 GiB RAM dự phòng/6 GiB tiến trình và thêm giới hạn private bytes/commit. Không đổi pagefile, đóng ứng dụng khác hoặc hạ ngưỡng; không suy cách này đã tối ưu toàn app.



**Bộ hiện hành:** [báo cáo và cặp nhập app](../data/exports/revit65_test_final_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [manifest](../data/datasets/revit65_cal_test_final_2026-12-02/manifest.json), [khóa nguồn](../data/datasets/revit65_cal_test_final_2026-12-02/split-freeze.json), [audit](../data/exports/revit65_test_final_2026-12-02/acceptance/acceptance-summary.json), [cảnh báo nguồn](../data/exports/revit65_test_final_2026-12-02/private/models/ADD01/conversion-warning.json), [kiểm chứng](../data/artifacts/revit65-test-final-verification-20261202.json). TEST-020 chấm được 51/52 mục máy; 13 mục rà soát chưa chấm. Có 325 điểm rà soát null trong 25 report; số nguồn đủ không phải kết quả đánh giá MAE/F1/ICC hoặc độ chính xác chuyên môn.



**Việc tiếp theo của tuần 3–4:** giữ TEST đánh giá-only; hoàn thiện minh chứng/nhãn có provenance trên CAL, kiểm phạm vi/phase/công năng, xử lý rõ cảnh báo chuyển đổi, chuẩn bị điểm đối chiếu và khóa benchmark trước khi chạy TEST. Ba nguồn bổ sung chưa có ảnh/PDF native hoặc rà soát hình ảnh; nguồn mới chưa marker. Không suy toàn bộ gate dữ liệu/đánh giá đã đạt từ 5+20 thành viên. Không train, infer Qwen, bật adapter, ghi cloud hoặc import qua tài khoản app thật trong đợt này.



## Lịch sử bổ sung 19 TEST trước khi chạy xong 1.rvt · 02/12/2026



**Hiện hành:** 5 CAL và **19/20 TEST** đã khóa thành viên; còn 1 vị trí. Hai RVT `2.rvt`/`3.rvt` được Revit 2027 đọc nền thành JSON 2.2 và bridge 2.1 khớp SHA-256 sau đóng nguồn, nhận TEST-018/019. `1.rvt` (khoảng 71,3 MiB) đã giữ bản gốc/hash, nhưng các lượt mở native bị dừng bởi ngưỡng RAM; chưa có kết luận kỹ thuật/phạm vi/lineage và chưa nhận TEST-020. Không kết luận đủ 20 từ số lượng tệp tải về.



**Điều đã kiểm và giới hạn:** không thấy trùng byte/UID/hình học thô với 58 nguồn cũ (frozen18 + D1eleven + CALseven + 22 RVT đợt trước). Hai mô hình mới có dữ kiện Level/cửa/cầu thang hỗ trợ tiếp nhận ứng viên hai tầng; đây là rà soát API, không phải xác nhận bằng ảnh hoặc đủ công năng/phase/phương án. Đọc nền dùng đường có sẵn trong extractor để tránh mở view 3D; giữ 4 GiB khởi động, 6 GiB tiến trình và 2 GiB RAM dự phòng. Các lượt 3D thất bại được giữ nhật ký; không coi chúng thành capture hợp lệ và không giảm ngưỡng/tắt ứng dụng người dùng. Ảnh/PDF hai nguồn mới chưa xuất; không dựng ảnh giả hoặc ghi đã kiểm thị giác.



**Bộ mới:** [báo cáo và cặp nhập app](../data/exports/revit65_test_supplement_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [manifest](../data/datasets/revit65_cal_test_supplement_2026-12-02/manifest.json), [khóa nguồn](../data/datasets/revit65_cal_test_supplement_2026-12-02/split-freeze.json), [audit](../data/exports/revit65_test_supplement_2026-12-02/acceptance/acceptance-summary.json), [biên bản kiểm chứng](../data/artifacts/revit65-test-supplement-verification-20261202.json). Giữ nguyên mọi dữ liệu và vai trò CAL/TEST cũ; bản 17 TEST là lịch sử trước phiên bản này. Trong 24 report native hiện có 312 điểm rà soát null, chưa có chấm đối chiếu độc lập/độ chính xác. Building Story không chặn tiếp nhận; rubric/M01/65 điểm máy không đổi. Không train, infer Qwen, kích hoạt adapter, ghi cloud hoặc import bằng tài khoản app thật trong đợt bổ sung.



**Việc còn lại:** có khoảng 6 GiB RAM trống để thử đọc lại `1.rvt` và xuất hình ảnh; chỉ khóa nguồn này khi capture và đối chiếu hợp lệ. Tiếp tục nhãn có provenance trên CAL và chuẩn bị benchmark/điểm đối chiếu, giữ TEST ngoài hiệu chỉnh/train/chọn checkpoint. Các gate tuần 3–4 về nhãn/phạm vi và đánh giá chưa được suy là hoàn tất từ số nguồn.



## Tiếp nhận TEST từ D:\test và cập nhật bộ nguồn · 02/12/2026



**Kết quả hiện hành:** 22 tệp gốc đã sao chép/kiểm SHA-256; 22/22 có native capture hợp lệ và cặp RVT 2027–JSON 2.1/2.2 khớp nguồn; 488 ảnh PNG, 47 trang PDF của các Sheet được chọn. Giữ **5 CAL** (CAL1/CAL2/CAL5/CAL6/CAL7), **TEST-001 = 27.rvt, TEST-002 = 24.rvt**; bổ sung 15 nguồn mới, hiện **17/20 TEST**, còn **3**. Đây là trạng thái thành viên dữ liệu theo quyết định người dùng ngày 01/12, chưa phải nghiệm thu đầy đủ công năng hoặc điểm chuẩn.



**Phân loại thay vì đếm tệp:** giữ riêng **1.rvt, 11.rvt, 12.rvt, 13.rvt, 15.rvt, 21.rvt, 22.rvt** theo bản vẽ/3D native và inventory; lý do từng nguồn trong CSV/báo cáo. Nhà một tầng, nhiều tầng, khung kết cấu hoặc phần nội thất chưa đủ cơ sở không thay thế công trình kiến trúc hai tầng trong TEST chính. Không suy số tầng từ cờ Building Story; thiếu Room/Sheet hoặc một mục rubric chưa đạt không tự làm nguồn kiến trúc hai tầng bị loại. Đã kiểm nguồn và đối chiếu GUID hợp lệ/UID cấu kiện/hình học thô với frozen18, bảy CAL tiếp nhận và 11 nguồn D1; không coi hai GUID rỗng là cùng công trình. Không thấy bản sao tự động vẫn chưa phải chứng minh tuyệt đối độc lập về kiến trúc.



**Gói hiện hành:** [báo cáo có ảnh và cặp nhập app](../data/exports/revit65_test_intake_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [catalog đủ 22 tệp](../data/exports/revit65_test_intake_2026-12-02/intake-catalog.csv), [manifest](../data/datasets/revit65_cal_test_2026-12-02/manifest.json), [khóa chia tập](../data/datasets/revit65_cal_test_2026-12-02/split-freeze.json), [audit nguồn](../data/exports/revit65_test_intake_2026-12-02/acceptance/acceptance-summary.json), [biên bản kiểm chứng](../data/artifacts/revit65-test-intake-verification-20261202.json). Manifest ngày 01/12 và mọi bản vẽ/nhãn/weights cũ giữ nguyên làm lịch sử; không thay rubric hoặc điểm máy. Nguồn R2/Supabase/MongoDB và dữ liệu tài khoản không bị sửa bởi đợt tiếp nhận local này.



**Đối chiếu tiến độ và bước tiếp:** phần thu nguồn tuần 3–4 có 5 CAL và 17 TEST đã khóa thành viên; còn 3 nguồn TEST phù hợp cần bổ sung. Trong 22 report native có 286 mục rà soát chưa chấm; không biến các quan sát tiếp nhận thành nhãn 65 tiêu chí hoặc hai người chấm độc lập. Giữ TEST đánh giá-only, không dùng để hiệu chỉnh rule/prompt, train hoặc chọn checkpoint; tệp mới chưa thêm marker, phạm vi/phase/công năng đầy đủ chưa được chứng nhận. Tiếp theo hoàn thiện minh chứng và nhãn có provenance trên CAL, khóa phương pháp/benchmark trước chạy TEST, chuẩn bị điểm đối chiếu và thêm các nguồn còn thiếu. Không suy hoàn thành toàn bộ tuần 3–4 hoặc đạt độ chính xác chỉ từ số lượng file.



## Chốt đặc tả kỹ thuật tuần 1–2 · 30/11/2026



**Mốc được chốt:** `BIM_INSIGHT_SPEC_W01_W02_V1`, phiên bản `1.0.0`. AI rà soát và chốt kỹ thuật theo ủy quyền đã có của Trần Nhật Chung; không phải chữ ký giảng viên hoặc kết quả kiểm định chuyên môn độc lập. Đối chiếu trực tiếp dòng 1 của [bảng kế hoạch chính thức](https://docs.google.com/document/d/1GvzOaovdgZv5henrB8qdS7eMe9jmrS7M/edit), đọc lại ngày 30/11/2026. Các quyết định dưới đây là đặc tả hiện hành; các mục có ngày cũ bên dưới giữ để truy vết lịch sử. Ngày 30/11 thuộc tuần 9 của lịch chính thức, nhưng lượt này đóng lại đầu ra đặc tả tuần 1–2 trước khi tiếp tục xây dựng dữ liệu tuần 3–4.



### 1. Bài toán, phạm vi và đầu vào/đầu ra



- **Bài toán chính:** hỗ trợ chấm và phản hồi bài thực hành dựng mô hình/lập hồ sơ kiến trúc nhà ở hai tầng trong Revit 2027. Rule Engine tính các mục đo được; nhận xét Qwen giải thích kết quả bằng minh chứng. Kiểm tra phối hợp IFC ARCH–STR giữ là chức năng mở rộng, không thay bài Revit 65 và không cộng điểm từ va chạm sang rubric này.

- **Công trình:** một tầng trệt, một tầng lầu, có mái, trần và cầu thang nối hai tầng; không có tầng hầm, tầng lửng hoặc phương án cạnh tranh trong cùng bài. Công năng gồm khách, bếp/ăn, tối thiểu hai phòng ngủ và khu vệ sinh. Kích thước/diện tích cụ thể theo đề và mô hình nguồn; không tự đặt yêu cầu an toàn hoặc quy chuẩn chưa thẩm tra.

- **Đầu vào bắt buộc để nộp bài:** RVT project local đã lưu bằng Revit 2027, JSON native từ Add-in hoặc capture có cùng SHA-256 nguồn; có marker khi bài tập yêu cầu template. PDF bộ tờ là tài liệu đối chiếu khuyến nghị trong app và là đầu ra hồ sơ bài thực hành; hiện không phải điều kiện API bắt buộc. RTE chỉ dùng khởi tạo. Không cần IFC STR/MEP, DWG/DXF để chấm bài kiến trúc này.

- **Giới hạn tiếp nhận hiện hành:** RVT tối đa 512 MiB, JSON 16 MiB, mỗi PDF 100 MiB. Đây là giới hạn của luồng Revit, tách khỏi giới hạn IFC; không bảo đảm mọi RVT sát mức này xử lý được trên laptop. Revit native chạy local Windows có Revit 2027; Web không tự đọc cấu trúc RVT khi thiếu bộ trích xuất local.

- **Đầu ra:** báo cáo JSON đủ 65 mục với dữ kiện, trạng thái, điểm hoặc `null`, Element/View ID và fingerprint nguồn; bảng tự kiểm, HTML để đọc/in PDF; điểm nháp/công bố của lớp lưu riêng; phản hồi từng tiêu chí và tổng thể bằng tiếng Việt có nguồn. Chỉ có tổng `/100` khi đủ 65 điểm thành phần, không quy đổi phần đã chấm thành điểm toàn bài.

- **Trạng thái phải phân biệt:** đủ dữ kiện và đạt; đủ dữ kiện và không đạt; chưa đánh giá được do thiếu/lỗi dữ kiện; mục cần rà soát; báo cáo không hợp lệ; chưa khớp RVT nguồn. Sai rubric, sai phiên bản hoặc sai SHA-256 bị từ chối; một mục chưa đạt không phải lý do từ chối nhận bài. Marker hợp lệ không chứng minh đúng hai tầng vật lý.



**Căn cứ source:** `revit-addin/rubric/bim-insight-arch-65-v1.json` (`assignment_brief`), `backend/app/revit_routes.py`, `revit65_contract.py`, `revit_plan.py`.



### 2. Template và quy ước bài V1



| Thành phần | Quyết định dùng chung | Cách kiểm và giới hạn |

|---|---|---|

| Profile bài | `BIM_INSIGHT_TWO_STORY_RVT2027_V1`, version `1.0.0` | Định nghĩa tại `revit-addin/template/bim-insight-two-story-v1.json`; marker gắn đúng SHA-256 RVT |

| Đơn vị | Project Units của Length là mm; quy đổi số đo API có ghi đơn vị | M02 kiểm mm; không suy mọi kiểu Dimension hoặc đơn vị nội bộ đều là mm |

| Level | Ít nhất 3 Level cho vai trò trệt, lầu, mái. Từ quyết định 01/12, cờ Building Story không chặn tiếp nhận CAL/TEST hoặc khớp template; số cờ gốc vẫn là dữ kiện chấm M01 V1 | M01/M03/M28 giữ rule/điểm gốc về cờ/số lượng/trùng cốt trong 1 mm; M29 kiểm hai tầng thực tế |

| Grid | Ít nhất 4 Grid, phương và cốt theo đề | Số đếm không thay xác nhận vị trí hoặc trục đúng thiết kế |

| Phạm vi | Cùng phương án nộp và một phase; không lẫn cấu kiện/Room của phương án khác | Collector V1 đọc toàn document; chưa có bộ lọc phase thay cho rà soát M29 |

| Cấu kiện | Tường, tối thiểu 2 Floor, 1 RoofBase, cửa đi/cửa sổ, Room, trần, thang native | Đúng category Revit, không dùng hình mô phỏng để tự đạt điều kiện kỹ năng native |

| View | 2 FloorPlan, 2 CeilingPlan, 4 Elevation, 2 Section có 1 qua thang, 1 View3D, 1 Detail | View không phải template; Detail là `ViewType.Detail`, không thay bằng DraftingView/Legend; nội dung kiểm tại các mục rà soát |

| Sheet/schedule | Sheet có khung tên, số/tên rõ, tên duy nhất; đặt các bản vẽ theo đề; schedule cửa đi, cửa sổ, phòng | Đếm tự động và kiểm đủ nội dung bộ tờ là hai loại minh chứng riêng |

| Tỷ lệ | 1:5, 1:10, 1:20, 1:25, 1:50, 1:100, 1:200 | D24 kiểm view bản vẽ; không áp dụng cho View3D |

| Định danh | Dùng ID Revit làm khóa; tên Level/view/sheet dễ đối chiếu với chức năng và tầng | Không thêm quy tắc tên tuyệt đối hoặc tự trừ điểm ngoài 65 tiêu chí đang khóa |

| Family và chất lượng dữ liệu | Category/type phù hợp bài; không Revit link, CAD ImportInstance, instance in-place; mục tiêu 0 warning | Là ràng buộc bài native độc lập, không phải lệnh cấm cho mọi công trình hoặc chứng nhận an toàn |



**Phần được cung cấp cho người học:** cùng đề, quy ước, rubric/hash, định nghĩa template và hướng dẫn Add-in. **Phần người học phải tạo:** mô hình native, tổ chức datum/công năng, bản vẽ, annotation, schedule và bộ tờ; không cung cấp một bài hoàn thành rồi xem các mục sẵn có là bằng chứng kỹ năng tự làm. Profile V1 không ấn định kích thước nhà hoặc sơ đồ mặt bằng duy nhất; ghi rõ yêu cầu kích thước nếu từng bài cần kiểm theo bản mẫu.



**Phân biệt đặc tả và tệp thực thi:** tuần 1–2 chốt hợp đồng template/quy ước. Nút **Chuẩn bị bản bài chuẩn** hiện ghi ba vai trò Level được chọn trên RVT bản sao, không sửa cờ tầng/hình học để làm đạt điểm. Đây chưa phải một tệp RTE khởi tạo đã kiểm đầy đủ; hoàn thiện/kiểm thử gói bài khởi tạo và việc giao cùng gói cho cả lớp thuộc tuần 5–7. Không ghi việc đó đã nghiệm thu trong lượt chốt đặc tả này.



### 3. Pipeline và lựa chọn công nghệ



```mermaid

flowchart TD

    A[RVT Revit 2027] --> B[Add-in C# chuẩn bị nguồn và trích dữ kiện]

    B --> C[JSON có fingerprint, 65 mục và minh chứng]

    C --> D[FastAPI xác thực, kiểm contract và tính lại 52 mục]

    D --> E[Kết quả tự kiểm và điểm máy bất biến]

    E --> F[Rà soát 13 mục hoặc override có lý do theo quyền]

    F --> G[Điểm lớp và lịch sử công bố]

    E --> H[Qwen: dữ kiện và rubric, RAG khi phù hợp]

    G --> H

    H --> I[Nhận xét JSON đã kiểm nguồn, không có thao tác sửa điểm]

```



| Công nghệ | Trách nhiệm và lý do chọn | Cách kiểm lựa chọn |

|---|---|---|

| Revit API 2027, C#/.NET của Add-in | Đọc category, parameter, view/sheet, Element ID trong mô hình gốc; phù hợp yêu cầu RVT của đề | Kiểm bằng native report gắn fingerprint và so dữ kiện với Revit, không suy từ ảnh preview |

| React/Vite và Tauri | Dùng lại giao diện Web cho ứng dụng Windows, kết nối xử lý local | UI theo vai trò, build và kiểm bộ cài thực tế là các bước riêng |

| Python/FastAPI | Xác thực/validate JSON, kiểm quyền, tính lại kết quả, điều phối Qwen và tệp | Contract tests, các ca sai nguồn/thiếu dữ kiện và sai quyền |

| MongoDB | Tài khoản, phiên, vai trò, lớp/thành viên, bài tập và tham chiếu bài nộp | Là hệ thống hiện có; giữ một nguồn quản lý quyền, kiểm quyền lại trước lưu |

| Supabase/Postgres private | Báo cáo đánh giá, phiên bản điểm, phản hồi và truy vết có cấu trúc | RLS và RPC chỉ qua backend tin cậy; frontend/bộ cài không chứa service key |

| Cloudflare R2 private | Tệp RVT/JSON/PDF và artifact lớn, tách nội dung nhị phân khỏi metadata | Upload/khôi phục kiểm SHA-256; trạng thái đồng bộ ghi riêng |

| Qwen3-4B | Mô hình bắt buộc theo đề; nhận dữ kiện/rubric để viết phản hồi tiếng Việt | Đo JSON hợp lệ, trích nguồn, bịa dữ kiện, chất lượng góp ý, latency và RAM/VRAM; không mặc định tốt nhất |

| Rule và Knowledge/RAG | Rule kiểm điều kiện đo được; Knowledge ghi nguồn/giới hạn; RAG cấp đoạn liên quan cho phản hồi | Mỗi rule truy về metric/ngưỡng; citation kiểm theo danh sách nguồn thực được đưa vào prompt |



**OCR/Vision:** không dùng để suy điểm mặc định. Dữ kiện có cấu trúc lấy từ Revit API; PDF phục vụ đối chiếu bố cục/nội dung. OCR/Vision chỉ là hướng bổ sung nếu cần đọc tài liệu không có dữ kiện native và phải có benchmark riêng trước đưa vào chấm.



**Chế độ triển khai:** Revit và Qwen chạy local; các dịch vụ metadata/tệp chạy cloud. Desktop cần gateway backend tin cậy cho nghiệp vụ cloud; không đóng gói secret Supabase vào máy người học. Native capture và Qwen phải xếp hàng theo ngân sách RAM; thiếu tài nguyên trả lỗi có lý do. Không chạy đồng thời Revit/Qwen nặng chỉ để đạt hình thức một nút bấm.



**Khảo sát và benchmark đã chốt về phương pháp:** so Rule-only (phản hồi mẫu), Qwen3-4B base, base + RAG và adapter thử nghiệm trên cùng phần dữ liệu được phép; thêm đối chứng `Qwen/Qwen2.5-3B-Instruct` và `meta-llama/Llama-3.2-3B-Instruct` khi môi trường/quyền tải cho phép. Lưu phiên bản, prompt, context/output budget, cấu hình lượng tử, seed, phần cứng và lỗi/OOM; phân biệt thời gian nạp model với sinh phản hồi. Chấm trên cùng công trình/tập khóa, không dùng tên model để kết luận chất lượng. Đây là thiết kế đánh giá, chưa phải bảng số liệu đã chạy. Qwen vẫn là model chính theo yêu cầu đề; đối chứng không thay ngầm model đang phục vụ.



**Nguồn kỹ thuật đối chiếu ngày 30/11/2026:** [Autodesk Revit 2027](https://help.autodesk.com/view/RVT/2027/ENU/), [Tauri](https://v2.tauri.app/start/), [FastAPI](https://fastapi.tiangolo.com/features/), [MongoDB data modeling](https://www.mongodb.com/docs/manual/data-modeling/), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [R2](https://developers.cloudflare.com/r2/), model card chính chủ [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B), [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct), [Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct). Các nguồn mô tả công nghệ; phân chia trách nhiệm và lựa chọn kiến trúc trong bảng là quyết định của dự án, không phải kết quả benchmark từ các nguồn.



### 4. Ma trận quyền



Ba vai trò cốt lõi theo kế hoạch là `admin`, `teacher`, `student`. Vai trò `user` đã được người dùng yêu cầu giữ làm phần mở rộng cá nhân; không thay thế một trong ba vai trò đào tạo.



| Thao tác | Admin | Giảng viên | Sinh viên | Người dùng thường |

|---|---|---|---|---|

| Hồ sơ cá nhân, đổi mật khẩu | Của mình | Của mình | Của mình | Của mình |

| Tự kiểm/import, xem nguồn, tạo phản hồi Qwen | Hồ sơ sở hữu | Hồ sơ sở hữu | Hồ sơ sở hữu | Hồ sơ sở hữu |

| Cấp/khóa tài khoản, cấu hình hệ thống, audit quản trị | Có | Không | Không | Không |

| Tạo lớp, quản lý thành viên, giao bài Revit | Không tự kế thừa quyền giảng viên | Lớp do mình quản lý | Không | Không |

| Xem lớp/bài được giao | Không tự truy cập lớp | Lớp của mình | Lớp đang là thành viên | Không |

| Nộp bài | Không | Không | Bài của mình, đúng lớp | Không |

| Xem/rà soát bài nộp, chấm nháp và công bố | Không tự kế thừa quyền chấm | Bài của lớp mình | Xem bài mình và điểm đã công bố | Không |

| Điều chỉnh điểm có lý do/minh chứng | Không tự kế thừa quyền chấm | Bài của lớp mình; lưu lịch sử | Không | Không |

| Xem file/báo cáo của tài khoản khác | Không có quyền mặc định | Chỉ qua bài nộp thuộc lớp mình | Không | Không |



Quyền kiểm ở backend theo vai trò **và** sở hữu/thành viên, không chỉ ẩn menu. Hết phiên, khóa tài khoản, đổi vai trò hoặc thu hồi thành viên phải kiểm lại trước lưu dữ liệu/chấm bài. Admin không được mặc định đọc mọi RVT cá nhân hoặc tự công bố điểm cho một lớp. **AI duyệt kỹ thuật theo ủy quyền** không phải tài khoản thứ năm và không tự vượt các quyền API này.



**Căn cứ source:** `backend/app/access.py`, `practice.py:PracticeStore.role`, `classes.py:ClassStore.require`, `revit_runtime.py:assignment/submission/grade/fresh_actor`.



### 5. Hợp đồng dữ liệu và nơi lưu



| Thực thể | Nơi lưu và trường liên kết chính | Ràng buộc |

|---|---|---|

| Account/session | MongoDB `auth_users`, `auth_sessions`; ID, role, trạng thái, auth version | Mật khẩu dạng hash; không xuất mật khẩu/token vào dữ liệu AI |

| Class/member | MongoDB `practice_classes`, `practice_class_members`; class ID, teacher ID, student ID, active | Chỉ giảng viên sở hữu sửa; thành viên hiện hành quyết định quyền sinh viên |

| Assignment | MongoDB `revit_assignments`; class ID, teacher ID, hạn nộp, `require_template`, rubric ID/version/SHA-256 | Bài mới yêu cầu template mặc định; rubric khóa cho bài |

| Source/report | Supabase private `bim_insight.app_reviews`; owner key, source/report hash, native report ID, raw report, validated report, file references | RVT đính kèm phải khớp hash JSON; raw giữ nguyên, không tin tổng điểm phía client |

| Submission | MongoDB `revit_submissions`; assignment/class/student/teacher ID, review ID, owner key, attempt, thời gian | Review thuộc người nộp; kiểm lại lớp, nguồn và template khi nộp |

| Grade | Supabase private `bim_insight.app_grades`; submission/review ID, version, người chấm, published, điểm, overrides | Giữ điểm máy ban đầu; cập nhật kiểm version để tránh ghi đè; điểm chưa công bố không lộ cho sinh viên |

| AI feedback | Supabase private `bim_insight.app_feedback`; review ID, người yêu cầu, phạm vi personal/submission, model, nguồn, nội dung | Lưu provenance model/prompt/knowledge; chỉ lưu sau khi output và quyền hợp lệ; không cập nhật điểm |

| File | R2 private và cache local; ID/kind/name/size/SHA-256/reference | Tải lại xác minh hash; file đồng bộ không tự thành bài nộp hoặc ground truth |



**Chuỗi liên kết:** tài khoản → lớp/thành viên → bài tập → bài nộp → report nguồn → điểm/feedback. MongoDB và Supabase không có transaction chung: API kiểm liên kết/phiên/sở hữu trước thao tác, lưu ID ổn định và kiểm xung đột/thử lại; không gọi đây là một transaction nguyên tử xuyên hai database.



**Schema JSON:** native chuẩn `2.2.0`, `format=bim_insight_revit_review_v1`; kế hoạch dùng trao đổi `2.1.0` qua bridge tường minh trong `revit_plan.py`. Bridge chỉ đổi lớp phiên bản của đúng định dạng BIM Insight rồi chạy toàn bộ validator; vẫn cần đúng nguồn, rubric và 65 hàng. Không nhập tùy ý JSON BIM Grader cũ chỉ vì cùng số phiên bản. Dữ liệu native cũ được bảo toàn, không ghi đè để đổi nhãn schema.



**Các trường phải truy vết:** report ID và thời gian có múi giờ; tên RVT, SHA-256, Revit version, trạng thái đã lưu/không modified, GUID và save number khớp trên đĩa; rubric ID/version/hash; facts có value/population/complete/unit/evidence; 65 kết quả đúng mã, mode/max điểm, status/measured/points/evidence; assignment context nếu có. Evidence ID chỉ có nghĩa trong đúng RVT/hash. `null` khác 0. Hash xác nhận cùng nội dung tệp, không chứng minh người học tự làm hoặc người ký báo cáo đáng tin.



### 6. Rubric và quyền của AI



| Thành phần khóa | Giá trị |

|---|---|

| Mã kế hoạch | `BIM-ARCH-RVT2027-v1` |

| Mã source tương ứng | `BIM_INSIGHT_ARCH_RVT2027_65_V1`, version `1.0.0` |

| Nguồn duy nhất | `revit-addin/rubric/bim-insight-arch-65-v1.json`; bản backend phải giống byte |

| SHA-256 rubric | `81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c` |

| Cơ cấu | D01–D31: 31 mục/60 điểm; M01–M34: 34 mục/40 điểm |

| Cách chấm | 52 tự động/76,5 điểm; 13 rà soát/23,5 điểm |

| Rule tự động | Metric + comparison + threshold + minimum population; đủ dữ kiện đạt toàn điểm, không đạt 0, thiếu/lỗi dữ kiện `null` |

| 13 mục rà soát | D25–D31 và M29–M34; mốc 0%/50%/100% của từng mục, có căn cứ và người/AI rà soát |

| Thay đổi | Đổi điều kiện/trọng số cần profile/version/hash mới và đánh giá lại; không sửa rubric đã khóa trong lượt này |



Mỗi mục đã có `requirement`, `rationale`, `limitation`, `source_ids`, ngưỡng hoặc `scoring_levels` trong JSON gốc; các nguồn là căn cứ phương pháp/API, không ban hành bộ 65 hay xác nhận ngưỡng là quy chuẩn. Template/hash hiện hành: `0fcfef95d3fb1247107aa2056dc13e92efb2ca52f089d180ba510bb132138e43`.



**Phân định AI:** AI cộng tác được người dùng ủy quyền chốt đặc tả và rà soát nhãn phát triển theo minh chứng, không phải chờ giảng viên để tiếp tục phát triển/tự kiểm. Qwen đang chạy trong sản phẩm chỉ sinh nhận xét/hướng sửa, không sinh hoặc sửa điểm. Tự kiểm theo ủy quyền, chấm/công bố lớp và nhãn chuyên gia độc lập là ba provenance riêng. Thiếu minh chứng vẫn `null`; không tự điền 13 mục cho đủ tổng hoặc chuyển nhãn AI thành hai giảng viên độc lập. Điều kiện ≥500 cặp phản hồi đã được giảng viên duyệt để thử QLoRA theo kế hoạch vẫn giữ; adapter pilot nhãn AI đã có không được báo cáo là đã đạt điều kiện này.



### 7. Điều kiện đóng tuần 1–2 và trách nhiệm tiếp theo



- [x] Chốt phạm vi nhà hai tầng/Revit 2027, vai trò RVT/JSON/PDF và đầu ra, các trạng thái thiếu/sai dữ liệu — mục 1.

- [x] Chốt hợp đồng template/quy ước V1, phân biệt marker với tệp RTE và nêu rõ phần người học phải tạo — mục 2.

- [x] Chốt pipeline Input → xử lý → Output, nhiệm vụ từng công nghệ, lý do lựa chọn và phương pháp kiểm chứng — mục 3.

- [x] Chốt ba vai trò đào tạo và vai trò cá nhân mở rộng, quyền theo sở hữu/thành viên — mục 4.

- [x] Chốt schema, liên kết giữa hai database và R2, source binding, bridge 2.1/2.2, `null` và lưu lịch sử — mục 5.

- [x] Khóa rubric V1, ánh xạ mã kế hoạch/source, giữ nguyên 65 mục/100 điểm và giới hạn AI — mục 6.

- [x] AI rà soát/chốt kỹ thuật theo ủy quyền; ghi riêng bằng chứng đối chiếu source và kiểm tra nhất quán tại `data/artifacts/revit65-weeks01-02-spec-20261130.json`; đồng bộ phần hướng dẫn Add-in còn mô tả cơ chế cũ.



**Kết luận cho đúng đầu ra tuần 1–2:** đặc tả kỹ thuật V1 đã được chốt theo ủy quyền. Việc ký/xác nhận hành chính theo quy định nhà trường do người có thẩm quyền thực hiện nếu cần; không tạo chữ ký hoặc gắn trạng thái giảng viên duyệt khi chưa có. Việc đóng đặc tả không đóng các gate chạy Revit/Qwen thật, gói template dùng cho lớp, độ chính xác, bộ cài máy sạch hoặc các giai đoạn sau.



**Tôi tiếp tục tự làm:** audit mô hình đã có theo phạm vi vừa chốt; nhóm cùng công trình, kiểm bản quyền/nguồn khi có chứng cứ; lập manifest, làm sạch thông tin cá nhân, tạo form nhãn và báo cáo thiếu 5 CAL/20 TEST, giữ split theo công trình. Tôi có thể rà soát nhãn phát triển và đề xuất nguồn tải; không giả danh hai người chấm độc lập.



**Bạn chưa cần bổ sung để đóng đặc tả này.** Ở tuần 3–4, phần có thể cần bạn cung cấp là RVT đúng phạm vi có quyền sử dụng và thông tin nguồn không có trong tệp. Khi làm phép đo độc lập theo kế hoạch, cần hai người thật chấm độc lập hoặc điều chỉnh phương án đánh giá được đơn vị đào tạo chấp nhận; AI không tự tạo minh chứng con người này. Cấu hình bí mật nếu cần bổ sung được chủ tài khoản nhập trên máy; không gửi vào chat. Không yêu cầu giải phóng thêm RAM cho lượt đặc tả.



## Chốt các phương án còn lại theo nhiều nguồn · 30/11/2026



**Quyết định hiện hành:** người dùng tiếp tục ủy quyền AI tổng hợp kiến thức và chốt phương án; không cần duyệt lại từng lựa chọn kỹ thuật. Giữ nguyên đầu ra của bảng kế hoạch chính thức, rubric 65 mục và mô hình nguồn. Các dòng dưới đây đóng **quyết định/phương pháp**; số liệu thực nghiệm chỉ được ghi đạt khi có bằng chứng chạy thật. Phần đặc tả tuần 1–2 ở trên vẫn là baseline, mục này cụ thể hóa công việc và cách nghiệm thu tiếp theo.



### 1. Những phương án đã được quyết định



| Mã | Nội dung chốt | Lý do và cách kiểm |

|---|---|---|

| C01 | Giữ bài Revit kiến trúc nhà hai tầng và đủ 65 mục; IFC ARCH–STR là nhánh mở rộng | Khớp đề tài/bảng kế hoạch; không gộp điểm va chạm vào điểm Revit |

| C02 | Đề mẫu dùng bộ quy ước V1; gói khởi tạo chỉ chứa tài nguyên/quy ước được công bố, không chứa bài hoàn thành | Không để nội dung có sẵn tự trở thành bằng chứng kỹ năng; người học vẫn phải tạo mô hình và hồ sơ được chấm |

| C03 | RVT/JSON và fingerprint là nguồn dữ kiện; PDF/ảnh là minh chứng quan sát | Revit views/sheets dùng chung cơ sở dữ liệu mô hình; ảnh đẹp hoặc số đếm view không chứng minh hồ sơ đúng |

| C04 | 18 RVT hiện có giữ làm corpus phát triển; không tự chuyển thành bộ CAL/TEST chính thức | Audit lại đủ 18 báo cáo và byte nguồn; chưa có xác nhận phạm vi vật lý hai tầng/template/nhãn độc lập |

| C05 | Giữ 5 công trình CAL và 20 công trình TEST riêng; train/validation phải ở nhóm công trình khác | Cùng công trình, bản sao, nâng phiên bản và bản sửa phải ở cùng nhóm; không dùng 65 hàng của một công trình như 65 công trình |

| C06 | Đánh giá bằng nguồn đầy đủ, không chỉ tên file hoặc cờ Building Story | Kiểm trệt/lầu/mái, plan/section/3D, công năng, phase/phương án; thiếu chứng cứ thì trạng thái chưa xác nhận |

| C07 | Giữ phép chấm 52 mục bằng dữ kiện xác định, backend tính lại | Đạt toàn điểm/không đạt 0 khi đủ dữ kiện; lỗi đọc/thiếu dữ kiện giữ `null`; không suy từ tên hoặc nhận xét AI |

| C08 | 13 mục có checklist quan sát, giữ đúng mốc 0%/50%/100% của rubric | Chốt được phương pháp cho từng mục; chỉ gán điểm sau khi đã quan sát đủ minh chứng của đúng RVT/hash |

| C09 | AI được duyệt kỹ thuật và nhãn phát triển theo ủy quyền; nguồn nhãn ghi rõ | Không cần chờ giảng viên để phát triển. Nhãn AI không tự đổi thành hai người chấm độc lập hoặc điểm Qwen trong sản phẩm |

| C10 | Chia train/validation/test theo công trình, khóa trước thử nghiệm | Giữ split corpus hiện có; không sửa tập test sau khi xem kết quả; nhóm trùng/biến thể xử lý trước freeze |

| C11 | Qwen3-4B là mô hình chính; base + RAG là hướng phản hồi nền; pilot adapter tách riêng | Model theo yêu cầu đề, tiếp nhận JSON thay vì tự đọc RVT/PDF; không khẳng định thắng đối chứng khi chưa benchmark |

| C12 | Knowledge chứa nguồn, phạm vi áp dụng và giới hạn; truy xuất theo tiêu chí | Nguồn API mô tả dữ kiện; nguồn rubric mô tả phương pháp. Không lấy bài viết trên mạng làm nhãn đúng cho một mô hình chưa xem |

| C13 | Benchmark so Rule-only, Qwen base, base + RAG, adapter pilot và các đối chứng nhỏ | Cùng tập khóa và ngân sách đầu ra; giữ log lỗi/thử lại/OOM, không chỉ chọn các phản hồi thành công |

| C14 | Đóng phương pháp MAE/F1/coverage và ICC(2,1); kết quả thiếu dữ liệu để `null` | Đo đúng loại sai lệch, mẫu số và người chấm; không đổi số test phần mềm thành độ chính xác chuyên môn |

| C15 | Mốc ≥500 phản hồi đã được giảng viên duyệt giữ cho thử QLoRA chính thức | Đây là yêu cầu kế hoạch, không phải định luật của paper QLoRA. Pilot nhãn AI được giữ như thử nghiệm riêng |

| C16 | Không tải/sửa/nâng phiên bản model chỉ để tăng số công trình hoặc làm đạt rubric | Chỉ nhận nguồn có lịch sử/quyền sử dụng rõ; giữ nguyên file gốc, thay đổi trên bản sao và ghi lineage |

| C17 | MongoDB quản lý tài khoản/lớp, Supabase lưu đánh giá private, R2 private giữ tệp | Backend kiểm quyền theo nguồn sở hữu; không phát service key cho frontend hoặc đóng gói vào máy người học |

| C18 | Bàn giao chỉ gọi đạt khi có cài/chạy/khôi phục thật và báo cáo khớp minh chứng | Build thành công, video slide hoặc dữ kiện cũ không thay kiểm Revit/Qwen mới và nghiệm thu máy sạch |



Các quyết định là thiết kế của dự án dựa trên nguồn, không tự mang danh tiêu chuẩn ISO/TCVN hoặc xác nhận của nhà trường. [Bảng Excel tra cứu](../data/exports/revit65_decisions_2026-11-30/BIM_Insight_Chot_phuong_an_2026-11-30.xlsx) chứa bảng chốt, đủ 65 tiêu chí, checklist 13 mục, audit dữ liệu và nguồn. [Bản đọc HTML](../data/exports/revit65_decisions_2026-11-30/CHOT_PHUONG_AN.html) dùng cùng dữ liệu.



### 2. Chuẩn hóa minh chứng cho 13 mục rà soát



[CMU](https://www.cmu.edu/teaching/assessment/assesslearning/rubrics.html) và [Cornell](https://teaching.cornell.edu/teaching-resources/assessing-student-learning/using-rubrics) được dùng làm căn cứ phân biệt tiêu chí, biểu hiện quan sát được và mức thực hiện. Cách áp dụng trong dự án: mỗi quyết định ghi mã tiêu chí, hash RVT/report/rubric, Element/View ID hoặc trang/tờ, điều quan sát, mốc điểm đúng rubric, lý do và nguồn người/AI rà soát. Các checklist dưới đây cụ thể hóa cách thu minh chứng, không thay ngưỡng/trọng số đã khóa.



| Mục | Cần quan sát trước khi cho điểm | Dữ kiện máy chỉ hỗ trợ, không thay quan sát |

|---|---|---|

| D25 | Toàn bộ tờ/PDF đúng khổ; vùng chồng/cắt, thứ bậc tiêu đề và khả năng đọc | Bounds/overlap viewport không phát hiện mọi va chữ/chú thích trong hình |

| D26 | Chuỗi kích thước chính trên plan/section, đối chiếu số đo nguồn và yêu cầu đề | Có Dimension hoặc số đo dương không chứng minh kích thước đủ/đúng |

| D27 | Chữ, tag, ký hiệu, đơn vị và chú giải trên bản xuất | Có TextNote/Tag không chứng minh gắn đúng đối tượng hoặc đọc được |

| D28 | Chi tiết bắt buộc, vị trí gọi và cấu tạo được thể hiện | Có Detail view không chứng minh nội dung/cấu tạo đúng |

| D29 | Hai tầng, bốn phía, hai mặt cắt có một qua thang; crop/cốt/lỗ mở | Bộ đếm view không xác nhận hướng hoặc vị trí cắt |

| D30 | Bảng cửa đi/cửa sổ/phòng, field/filter/đơn vị và đối chiếu danh mục nguồn | Có schedule không chứng minh đủ type hoặc đúng filter |

| D31 | Danh mục toàn bộ bộ tờ, mặt bằng trần, bảng và phần giải trình | Không chấm lại bố cục D25; kiểm sự đầy đủ và liên kết hồ sơ |

| M29 | Plan/section/3D xác nhận hai tầng vật lý, công năng, datum và phase/phương án | Hai cờ Building Story hoặc marker không chứng minh đúng phạm vi |

| M30 | Nút tường–sàn–mái ở section/3D; phân biệt tiếp giáp có chủ ý và lỗi | Bounding box/chỉ số giao không tự chứng minh tiếp giáp sai |

| M31 | Type/vị trí/cốt/hướng mở cửa và tương quan Room theo đề | Host và kích thước dương không chứng minh sử dụng phù hợp |

| M32 | Plan/section/3D và thuộc tính thang, tầng nối, bậc/vế/chiếu nghỉ/lan can theo đề | Có Stair không chứng minh cấu tạo, kết nối hoặc đáp ứng đề |

| M33 | Category/type/tham số và lớp cấu tạo tường/sàn/mái/cửa | Không suy đúng kỹ thuật từ tên type hoặc vật liệu có tên |

| M34 | Mở đúng RVT/hash, tìm được ID minh chứng, truy vết và giải thích cách sửa | Hash chứng minh cùng byte nguồn, không chứng minh tác giả hiểu bài |



**Quy tắc duyệt đã chốt:** quan sát đủ mà sai rõ thì 0; khớp mô tả trung gian thì 50%; đủ mô tả cao nhất thì 100%; không đủ quan sát thì `null` và ghi chính xác thiếu gì. Không thưởng điểm vì có checklist, có số đếm hoặc tìm được một tài liệu tham khảo. Dùng [Project Views](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-DocumentPresent/files/GUID-8B1294DC-617E-48F9-AC18-A998F43384C9.htm) và [Sheets](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-DocumentPresent/files/GUID-3F663CC2-A83E-409F-94F8-ACE7737AE59C.htm) của Autodesk để xác định ý nghĩa đối tượng và quan hệ view/tờ; các trang này không ban hành điểm 0/50/100 của đề tài.



### 3. Dữ liệu và nhãn: quy trình đã chốt



1. Nhận file gốc và ghi URL/nguồn, quyền dùng trong nghiên cứu/train/evaluation, quyền phát hành riêng. Tải miễn phí hoặc xem được công khai chưa đủ để gắn quyền train/phát hành. File chưa rõ quyền chỉ nằm vùng intake local; không tự tải lên cloud hoặc đưa vào bộ phát hành.

2. Gắn `original_building_id`; kiểm cùng byte, version GUID, ID vật lý và hình học/vị trí, sau đó rà biến thể gần giống. Bản sửa/nâng phiên bản của cùng một công trình phải giữ một nhóm. Không chứng minh độc lập chỉ bằng tên file hoặc hash khác nhau.

3. Xác nhận RVT 2027, scope hai tầng, template và nguồn ổn định; xuất native JSON, kiểm contract 2.2 và bridge 2.1 như đặc tả. Nếu không thể xác nhận scope thì chỉ dùng development, không ép vào CAL/TEST chính thức.

4. Thu minh chứng theo rubric. Nhãn phát triển do AI rà soát có `provenance=ai`, người/AI rà soát và căn cứ. Mục thiếu dữ kiện giữ `null`. Hai người chấm thật, làm riêng và chưa thấy điểm máy/điểm người kia, mới dùng cho phép đo độc lập trong kế hoạch.

5. Giữ 5 CAL để hiệu chỉnh rồi khóa; 20 TEST là công trình khác, không dùng sửa rule/prompt/chọn checkpoint. Train/validation là nhóm khác; khi dữ liệu mới đủ, chia theo nhóm với seed cố định và lưu freeze/checksum. [GroupShuffleSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html) là căn cứ cách tách nhóm; dự án vẫn phải kiểm giao nhóm/biến thể và không coi nhiều lần random split là các tập test độc lập.

6. Xuất payload train theo allowlist, bỏ tên người, đường dẫn máy, email/token và chuỗi tự do không cần thiết. RVT và ảnh gốc không mặc nhiên đã ẩn danh; giữ local theo quyền đã cấp. Không sửa nhãn test theo dự đoán Qwen.



**Nguồn mô hình đã kiểm tra đường dẫn:** [Autodesk sample Revit 2027](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-GetStarted/files/GUID-61EF2F22-3A1F-4317-B925-1E85F138BE88.htm) có các mẫu kiến trúc; [Autodesk Learn](https://www.autodesk.com/learn/ondemand/tutorial/sample-project-files) có tài nguyên thực hành; [Pacific Continental Residence](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-GetStarted/files/GUID-8D515481-AF33-4C33-9DBC-962D4E969D6A.htm) là ứng viên khảo sát. Đây là nguồn ứng viên, không phải xác nhận đã tải/đủ hai tầng/có quyền train/phát hành. Snowdon/MEP/Structure riêng hoặc family thư viện không tự thay một bài kiến trúc hai tầng hoàn chỉnh. Một sample qua nhiều phiên bản không tạo thành nhiều công trình test.



**Audit mới ngày 30/11:** 18/18 report và byte RVT nguồn hợp lệ; split 10/4/4 được giữ nguyên và kiểm freeze đạt. Có 18 nhóm theo danh tính/hash đang khai báo, chưa phải 18 công trình đã được chứng nhận độc lập. Cờ Building Story nằm trong 3–8; không suy từ đó số tầng vật lý. Chưa có mô hình nào đủ hồ sơ phạm vi/template để nhận slot CAL/TEST chính thức. Có 234 điểm rà soát còn `null`; các nhãn phản hồi AI và dữ liệu chuẩn bị train không làm chúng tự trở thành điểm đã chấm. `data/inputs` có 5 RVT khác byte; khác byte không có nghĩa là 5 công trình. [Audit thật](../data/exports/revit65_decisions_2026-11-30/acceptance/acceptance-summary.json) và [form gắn nguồn](../data/exports/revit65_decisions_2026-11-30/acceptance/review-templates.json) đã xuất mới, không sửa corpus cũ.



**Độ phủ tính điểm được tách riêng:** corpus development hiện có 876/936 mục tự động có điểm, tương đương **93,59%**, và 60 mục tự động `null`. Cả 60 có dữ kiện đọc hoàn tất nhưng quần thể bằng 0, dưới `minimum_population=1`; không phải 60 lỗi đọc. Các nhóm thiếu là D08–D10 (Sheet), D22 (Tag), M17–M19 (Room), M20–M22 (cửa/kích thước). Giữ cách chấm của rubric đã khóa, không tự cho điểm hoặc đổi `null` thành 0. Coverage toàn bộ 65 mục của export cũ là 876/1.170, khoảng 74,87%, do tính cả 234 mục thủ công; không dùng mẫu số đó thay coverage 52 mục. [Phép tính riêng 52 mục](../data/exports/revit65_decisions_2026-11-30/automatic52-metrics.json) và [60 nguyên nhân](../data/exports/revit65_decisions_2026-11-30/automatic-null-reasons.csv) ghi rõ phạm vi. Đây là tỷ lệ đủ điều kiện tính điểm trên corpus phát triển, không phải độ chính xác so với nhãn hoặc kết quả trên 20 TEST.



### 4. Đánh giá: công thức, mẫu số và mục tiêu nội bộ



- **MAE:** trung bình sai lệch tuyệt đối giữa điểm máy và mỗi người chấm; báo cả đơn vị điểm và bản chuẩn hóa theo `max_points`. Không gộp điểm 1 và 2 như cùng trọng số nếu không nêu cách chuẩn hóa. Chỉ tính trên cặp có dữ kiện hợp lệ, đồng thời luôn báo coverage để không che các mục `null`. Căn cứ định nghĩa: [MAE](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mean_absolute_error.html).

- **F1:** lớp dương là đạt toàn điểm ở 52 mục tự động; ghi TP/FP/FN và F1 từng tiêu chí, macro và pooled. Tiêu chí không có mẫu dương cả ở dự đoán và nhãn thì F1 không xác định; không tự ghi 1. Báo số tiêu chí F1 tính được và số mẫu. Căn cứ: [F1](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html).

- **Coverage:** số mục tự động có kết quả / toàn bộ số mục phải đọc (`52 × số công trình`); báo riêng độ phủ nhãn và số cặp so sánh được. `null` không biến thành 0 để tăng số mẫu hoặc loại âm thầm khỏi mẫu số.

- **ICC:** dùng `ICC(2,1)` theo hai chiều ngẫu nhiên, một người chấm, absolute agreement, trên cùng các công trình có hai điểm đầy đủ; ghi rõ đo phần điểm nào. Nếu chỉ chấm một phần thì không gọi là tổng 100. [Koo & Li (2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/) hướng dẫn lựa chọn dạng ICC và diễn giải theo khoảng tin cậy. Code hiện trả point estimate và lý do chưa có CI; chưa được diễn giải một giá trị đơn lẻ thành đã chứng minh độ tin cậy tốt.

- **Phản hồi AI:** đo đúng định dạng JSON, đúng mã tiêu chí, citation hợp lệ và bám nguồn, phát biểu không có căn cứ, nhận biết thiếu dữ kiện và mức hữu ích của hướng sửa. Hai vòng đánh giá tách biệt: validator tự động kiểm định dạng/ID/phạm vi nguồn; đánh giá nội dung cần đối chiếu thật, không dùng Qwen tự chấm Qwen làm kết quả độc lập duy nhất.

- **Thời gian/tài nguyên:** báo cold load riêng, thời gian sinh/validate/retry, p50/p95 khi đủ lượt, RAM/VRAM đỉnh, số timeout/OOM và tổng số yêu cầu. Không lấy lượt cache nhanh nhất hoặc một lượt thành công làm tốc độ toàn hệ thống.



**Mục tiêu nghiên cứu nội bộ chốt trước bộ test mới:** coverage phần tự động ≥95%; macro F1 ≥0,90 ở các tiêu chí có thể tính, kèm số lượng và phân bố nhãn; MAE chuẩn hóa ≤0,10 trên các cặp được chấm; JSON/ID/citation của **output được chấp nhận** phải hợp lệ 100%, còn tỷ lệ thành công trên toàn bộ yêu cầu phải báo riêng. Mục tiêu phát biểu không có căn cứ ≤5% trên tập phát biểu đã rà soát. Đây là mục tiêu dự án, chưa phải kết quả đo hoặc ngưỡng do các nguồn ban hành. Không coi đạt các con số này là chứng nhận an toàn thiết kế hoặc thay yêu cầu 20 TEST và hai người chấm. Nếu thiếu nhóm lớp, CI hoặc nhãn cần thiết, ghi hạn chế và không công bố nghiệm thu chuyên môn.



### 5. Phản hồi Qwen và train: phương án đã chốt



- Pin `Qwen/Qwen3-4B`, revision `1cfa9a7208912126459214e8b04321603b3df60c`; không đổi trọng số/tokenizer/adapter cũ trong lượt chốt này. Theo [model card chính chủ](https://huggingface.co/Qwen/Qwen3-4B), dùng chế độ non-thinking cho nhánh phản hồi có cấu trúc; vẫn kiểm output thay vì mặc định model luôn trả đúng JSON. Cấu hình sinh benchmark phải lưu rõ; không đổi cấu hình phục vụ hiện hành chỉ để theo một ví dụ tài liệu.

- Rule Engine quyết định 52 điểm máy. Qwen nhận JSON/rubric/minh chứng và nội dung Knowledge đã truy xuất, viết giải thích tiếng Việt và hướng sửa; không được đổi điểm, phát sinh Element ID hoặc tự khẳng định tuân thủ quy chuẩn. [RAG](https://arxiv.org/abs/2005.11401) là căn cứ phương pháp truy xuất tri thức, không bảo đảm mọi câu sinh đều đúng.

- Nhánh base hiện có tối đa 2 thẻ Knowledge cho mỗi lượt, ngân sách context được kiểm. Nhánh adapter một tiêu chí giữ prompt compact đã train; không thêm RAG làm đổi phân phối prompt của adapter một cách âm thầm. Tổng thể đọc đủ 65 mục nhưng ưu tiên tối đa 4 vấn đề; phải nêu phần chưa chấm.

- Đối chứng giữ `Qwen2.5-3B-Instruct` và `Llama-3.2-3B-Instruct`; kiểm quyền tải/sử dụng và phù hợp tiếng Việt trước benchmark, không tải thêm trọng số lớn trong lượt tổng hợp này. [Qwen2.5](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) và [Llama](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) có model card riêng; không gắn kết quả của model khác vào Qwen3-4B.

- Thử QLoRA chính thức chỉ sau gate ≥500 cặp phản hồi đã được giảng viên duyệt theo kế hoạch, có split/rights/provenance hợp lệ. [QLoRA](https://arxiv.org/abs/2305.14314) là căn cứ kỹ thuật giảm chi phí tinh chỉnh; paper không chứng minh laptop này đủ RAM/VRAM hoặc quy định 500 cặp. Pilot hiện có giữ làm thử nghiệm nhãn AI; không train lại hoặc kích hoạt adapter mới chỉ để đóng tiến độ.



### 6. Bảo mật, bàn giao và việc còn phải thực hiện



Chốt giữ R2 private theo [tài liệu Cloudflare](https://developers.cloudflare.com/r2/buckets/public-buckets/) và tách quyền dữ liệu theo backend tin cậy; [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) là căn cứ kiểm chính sách ở database, không thay kiểm quyền lớp/sở hữu ở API. Không thay cloud configuration, không công khai bucket, không gửi secret hoặc upload mô hình trong lượt này.



**Thứ tự thực hiện tiếp theo đã quyết định, không cần xin duyệt lại:** (1) hoàn thiện gói bài khởi tạo và minh chứng native khi tài nguyên đáp ứng; (2) tiếp nhận/kiểm phạm vi, quyền và lineage mô hình mới; (3) thu/rà soát minh chứng, gán nhãn đúng provenance; (4) khóa CAL/TEST và tập train/validation; (5) chạy benchmark nền/RAG, chỉ train chính thức khi gate dữ liệu đạt; (6) chạy đánh giá độc lập và cài/chạy/khôi phục trên môi trường nghiệm thu. Tài nguyên thiếu thì giữ nguyên ngưỡng an toàn và tiếp tục việc nhẹ; không tắt ứng dụng của người dùng hoặc giả chạy thành công.



**Còn thiếu bằng chứng thực tế:** 5 CAL, 20 TEST đúng phạm vi và được xác nhận; hai bộ nhãn người thật độc lập; 500 phản hồi được duyệt đúng điều kiện train chính thức; capture Revit mới sau sửa DLL, Qwen/RAG GPU mới và nghiệm thu máy sạch. Tôi tự xử lý mọi phần đặc tả, chuẩn hóa, công cụ, audit và nhãn phát triển có đủ minh chứng. Nguồn mô hình ngoài máy, quyền do chủ sở hữu cấp, dữ liệu quan sát còn thiếu và danh tính hai người chấm không tự sinh từ tài liệu Internet. Không tạo yêu cầu bạn duyệt lại phương pháp; chỉ báo chính xác hồ sơ thực tế thiếu khi tới bước cần dùng.



**Bằng chứng lượt này:** `data/artifacts/revit65-acceptance-20261130.json`, bộ tra cứu/nguồn tại `data/exports/revit65_decisions_2026-11-30/`, biên bản chốt `data/artifacts/revit65-decisions-20261130.json`. Không có thay đổi điểm, file RVT, corpus/split/model/adapter đã khóa hoặc dữ liệu cloud.



**Kiểm tra phần mềm ngày 30/11:** 98 test liên quan acceptance/dataset/Knowledge/nhãn theo ủy quyền/bridge kế hoạch đạt trong 21,84 giây. Excel đã mở lại kiểm cấu trúc 9 sheet, đủ 65 dòng tiêu chí, 13 checklist và 234 dòng độ sẵn có minh chứng; tham chiếu nguồn của 65 mục đều phân giải được. Các kiểm tra này không xác nhận layout bằng Excel desktop, không thay phép đo độ chính xác hoặc lượt Revit/Qwen mới.



## Quyết định chốt CAL/TEST và bỏ điều kiện tiếp nhận theo Building Story · 01/12/2026



Theo chỉ đạo mới của người dùng, đã chốt **5/5 CAL**: CAL1, CAL2, CAL5, CAL6, CAL7; **2/20 TEST**: 27.rvt và 24.rvt, còn **18 công trình TEST** cần bổ sung. Building Story không còn là điều kiện nhận dữ liệu vào CAL/TEST hoặc khớp template. Chấp nhận bài có lỗi/thiếu hồ sơ để kiểm tra việc chấm; giữ nguyên 65 tiêu chí, điểm M01 hiện có, thiếu dữ kiện và provenance nhãn. Chốt thành viên tập dữ liệu không có nghĩa xác nhận đủ công năng, có điểm chuẩn độc lập hoặc đạt độ chính xác.



**Bộ tại mốc 01/12 (giữ làm lịch sử):** [danh sách và RVT–JSON](../data/exports/revit65_cal_test_2026-12-01/BO_CAL_TEST_DA_CHOT.html), [manifest](../data/datasets/revit65_cal_test_2026-12-01/manifest.json), [quyết định/khóa chia tập gắn hash](../data/datasets/revit65_cal_test_2026-12-01/split-freeze.json), [25 vị trí CAL/TEST](../data/exports/revit65_cal_test_2026-12-01/slots.csv), [audit mới](../data/exports/revit65_cal_test_2026-12-01/acceptance/acceptance-summary.json). Năm nguồn CAL lần lượt chiếm CAL-001…005; 27/24 chiếm TEST-001/002. TEST-003…020 còn trống. Gói này thay vai trò lựa chọn hiện hành của manifest tiếp nhận cũ; giữ nguyên mọi tệp và biên bản cũ để truy vết.



**Đã kiểm:** 7 cặp report–RVT khớp SHA-256, marker khớp nguồn; audit chia tập mới xác nhận 7 vị trí `ready` theo quyết định nhận dữ liệu, 18 vị trí `missing`. Đối chiếu cả 18 nguồn phát triển cũ và 7 nguồn mới cho 25 nhóm nguồn, không có xung đột split/hash hoặc chữ ký vật lý chính xác; không suy từ việc khác hash rằng mọi công trình đã được chứng minh độc lập kiến trúc. Bộ tiếp nhận chỉ áp dụng ngoại lệ khi quyết định người dùng, nguồn, report, origin, vị trí và split cùng khớp biên bản đã khóa. File sai hash/quyền, trùng nguồn, đổi split hoặc TEST từng dùng hiệu chỉnh vẫn bị chặn. CAL phải có quyền hiệu chỉnh, không chỉ quyền đánh giá. 98 test liên quan tiếp nhận/template/capture/dataset đạt sau thay đổi; tự kiểm việc chạy lại từ chối bộ xuất thiếu tệp/checksum/biên bản. Trang danh mục kiểm ở 1440/820/390 px, đúng 7 vị trí và 20 liên kết, điều hướng manifest đạt; không có lỗi console hoặc request Internet. [Biên bản kiểm định](../data/artifacts/revit65-cal-test-verification-20261201.json).



**Giới hạn và việc tiếp theo:** TEST 27/24 không dùng hiệu chỉnh/train/chọn checkpoint, đồng thời ghi rõ đã từng xem phục vụ tiếp nhận và có nhận xét AI trước khóa, không gọi là dữ liệu hoàn toàn chưa từng xem. Còn 91 điểm rà soát trong 7 report native chưa chấm; 12 nhận xét AI trước đây của 27/24 giữ riêng để tham khảo. Chưa có hai bộ chấm độc lập hoặc MAE/F1/ICC/độ chính xác; không sửa các điểm thiếu thành 0 hoặc tự nhận nhãn AI là người chấm độc lập. Quyền dùng nguồn theo xác nhận đã có của người dùng được giữ, chưa công khai bản vẽ/mô hình. Tiếp theo rà 13 mục và thực hiện hiệu chỉnh trên CAL, nhận thêm 18 TEST khác công trình, khóa trước đánh giá. Chưa chạy train/adapter/cloud trong lượt chốt này.



## Bổ sung bộ hiệu chỉnh từ D:\CAL · 01/12/2026



**Lịch sử trước quyết định chốt cùng ngày:** phần này giữ nguyên kết quả tiếp nhận theo điều kiện cũ. Trạng thái tại mốc 01/12 là **5 CAL đã chốt, 2 TEST đã chốt, còn 18 TEST**; cập nhật hiện hành ở mục tiếp nhận TEST ngày 02/12; số `0/5` của audit cũ không phải trạng thái lựa chọn mới.



**Đã tiếp nhận thực tế:** bảy tệp `CAL1.rvt`–`CAL7.rvt`, giữ nguyên tại `D:\CAL` và sao chép có kiểm SHA-256 vào `data/inputs/calibration_candidates/libraryrevit-2026-12-01/received/`. Đã dùng Revit 2027 mở/nâng cấp trên bản sao, xuất JSON native 2.2, JSON kế hoạch 2.1, inventory và bản vẽ nguyên trạng cho cả 7/7. Xác nhận quyền Library Revit đã có của người dùng được gắn với hash từng tệp, không yêu cầu duyệt lại; chưa xác minh được URL riêng của các tệp đã đổi tên hoặc quyền phát hành công khai.



**Bộ mới:** [mở danh mục RVT–JSON–minh chứng](../data/exports/revit65_calibration_2026-12-01/MO_BO_HIEU_CHINH.html), [manifest hiệu chỉnh riêng](../data/datasets/revit65_calibration_2026-12-01/manifest.json), [lựa chọn/căn cứ từng nguồn](../data/exports/revit65_calibration_2026-12-01/selection.json), [audit tiếp nhận](../data/exports/revit65_calibration_2026-12-01/acceptance/acceptance-summary.json). Năm nguồn dưới đây được dành **chỉ cho hiệu chỉnh có điều kiện**, không đưa vào train/validation/test và không sửa corpus 18 RVT hoặc các ứng viên đánh giá 27/24.



| Vai trò dự kiến | Tệp nguồn | Vai trò marker: trệt / lầu / mái | Ca hiệu chỉnh, giới hạn nguồn |

|---|---|---|---|

| CAL-001 | CAL1.rvt | 694 / 221394 / 221489 | Có 23 Room native; plan/section cho hai tầng. Chưa xác nhận riêng công năng ngủ của các phòng ODA; 0 Sheet/Schedule, 4 cờ Story. |

| CAL-002 | CAL2.rvt | 13071 / 15913 / 201100 | Hai tầng trong elevation/3D; có bếp, giường, vệ sinh. 0 Stair/Room/Sheet; mái là Floor, không đổi category. 6 cờ Story; đường đi giữa tầng chưa xác nhận. |

| CAL-003 | CAL5.rvt | 311 / 694 / 337628 | Nhà hẹp, ba không gian ngủ trong plan, thang nối hai tầng rõ trong section; 0 Room/Sheet/Schedule; 3 cờ Story. |

| CAL-004 | CAL6.rvt | 355 / 2607 / 140081 | Hai tầng và mái dốc; 21 Schedule, 28 mảnh Floor không có nghĩa là 28 tầng; 0 Room/Sheet. Còn rà khu bếp; 5 cờ Story. |

| CAL-005 | CAL7.rvt | 13071 / 15913 / 197128 | Có một Sheet; mái dốc, thang và hai tầng trong section. Vách/phân khu ngủ chưa rõ; datum lầu 4000 khác datum sàn 3400 mm; 5 cờ Story. |



**Dự phòng:** CAL3 có 25 Sheet nhưng A101 trống viewport và section đã xem chưa xác nhận đủ hai tầng sử dụng; giữ để khảo sát thêm. CAL4 trùng hoàn toàn byte `D:\1\31.rvt`, gom cùng lineage, không tính là công trình mới; chỉ có hai Level và chưa có Level mái riêng để gắn ba vai trò mà không thay nguồn. Không chọn chỉ vì nhiều Sheet hoặc tên tệp CAL.



**Marker và bản vẽ:** đã chạy lại Revit thật cho cả năm nguồn chính, chỉ ghi marker trên bản sao mới. Bộ xác minh kiểm ba ID Level, từng cờ Level/cao độ, toàn bộ facts/52 hàng máy và chữ ký vật lý không đổi so với baseline 2027; không chứng minh không có thay đổi ngữ nghĩa từ mọi phiên bản Revit cũ trước nâng cấp. Năm bản marker xuất **91 PNG, PDF một trang** của CAL7; bốn nguồn còn lại không có Sheet nên PDF bộ tờ không áp dụng. Toàn bộ bảy baseline có 162 PNG/PDF 21 trang; CAL3/CAL4 chỉ xuất tối đa 10 Sheet mỗi nguồn, không gọi đó là PDF toàn bộ bộ tờ. Ảnh giữ nguyên chữ/khung tên và ở private, chưa ẩn danh để công khai.



**Kết quả tiếp nhận so với gate tuần 3–4:** 5/5 cặp report–RVT trong manifest hợp lệ, khớp SHA-256, không có lỗi audit manifest; có **5 ứng viên hiệu chỉnh đã chuẩn bị**, nhưng **0/5 slot CAL chính thức sẵn sàng**. Cả năm vẫn có 3–6 cờ Building Story thay vì đúng hai và phạm vi đầy đủ/phase/phương án chưa xác nhận hết. Marker hợp lệ không thay điều kiện này. Các thiếu sót mô hình được giữ làm ca hiệu chỉnh, không sửa cờ/hình học/điểm để đạt gate. Còn 65 điểm rà soát của năm nguồn (5 × 13) là null; chưa có hai bộ chấm độc lập, MAE/F1/ICC hoặc tổng /100. Không có train/adapter/cloud write mới. Không dùng các bản đã xem hiệu chỉnh làm TEST độc lập về sau.



**Cách dùng ngay:** mở danh mục, vào mục CAL tương ứng, lấy đúng **RVT 2027 phải nhập cùng JSON này** và **JSON 2.1 nhập app**, nhập ở màn hình Revit 65. Đừng ghép JSON marker với RVT gốc ở `D:\CAL`. Các cặp đã qua validator/source binding offline; chưa xác nhận lượt import bằng tài khoản thật. Bước tiếp là rà đủ phạm vi/phương án và 13 mục bằng chứng, xác định ca đạt/không đạt/thiếu dữ kiện rồi khóa bộ hiệu chỉnh; không tạo điểm hoặc giả người chấm để đóng tiến độ.



**Kiểm định bàn giao:** 65 test liên quan controller/quyền sở hữu tiến trình/capture/acceptance đạt; kiểm lại 7 baseline và 5 marker, byte 7 nguồn gốc, rubric/corpus khóa và 72 tệp bàn giao 27/24. Báo cáo local đã kiểm bằng Playwright/Chrome ở 1440/820/390 px: 26 ảnh, 68 liên kết, điều hướng CAL5, không lỗi console hoặc request Internet. Rà soát AI độc lập phát hiện một điều kiện tiếp tục hộp thoại GRAITEC quá rộng; đã tái hiện rồi sửa bằng toàn bộ thông báo chính xác, có ca từ chối updater khác và phát lại đúng nội dung CAL6 đã ghi. Không mở lại Revit chỉ để thử hộp thoại. [Biên bản/hash/phạm vi kiểm](../data/artifacts/revit65-calibration-intake-20261201.json) ghi giới hạn nghiệm thu.



## Gắn marker và xuất bản vẽ nguyên trạng · 01/12/2026



**Đã hoàn tất lượt native:** Revit 2027 đã mở, gắn marker và xuất trên hai bản sao mới. [Bộ bàn giao RVT–JSON–bản vẽ](../data/exports/revit65_marker_original_2026-12-01/MO_KET_QUA.html), [biên bản từng tệp/hash](../data/exports/revit65_marker_original_2026-12-01/delivery.json) và [nhật ký native](../data/exports/revit65_marker_original_2026-12-01/native-run.json) ghi kết quả thật; các lượt thiếu RAM/lỗi khóa tệp trước đó giữ làm lịch sử.



| Nguồn | Vai trò Level trong marker | Đầu ra nguyên trạng | Giới hạn còn giữ |

|---|---|---|---|

| 27.rvt | Trệt/lầu `311`, `694`; mái `354072` | 27 PNG và PDF native 9 trang, đủ 9 Sheet của nguồn | Cờ Building Story vẫn 4; marker hợp lệ không làm điều kiện đúng hai cờ đạt |

| 24.rvt | Trệt/lầu `311`, `694`; mái `354146` | 12 PNG; PDF bộ tờ không áp dụng vì nguồn có 0 Sheet | Cờ Building Story vẫn 3; Revit báo thiếu tham chiếu ngoài, tiếp tục bằng nội dung đã lưu/cache, không tự relink |



**Kiểm nguồn:** SHA-256 hai RVT gốc trong `D:\1` và bản native đầu vào không đổi. Từng cờ/cốt Level, ID và bố trí hình học, facts và toàn bộ 52 hàng máy khớp baseline. Chỉ marker được ghi vào bản sao; không sửa mô hình, chữ/khung tên hoặc điểm để làm đạt tiêu chí. Hai bản sao có hash mới nên JSON mới phải ghép đúng RVT trong cùng bộ, không dùng RVT gốc thay thế.



**Nhận xét AI và phạm vi:** mỗi JSON cá nhân giữ 6 nhận xét AI có điểm từ lượt trước và 7 mục còn `null`, kèm hash bản nhận xét cũ, report/RVT cũ–mới và biên bản đối chiếu. Không chấm thêm trên ảnh mới, không tạo tổng /100 hoặc hàng train mới; rubric và manifest 18 nguồn giữ nguyên. Hai marker xác minh được không đồng nghĩa hai mô hình đã đủ điều kiện CAL/TEST hoặc đạt bài chuẩn. 14 mục thiếu căn cứ cần lượt rà soát riêng trên bản xuất mới.



**Bản sửa và kiểm chứng:** sửa cách đọc hash khi Revit giữ handle ghi (`FileShare.ReadWrite`); nhận đúng nút tiếp tục của hộp thoại thiếu tham chiếu và giữ tên hộp thoại trước khi đóng để truy vết. Hai lỗi marker trước sửa có log, sau sửa cả hai qua bộ xác minh capture. Corpus build đạt 0 warning/0 error; chạy lại 103 test Python đạt trong 31,61 giây và 18 kiểm tra corpus đạt. Kiểm HTML ở 1440/820/390 px, 54 liên kết local và 4 ảnh đại diện: không lỗi trang, không tràn ngang. Đã xem ảnh Sheet/mặt cắt và PDF thật trong Chrome; không suy thành đã import bằng tài khoản app thật. DLL Add-in cài sẵn chưa được phát hành lại trong lượt này; bản native dùng DLL build riêng của tác vụ.



## Tiếp nhận 27/24 và rà soát AI theo nguồn · 01/12/2026



**Nguồn đã được người dùng xác nhận:** “tôi được cấp và chúng là 2 công trình khác nhau”. Ghi thành attestation gắn hash của đúng `27.rvt` và `24.rvt`, cho phép xử lý nội bộ theo ủy quyền; không tự tạo tác giả/link/giấy phép công khai. Kiểm byte RVT gốc và bản 2027 vẫn khớp; giữ nguyên rubric, corpus 18 nguồn/split 10/4/4 và adapter.



**Đã thực hiện trong lượt này:** tạo manifest tiếp nhận hai ứng viên bảo lưu cho đánh giá, rà soát đủ 13 mục mỗi mô hình và xuất **26 nhận xét AI: 12 mục có điểm, 14 mục giữ null**. Nhãn có reviewer AI, mốc đúng rubric, hash RVT/report/rubric và ID cấu kiện/view. Đây là nhãn kỹ thuật theo ủy quyền, không phải hai người chấm độc lập; `train_eligible=false`, không tạo hàng train mới hoặc gán slot CAL/TEST chính thức.



| Nội dung | 27.rvt | 24.rvt |

|---|---|---|

| 52 mục tự động | 49 mục có điểm, giữ nguyên từ native | 45 mục có điểm, giữ nguyên từ native |

| Mục AI có điểm | D28, D30, D31, M29, M32, M33 | D28, D29, D30, D31, M32, M33 |

| Mục còn null | D25–D27, D29, M30, M31, M34 | D25–D27, M29–M31, M34 |

| Căn cứ lỗi thang | Stair 362835 tham chiếu đỉnh mái 6600 mm thay tầng trên 3300 mm; actual 19/desired 37 bậc, warning không đạt đỉnh; mốc 50% vì tuyến được dựng nhưng phối hợp cốt còn lỗi | Stair 366170 nối 0–3000 mm, 17 bậc, có railing nhưng warning tread=180 mm nhỏ hơn Minimum Tread Depth của chính type; mốc 50%, không gán ngưỡng quy chuẩn bên ngoài |

| Khác biệt phạm vi và điểm | Vẫn là hai tầng vật lý; mặt bằng được xem chỉ có một không gian ngủ, khác yêu cầu tối thiểu hai phòng ngủ nên M29=0 trong nhãn AI. Không coi đây là bài mẫu đạt chuẩn | Hai tầng và công năng quan sát được; toàn bộ phase/design option chưa được xác nhận nên M29 giữ null |



Các nhãn 0 do vắng thành phần bắt buộc chỉ dùng khi danh mục native đã đọc hoàn tất và có yêu cầu tương ứng trong đề (chi tiết, bảng, bộ tờ); không biến lỗi đọc/thiếu quần thể thành 0 hoặc suy điểm đạt từ đếm đối tượng. M33 dùng căn cứ phần mái thực tế được dựng bằng Floor trong khi đề yêu cầu native RoofBase; không sửa category nguồn để đổi điểm. Những việc cần PDF nguyên trạng, cung mở, ý đồ tiếp giáp hoặc giải trình người học được giữ null và ghi rõ phần thiếu.



**Gói dùng được ngay:** [báo cáo tiếp nhận có liên kết JSON–RVT](../data/exports/revit65_candidate_intake_2026-12-01/TIEP_NHAN_27_24.html), [Excel](../data/exports/revit65_candidate_intake_2026-12-01/BIM_Insight_Tiep_nhan_va_nhan_AI_27_24_2026-12-01.xlsx), [26 nhãn và căn cứ](../data/exports/revit65_candidate_intake_2026-12-01/manual-ai-reviews.json), [cảnh báo native](../data/exports/revit65_candidate_intake_2026-12-01/native-findings.json). Hai JSON `private/app-import/<mã>/review-ai-plan-2.1.json` có thể nhập ở Revit 65 cùng RVT 2027 khớp hash được liên kết trong báo cáo. Đây là nhận xét AI local; không tự ghi điểm lớp hoặc đổi 52 kết quả máy. Tổng /100 vẫn null vì chưa đủ 65 điểm thành phần.



**Template và ảnh nguyên trạng — ghi đúng giới hạn:** đã chuẩn bị job gắn vai trò trệt/lầu/mái dựa đúng Level ID đã xem, chỉ trên bản sao; không sửa cờ Building Story, hình học hay điểm máy. Bổ sung `PrivateOriginalRenders` vào công cụ native để giữ nguyên tên view/số tờ/chữ cho rà soát D25/D27; mặc định cũ vẫn dùng bản che chữ, metadata của chế độ mới ghi `anonymized=false`, `sanitized_copy=false`, private. Policy test đã thấy đỏ ở cấu hình chưa hỗ trợ rồi xanh 18 kiểm tra; build corpus thành công, 0 warning/0 error.



**Lịch sử trước lượt tiếp tục:** 27 từng bị bộ chặn RAM dừng tại `open_private_copy`; log chung chưa phân biệt do working set hay dự phòng hệ thống. 24 và hai lượt nền từng bị chặn trước mở dưới 4 GiB. Các lượt này chưa tạo được bản marker/PDF và vẫn được giữ ở [lượt xuất hình cũ](../data/exports/revit65_candidate_intake_2026-12-01/native-full-render-attempt.json) và log `.local`. **Lượt tiếp tục đã gắn marker và xuất thành công cả hai**, ghi ở mục mới ngay trên và [native-progress.json hiện hành](../data/exports/revit65_candidate_intake_2026-12-01/native-progress.json). Không đóng ứng dụng người dùng hoặc hạ dự phòng RAM 2 GiB.



**Kiểm định và bước tiếp:** audit kỹ thuật mới xác nhận 2 report/2 byte nguồn; chưa đủ 5 CAL, 20 TEST, hai bộ nhãn độc lập hoặc 500 phản hồi theo gate train chính thức. Có 83 test liên quan native/template/acceptance/dataset/nhãn theo ủy quyền và 20 ca hồi quy xác minh capture; không diễn giải thành độ chính xác chuyên môn. Bộ xác minh mới yêu cầu đúng ba vai trò Level, nguyên vẹn cờ từng Level, 52 hàng tự động/facts và chữ ký vật lý; mỗi PNG phải đúng view, tồn tại và khớp hash; PDF phải đủ sheet ID và số trang. Trường hợp không có sheet như 24 được ghi PDF không áp dụng; xuất hình thiếu được ghi `partial_render_evidence`, không nhận như đã hoàn tất. Đồng bộ lời giải thích của 12 dòng có điểm với căn cứ AI, không giữ lời “chưa đủ căn cứ” cũ. Phần gắn marker và xuất hình đã hoàn tất trong lượt tiếp tục; bước sau là rà soát 14 mục còn null trên minh chứng mới và xác minh điều kiện tiếp nhận trước khi khóa bộ test. Không dùng 27/24 hiệu chỉnh rule/prompt hoặc train.



## Rà soát 14 RVT còn lại trong D:\1 · 30/11/2026



Đã kiểm kê, trích ảnh xem trước nhúng và thử mở **đủ 14 tệp chưa thuộc corpus 18 nguồn cũ**. Mỗi lượt chạy Revit 2027 trên bản sao, giới hạn 6 GiB cho tiến trình và giữ dự phòng RAM hệ thống 2 GiB. **11/14 tệp có native JSON hợp lệ**; ba tệp chưa có đủ kết quả được giữ trạng thái chưa xác nhận. Đối chiếu SHA-256 trước/sau của cả 14 bản gốc đều khớp. Không thay rubric, split hay trọng số AI.



| Nhóm | Tệp | Quyết định và căn cứ |

|---|---|---|

| Ưu tiên tiếp nhận | `27.rvt` | Mặt cắt 440264, 3D 354449 và plan 695 xác nhận hai tầng sử dụng 0/3300 mm, mái 6600 mm. Có 9 sheet, 24 view; 49/52 mục tự động có điểm. Bảo lưu ứng viên test, chưa dùng sửa rule/prompt/checkpoint. |

| Dự phòng ca hồ sơ thiếu | `24.rvt` | Mặt cắt 481861 và 3D 354191 xác nhận hai tầng 0/3000 mm; datum tên TẦNG 3 ở 6000 mm là mái trong hình đã xem. Có 0 sheet, 17 view; 45/52 mục tự động có điểm. Phù hợp ca thiếu hồ sơ, không phải bài chuẩn hoàn chỉnh. |

| Ứng viên có điều kiện | `31.rvt` | Mặt cắt 916524 và plan L2 9948 xác nhận hai tầng có cửa, phòng, thang; công năng nhà ở chưa được xác nhận. Có 22 sheet, 34 view, 14 schedule; không nâng thành ứng viên cùng mức với 24/27 chỉ vì có nhiều hồ sơ. |

| Hiệu chỉnh/development | `7.rvt` | Mặt cắt 279015 xác nhận hai tầng; 15 sheet. So với bộ 04 đã phát triển: 52/52 facts và tập ID bằng chứng trùng nhau. Gom cùng nhóm 04, không đếm là TEST độc lập mới. |

| Không chọn cho phạm vi hiện tại | `6`, `8`, `15`, `19`, `25`, `26`, `28` | 6/8 có hồ sơ tầng lửng, ba tầng và tum; 19/25/26/28 có hồ sơ từ ba tầng trở lên. Mặt cắt native 1130763 của 15 cho thấy một tầng sử dụng dưới mái dốc. Không cắt/sửa tầng để tăng số công trình. |

| Chưa xác nhận | `0`, `14`, `16` | 14/16 bị dừng khi mở bản sao do RAM; không kết luận sai phạm vi. 0 gặp cảnh báo family “Can't create sweep” đề nghị tự xóa phần tử và thất bại khi lưu snapshot với lỗi quyền; chưa có report native hợp lệ để đánh giá phạm vi. |



**Bộ minh chứng đã chuẩn bị:** [HTML có ảnh và quyết định từng tệp](../data/exports/revit65_D1_review_2026-11-30/RA_SOAT_14_RVT.html), [Excel](../data/exports/revit65_D1_review_2026-11-30/BIM_Insight_Ra_soat_14_RVT_2026-11-30.xlsx), [biên bản JSON](../data/exports/revit65_D1_review_2026-11-30/candidate-review.json), [hash nguồn trước/sau](../data/exports/revit65_D1_review_2026-11-30/original-integrity.json). Đã xuất và đối chiếu chữ ký hình học của 54 PNG từ năm mô hình 7/15/24/27/31; ảnh/RVT vẫn private, chưa chứng nhận ẩn danh. Bộ ứng viên tại `private/models/7`, `24`, `27`, `31` có RVT 2027 và JSON 2.1/2.2 khớp hash. Khi nhập app phải dùng đúng RVT trong gói, không ghép JSON sau nâng phiên bản với RVT gốc `D:\1`.



**Kiểm lineage và giới hạn nhận dữ liệu:** so 11 inventory mới với 18 nguồn cũ bằng byte hash, Version GUID, giao Unique ID và mô tả hình học không phát hiện thêm cặp đạt ngưỡng gom nhóm; 7–04 được loại khỏi TEST mới bằng lịch sử facts/ID. Không có match không chứng minh công trình độc lập hoặc quyền train/phát hành. 24/27 còn cần provenance, template và nhãn theo protocol; 31 cần thêm xác nhận công năng. Chưa gán slot **5 CAL/20 TEST** chính thức; cả 13 điểm rà soát trong từng report vẫn `null`. Đây là chọn phạm vi kỹ thuật theo ủy quyền, không phải 65 điểm đúng hoặc hai người chấm độc lập.



**Sửa công cụ và xác minh:** bộ quản lý native chờ lại metadata tiến trình khi Revit khởi động/thoát, vẫn yêu cầu đúng executable và thời điểm khởi động UTC tuyệt đối để tránh nhận nhầm PID tái sử dụng. Khi tạo bản che chữ để xuất ảnh, không xóa Sheet Number/Sheet Name bắt buộc trước bước đổi tên; lỗi modal “Sheet Number is empty” ở 7 đã được tái hiện rồi chạy lại native thành công. 10 test liên quan process ownership/backend native đạt; việc xuất ảnh mới giữ đúng chữ ký hình học và hash nguồn. Cách rút ngắn đường dẫn `.local/d1r` giải quyết đường dẫn dài cho lượt rà soát này, chưa tuyên bố sửa toàn bộ long-path trong app. Biên bản `data/artifacts/revit65-D1-review-20261130.json` ghi đầu ra và checksum.



**Việc làm tiếp đã chốt:** ưu tiên nhận 27 và 24, giữ cả hai chưa dùng hiệu chỉnh nếu dự kiến làm TEST; dùng 7/04 cho development. Kiểm nguồn/quyền/template, thu nhãn đúng provenance rồi mới freeze vai trò CAL/TEST. Không tự dùng các điểm còn thiếu làm nhãn train. Ba tệp lỗi được ghi rõ và không cản việc chuẩn bị dữ liệu từ các ứng viên đã đọc được.



## Hoàn thiện theo kế hoạch chính thức · 24/11/2026



**Bàn giao phần triển khai · 25/11:** đã có bộ cài NSIS, gói Add-in đã đăng ký, báo cáo Word/PDF 15 trang, 10 slide và video slide tiến độ 31 giây. [README mục 27](../README.md#27-hoàn-thiện-theo-kế-hoạch-15-tuần--24112026) chứa các tệp và cách chạy; [biên bản cuối](../data/artifacts/revit65-plan-verification-20261125.json) ghi hash và phạm vi kiểm. Cổng Revit mới sau sửa, Qwen/RAG GPU và nghiệm thu máy sạch vẫn mở; người dùng xác nhận không giải phóng thêm RAM. Dữ liệu 5 CAL/20 TEST, hai người chấm và benchmark chuyên môn còn thiếu, không thay bằng kiểm thử phần mềm.



**Yêu cầu đã được giao thực hiện:** triển khai các phần thiếu khi đối chiếu bảng 15 tuần tại Google Docs `1GvzOaovdgZv5henrB8qdS7eMe9jmrS7M`. Người dùng tiếp tục ủy quyền AI rà soát, không chờ giảng viên phê duyệt để vận hành. Nguồn dữ liệu, 65 tiêu chí và trọng số giữ nguyên. File kế hoạch này được giữ tên cũ để không làm gãy liên kết; các mục 12 tuần bên dưới là lịch sử.



**Thiết kế và giới hạn toàn cục:** thêm lớp quản lý bài chuẩn/template và trao đổi JSON 2.1 quanh contract native 2.2; không sửa hash rubric `81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c`, không thay dữ liệu/model/adapter đã khóa. Schema 2.1 chỉ là định dạng trao đổi được đặc tả rõ, không tự nhận tương thích mọi JSON BIM Grader khác. Override là quyết định giảng viên có lý do/minh chứng, lưu riêng điểm máy ban đầu và lịch sử; Qwen không được gửi hoặc áp dụng điểm. RAG local có trích nguồn; prompt compact của adapter đã train giữ nguyên. Tập calibration/test thiếu dữ liệu phải ghi thiếu; bản sao/biến thể của cùng công trình không thành mô hình test độc lập. Nhãn AI theo ủy quyền giữ provenance, không gắn thành hai giảng viên hoặc tự điền ICC/MAE/F1 chuyên môn.



**Trạng thái ngày 25/11/2026:** đang ở **tuần 8 (23–29/11)** của lộ trình chính thức 15 tuần. Các checkbox dưới đây ghi phần triển khai và kiểm thử đã có; nghiệm thu dữ liệu/chuyên môn là điều kiện riêng. N2/N3/N5/N6 đã triển khai phần mềm. N1/N4 đã có source/build và test liên quan, còn kiểm native thực cuối; N7/N8 đang thực hiện. Chưa đóng toàn bộ kế hoạch.



**Phân công, kết quả và phần còn lại:**



- [ ] N1 — Add-in/native: `revit-addin/template/bim-insight-two-story-v1.json`, lớp marker/template và xuất 2.1 trong `BimInsight.Revit.Core`/`BimInsight.Revit2027`, helper capture/script và `backend/app/revit_native.py`, tests. Template ID `BIM_INSIGHT_TWO_STORY_RVT2027_V1`, version `1.0.0`, ExtensibleStorage GUID `f40e4cd4-a0ef-4837-aad2-e867f4d01651`. Report thêm `assignment_context` với schema `bim_insight_assignment_template_v1`, template ID/version/SHA-256, marker GUID, `present`, hai `building_story_level_ids`, `roof_level_id` và `source_sha256` khớp report. Chuẩn hóa chỉ trên bản sao khi có lựa chọn tầng rõ ràng; không đổi cờ tầng để che thiếu mô hình đúng đề. `native_status()` trả trạng thái local; `capture_uploaded_rvt(request, inspections, source_path:Path, work_dir:Path)` trả receipt chứa `report_path`, `source_path`, `origin_sha256`, mọi tệp nằm trong work_dir. Không đóng Revit của người dùng; hủy/timeout/RAM chỉ xử lý tiến trình tác vụ đã sở hữu.

- [x] N2 — Phần mềm dữ liệu/đánh giá: đã có `backend/research/revit65_acceptance.py`, tests, `audit_manifest(path)`, `evaluate_records(predictions, ratings, ...)` và CLI JSON/CSV. Đã audit manifest/input và xuất 5 CAL/20 TEST còn thiếu, mẫu hai người chấm gắn nguồn/rubric và provenance. Kiểm cùng công trình/biến thể và split khóa; MAE/F1/coverage/ICC(2,1) thiếu dữ liệu hợp lệ/độc lập giữ null với lý do. [Artifact thật](../data/artifacts/revit65-acceptance-20261124.json) và [bộ xuất](../data/exports/revit65_acceptance_2026-11-24/acceptance-summary.json) đã lưu. Checkbox này không xác nhận có nhãn chuyên gia hoặc 20 công trình test.

- [x] N3 — Phần mềm Knowledge/RAG: `backend/app/revit_knowledge.py`, `revit_knowledge.json`, tests và tích hợp API/UI đã có. Snapshot 30 thẻ/30 nguồn, v1.0.0, SHA-256 `2476080d48a33bff96891394663a2c52578b53647dafdefab9176d3236e830d3`; truy xuất local theo tiêu chí tối đa 2 thẻ, lưu đúng nguồn/phiên bản/hash đã dùng. Nhánh base có RAG. Từ 14/12/2026, adapter một tiêu chí dùng ngữ cảnh compact grounded_v2 không thêm RAG; prompt SFT v1 giữ riêng để tái lập bộ train cũ. Tổng thể đọc bảng đủ 65 mục, giải thích tối đa 4 ưu tiên; nguồn RAG không tạo minh chứng hoặc điểm. Lượt Qwen thật đã kiểm trong biên bản tích hợp/phản hồi chi tiết ở đầu bảng; không thay nghiệm thu chuyên môn độc lập.

- [ ] N4 — Root: tương thích/kiểm bài chuẩn trong `app/revit_plan.py`, tests; mở profile API/báo cáo và luồng import 2.1 có kiểm đầy đủ, chặn template thiếu cho bài mới yêu cầu bài chuẩn. Thêm nhập RVT trực tiếp qua native capture local; kiểm lại phiên trước lưu. Self-check lịch sử và bài cũ vẫn đọc được, trạng thái đúng phạm vi được hiển thị riêng với điểm.

- [x] N5 — Phần mềm điều chỉnh điểm: `revit_runtime.py`/API/UI/SQL migration và tests đã có. `automatic_overrides` gồm `id,points,note,evidence_ids`; chỉ 0 hoặc toàn điểm, lý do 12–2.000 ký tự, 1–9 reference của đúng SHA-256 nguồn hoặc minh chứng thực trong tiêu chí. Nguồn raw, số đo, bằng chứng và điểm máy ban đầu giữ riêng; lịch sử đánh giá có revision, kiểm quyền hiện hành và xung đột/thử lại. Đã kiểm SQL thật 39 ca validator/5 ca RPC trong rollback, baseline 2 reviews/0 grades/1 feedback không đổi, RLS/private và quyền invoker được kiểm. Mặc định không override; Qwen không tạo điểm, override không thành nhãn máy train.

- [x] N6 — Phần mềm UI: đã có kiểm bài chuẩn, tạo bài `require_template=true` mặc định, nhập RVT/hủy, JSON 2.1, điều chỉnh điểm và nguồn RAG. UI fixture đạt 139 request, 4 role × 3 viewport và không lỗi trang; build frontend đạt. Template là điều kiện riêng; hồ sơ sai tiêu chí vẫn được chấm, chưa đủ 65 điểm thì tổng /100 để trống. Kiểm fixture/keyboard/mobile không thay capture Revit thật ở N7.

- [ ] N7 — Thực nghiệm: audit dữ liệu đã chạy; HTTP/Supabase/R2 thật với RVT/JSON native đã có đạt ngày 25/11, có cleanup theo đúng ID. Capture RVT mới và Qwen thật với RAG chưa đạt bước chạy do RAM; giữ hai mục này mở. Chỉ train thêm khi dữ liệu mới đủ điều kiện đã công bố; không tự coi bản train cũ là đáp ứng 500 nhãn độc lập hoặc thay bộ test/ground truth thiếu.

- [ ] N8 — Bàn giao: build/cài Add-in mới, build Windows khi toolchain đáp ứng; tạo kiểm tra cấu hình gateway để bộ cài không mang secret. Đồng bộ README, báo cáo Word, minh chứng và bộ demo với Revit65/source hiện tại. Giữ bản báo cáo cũ trước thay đổi. Những hạng mục cần tài khoản host, mô hình mới hoặc kết quả hai lượt chấm độc lập được ghi rõ trạng thái thực tế.



**Quy trình kiểm chứng:** viết test thất bại trước mỗi thay đổi logic, chạy test liên quan; kiểm độc lập từng phần rồi tích hợp, chạy build/UI/native thực và bộ hồi quy Windows sau cùng. DPAPI chạy bằng danh tính Windows với thư mục test mới, không hạ mã hóa để vượt sandbox. `.git` read-only và đang có thay đổi từ trước nên không commit/worktree/push. Không tạo thêm file kế hoạch Markdown; log điều phối, bản đọc tài liệu và báo cáo thử nằm dưới `.local/revit65-plan-completion-20261124/`.



**Phần N1/N4 đã có và còn kiểm:** Add-in có **Chuẩn bị bản bài chuẩn**, chọn hai tầng sử dụng và mái bằng ba ID Level riêng rồi ghi marker trên RVT mới; giữ cờ Building Story/hình học. Native 2.2.0 và JSON kế hoạch 2.1.0 dùng cùng rubric/65 mục/nguồn. Nhập RVT trực tiếp tối đa 512 MiB, Windows/Revit 2027 local, chặn phiên Revit đang mở, cần ít nhất 4 GiB RAM khả dụng và giữ dự phòng 2 GiB. Hủy/timeout chỉ xử lý tiến trình có manifest sở hữu. N1 có build/package và core/corpus tests; N4 có test route/contract, gồm phiên bị thu hồi sau đọc cloud hoặc sao chép và số nguyên JSON quá lớn. Capture trước đó phát hiện DLL Core cũ nạp cùng Add-in cài sẵn và lỗi xác minh sở hữu; bản sửa cô lập DLL/manifest và xử lý tiến trình thoát đã qua test phần mềm. Lượt native mới ngày 25/11 bị chặn 503 trước mở Revit vì RAM khả dụng khoảng 3,3 GiB, nên chưa xác nhận capture thật sau sửa. Marker không chứng nhận đúng hai tầng vật lý hoặc thay tệp `.rte` do nhà trường cung cấp.



**Minh chứng phần mềm hiện có:** bộ backend Revit bị ảnh hưởng đạt 297 passed/5 skipped; test helper tiến trình native sau sửa đạt riêng. Lượt toàn backend Windows trước các bản sửa cuối đạt 790 passed/10 skipped trong 745,16 giây. Không gọi bộ con 297 ca là hồi quy toàn source cuối. UI fixture và SQL trực tiếp nêu ở N5/N6. Kết quả Qwen thật ngày 24/11 trong [biên bản tổng thể cũ](../data/artifacts/revit65-overall-native-api-20261124.json) chưa có RAG; không dùng lượt đó để xác nhận nhánh mới. Tokenizer CPU kiểm 1.080 nhóm tám tiêu chí có RAG, tối đa 3.445/4.096 token gồm lượt thử sửa, không nạp Torch/GPU hoặc xác nhận chất lượng. N7 còn lượt Qwen + RAG và RVT direct mới.



**HTTP/cloud thật ngày 25/11:** [biên bản HTTP/Supabase/R2](../data/artifacts/revit65-plan-cloud-http-20261124.json) đạt 24,352 giây từ RVT/JSON native đã có. Đã thử điều chỉnh private/nháp/công bố/retry, kiểm điểm máy nguồn bất biến, upload R2 rồi xóa cache và phục hồi đúng SHA-256. Dữ liệu thử MongoDB và cloud/R2 được dọn theo đúng ID; baseline 2 reviews/0 grades/1 feedback giữ nguyên. Đây là luồng thật qua HTTP/cloud, không thay lần capture RVT mới hoặc Qwen/RAG còn chưa chạy.



**N8 đã chuẩn bị:** [README mục 27](../README.md#27-hoàn-thiện-theo-kế-hoạch-15-tuần--24112026) có hướng dẫn source/Add-in/import/template/override/RAG và gateway. Launcher `npm run gateway -- --check`, rồi `npm run gateway -- --app "C:\duong-dan-tuyet-doi\BIM_Insight.exe"` dành cho EXE hỗ trợ handoff mới. URL/token loopback chỉ truyền trong môi trường tiến trình; client frozen từ chối khóa Supabase đặc quyền. Test Node lifecycle đã đạt trên tiến trình mô phỏng; 2 test Rust gateway và build frontend đạt. Bộ cài NSIS 73,86 MiB đã tạo; backend EXE đã khởi động và trả đủ profile/template, giữ chặn service key; gateway nguồn thật kiểm readiness đạt. Add-in mới đã đăng ký. Chưa nghiệm thu cài mới/nâng cấp và giao diện Windows trên máy sạch. [Word 14 phần](../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.docx), [HTML](../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.html) và [demo](../data/exports/revit65_plan_completion_2026-11-24/demo-script.html) đã tạo; Word đã được lưu/xuất PDF bằng Microsoft Word desktop, 15 trang và kiểm hình/biên trang. Giữ luận văn ARCH–STR trước đây, chưa xác nhận đã viết lại toàn bộ luận văn.



**Dữ liệu đã audit:** 18 RVT/báo cáo có byte đã đối chiếu, 18 nhóm nguồn gốc được khai báo, split khóa 10/4/4; dấu nhận dạng chưa chứng minh độc lập kiến trúc của các biến thể gần nhau. 234 mục thủ công (18 × 13) chưa có điểm xác minh; 1.170 nhãn AI theo ủy quyền và 355 train/117 validation/127 test prompt là dữ liệu yếu của thử nghiệm hiện có. Audit ngày 24/11 ghi 0 mô hình hai tầng vật lý được chứng nhận, 0 người chấm độc lập, 0/500 cặp phản hồi duyệt, 0/5 CAL và 0/20 TEST đủ điều kiện chính thức; `domain_accuracy`, MAE/F1/ICC giữ null. Không đổi tên test đã xem thành bộ độc lập mới hoặc coi nhãn AI là hai giảng viên.



**Điều kiện nghiệm thu cần dữ liệu ngoài source:** ít nhất 500 cặp phản hồi có duyệt, 5 CAL và 20 công trình test khóa đúng phạm vi, căn cứ cho 13 mục, hai bộ chấm độc lập và số liệu so sánh thực tế. [Bộ phiếu và slot](../data/exports/revit65_acceptance_2026-11-24/review-templates.json) đã được tạo trống, giữ điểm thiếu là null. Có thể tái lập bằng `python -m backend.research.revit65_acceptance audit` với manifest đã khóa, `--input-root data/inputs` và `--output` mới; lệnh đầy đủ ở README mục 27. Dùng `evaluate` khi đã có hai bộ ratings có căn cứ; không train thêm chỉ để bù thiếu người chấm hoặc công trình.



**Nguồn mô hình để tiếp tục khảo sát:** [RuralHouse G+1](https://github.com/Mrk445/RuralHouse-GPlus1-Revit) có RVT 2023/PDF theo mô tả học tập/cá nhân của tác giả; [Autodesk Sample Project Files](https://www.autodesk.com/learn/ondemand/tutorial/sample-project-files) và [Revit 2027 Tutorial Files](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-GetStarted/files/GUID-9E9688A2-0645-4F8E-9D96-F1B76291A6C6.htm) là nguồn bổ sung. Cần kiểm quyền, nguồn gốc, trùng công trình và đúng nhà hai tầng; nâng cấp/chỉnh trên bản sao. Một file tải được không tự trở thành CAL/TEST được chứng nhận.



## Phân tích tổng thể Revit 65 · 24/11/2026



Yêu cầu: thêm phân tích toàn bộ báo cáo bên cạnh phản hồi từng tiêu chí. Dùng Qwen gốc đọc bảng trạng thái đủ 65 mục và tối đa 4 mục ưu tiên có minh chứng; adapter hiện tại chỉ được train cho một tiêu chí. Backend tính thống kê và điểm từ luật/đánh giá đã lưu, Qwen chọn nhận xét/hướng xử lý trong căn cứ cho phép. Phần tổng thể ghi rõ dữ kiện máy, rà soát theo ủy quyền hoặc đánh giá lớp; mục thiếu dữ kiện giữ null. Không thêm điểm bằng AI, không sửa RVT/rubric/dataset/trọng số.



- [x] O1 — `app/revit_overall.py`, tests: tổng hợp đủ 31 bản vẽ + 34 mô hình; nhóm điểm, trạng thái, mục đạt, ưu tiên, căn cứ và giới hạn. 10 kiểm thử tổng thể đạt, gồm thiếu dữ kiện, đủ 65 điểm, điểm thủ công 0/50%, giả mạo/đổi thứ tự/căn cứ và trường hợp toàn bộ 8 tham chiếu thuộc một mục. Mục rà soát đã lưu có citation riêng; giữ tối đa 9 citation/mục và ghi số tham chiếu vật lý lược bớt.

- [x] O2 — `revit_runtime.py`, API tests: thêm `analysis_type=overall`, dùng base riêng, giữ một slot xử lý/hủy/kiểm lại phiên trước lưu. Lưu overview cùng lịch sử hiện có; chặn lưu nếu bản đánh giá lớp thay đổi trong lúc suy luận. Kiểm Supabase BIM_Grader trực tiếp: RPC MD5 `7c1a4a9ce9f4973ba980c53dd3d5a919` khớp source migration, payload JSONB hỗ trợ metadata, RLS bật, anon/authenticated không gọi RPC. Không đổi schema/quyền hoặc ghi dữ liệu cloud.

- [x] O3 — giao diện Revit: hai chế độ riêng, nút **Phân tích tổng thể 65 tiêu chí** không phụ thuộc checkbox; thống kê, điểm mạnh, việc cần sửa và mục thiếu minh chứng; lịch sử/JSON và nhãn base thực tế. Playwright đạt với 4 role, desktop/mobile/landscape, hủy chờ Qwen và 21 phản hồi từng mục mới hơn vẫn mở lại được tổng thể cũ; 122 request fixture, không lỗi console hay endpoint ngoài dự kiến. Build đạt; cảnh báo chunk 3D lớn có sẵn.



**Minh chứng thực thi:** `data/artifacts/revit65-overall-native-api-20261124.json`: Qwen thật từ worker/API với báo cáo Revit native, 2125 token vào/739 ra, 31,29 giây nạp và hash + 55,94 giây sinh (87,23 giây), base NF4, peak allocated 3.172.457.984 byte. Lịch sử fixture đọc lại đúng, điểm và báo cáo nguồn giữ nguyên; database test localhost đã xóa. Kiểm lại phản hồi này bằng validator cuối và xác nhận prompt không đổi. Chưa phải kiểm thử ghi cloud toàn luồng hoặc thước đo độ chính xác chuyên môn.



**Giới hạn và quyết định:** thống kê/nhãn lấy từ nguồn luật và đánh giá đã lưu; Qwen chọn lời phản hồi trong tập căn cứ cho phép. 18 báo cáo được đo bằng tokenizer đã ghim: 1960–2125 token, dưới 4096; không cắt/bỏ tiêu chí. Bản tổng thể lưu snapshot đánh giá lớp, tách lịch sử theo chế độ qua phân trang, giữ adapter từng tiêu chí và dữ liệu train bất biến. Rà soát độc lập đã kiểm lại các bản sửa về ưu tiên thủ công, thứ tự, lịch sử và giới hạn citation; không còn vấn đề Important/Critical trong phạm vi đó.



**Hồi quy rộng:** toàn bộ backend bằng tài khoản Windows đạt **677 passed / 10 skipped**, không có lỗi, 667,99 giây; dùng basetemp mới trong workspace. Sau đó kiểm lại 33 tests tổng thể/phản hồi khi bổ sung chặn `requires_review=1` (JSON phải là boolean `true`, không nhận ép kiểu của Literal). Lượt sandbox trước có 15 lỗi DPAPI do danh tính Windows, đã được kiểm lại thành công trong suite thật; không sửa/hạ mã hóa. Minh chứng tổng hợp: `data/artifacts/revit65-overall-verification-20261124.json`. Chưa rebuild bộ cài hoặc deploy trong lượt này.



Triển khai trực tiếp trên source hiện có theo yêu cầu tiếp tục của người dùng; giữ mọi thay đổi từ lượt trước và không thực hiện commit/deploy. Browser plugin không có trong phiên; dùng Playwright hiện có để kiểm giao diện.



## Huấn luyện toàn bộ corpus và tích hợp phản hồi Revit · 24/11/2026



**Mục tiêu:** tiếp tục từ pilot đã đạt, dùng đủ 355 mẫu train/117 validation của 18 RVT, lưu và tiếp tục checkpoint; tích hợp adapter Revit riêng khi qua kiểm thử kỹ thuật. Người dùng đã giải phóng RAM và yêu cầu chạy ngay sau khi source sẵn sàng. Giữ nguyên rubric, 52 tiêu chí tính bằng luật, nguồn RVT, tài khoản và adapter va chạm hiện có.



**Cách triển khai:** mở rộng trainer hiện có bằng module epoch/checkpoint riêng; cấu hình một epoch đầy đủ, context 3072 (mẫu train dài nhất đã đo 2364 token), NF4/LoRA hai layer cuối, batch 1, validation định kỳ và cuối epoch. Checkpoint chỉ chứa LoRA/optimizer/scaler và metadata gắn hash config/dataset, nạp `weights_only=True`; không lưu lại base 4B. Bộ test ngày 23/11 đã dùng cho pilot nên lượt này là hồi quy trên các nhóm giữ riêng, không gọi là test độc lập mới. Adapter chỉ sinh phản hồi một tiêu chí bằng đúng prompt compact đã train; nhiều tiêu chí dùng base hiện có. Chọn checkpoint bằng validation, không chỉnh prompt/trọng số theo test.



**Tệp và kiểm chứng:**



- [x] F1: `backend/research/revit65_epochs.py`, `revit65_train.py`, `configs/revit65-corpus.json`, tests epoch/resume. Kiểm đủ mỗi mẫu một lần/epoch, không bỏ/cắt mẫu dài, checkpoint gắn nguồn và resume tương đương trên tiny Qwen; giữ chế độ pilot cũ. 27 kiểm thử trainer/epoch/attention đạt trong môi trường AI đã ghim phiên bản; validate-only đủ 355/117 mẫu, không cắt hoặc loại mẫu dài.

- [x] F2: `app/revit_feedback.py`, `ai_adapter.py`, `ai.py`, `revit_runtime.py`, cấu hình AI và nhãn model ở UI. Dùng chung prompt compact, cô lập scope Revit/ARCH–STR, kiểm hash/model/report, giữ quyền truy cập và kiểm lại phiên trước lưu; thử sai adapter/tamper/quyền bị thu hồi và dùng base cho nhiều tiêu chí. Release ghim corpus/config và 12 case; luồng pair ghim hai artifact đã có, không gắn nhãn Revit thành pair. CLI giữ slot độc lập, kể cả trạng thái tắt ở cấu hình mirror. Giao diện cho chọn tự động/base và hiện đúng nguồn model. Nhóm 59 test sau sửa cuối đạt; build và kiểm UI bốn role/ba viewport đạt với API fixture.

- [x] F3: train thật hoàn tất **355/355 cập nhật**, chọn bước 355 bằng validation, lưu/nạp/hash đạt. Validation loss 0,057338 → 0,000149; validator trên 12 ca hồi quy: base 11/12, adapter 12/12. Toàn lượt 2.097,97 giây; RSS cây tiến trình 4,62 GiB, CUDA reserved 3,30 GiB, không chạm watchdog. Đã bật adapter Revit trong cấu hình DPAPI của workspace; giữ slot `jp-feedback-pilot-v1` đang dùng. Ba lượt HTTP API với Qwen thật/báo cáo native đạt, điểm 65 mục không đổi; fixture lưu cloud riêng, Supabase thật đã kiểm rollback độc lập. Audit lại 18 RVT/snapshot/báo cáo/inventory, dataset, rubric và base weights đạt. Toàn backend dưới tài khoản Windows: 661 đạt/10 skip; 27 test trainer/tiny Qwen/attention trong AI runtime đạt; không cộng các bộ con trùng nhau. README mục 25 và `data/artifacts/revit65-rollout-20261124.json` chứa kết quả và cách chạy. Cần khởi động lại app để nhận cấu hình; chưa đóng gói bộ cài mới.



**Ruling về bộ nhớ:** lần chạy đầu dừng ở baseline validation với CUDA OOM; ma trận GQA mặc định dùng math kernel trên PyTorch Windows không có Flash Attention. Probe ban đầu đo đỉnh 1.627 GiB với GQA trực tiếp và 80.06 MiB khi lặp K/V trước SDPA. Probe cuối với chính helper đã tích hợp (giữ cả tensor K/V gốc ở caller) đo **89.09 MiB**, sai số tuyệt đối tối đa 0,001953 ở fp16, đạt ngưỡng đã khai báo. Đã thêm `app/qwen_attention.py` bằng AttentionInterface/AttentionMaskInterface của Transformers, giữ causal mask, dropout và cache; tiny Qwen kiểm loss/gradient/không nhìn token tương lai và decode cache đạt. Không giảm context, không cắt mẫu, không tăng giới hạn an toàn. Đây chỉ là attention probe, không phải tốc độ hay VRAM toàn app. Nguồn API: [PyTorch SDPA 2.11](https://docs.pytorch.org/docs/2.11/generated/torch.nn.functional.scaled_dot_product_attention.html), [Transformers AttentionInterface](https://huggingface.co/docs/transformers/attention_interface).



**Ruling về lưu lịch sử:** phát hiện bảng và RPC Supabase cũ chỉ nhận `fine_tuned=false`. Migration `backend/migrations/20261123211420_revit65_feedback_adapter.sql` bổ sung đúng scope Revit và hash hai tệp, giữ RPC security invoker/chỉ service_role, RLS và quyền client. Đã áp dụng tại BIM_Grader, thử lưu/readback rồi rollback: 2 hồ sơ giữ nguyên, 0 phản hồi/0 dữ liệu test còn lại; sai scope ARCH–STR, thiếu provenance và hash sai bị từ chối. Kiểm lại phiên/role/quyền lớp vẫn diễn ra ở backend trước lưu. Không thay đổi 65 dòng điểm.



**Ruling sau review:** năm phát hiện đã sửa và rà soát lại: release phải nhận đúng corpus/regression đã khóa; pair không nhận trọng số Revit; cấu hình độc lập không bị xóa hoặc lan bật sang mirror; checkpoint v2 có tên bất biến tránh orphan cản resume và vẫn đọc v1; báo riêng độ phủ toàn lượt và độ phủ trọng số checkpoint được chọn. Gate không ép checkpoint cuối: validation winner sớm được nhận khi khai báo đúng số mẫu đã thấy và đạt các kiểm định còn lại. Lượt thật lần này chọn bước 355, đủ 355 mẫu. Reviewer xác nhận không còn Important/Critical trong phạm vi rà soát; nhóm hồi quy đã chạy lại. `.git` giữ read-only và công việc được để trong workspace hiện tại theo phạm vi đã được người dùng cho phép; không mở thêm quy trình duyệt Git.



**Giới hạn nghiên cứu:** nhãn vẫn là AI theo ủy quyền và luật nguồn; hồi quy dùng tập đã nhìn ở giai đoạn pilot. Chưa có kết quả độ chính xác chuyên môn/test công trình độc lập, chưa có bộ cài Windows mới. `domain_accuracy`/`expert_accuracy` giữ null; 13 mục thiếu minh chứng không bị biến thành điểm đạt. Bước tiếp theo là công trình RVT mới và đánh giá phản hồi ngoài tập đã dùng, không chờ giảng viên duyệt lại để vận hành phần đã kiểm chứng.



**Rủi ro cần kiểm:** gián đoạn giữa optimizer/checkpoint; config/dataset đổi khi resume; context không chứa đủ mẫu; nhầm adapter khác task; nhãn AI và kết quả hồi quy bị hiểu thành độ chính xác chấm thiết kế. Kế hoạch và tiến độ tiếp tục ghi tại file này, không tạo thêm file kế hoạch hoặc commit trong `.git` read-only.



## Dữ liệu Revit 65 và train thử trên laptop · 23/11/2026



**Yêu cầu được duyệt:** triển khai đồng bộ nhãn AI theo ủy quyền, bổ sung minh chứng 13 mục, xử lý hàng loạt RVT đang có trong `D:\1`, chia theo công trình và chạy train thử Qwen3-4B miễn phí tại máy. Giữ nguyên nguồn, rubric V1 và adapter ARCH–STR. Adapter Revit thử nghiệm chưa được kích hoạt trong app.



**Thiết kế:** nhận xét AI có căn cứ và bản ghi ủy quyền được phép dùng cho train/validation và tập đối chiếu công trình giữ riêng; nguồn nhãn luôn là AI, không giả thành chuyên gia độc lập. Nhãn máy 52 mục không bị AI thay. Trích xuất/additive `manual_evidence` có giới hạn mẫu và thông báo phần chưa đọc; ảnh/bảng và nguồn gốc được quản lý riêng. Gom nhóm bằng hash tệp, ID cấu kiện và dấu hình học trước khi chia tập; các biến thể cùng nhóm không vượt split. Loại trùng nội dung và thông tin cá nhân khỏi ML payload. Quyền sử dụng áp dụng cho nghiên cứu/huấn luyện/đánh giá local theo yêu cầu này; không tự công bố hồ sơ hoặc chuyển dữ liệu ra dịch vụ AI ngoài.



**Phạm vi đánh giá:** tập test gồm nhóm công trình giữ riêng, khóa trước train; nếu đáp án do AI gán thì báo mức khớp nhãn AI/định dạng/căn cứ và loss, không gọi đó là độ chính xác chuyên môn độc lập. Chọn checkpoint chỉ bằng validation. Thử NF4/LoRA hai layer cuối trên RTX 3050 4 GB, đo RAM/VRAM và dừng khi vượt giới hạn. Không tự chuyển sang CPU khi máy không đủ RAM.



- [x] P1: bộ xuất v2 nhận nhãn AI có hồ sơ ủy quyền gắn đúng hash nguồn/báo cáo; giữ provenance, nhãn máy và cờ chuyên gia/đánh giá độc lập; kiểm thử từ chối giả nhãn, sai hash và rò split đạt.

- [x] P2: trích xuất native 15 nhóm minh chứng cho 13 mục; giữ schema/65 điều kiện/luồng một lần bấm. Đã đọc RVT thật, ghi rõ mẫu/lỗi/bỏ qua; khung viewport rỗng là chưa có dữ kiện, không phải tọa độ khổng lồ. Add-in gói `04b655de7268d9e8` đã cài, build và 73 core check đạt.

- [x] P3 trong phạm vi người dùng chọn: kiểm kê 31 RVT/2,02 GB; dùng 18 RVT đã xuất hợp lệ để train thử, dừng phần còn lại theo trả lời ngày 23/11. Nguồn và snapshot được kiểm hash sau đóng; lưu riêng các lần dừng RAM/timeout. 15 nhóm native được lọc trường an toàn cho payload train; RVT/inventory/ảnh private không tự coi là đã ẩn danh để công bố.

- [x] P4: khóa 18 nhóm theo công trình (10 train/4 validation/4 test), không thấy bản sao theo phương pháp nhận dạng hiện tại. 1.170 bản ghi, giữ riêng 1.170 nhãn rule/1.170 nhãn AI theo ủy quyền. Loại 52 nhóm prompt trùng qua split; còn 355/117/127 bản ghi, không còn prompt hash trùng giữa các tập. Tập cũ đã dùng phát triển không vào test. `training_ready=true`, kiểm nạp dữ liệu đạt, chưa mở test ở bước validate-only.

- [x] P5: pilot Qwen3-4B/NF4 hoàn tất 4 cập nhật thật, 81.920 tham số LoRA ở layer 34–35, không skip AMP; chọn bước 4 bằng validation, lưu/nạp lại adapter đạt và base tensors/files giữ nguyên. Dùng 4 mẫu train/2 validation/2 test, không phải train hết 355 mẫu. Hai ca held-out: base và adapter cùng đạt 2/2 về định dạng/citation/phát biểu giới hạn; loss 0,070262 → 0,068406, chưa chứng minh cải thiện chấm thiết kế. Tổng 193,54 giây; RSS đỉnh 4,61 GiB, CUDA allocated 2,85 GiB/reserved 3,04 GiB. Adapter không kích hoạt.



**Trách nhiệm tệp:** root sửa `revit65_dataset.py`, policy/protocol, tests dữ liệu và điều phối intake/split/nhãn/QA. Phần native sửa DTO/ManualEvidenceExtractor và helper batch riêng; phần trainer sửa module Revit riêng và tests, không dùng nhãn ARCH–STR cho Revit. Tất cả ghi chung tiến độ ở kế hoạch này; `.git` read-only nên không commit/worktree.



**Minh chứng đợt 23/11:** `data/datasets/revit65_corpus_2026-11-23/` giữ authorization, split-freeze, grouping, nhãn và readiness; `data/exports/revit65_corpus_2026-11-23/` giữ kết quả native. `data/artifacts/revit65-validate-20261123.json` xác nhận kiểm nạp đạt, 0 cập nhật trọng số ở bước kiểm dữ liệu. Bộ 142 test Python liên quan đạt/2 test Torch bỏ qua ở môi trường backend; AI runtime có bộ kiểm Torch riêng. Những mục rà soát thiếu minh chứng ngữ nghĩa giữ điểm null; corpus này huấn luyện phản hồi có căn cứ/bất định, chưa phải ground truth chấm thiết kế đủ 65 mục.



**Kết quả cuối:** `data/artifacts/revit65-rollout-20261123.json` và `data/artifacts/revit65-train-smoke-20261123-attempt2.json`; adapter `data/adapters/revit65-feedback-smoke-20261123-attempt2/`. Lần đầu dừng ở ngưỡng dự phòng RAM, giữ báo cáo thất bại riêng; lần hai hoàn tất với cùng giới hạn dự phòng, không tự chuyển CPU. 17 test trainer trong AI runtime đạt. Audit sau train xác nhận cả 31 RVT gốc không đổi, file bộ dữ liệu/adapter đúng hash và không còn phiên Revit của tác vụ. Readiness/summary trong thư mục dataset là ảnh chụp trước train; trạng thái chạy thực tế ở báo cáo artifact nêu trên. Chưa train toàn corpus, chưa tích hợp adapter vào app hoặc xác lập độ chính xác chuyên môn độc lập.



## Một lần bấm Tự kiểm → chấm → JSON sẵn dùng · 22/11/2026



**Yêu cầu:** bấm nút Tự kiểm trên ribbon phải chạy chấm và có JSON ngay, không phải lưu bản sao hoặc bấm kiểm tra lại bằng tay. Giữ 65 tiêu chí/ngưỡng/trọng số và contract nguồn đã lưu; không tự cho điểm đạt khi thiếu dữ kiện.



**Thiết kế:** dùng RVT đang mở nếu phiên bản đã khớp. Nếu chưa lưu/có sửa/phiên bản trên đĩa lệch, tự lưu một RVT vào thư mục lượt kiểm tra rồi trích xuất/chấm trong chính lệnh đó; giữ nguyên tệp gốc. JSON tự lưu trước khi bảng hiện ra. Thư mục mặc định Documents/BIM Insight/Revit Reviews, một thư mục cho mỗi lượt; bảng có Mở thư mục kết quả và đường dẫn RVT đi kèm. Khi SaveAs tạo ảnh chụp, Revit tiếp tục làm việc trên RVT mới và giao diện cần báo rõ việc này. Không đổi rubric để đạt đủ điểm.



- [x] O1: `ReviewSession.Capture` dùng chung cho ribbon và native test; tự chuẩn bị RVT khi cần, chấm và ghi JSON trước khi hiện bảng. Nguồn đã khớp không cần SaveAs thêm; nguồn gốc và RVT của lượt trước giữ đúng SHA.

- [x] O2: bỏ vòng/nút kiểm tra lại và lưu bản sao thủ công; bảng có Mở thư mục kết quả, thông báo JSON đã lưu và đường dẫn RVT đi kèm. Khi tự SaveAs, báo rõ phiên đang trên tệp mới. Thông báo web và README mục 23 đồng bộ luồng mới.

- [x] O3: build không lỗi, cài gói `4d0ebd3db12fa332`; 67 core check/59 test Python và UI bốn vai trò đạt. Native bốn ca phiên bản lệch/đã lưu/có sửa chưa lưu/dự án mới đều tự có JSON hợp lệ, source SHA/GUID/save number khớp, qua validator backend. Helper riêng đã dọn; tệp gốc và các Add-in khác giữ nguyên. Ledger/ảnh native ở `.local/revit65-oneclick-20261122/`; phạm vi kiểm là các mô hình local nói trên.



## Tự duyệt theo ủy quyền và sửa nhập báo cáo · 22/11/2026



**Yêu cầu hiện hành:** người dùng ủy quyền AI rà soát và duyệt trong phạm vi dự án, không dùng việc chờ giảng viên làm điều kiện chặn tiến độ. Giữ đủ 65 mã, ngưỡng, trọng số và SHA của rubric V1. Ghi nguồn người/AI rà soát và căn cứ; thiếu minh chứng giữ null. Tự duyệt trong dự án không đồng nghĩa có đánh giá độc lập hoặc giả chữ ký của giảng viên.



**Thiết kế:** áp dụng chính sách rà soát riêng với rubric bất biến. Điểm rà soát local hợp lệ được sử dụng trong tự kiểm cá nhân theo ủy quyền, tách khỏi kết quả đã công bố của lớp. Add-in có đường lưu bản sao RVT/kiểm tra lại để khớp dữ kiện với tệp thật; app phân biệt lỗi nguồn, contract và kết nối cloud trước khi tải RVT/PDF lớn. Giữ tài khoản/quyền hiện có.



- [x] X1: đã tái hiện JSON `D:\BIMInsight-7d8f50f0.json` có is_modified=true/version_matched=false; trả đúng mã lỗi nguồn trước upload lớn. Cloud ping/list rỗng và có dữ liệu đã chạy thật; bổ sung retry đọc một lần với lỗi mạng/503 tạm thời và phân biệt lỗi schema/key/timeout. Lỗi `200.js/M_ID` khớp cột 762 trong Urban VPN Proxy 5.15.1, không phải mã app; hướng dẫn tắt tiện ích khi dùng app.

- [x] X2: sửa Add-in, nhãn/HTML/chính sách duyệt, nút lưu bản sao/kiểm tra lại và chặn JSON chưa khớp nguồn. Build không lỗi, 67 core check đạt; đã cài gói `b90b6449d304548a`. Native Revit 2027 đã tạo bản sao 04 có GUID/save number/SHA khớp, giữ nguyên RVT gốc. Helper riêng đã dọn.

- [x] X3: app/API có `/reviews/validate`, hiển thị `delegated_assessment` từ nhận xét JSON cho tự kiểm cá nhân; giữ null kèm lý do, không đợi tài khoản giảng viên duyệt lại hoặc ghi đè điểm máy/lớp. 110 test Python liên quan đạt; build và UI bốn vai trò/desktop/mobile/landscape đạt, không page error.

- [x] X4: đã rà soát 13 mục trên bộ 04 bằng inventory native và PDF trang 16–31, 11 có điểm/2 giữ null với yêu cầu minh chứng cụ thể. Máy 43,5/70,5; kết hợp 50,75/90,5 trên 58/65 mục, tổng /100 null vì còn 5 mục máy và 2 mục rà soát thiếu dữ kiện. Chromium thật → API/Mongo/Supabase với JSON/RVT/PDF đã nhập thành công; R2 đồng bộ 3 tệp và phục hồi RVT đúng SHA. Tài khoản/database/row/object test đã dọn; README mục 22 ghi cách chạy và bộ tệp mới. Chưa huấn luyện hoặc công bố độ chính xác chuyên môn trong bản sửa này.



## Triển khai trọn luồng Revit 65 trong app · 22/11/2026



**Yêu cầu thực hiện:** người dùng duyệt triển khai cả bốn phần đã đề xuất: nhập Add-in/gắn lớp-bài nộp, màn hình chấm theo vai trò, bản Duplex đối chứng và Qwen/dữ liệu/benchmark trước train. Giữ nguyên V1, nguồn Duplex, toàn bộ luồng IFC đang có và tài khoản MongoDB; không tự công bố độ chính xác hoặc tạo bài giải trình giả danh sinh viên.



**Thiết kế đã chọn:** nhánh `/api/revit` và không gian Revit 65 riêng; tái sử dụng lớp/thành viên/tài khoản hiện có. MongoDB giữ `revit_assignments`/`revit_submissions` và quyền, Supabase giữ các lượt đánh giá/phản hồi/lịch sử điểm mới. Không nới tùy tiện form IFC 20 tiêu chí. Backend kiểm lại 52 điều kiện/65 định nghĩa từ profile, hash nguồn khi có RVT; nhận xét trong JSON vẫn là thông tin local chưa xác thực. Giảng viên phụ trách có thể lưu nháp/công bố phản hồi theo tài khoản hiện hành; điểm thiếu dữ kiện giữ null, công bố phản hồi từng phần không biến thành tổng /100. Người dùng/sinh viên được tự kiểm của mình; admin xem vận hành, không tự nhận quyền chấm lớp hoặc đọc hồ sơ riêng.



**Kết nối:** private schema và RPC chỉ cho backend. Secret Supabase nhập kín cho máy phát triển qua DPAPI hoặc biến môi trường máy chủ; không truyền cho frontend hay đóng gói vào EXE. Backend phân phối phải gọi máy chủ tin cậy, không dùng key quản trị local. Upload source/R2 dùng quản lý tệp và quota hiện có, có hash/owner rõ, không thay blob dự án IFC.



**Qwen/dữ liệu:** dùng base Qwen3-4B cho phản hồi tiêu chí, tắt adapter ARCH–STR trong luồng mới. Prompt chỉ từ facts/định nghĩa/ID minh chứng, output có cấu trúc, không cho AI sửa điểm máy. Kiểm quyền lần nữa sau inference trước lưu. Export dữ liệu phân biệt rule/AI/user, chia theo công trình nguồn (bản gốc và bản sửa Duplex cùng một nhóm), giữ dữ liệu không đủ căn cứ và quyền sử dụng riêng. Benchmark base đo định dạng/bám chứng cứ/tài nguyên; không coi nhãn do chính AI sinh là đáp án chuẩn để công bố độ chính xác. Triển khai công cụ chuẩn bị train; chỉ train khi bộ dữ liệu đạt cổng đã ghi rõ.



- [x] T1: hợp đồng dùng chung, Supabase RPC/lịch sử runtime, cấu hình kín và API quyền/nguồn/lớp-bài nộp; kiểm thử biên, CAS, nháp/công bố từng phần, thu hồi quyền/logout và lỗi đồng bộ. Đã nhập key kín và kiểm RPC thật.

- [x] T2: UI nhập JSON/RVT/PDF, đủ 65 mục/minh chứng, lớp/bài giao/bài nộp/13 nhận xét/công bố. UI giả lập bốn role, desktop/mobile/landscape đạt; đã chạy Chromium với API/MongoDB/Supabase/R2 thật và RVT/PDF native bằng tài khoản cô lập.

- [x] T3: bản Duplex phát triển riêng + PDF 11 trang A2 và native report; mở lại kết quả giống nhau, hash nguồn/rubric giữ nguyên, giữ 65 ID cấu kiện/10 in-place và bounding box. 51/52 điều kiện tự động đạt, 75,5/76,5; 13 mục thủ công vẫn trống. PDF còn một số nhãn/chữ chồng nhau và chi tiết chưa đủ đặc tả, được ghi trong biên bản, không nhận là mô hình chuẩn.

- [x] T4: Qwen base phản hồi Revit, export dữ liệu/protocol/benchmark và cổng train. Prompt/mẫu JSON/lần thử lại được kiểm bằng GPU thật: bốn ca native kỹ thuật đều qua, ba ca qua lần đầu. Đây là kiểm định cấu trúc/ID/bám câu đã cung cấp, không phải độ chính xác chuyên môn. Hai biến thể Duplex cùng một nhóm, 130 bản ghi development; train/validation/test rỗng, chưa train/kích hoạt adapter.

- [x] T5: Chromium → API/MongoDB/Supabase/R2 → Qwen3-4B GPU thật → lưu/mở lại lịch sử giảng viên đã chạy thành công với RVT/JSON/PDF native. Dữ liệu test riêng đã dọn, hai lượt nghiên cứu cũ giữ nguyên. Sửa lỗi Windows worker kế thừa stdin bị tiến trình cha giữ, có test tái hiện RED/GREEN; không tăng timeout hoặc bỏ kiểm định. Toàn bộ backend và rubric cuối **579 đạt/3 skip/0 lỗi**, build và UI giả lập bốn role đạt. Bàn giao ở `data/exports/revit65_rollout_2026-11-22/`, cách chạy ở mục 21 cuối README.



**Phạm vi kiểm chứng:** toàn bộ backend/rubric cuối 579 đạt/3 skip; các bộ con không cộng thêm vào con số này. Lần đầu có 15 lỗi do DPAPI trong sandbox, đã chạy lại đúng môi trường và kiểm cả suite cuối. Qwen trên GPU thật đo định dạng/ID/câu bám dữ kiện; các metrics 73,47 giây của lượt UI cuối chỉ thuộc lần sinh cuối, không phải tổng thời gian giao diện vì có lần thử lại. Không diễn giải số test phần mềm thành độ chính xác chấm bài. Chưa có đánh giá độc lập đa công trình, chưa train Revit, chưa triển khai gateway/bộ cài phân phối chứa luồng Supabase. Qwen nhận facts/ID từ JSON, không trực tiếp đọc RVT hoặc hình ảnh PDF để chấm thiết kế.



**Ledger/chia việc:** `.local/revit65-rollout-20261122/progress.md`; contract ở `api-contract.json` cùng thư mục. Thực hiện song song các phần tách biệt theo skill dispatching-parallel-agents; backend/cấu hình/cloud do agent chính, UI chỉ sửa frontend, mô hình chỉ sửa bản sao/native scripts, dữ liệu/Qwen chỉ sửa module đã phân. Các lần chạy Revit/GPU điều phối riêng để không tranh tài nguyên. Nhánh hiện có thay đổi chưa commit; giữ nguyên `.git` và các chỉnh sửa không thuộc yêu cầu này.



## Rà soát 13 tiêu chí theo ủy quyền người dùng · 22/11/2026



**Yêu cầu đã chốt:** người dùng cho phép AI tự rà soát cả các mục vốn dành cho giảng viên. Áp dụng đúng rubric V1 và các mức 0/50/100%, có căn cứ theo từng mục; ghi người thực hiện là AI theo ủy quyền, không giả tên/chữ ký giảng viên. Giữ nguyên RVT, rubric và báo cáo máy ngày 21/11. Kết quả rà soát là lớp bổ sung có lịch sử riêng; không tự trở thành nhãn chuyên gia, điểm công bố hoặc dữ liệu test độc lập.



**Thiết kế/triển khai tối thiểu:** (1) mở bản sao RVT đã khớp SHA trong Revit 2027, xuất hình plan/elevation/3D và mặt cắt quan sát tạm, đọc thuộc tính cửa/thang/type/phase; rollback mọi view tạm và không lưu mô hình; (2) đối chiếu 13 thang mô tả, chỉ chấm khi đủ căn cứ, ghi điểm/lý do/hướng sửa và các phần chưa xác minh; (3) xuất JSON/HTML/Excel mới, lưu một lượt AI review private bổ sung trong Supabase, không ghi đè 65 dòng nguồn; (4) kiểm nguồn, tổng điểm phần đã chấm, đóng quyền client, retry và readback. Tổng /100 chỉ có khi cả 65 mục đã đủ căn cứ; mục máy chưa đánh giá vẫn null.



- [x] R1: thu 15 hình native (hai section và một 3D tạm đã rollback), đọc 65 instance vật lý/Room/type/phase; nguồn 2017 và bản 2027/rubric giữ đúng SHA-256.

- [x] R2: đã xem 13 mục; 8 có điểm (D25/D26/D28/D29/D30/D31 = 0, M32 = 2, M33 = 0,75), D27/M29/M30/M31/M34 giữ null với danh sách minh chứng cần bổ sung. Điểm AI phần đã chấm 2,75/15; kết hợp phần máy 36,25/83,5, 56/65 mục; tổng /100 vẫn null. Xuất JSON/HTML/Excel và bộ 15 ảnh tại `data/exports/revit_duplex_ai_review_2026-11-22/`.

- [x] R3: đã lưu lượt bổ sung `f081691b269a4d1b8b62705fd16ecaed` trong Supabase BIM_Grader. Readback: 1 mô hình/2 lượt/130 dòng, 52 dòng máy bằng lượt nguồn; 8 nhận xét AI và 13 quyết định giữ đủ, retry không trùng. Bảng `criterion_results` chuẩn giữ 13 `manual_pending`, nhận xét AI nằm ở `local_manual_reviews`/raw report, năm quyết định thiếu bằng chứng nằm trong inventory bổ sung; chưa công bố qua tài khoản giảng viên. 26 test contract/profile và 63 check core đạt; kiểm HTML desktop/mobile, Excel 65 dòng, hash ảnh và quyền private. Không nối thêm runtime/UI ngoài yêu cầu rà soát này.



**Bàn giao:** `RA_SOAT_13_TIEU_CHI.html`, `DUPLEX_AI_RA_SOAT_65.xlsx`, `review.json`, `cloud-verification.json` và minh chứng trong thư mục xuất mới. Một review độc lập xác nhận số điểm/bảo toàn nguồn, đã sửa tham chiếu M34 về trường inventory có thật trước khi nhập cloud. Đây là đánh giá AI theo ủy quyền; các cờ chuyên gia/chính thức/train/test độc lập giữ false. Thiếu hồ sơ ở năm mục không được thay bằng điểm 0 hoặc điểm đạt.



**Ledger:** `.local/revit-duplex-review-20261122/progress.md`. Điểm dễ sai cần kiểm: gán tất cả đạt không có bằng chứng; nhầm quyền AI với xác thực chuyên gia; thay null bằng 0; sửa điểm máy/nguồn; dùng kết quả AI làm ground truth; retry ghi đè lịch sử.



## Triển khai bằng mô hình duplex-two-story · 21/11/2026



**Goal/Spec:** dùng RVT do người dùng cung cấp tại `D:\duplex-two-story.rvt` (43.786.240 byte) làm mô hình phát triển đầu tiên cho luồng Revit 65. Giữ nguyên nguồn; chép hồ sơ vào `data/inputs/duplex_two_story/` và chỉ mở/lưu bản làm việc riêng trong Revit 2027. Không sửa rubric để làm mô hình đạt điểm, không gán mô hình chuẩn/nhãn giảng viên hay blind test từ một lượt tự kiểm.



**Implementation scope:** chạy trích xuất/65 điều kiện trên RVT thật → thống kê Level/Building Story/view/cấu kiện/phạm vi phase để đánh giá đầu vào → gói kết quả và danh sách cần sửa → contract nhập JSON 2.2.0 và bước lưu Supabase theo phương án hai database. Giữ MongoDB làm nguồn tài khoản/quyền và dữ liệu đang có, R2 giữ tệp lớn. Người dùng đã chọn project Supabase BIM_Grader; đã kiểm tra public/bim_insight không có bảng. Dùng schema riêng bim_insight, không tạo hệ đăng nhập thứ hai hoặc mở bảng phát triển cho client.



- [x] **D1 — Tiếp nhận/chạy thật:** nguồn Revit 2017 giữ nguyên SHA-256; chỉ nâng/lưu bản sao thành 2027. Đã đọc 52 facts, đánh giá 48/52 điều kiện tự động; native hiển thị đủ 65 mục và mở đúng view minh chứng. Bản làm việc cho người dùng ở `data/inputs/duplex_two_story/revit2027/`.

- [x] **D2 — Đối chiếu:** 28 đạt/20 chưa đạt/4 chưa đánh giá/13 chờ giảng viên, phần đã chấm 33,5/68,5; không có tổng /100. Lưu inventory và HTML/Excel đủ 65 kèm hướng xử lý. Mô hình thiếu Sheet/Section/Detail/Schedule/Grid, 11 Room có diện tích 0, một Room thiếu số, 11 warning, 10 in-place; không tự sửa mô hình hoặc chấm chuyên môn.

- [x] **D3 — Nền dữ liệu Supabase:** người dùng đã chọn BIM_Grader; áp dụng migration bốn bảng private và importer server-only, nhập 1 nguồn/1 lượt/65 dòng thật. Contract Python tính lại điểm máy, kiểm nguồn/hash, giữ nhận xét local chưa xác thực. PostgreSQL đã xác minh readback, RLS/quyền đóng cho client, retry không trùng, từ chối inventory đổi và rollback khi dòng con sai. Không cài secret vào app Windows.

- [x] **D3b — Tích hợp runtime/UI · cập nhật 22/11:** đã nối API tài khoản/quyền MongoDB, lớp/bài nộp/13 nhận xét/công bố từng phần, UI giáo viên/sinh viên và RVT/PDF/JSON trên R2. Chi tiết kiểm chứng hiện hành ở mục Triển khai trọn luồng Revit 65 đầu file.

- [x] **D4 — Kiểm chứng/bàn giao:** giữ hash nguồn, bản raw và rubric V1; 22 kiểm thử contract đạt (26 khi chạy cùng bốn test profile); native thật và SQL hosted đã kiểm. Một review độc lập không có Critical/Important, sửa Minor xung đột inventory khi retry. Helper đăng ký riêng đã dọn, Revit kiểm thử đã thoát. Bàn giao dưới `data/exports/revit_duplex_2026-11-21/`, không nhận đây là nhãn chuyên gia hoặc test độc lập.



**Ledger:** `.local/revit-duplex-20261121/`; không ghi đè minh chứng rubric/sample cũ hoặc dùng mô hình đã xem để công bố đánh giá độc lập.



## Dùng song song MongoDB và Supabase · 21/11/2026



**Quyết định người dùng:** dùng cả MongoDB và Supabase, thay cho chuyển toàn bộ hệ thống sang Supabase. Đã triển khai nền dữ liệu private cho Revit 65 và nhập mô hình duplex như mục trên; tài khoản/quyền MongoDB giữ nguyên. API/giao diện xác thực và chấm bài qua Supabase đã được nối ngày 22/11; xem mục triển khai đầu file.



| Nơi lưu/xử lý chính | Phạm vi |

|---|---|

| MongoDB hiện có | Tài khoản, phiên đăng nhập, bốn vai trò, profile; lớp/thành viên, giao bài và bài nộp hiện có; dự án IFC, lượt kiểm tra, nhãn va chạm, kết luận Qwen; metadata/quota/tham chiếu tệp R2 và khóa đồng bộ/xóa. |

| Supabase PostgreSQL bổ sung | Profile/phiên bản bộ 65 tiêu chí; lượt đánh giá RVT, điểm từng tiêu chí, minh chứng tham chiếu; nhận xét 13 mục thủ công, lịch sử và trạng thái công bố của luồng Revit 65 mới. |

| R2 private và cache local | Hồ sơ RVT/IFC/DWG/DXF/PDF/GLB, báo cáo lớn và các tệp đã được cấu hình quản lý; không đưa hình học hoặc trọng số AI vào bảng PostgreSQL. |

| Revit/Add-in và worker local | Trích xuất, tự kiểm 65 mục, đọc IFC/CAD, dựng hình, va chạm và Qwen; không thay trọng số/thuật toán do quyết định dùng hai database. |



**Một nơi lưu chính cho mỗi dữ liệu:** không nhân đôi tài khoản hoặc cùng bộ điểm ở hai database. Tài khoản/quyền hiện tại tiếp tục do MongoDB quản lý; chưa thêm một hệ Supabase Auth hoặc một lần đăng nhập khác. Các điểm của luồng bài tập cũ vẫn thuộc MongoDB; điểm của luồng Revit 65 mới thuộc Supabase. Luồng web Revit 65 riêng đã được bổ sung ngày 22/11; form chấm IFC 20 mục cũ được giữ nguyên.



**Liên kết và quyền:** dùng account_id/project_id/submission_id hiện có làm mã tham chiếu ổn định, có rubric ID/version/SHA-256, dấu kiểm nguồn và bằng chứng. Không ép toàn bộ ID MongoDB thành UUID mới. Backend phải kiểm quyền hiện hành trước khi đọc/ghi điểm; snapshot tên/vai trò trong minh chứng không được dùng làm quyền đăng nhập. Khóa quản trị Supabase phải ở dịch vụ máy chủ tin cậy, không đóng gói vào frontend/EXE/backend local phân phối cho người dùng. Thiết kế quyền bảng/RLS và endpoint sẽ được kiểm thử trước khi đưa dữ liệu thật lên.



**Tính nhất quán:** hai database không có khóa ngoại hay transaction chung. Luồng tạo/đồng bộ điểm phải có mã yêu cầu chống ghi lặp, trạng thái rõ và khả năng thử lại. Kiểm tra tham chiếu ở cả hai bên trước xóa bài/dự án; lỗi Supabase không được báo điểm đã công bố, lỗi xác thực MongoDB không được bỏ qua quyền. Giữ metadata R2 và namespace hiện tại để không mất tham chiếu hoặc xóa nhầm blob dùng chung.



**Thứ tự tiếp theo:** thiết kế contract nhận JSON Revit 2.2.0 và schema Supabase → kiểm quyền bằng cùng tài khoản MongoDB → nối lượt đánh giá/nhận xét/công bố điểm → UI giáo viên/sinh viên → thử lỗi đồng bộ, bốn role và dữ liệu thật. Trước mắt Add-in V1 vẫn tự kiểm/export local; kết quả local tiếp tục `is_official=false` cho tới quy trình giảng viên duyệt được triển khai.



## Chốt bộ 65 tiêu chí phiên bản 1.0 · 21/11/2026



**Goal/Spec:** người dùng giao tự nghiên cứu nhiều nguồn và chốt bộ mới. Giữ 31 bản vẽ/60 điểm, 34 mô hình/40 điểm, 52 tự động/13 thủ công. Chốt `BIM_INSIGHT_ARCH_RVT2027_65_V1`, trạng thái `project_baseline`, cho bài kiến trúc nhà hai tầng; đây là quyết định phạm vi nghiên cứu theo ủy quyền, chưa là phê duyệt của giảng viên. Bản nháp và minh chứng cũ được giữ riêng.



**Phạm vi thay đổi:** JSON nguồn → contract/validation/core → UI và JSON/HTML → Excel có căn cứ → build/package/installer → README. Tái sử dụng extractor hiện có; chỉ chấm điều kiện mà API thật sự đo. Ngưỡng số lượng, tỷ lệ, không link/in-place và mục tiêu 0 warning là quy ước của bài thực hành này, không gán thành yêu cầu ISO/TCVN hay quy tắc cho mọi dự án. Phần IFC ARCH–STR và dữ liệu/adapter AI không đổi.



- [x] **R1 — Nghiên cứu:** đọc Autodesk Help Revit 2027, hướng dẫn rubric của CMU/Cornell và UK BIM Framework Part D (2021); tách căn cứ kỹ thuật khỏi quyết định ra đề. Lưu URL, ngày truy cập, vai trò và giới hạn cho từng nguồn trong profile.

- [x] **R2 — Chốt:** đủ 65 điều kiện, lý do, giới hạn và mã nguồn; 13 mục thủ công có các mốc 0/50/100% cùng căn cứ cần quan sát. Chốt M03 ≥3 Level (trệt/lầu/mái), thêm tỷ lệ 1:5/1:10; làm rõ proxy bounding box M14 và truy xuất/giải trình M34. Giữ mã, trọng số và cơ cấu. Bản chốt vẫn xuất `is_official=false`.

- [x] **R3 — Đồng bộ:** RED trước khi có profile/DTO mới, sau đó 63 core checks và 9 pytest đạt; build 0 lỗi/0 cảnh báo. Excel 5 sheet và HTML dùng cùng JSON SHA-256 `81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c`. Đã cài gói `1f18e19ba0c66da7`; giữ hash bản nháp/bàn giao cũ, Add-in BIM Grader và RVT Autodesk gốc. JSON report mới 2.2.0 lưu phạm vi, nguồn và mốc điểm.

- [x] **R4 — Kiểm chứng/bàn giao:** một lượt review độc lập không có Critical/Important, sửa một tooltip còn ghi bản nháp, build và native lại đúng gói cuối. Revit 2027 thật đọc 52/52 metric, hiển thị 65 mục, mở đúng view và không sửa document sau trích xuất. Mẫu trả 42 đạt/10 chưa đạt/13 chờ rà soát; không có tổng điểm. Native component smoke không thay kiểm độ chính xác hay thao tác click ribbon/manual-dialog đầy đủ. HTML desktop/mobile đã render, xem ảnh và thử liên kết nguồn; Excel được đọc lại giá trị, chưa kiểm render Excel desktop. Bàn giao ở `data/exports/rubric65_v1_2026-11-21/delivery.json`. Hiệu chỉnh 5 mô hình, 20 test khóa và 2 giảng viên vẫn là bước tiếp theo, chưa thực hiện.



**Review focus:** không biến đề xuất thành chuẩn quốc gia/điểm chính thức; nguồn không tồn tại hoặc nguồn không hỗ trợ kết luận; tiêu đề vượt khả năng metric; số điểm/thang thủ công lệch giữa UI/core/Excel; lỗi đọc phải là chưa đánh giá được; giữ bản nháp, RVT và Add-in cũ. Tiến trình riêng ở `.local/rubric65-20261121/`.



## Add-in Revit 2027 mới · 21/11/2026



**Goal:** xây Add-in BIM Insight độc lập, đủ 65 mục (31 bản vẽ/60 điểm, 34 mô hình/40 điểm; 52 tự động/13 giảng viên). Giữ nguyên lõi IFC ARCH–STR và bản BIM Grader đã cài; không tái sử dụng DLL cũ.



**Spec:** yêu cầu người dùng xây Add-in mới; các yêu cầu của tài liệu kế hoạch 15 tuần vẫn giữ. Người dùng đã chọn “Chưa có, soạn bộ 65 tiêu chí mới để tôi duyệt”. Dùng profile mới `BIM_INSIGHT_ARCH_RVT2027_65_DRAFT_V1`, không đồng nhất với rubric BIM Grader cũ; không tự gắn trạng thái chuyên gia phê duyệt cho rubric.



**Architecture/Tech Stack:** C# .NET 10, Revit 2027 API đang cài, core chấm độc lập Revit, ribbon và cửa sổ kết quả, xuất JSON/HTML có fingerprint/phiên bản/bằng chứng. Không cần package NuGet bên ngoài. Không gọi cloud hoặc tự sửa RVT.



- [x] **A1 — Contract/core:** bộ dự thảo đủ 65 mục, tổng điểm 60/40; 52 tự động/76,5 điểm và 13 thủ công/23,5 điểm. 42 self-check đạt: thiếu dữ liệu khác 0 điểm, nguồn chưa lưu/khác phiên bản không chấm, thủ công chưa nhập không có tổng điểm, HTML escape, export không ghi đè và giữ trạng thái nhận xét chưa xuất. Dữ kiện tổng hợp không thay kiểm chứng Revit thật.

- [x] **A2 — Revit:** build thật không lỗi/cảnh báo; native trên bản sao RVT Autodesk đã lưu bằng Revit 2027 đọc đủ 52 metric, chấm 52 mục tự động (42 đạt/10 chưa đạt), 13 chờ giảng viên, không có tổng điểm. Đã hiển thị WPF, chọn minh chứng và mở đúng view qua RequestViewChange sau đóng bảng; document không bị sửa sau thao tác. Đây là component smoke, chưa click ribbon bằng người dùng và không là độ chính xác chuyên môn.

- [x] **A3 — Bàn giao:** 5 test installer đạt, gồm từ chối manifest khác chủ, package sửa đổi và phục hồi khi sao chép gián đoạn. Đã cài manifest riêng, giữ checksum 3 tệp Add-in cũ và RVT gốc; dọn đăng ký helper test. Excel góp ý, ZIP và minh chứng native ở `data/exports/revit_addin_2026-11-21/`; biên bản `delivery.json`. Chưa nối luồng điểm web/Supabase hoặc chấm chính thức.



**Interfaces:** Revit extractor → facts đã định kiểu/đơn vị và ID → core/profile → report → UI/export. Các mục chưa trích được phải là chưa đánh giá được; không suy có cấu kiện là thiết kế đúng. Bản nháp chỉ dùng tự kiểm; điểm chính thức cần quy trình duyệt.



**Ruling:** làm trong thư mục `revit-addin` mới của workspace hiện tại, nhánh `deploy/render-demo`; giữ nguyên thay đổi có sẵn, không commit/push hoặc tạo worktree vì `.git` chỉ đọc trong môi trường này. Ledger/log task ở `.local/revit-addin-20261121`.



**Review Focus:** không đọc được nguồn/nguồn thay đổi khi hash, dữ liệu thiếu hoặc không hữu hạn, profile sai cơ cấu, tiêu chí thủ công chưa nhập, export ghi đè hoặc mất dữ liệu, manifest trỏ sai/đụng Add-in cũ.



**Review cuối:** một lượt độc lập đã nêu các finding về phiên bản RVT, số đo không hữu hạn/cờ thiếu, cốt Level khác hệ quy chiếu, điều hướng view trong command read-only, giả trạng thái phê duyệt, installer ghi đè manifest khác chủ/khó retry, mất nhận xét chưa xuất, hiển thị 0 khi chưa đánh giá, tiêu đề vượt ý nghĩa số đo. Đã sửa, bổ sung hồi quy và chạy native; dùng cùng byte array để parse/hash rubric. Không dispatch lại reviewer. Các lần thử trước giữ log: bản sao mẫu kế thừa read-only, điều hướng đồng bộ bị Revit chặn và helper đăng ký event trong event; bản cuối dùng bản sao ghi được và yêu cầu view bất đồng bộ, đạt.





## Dữ liệu theo tình huống và huấn luyện theo epoch · 17/11/2026



**Goal:** tự tổng hợp nguồn gốc, cải thiện dữ liệu phản hồi ARCH–STR và thực hiện một đợt QLoRA có validation/chọn checkpoint trên laptop. IFC mới chỉ cần cho bước đánh giá độc lập; tiếp tục triển khai bằng JP/Snowdon hiện có, không coi chúng là blind test.



**Spec:** yêu cầu người dùng ngày 17/11 và phạm vi ARCH–STR đã chốt. Giữ IFC gốc, tài khoản, cấu hình, trọng số base và adapter pilot; không publish, push hoặc upload. Chỉ một file kế hoạch hiện hành, không tự commit các thay đổi có sẵn trong checkout.



**Architecture/Tech Stack:** tái sử dụng IfcOpenShell/NumPy để kiểm nhãn, bộ kiểm đầu ra của app và runtime Transformers 4.57.6/PEFT 0.21.2 hiện có. Phản hồi được phân theo loại cặp và yêu cầu kiểm chứng từ nguồn buildingSMART, không suy ý đồ thiết kế từ giao khối. Giữ các nhãn hình học cũ, thêm ca bề mặt thật nếu kiểm chứng được, loại trùng đầu vào. Trainer riêng theo epoch dùng lại NF4/rank 4/q_proj-v_proj, completion-only loss, batch một mẫu và gradient accumulation; chọn checkpoint bằng macro validation loss theo nhóm nhãn. Không cắt completion, không sinh ca giả để tăng số lượng hoặc gán chuyên gia xác nhận.



**Interfaces/Scope:** `knowledge.py`/JSON → checklist của cặp và nguồn; `ai.py`/nhãn frontend → schema và prompt chung; `label_arch_str.py` → target theo tình huống; module `feedback_data.py` → bộ JSONL/manifest phiên bản mới; module `feedback_train.py` → validation theo epoch, checkpoints/adapter cuối; module đánh giá dùng cùng validator để đối chiếu base/adapter trên toàn bộ development validation. Pilot CLI cũ giữ giới hạn 20–50 bước và tiếp tục hoạt động.



- [x] **T1 – Nguồn và phản hồi:** đọc tài liệu gốc (IFC properties/relationships, QLoRA, PEFT, Transformers, datasheets), lưu ngày/phiên bản/vai trò/giới hạn. RED → GREEN cho checklist cửa/lỗ mở, thang/chiếu nghỉ, tường/chịu lực, liên kết; giữ tương thích MEP và không gán quy chuẩn/số đo tự phát.

- [x] **T2 – Dữ liệu mới:** kiểm fingerprint bộ V3 và IFC cache, tạo phiên bản mới có checklist/target theo tình huống. Thêm hai surface_review thật đã kiểm chứng độc lập là thiếu bằng chứng. Audit riêng số ca gốc, số prompt, phân bố lớp, số target khác nhau, source hashes và loại trùng giữa train/validation; không gọi lặp lại/đổi câu chữ là ca độc lập.

- [x] **T3 – Trainer đầy đủ:** test trước các cửa sổ accumulation cuối epoch, validation token/macro loss, giữ checkpoint đạt ngưỡng cải thiện/early stop, chặn rò rỉ và ghi đè. Thêm CLI validate/train với epochs 1–5, accumulation 1–4, context tối đa 1024, cap số cập nhật và thời gian rõ ràng. Lần chạy hai epoch, LR 0,0001, accumulation 2; preflight dùng runtime/tokenizer/trọng số thật đạt, không sửa base/pilot.

- [x] **T4 – Thực nghiệm:** train bằng GPU thật; lưu mọi epoch và adapter tốt nhất, kiểm tensor/hash/nạp lại. So sánh phản hồi base/candidate bằng cùng validator/checklist trên toàn bộ development validation. Candidate chưa đạt gate thiếu bằng chứng; giữ cấu hình cũ và lưu đầy đủ lỗi, không tự bật chỉ vì loss giảm.

- [x] **T5 – Bàn giao:** regression backend, kiểm tra UI khi thay nhãn/checklist, review đọc riêng một lần và sửa finding có test. Cập nhật README, biên bản, dữ liệu và hướng dẫn cung cấp IFC độc lập; không bắt người dùng chờ/chốt lại các bước đã duyệt.



**Pre-flight interfaces:** target mới phải qua schema app; train/validation phải dùng cùng prompt/Knowledge snapshot; tensor checkpoint phải tương thích loader hash-pinned hiện có. Quyết định: thêm các check enum mới, giữ enum cũ hợp lệ và cập nhật frontend; tạo dataset mới bất biến; không mở rộng pilot thành trainer không giới hạn.



**Review Focus:** nhãn bề mặt không được nâng thành hard clash; khai báo LoadBearing/connection không đồng nghĩa phê duyệt thiết kế; input trùng không có target mâu thuẫn; gradient window cuối/AMP skip không bỏ mẫu hoặc tính thừa bước; loss validation chỉ tính completion và không dùng test; checkpoint thiếu tensor/ghi đè/sai base bị chặn; đánh giá rule compliance không phải độ chính xác chuyên gia. Các tham số là cấu hình thực nghiệm, kết quả sẽ ghi sau khi chạy.



**Ledger 17/11:** Knowledge v3 có 13 thẻ/18 nguồn, thêm bốn checklist có căn cứ. Bộ V4 gồm 97 prompt train (45 giao/49 không giao/3 thiếu dữ liệu) và 54 development validation (25/27/2), không trùng source/prompt giữa hai tập; 16 dạng phản hồi train. Preflight thật: dài nhất 682 token, không cắt completion, dự kiến 98 cập nhật cho hai epoch. 56 test trọng tâm đạt; build và UI desktop/mobile với checklist mới đạt, database test localhost đã dọn. Full backend và thực nghiệm GPU còn đang chạy tại thời điểm ghi dòng này.



**Final review/Ruling:** một reviewer fresh-context đọc riêng, không sửa file hoặc chạy GPU; không có finding Important/Critical. Minor: `min_delta=0,001` áp dụng cả chọn checkpoint và patience. Giữ hành vi này và mô tả là checkpoint tốt nhất theo ngưỡng cải thiện; một cải thiện nhỏ hơn ngưỡng không đổi checkpoint. Không diễn giải thành cực tiểu loss tuyệt đối. Reviewer không thay thế bằng chứng native.



**Ruling về test độc lập:** người dùng sẽ bổ sung IFC vào `inputs` sau. Tiếp tục train/validation hiện có; không tự đổi tên/chia tầng JP/Snowdon thành test mới hoặc ghi xác nhận chuyên gia thay người có trách nhiệm.



**Ruling sau regression:** ca test registry phát hiện mã AS04 của nhóm sàn mới trùng AS04 tham chiếu chung trong đề cương cũ. Tách nhóm sàn thành **AS05**, giữ AS04 cho tham chiếu chung cần bằng chứng. Hai test quan sát RED rồi GREEN; 22 test policy/registry/data/evaluation đạt. Xuất **dataset-v5** để sửa metadata/ảnh chụp protocol, giữ dataset-v4 đã dùng train. Hai JSONL, Knowledge và cấu hình train V4/V5 có SHA-256 giống hệt; không cần train lại chỉ vì đổi mã nhóm. Biên bản `metadata-correction.json` ghi fingerprint đối chiếu, không thay nhãn hình học hoặc xóa lịch sử.



**Train GPU thật:** hoàn tất hai epoch/98 cập nhật, không AMP skip; mỗi epoch dùng đủ 97 case duy nhất (45 giao/49 không giao/3 thiếu dữ liệu), validation 54 case. Toàn lượt 1.121,44 giây; macro loss validation baseline 2,12056 → epoch 1: 0,70051 → epoch 2: 0,44617. Chọn epoch 2, nạp lại khớp tensor, base giữ nguyên hash. Adapter riêng `data/adapters/arch-str-feedback-v2`; adapter pilot cũ giữ nguyên hash. Đây là loss của target trợ lý, không phải độ chính xác thiết kế. So sánh sinh phản hồi 54/54 đã hoàn tất; kết quả dưới đây, không đổi cấu hình app.



**Regression cuối:** suite đầy đủ sau sửa AS05 dưới tài khoản Windows thật **485 passed, 3 skipped, không warning**, 1.073,79 giây. Ba skip là large-transfer tùy chọn, MongoDB URI integration tùy chọn và desktop loopback tùy chọn; UI lần này dùng MongoDB localhost thật và đã dọn database riêng. Build và ảnh UI desktop/mobile đạt; AI trong UI là fixture, native GPU comparison tách riêng. Lượt đầy đủ trước đó 484 passed/1 failed/3 skipped phát hiện expectation AS04 cũ; đã giữ log và sửa, không che finding. Tắt cache provider ở lượt cuối để tránh cache pytest cũ do sandbox sở hữu, không thay ACL hoặc DPAPI. Hai thư mục pytest task đã dọn bằng đường dẫn tuyệt đối kiểm tra phạm vi; giữ log và các artifact nghiên cứu.



**Đối chiếu GPU cuối/Ruling:** cả base/candidate 54/54 đầu ra hợp lệ; checklist task pass **2/54 → 51/54**. Hai ca surface_review AS03 có `complete_geometry` trong checks/missing data **base 2/2 → candidate 0/2**; candidate có lời nhắc xác minh bằng văn bản, nên không gọi đây là hai kết luận hình học sai hoặc hai phản hồi không nhắc bất định. Gate đã đặt yêu cầu trường máy đọc rõ ràng, giữ nguyên gate và kết quả không đạt. Một ca cửa–dầm thiếu `opening_relationship`. Chưa chạy API với candidate hoặc kích hoạt nó; cấu hình nguồn vẫn `jp-feedback-pilot-v1`, bản cài Windows giữ base. Không chọn route/model bằng nhãn đáp án hoặc đổi validator sau khi xem kết quả để nâng điểm. Toàn lượt so sánh 2.086,26 giây, base/hash và adapter được xác minh lại.



Bàn giao ở `data/exports/feedback_2026-11-17/delivery.json`; `comparison.json`/`comparison-raw.json` giữ toàn bộ 108 phản hồi và các chỉ số, `failure-analysis.json` giữ ba ca chưa đạt cùng target trợ lý. Dữ liệu hiện hành V5, tensor candidate và checkpoint epoch 1–2 giữ riêng; README mục 18 có lệnh tái lập. Chưa có test độc lập hoặc độ chính xác chuyên gia. Công trình mới người dùng bổ sung sẽ khóa riêng làm test; mở rộng train cần nguồn train khác, không nhập các ca validation này sang train. Chưa benchmark PDF-RAG hoặc fine-tune chấm điểm/kết luận tổng thể trong đợt này.



## Ổn định Qwen và train pilot · 14/11/2026



Yêu cầu: xử lý phản hồi Qwen bị chặn và chuẩn bị rõ dữ liệu cần đưa vào để train. Dùng bộ JP đã tự gán nhãn kỹ thuật, không đổi thành nhãn chuyên gia. Giữ nguyên IFC, tài khoản, trọng số và các thay đổi source có sẵn; không deploy hoặc đồng bộ R2 trong đợt này.



Thực hiện inline theo `writing-plans`/`executing-plans`, kiểm thử RED → GREEN cho hành vi mới. Không tạo thêm file kế hoạch hoặc tự commit checkout đang có thay đổi.



- [x] Chẩn đoán: chạy lại đúng cặp JP từng bị chặn bằng Qwen thật, lưu đầu ra cục bộ và điều kiện kiểm tra bị vi phạm. Phạm vi: `ai.py`, `qwen_worker.py`, các caller, test và minh chứng mới ở `data/exports/qwen_2026-11-14`.

- [x] Ổn định phản hồi: sửa nguyên nhân đã quan sát; phân biệt lỗi cấu trúc/nguồn/phạm vi bằng mã hữu hạn, chỉ sửa lại một lần khi cần, tiếp tục chặn phản hồi sai. Kiểm tra hủy/quyền hiện hành trước khi lưu sau suy luận.

- [x] Train: kiểm dữ liệu/hash, chạy pilot QLoRA 20 bước trên 95 mẫu JP; lưu adapter riêng và bằng chứng cập nhật/nạp lại, không tự coi pilot là fine-tune hoàn chỉnh.

- [x] Tích hợp: cho phép nạp adapter được xác minh riêng với đúng model/revision/hash, bảo toàn mode base và nguồn model của các caller. Chạy đối chiếu base/adapter trên development validation; chỉ kích hoạt sau đánh giá, không gọi Snowdon là test độc lập.

- [x] Bàn giao: cập nhật README với kết quả thật, dữ liệu đầu vào cần bổ sung, cách train/chọn model/hoàn tác; chạy regression và một lượt review riêng.



Giao diện chung: dữ liệu JSONL/manifest hiện hành → trainer → adapter/checksum; cấu hình AI/worker → phản hồi đã kiểm → lưu lịch sử. Ràng buộc: cùng prompt/parser cho base và adapter; không dùng validation trong train; không sửa dataset bất biến để vừa prompt mới. Mọi thay đổi prompt phải tái tạo dataset phiên bản mới và kiểm lại context nếu cần.



Review Focus: cấu hình cũ vẫn chạy base; adapter giả/sai revision/extra weights phải bị chặn; kết quả retry không hợp lệ không được lưu; logout/đổi quyền/hủy trong lúc GPU chạy phải chặn lưu; so sánh trên nhãn trợ lý chỉ là đánh giá phản hồi kỹ thuật, không phải độ chính xác thiết kế.



**Kết quả thực thi:** đã tái hiện `coordinate_opening + target=pair` thiếu điều kiện phê duyệt, không phải JSON hỏng. Prompt mới qua cùng ca Qwen base thật trong 46,107 giây, validator không nới. Có mã lỗi hữu hạn và tối đa một lần thử sửa; các ca không hợp lệ không lưu. Reauthentication dưới project lock chặn lưu khi đổi role, khóa tài khoản, logout, thu hồi quyền hoặc buộc đổi mật khẩu trong lúc suy luận.



Bộ V3 tạo lại prompt, giữ nguyên 240 nhãn/proof JP V2; 95 train, 54 development validation, tối đa 594 token, không cắt completion. Pilot **20/20 bước optimizer** hoàn thành trong 94,009 giây (train 59,942 giây), adapter đổi thật/nạp lại khớp, base giữ nguyên. LoRA rank 4, q_proj/v_proj, NF4, file `data/adapters/jp-feedback-pilot-v1/adapter_model.safetensors` có SHA-256 `3917c04c99a8d235770937847db1e24f790640082a67aff634c790cb00b3ed0a`. Chỉ 20 bước, không nói đã học hết bộ dữ liệu hoặc hoàn thành fine-tune.



So sánh **12 mẫu development validation** cùng prompt/validator: base và adapter đều 12/12 hợp lệ, action-target trùng mẫu trợ lý đều 7/12; chưa chứng minh cải thiện hoặc độ đúng thiết kế. Gate kỹ thuật cho trial đạt, không phải kiểm định thống kê. Adapter được bật **chỉ cho phản hồi từng cặp** trong app source; tổng kết và phân tích bài nộp giữ base theo cấu hình mặc định. API thật trên ca cũ trả hợp lệ ngay lần đầu khoảng 47,850 giây, lưu/đọc lại khớp adapter; UI thật 1536/390 px mở đúng lịch sử, không mock/không lỗi JavaScript. Dự án và 160 nhãn gốc giữ nguyên; lượt này thêm một phản hồi AI riêng, không biến phản hồi đó thành nhãn train.



**Review cuối:** hai finding quan trọng đã sửa với RED → GREEN: không cho PEFT thiếu LoRA tensor/chèn base weights vẫn được coi verified; không phụ thuộc cwd khi đọc hint đường dẫn base của adapter. 3 test CPU trong môi trường AI dùng model cực nhỏ tạo tại chỗ, không tải model/GPU, kiểm đủ tensor/thiếu tensor/base injection. Bổ sung 2 ca tương thích CLI: payload base không có adapter null để bản cũ vẫn đọc được; bật adapter chỉ ghi thư mục dữ liệu hiện tại, cấu hình bản cài Windows giữ base. Không dispatch re-review hoặc sửa các thay đổi cũ ngoài phạm vi.



**Kiểm chứng:** toàn bộ backend chạy dưới tài khoản Windows thật đạt **456 passed, 3 skipped**; lượt sandbox trước đó 440 passed/15 failed/3 skipped do DPAPI Windows bị hạn chế, không đổi code mã hóa để né lỗi. Sau phần tương thích CLI và giới hạn adapter về cặp cấu kiện xây dựng (cặp MEP/proxy chưa phân loại vẫn base), 27 test repair/adapter đạt; 3 test CPU LoRA đạt; build và UI tổng hợp desktop/mobile đạt. Script UI cũ `test:ai-ui` yêu cầu server/fixture được chuẩn bị nên không dùng trực tiếp; dùng harness `test:arch-str` tự quản lý localhost/database riêng. Một lần UI thật chọn trùng selector đã được sửa trong script kiểm thử; lần cuối đạt, biên bản trước giữ riêng.



Final: Ruling: độ chính xác chuyên ngành chưa được nghiệm thu — nhãn trợ lý phục vụ pilot phản hồi, chưa dùng làm benchmark/chấm điểm chính thức; chi phí nếu diễn giải sai là công bố sai độ chính xác hoặc điểm. Muốn đánh giá độc lập cần một công trình ARCH–STR mới, khóa riêng và nhãn có căn cứ.



Final: Ruling: chưa rebuild bộ cài Windows — adapter đang được dùng/test ở app source, giữ cấu hình cũ của bản cài ở base; chi phí là bản cài cũ chưa sử dụng tính năng adapter mới. Native comparison và full suite đã được tự kiểm chứng như trên, không còn để ngỏ theo phạm vi reviewer đã nêu.



Bàn giao [biên bản thực thi](../data/exports/qwen_2026-11-14/delivery.json), [pilot train](../data/exports/qwen_2026-11-14/jp-labels-v3/pilot-training.json), [so sánh](../data/exports/qwen_2026-11-14/comparison-summary.json), [API thật](../data/exports/qwen_2026-11-14/native-api-summary.json), [UI thật](../data/exports/qwen_2026-11-14/native-ui/result.json), [Excel thu thập dữ liệu](../data/exports/qwen_2026-11-14/DU_LIEU_CAN_BO_SUNG.xlsx). README mục 17 có dữ liệu cần đưa thêm, train lại, bật adapter và hoàn tác. Không upload IFC/dataset/trọng số; giữ tài khoản, nguồn MEP và nguồn ARCH/STR.



## Thuyết minh phương pháp và thực nghiệm theo góp ý cô Nguyệt · 11/11/2026



**Phạm vi hiện hành đã được người dùng chốt ngày 11/11/2026: 02 mô hình IFC — ARCH và STR.** Một IFC Kiến trúc và một IFC Kết cấu thuộc cùng công trình/phương án/giai đoạn, được kiểm tra cùng hệ tọa độ. MEP là hướng phát triển tiếp theo, không phải đầu vào bắt buộc hoặc điều kiện nghiệm thu trong 12 tuần.



**Cách đọc:** đây là phần thuyết minh hiện hành để trình bày pipeline, căn cứ lựa chọn và phương pháp đánh giá. Các ngưỡng, rubric mẫu, quy mô dữ liệu và chức năng ghi **đề xuất** cần được thống nhất trước thực nghiệm; chúng không phải kết quả đã đạt. Các mục có ngày phía dưới lưu lịch sử triển khai, gồm cả các phép thử MEP trước khi thu hẹp; chúng không chứng minh độ chính xác ARCH–STR. Phát biểu cũ về việc chưa có module chấm bài không mô tả source hiện tại. Lịch 12 tuần tại mục 5 giữ mốc 30/10/2026–21/01/2027. Không tạo thêm file kế hoạch.



### Đợt triển khai ARCH–STR · 13/11/2026



#### Cập nhật bộ JP và gán nhãn để train thử · yêu cầu bổ sung 13/11/2026



**Goal:** kiểm tra `archjp.ifc`–`strjp.ifc` mới, tự tổng hợp căn cứ và xuất bộ nhãn kỹ thuật/SFT có thể dùng cho train thử Qwen3-4B trên laptop. Giữ nguyên MEP cho nhánh phát triển sau và giữ lịch sử Snowdon.



**Architecture:** dùng engine hiện có để sàng lọc; kiểm lại giao bằng điểm nằm trong hai mesh kín và khoảng cách tới bề mặt, kiểm ca âm bằng AABB tách biệt của hình học nguồn. Nhận xét SFT được soạn theo quy tắc có nguồn, kiểm schema và ghi nguồn trợ lý. Nhãn ý đồ thiết kế vẫn để chưa xác định khi thiếu bằng chứng; `expert_accepted=false` không ngăn pilot học phản hồi kỹ thuật, nhưng ngăn tuyên bố là ground truth chuyên gia.



**Tech Stack:** IfcOpenShell 0.8.5, NumPy, FastAPI/MongoDB hiện có; Qwen3-4B pinned revision, NF4/PEFT trên môi trường AI riêng. Không thêm thư viện hình học/AI chỉ để thực hiện bước này.



**Spec:** phạm vi A1–A8 trong tài liệu này và yêu cầu người dùng tự gán nhãn để tiến tới train. Lựa chọn thực hiện là quy tắc + kiểm chứng hình học; gán thẳng dự đoán Qwen thành nhãn chuẩn không có bằng chứng sẽ làm sai đánh giá. Nhãn chuyên gia sẽ bổ sung sau cho benchmark chính thức, không chặn việc xuất dữ liệu pilot có ghi rõ nguồn tự động.



- [x] Hash/preflight JP: đối chiếu IFC, đơn vị, placement, tầng; giữ chênh lệch cao độ khoảng 100 mm như nguồn, chưa tự dịch mô hình.

- [x] Knowledge: bổ sung nguồn buildingSMART về tầng/cốt, tài liệu hình học, nghiên cứu weak supervision và tài liệu SFT/PEFT; lưu phiên bản/ngày, giới hạn và vai trò của từng nguồn.

- [x] `backend/research/label_arch_str.py` và test: nhãn giao có witness bên trong hai mesh kín, nhãn không giao có AABB cách biệt; kiểm ca tiếp xúc, bao chứa, mesh hở, NaN, sai nguồn và ghi đè. Trường hợp không đủ bằng chứng phải abstain.

- [x] Xuất nhãn, JSONL và dataset card: tách nhãn hình học với quyết định thiết kế, loại trùng prompt, chia theo họ công trình. JP dùng train pilot; Snowdon chỉ là development validation vì đã được sử dụng trước đó. Không tạo test độc lập giả bằng tầng/phiên bản.

- [x] Mở rộng `backend/research/pilot.py` để đọc JSONL, chỉ tính loss trên completion, kiểm độ dài đầy đủ trước train và giữ hash/adapter riêng; chạy kiểm chứng đọc/tokenize dữ liệu thật, chưa tự kích hoạt adapter trong app.

- [x] Cập nhật đúng dự án/lượt kiểm tra trong app bằng API có đăng nhập; lưu nguồn `assistant`, xuất nhãn và minh chứng UI. Bảo toàn hồ sơ/dự án cũ, tài khoản và trọng số gốc.



**Review Focus:** không biến engine-only thành kiểm chứng độc lập; không suy chênh cốt thành lệch tọa độ; không gán chuyên gia phê duyệt hoặc đo độ chính xác thiết kế từ nhãn tự động; không để cùng prompt/họ mô hình lọt hai tập; không cắt mất completion hay tính loss trên chỉ dẫn. Kết quả thực hiện và kiểm chứng được ghi ngay dưới đây.



**Kết quả cập nhật JP:** các IFC mới là `archjp.ifc` (14.757.123 byte), `strjp.ifc` (22.958.818 byte), `mepjp.ifc` (giữ ngoài phạm vi). Cả hai IFC ARCH/STR là IFC4, đơn vị nguồn mm → m = 0,001. Gốc context trùng; placement của các tầng cùng tên có chênh khoảng 100 mm và chưa thấy khai báo FFL/SSL để tự kết luận nguyên nhân. Không áp phép dịch nào. Hash hai IFC trước/sau giữ nguyên. Hồ sơ `test` mà người dùng đã nhập được giữ; dự án chuẩn bị train mới có tên **JP_ARCH_STR_Training_20261113**, ID `91f00a26-47fb-4d58-982d-d1920443a4d2`, bộ môn nhập rõ ARCH/STR.



Lượt app `c954796a927c4bd3b51119ac39e39954` kiểm tra **5.830 cấu kiện**, thiếu hình học 0, chưa kín 83; ghi nhận **2.478 giao hình học + 170 cặp bề mặt cần rà soát**, vẫn `partial`. API chạy/lưu khoảng 69,313 giây; lượt nghiên cứu riêng có bước hình học 60,720 giây, RSS đỉnh cây tiến trình 645.083.136 byte. Đây là hai phép đo khác phạm vi, không quảng bá thành tốc độ tổng quát cho mọi IFC.



**Tự xác nhận và gán nhãn kỹ thuật:** 240 ca JP được chọn và kiểm chứng: **120 giao** có witness bên trong hai mesh kín/hướng nhất quán và cách mỗi bề mặt >2 mm; **80 không giao** có AABB của mesh nguồn tách biệt; **40 chưa đủ dữ liệu** dùng dạy phản hồi thận trọng. Biên 2 mm là thiết lập kiểm chứng thực nghiệm, không phải quy chuẩn. Một hard candidate không vượt được kiểm tra được cách ly. Đây là phép tính bổ sung trên cùng mesh nguồn, không phải đối chiếu as-built hoặc xác nhận thiết kế độc lập. Các ca giữ `origin=assistant_rule_geometry_verified`, `design_label=null`, `expert_accepted=false`; `train_eligible=true` chỉ cho pilot phản hồi kỹ thuật. Không còn chờ nhãn chuyên gia để chạy pilot này; benchmark/chấm điểm thiết kế chính thức vẫn cần dữ liệu đánh giá riêng.



Bản **jp-labels-v2** cân bằng lựa chọn ca âm theo nhóm: AS01=48, AS02=17, AS03=175. Sau loại prompt trùng còn **95 mẫu train JP**, **54 mẫu development validation Snowdon**; một prompt trùng giữa hai họ được loại. Snowdon đã dùng trong phát triển nên không coi là blind test; chưa có tập test cuối độc lập. V1 được giữ làm bản kiểm tra ban đầu, V2 là bộ được khuyến nghị hiện hành. Không tự đặt tỷ lệ chính xác từ nhãn do quy tắc tạo.



Knowledge v2 có 11 thẻ/14 nguồn; giao thức nhãn có 9 nguồn gồm buildingSMART, IfcOpenShell, ETH Zurich, nghiên cứu weak supervision, scikit-learn, Qwen và Hugging Face. Ghi rõ phần tham khảo khái niệm, phần tự triển khai và giới hạn; không tuyên bố đã chạy bộ denoising Snorkel. Đã sửa ba điểm qua review độc lập: 20 bước đầu phải có đủ loại nhãn (bộ hiện tại: 10 giao, 9 không giao, 1 abstain), chặn file validation bị dùng làm train, bắt buộc đủ checksum `geometry.h5` và `objects.ifc` trước đọc cache.



**Kiểm chứng:** 88 test backend liên quan đạt; build frontend và UI tổng hợp 1536/390 px đạt. UI thật mở hai IFC JP, xoay/phóng/cô lập cặp, đọc lại đủ **160 nhận xét trợ lý** sau restart, mở kết luận và xuất lại JSON, không lỗi JavaScript/tràn ngang. 80 ca không giao ở dataset riêng vì không phải cặp engine đã báo. Qwen base thật tạo kết luận tổng thể HTTP 200 khoảng 46,953 giây; một đề xuất từng cặp bị chặn `ai_output_invalid` sau 45,422 giây, không dùng làm nhãn. Kiểm tra weights/tokenizer thật trên bộ V2 đạt: 95/54 ví dụ, tối đa 636 token, loss chỉ trên completion, không cắt mẫu; `optimizer_steps=0`, chưa tạo/kích hoạt adapter và chưa đo VRAM của lượt train.



Bàn giao [biên bản JP](../data/exports/arch_str_2026-11-13/jp-labels-v2/delivery.json), [Excel 240 ca](../data/exports/arch_str_2026-11-13/jp-labels-v2/NHAN_JP_240_CA.xlsx), [train JSONL](../data/exports/arch_str_2026-11-13/jp-labels-v2/train.jsonl), [dataset card](../data/exports/arch_str_2026-11-13/jp-labels-v2/DATASET_CARD.md), [giao thức có nguồn](../data/exports/arch_str_2026-11-13/jp-labels-v2/label-protocol.json), [kiểm chứng sẵn sàng train](../data/exports/arch_str_2026-11-13/jp-labels-v2/training-readiness.json). Lệnh train pilot và cách mở dự án ở mục 16 README. Tệp nguồn/tài khoản/trọng số gốc được giữ, không tự upload R2 hoặc publish dataset.



Người dùng đã chốt ARCH–STR và yêu cầu tự tổng hợp nguồn Internet, triển khai các bước tiếp theo. Thực hiện ngay trên source hiện tại, giữ các thay đổi tài liệu đang có; chỉ dùng dữ liệu thử riêng và giữ nguyên IFC nguồn. Không thêm file kế hoạch khác.



- [x] Knowledge: tổng hợp 10 bản ghi có 13 nguồn buildingSMART/IfcOpenShell/Autodesk, phiên bản/ngày tra cứu, phạm vi và giới hạn; trạng thái `draft_for_expert_review`, không tự coi là quy chuẩn hoặc phê duyệt thiết kế.

- [x] App: bỏ thiên lệch MEP ở số liệu/cảnh báo/retrieval; thêm phản hồi rà soát ý đồ thiết kế cho cặp cấu kiện xây dựng, giữ kiểm schema, quyền, lịch sử và hỗ trợ MEP hiện có.

- [x] Kiểm chứng: test hồi quy và UI desktop/mobile, mô hình tổng hợp ARCH–STR có đáp án hình học độc lập; không suy kết quả tổng hợp thành độ chính xác thiết kế.

- [x] Hồ sơ thật: chạy riêng hai IFC Architectural/Structural tại `data/inputs/37/MODEL`, lưu hash/preflight/coverage/kết quả/chi phí; không ghi Atlas/R2 production.

- [x] Dữ liệu: xuất 100 ca ứng viên và bộ nhãn chờ duyệt, giữ riêng dữ liệu tổng hợp và hồ sơ thật; chưa train hoặc khóa test từ nhãn chưa được kiểm chứng.



Các test trọng tâm: cặp cửa–dầm, thang–sàn, tường–cột; nguồn PDF không thuộc dự án; MEP cũ; bề mặt chưa kín; GUID/tham chiếu chung; tệp đầu ra không ghi đè nguồn; nhãn ứng viên không tự trở thành nhãn chuyên gia. Dấu hoàn thành ở trên xác nhận công việc kỹ thuật đã thực hiện, không xác nhận mô hình hoặc Knowledge đã được chuyên gia nghiệm thu.



| Hạng mục đã kiểm chứng ngày 13/11/2026 | Kết quả và phạm vi minh chứng |

|---|---|

| Knowledge có nguồn | `backend/app/arch_str_knowledge.json`: 10 thẻ/13 nguồn, có giới hạn áp dụng. IfcOpenShell phân biệt giao, tiếp xúc và khoảng hở; buildingSMART giải thích đơn vị, vị trí, GUID, lỗ mở/cấu kiện chèn và ngữ nghĩa cửa/thang/tường. Các tài liệu IFC4.3 development chỉ làm căn cứ khái niệm; không thay phiên bản IFC của đầu vào hoặc quy chuẩn dự án. |

| Hồi quy và giao diện | 408 backend tests đạt, 2 skip tùy chọn (truyền tệp lớn và khởi động desktop); build frontend đạt. Playwright nhập hai IFC tổng hợp qua parser thật, chạy 24 giao hình học, chọn cặp 3D, kiểm tra desktop 1536 px/mobile 390 px, không lỗi JavaScript hoặc tràn ngang. Phản hồi AI trong phép thử UI là fixture có kiểm soát. |

| Hình học có đáp án dựng trước | 60 ca hộp tổng hợp: hard clash TP=24, FP=0, FN=0; nhánh clearance TP=48, FP=0, FN=0. Precision/recall 1,0 chỉ trong bộ hộp này. Không phải 60 công trình độc lập, không chứng minh chất lượng phát hiện lỗi thiết kế/cửa/thang thực. |

| Snowdon ARCH–STR thật | 7.645 cấu kiện đã kiểm tra; thiếu hình học 0; 237 bề mặt chưa kín. Có 2.796 giao hình học + 1.129 cặp `surface_review`, trạng thái **partial**. Thời gian 117,759 giây chỉ cho bước hình học/va chạm, không phải toàn bộ nhập và xử lý; RSS đỉnh cây tiến trình khoảng 1,17 GiB, lấy mẫu 0,2 giây. |

| Điều kiện tọa độ | Hai IFC có gốc context trùng và cùng đơn vị feet → mét 0,3048. Thực nghiệm có điều kiện cùng hệ quy chiếu; vẫn cần đối chiếu điểm khống chế/trục và phương án với hồ sơ gốc. Trùng gốc không tự chứng minh phối hợp đúng. Hash hai IFC trước/sau giữ nguyên. |

| Qwen3-4B thật | Model gốc NF4 trên RTX 3050 Laptop: API đề xuất từng cặp 46,188 giây; API kết luận tổng thể 42,906 giây, gồm kiểm hash/nạp/sinh. Lưu và đọc lại sau phiên app mới thành công. Đã chặn trường MEP không phù hợp ở cặp xây dựng; kết luận vẫn `incomplete`/cần rà soát. Đây là xác minh tích hợp, chưa là benchmark chất lượng chuyên ngành. |

| Bộ ứng viên và đề cương đánh giá | 100 ca chờ duyệt: AS01=3, AS02=4, AS03=93; 10 ID pilot chỉ rõ trong JSON. Chưa có AS04 hoặc ca âm tính thật được xác nhận. Rubric đề xuất 100 điểm, giao thức so sánh rule/model gốc/model + Knowledge/model đối chứng/adapter và split manifest đã xuất; chưa đánh giá mô hình đối chứng hoặc huấn luyện. |



Bằng chứng: [biên bản bàn giao](../data/exports/arch_str_2026-11-13/delivery.json), [báo cáo Snowdon](../data/exports/arch_str_2026-11-13/snowdon/summary.json), [100 ca ứng viên](../data/exports/arch_str_2026-11-13/snowdon/candidate-labels.json), [giao thức benchmark](../data/exports/arch_str_2026-11-13/snowdon/benchmark-protocol.json), [điều kiện chia tập](../data/exports/arch_str_2026-11-13/snowdon/split-manifest.json). Log kiểm thử chi tiết nằm trong `.local/arch-str-20261113/`; không đưa credential vào báo cáo.



**Cổng tiếp theo:** trợ lý đã rà soát kỹ thuật sơ bộ 10 cặp trong app như biên bản bên dưới; giảng viên/kỹ sư vẫn cần xác nhận căn cứ và cách xử lý trước khi dùng làm nhãn chuẩn. Mở rộng đủ nhóm ca, bổ sung ca âm tính được kiểm chứng và công trình độc lập. Các trường `label=null`, `review_state=unreviewed`, `train_eligible=false` trong registry nghiên cứu ban đầu vẫn được giữ; nhận xét sơ bộ được xuất riêng, không tự nâng thành ground truth. Registry nghiên cứu không phải định dạng nhập nhãn trực tiếp của app. Chỉ sau khi xác nhận nhãn, quyền dùng dữ liệu và phân nhóm theo công trình mới khóa train/validation/test, chạy benchmark chất lượng, rồi cân nhắc LoRA/QLoRA. Không lấy tầng hoặc phiên bản của một công trình làm các công trình độc lập.



**Lượt pilot thực hiện trực tiếp trong app theo yêu cầu làm thay người dùng · 13/11/2026:** đã đăng nhập tài khoản admin hiện có, tạo dự án `Snowdon_ARCH_STR_Pilot_20261113`, nhập hai IFC thật, xoay/phóng mô hình và cô lập đủ 10 cặp theo GUID. Lượt `27bc9e22a6de4b708451103ed5f01412` kiểm tra 7.645 cấu kiện, không thiếu hình học, 237 hình học chưa kín; có 2.796 giao hình học + 1.121 cặp bề mặt cần rà soát, trạng thái `partial`. Thời gian đến lúc UI hoàn tất 157,812 giây; bước hình học 148,392 giây. Tập 2.796 cặp giao giống lượt offline; nhóm bề mặt có 33 cặp chỉ xuất hiện ở lượt offline và 25 cặp chỉ xuất hiện ở lượt app. Thứ tự nguồn khác nhau, nhưng chưa chứng minh đó là nguyên nhân; không dùng các cặp bề mặt chưa xác minh làm nhãn lỗi thiết kế.



Đã lưu **10 nhận xét sơ bộ** (2 AS01, 4 AS02, 4 AS03), đều `state=insufficient_data`, `origin=assistant`, `expert_accepted=false`. Nhận xét nêu quan hệ lỗ mở, thuộc tính chịu lực đã khai báo, vị trí/tầng và chi tiết cần bổ sung; không gán nhãn “Cần sửa”/“Giao có chủ ý” khi chưa có hồ sơ thiết kế. Source đã bổ sung nguồn nhận xét `assistant` bên cạnh mặc định `human`, kiểm schema và hiển thị rõ provenance; định danh tài khoản thực hiện vẫn được giữ. 13 test hồi quy project/pilot đạt, UI tổng hợp desktop/390 px và build frontend đạt.



Qwen thật đã chạy cho đủ 10 cặp: **8 đề xuất hợp lệ về schema được lưu**, 2 cặp thang xoắn–dầm trả `ai_output_invalid` sau hai lần thử và không được lưu làm kết luận. Tỷ lệ này chỉ mô tả tính hợp lệ đầu ra trong 10 ca, không phải độ chính xác chuyên ngành. Kết luận tổng thể thật đã lưu với trạng thái `incomplete`. Sau khi dừng/khởi động backend và đăng nhập browser mới, đủ 10 nhận xét, 8 lịch sử đề xuất và kết luận tổng thể đọc lại đúng; JSON xuất lại giữ nguyên nguồn/tham số/nhận xét, không có lỗi JavaScript. IFC gốc giữ nguyên SHA-256. Không đổi tài khoản/mật khẩu hoặc tự đồng bộ R2 trong lượt pilot này.



Bàn giao [biên bản pilot](../data/exports/arch_str_2026-11-13/pilot-app-20261113/summary.json), [JSON nhãn xuất từ app](../data/exports/arch_str_2026-11-13/pilot-app-20261113/dataset.json) và [Excel 10 ca chờ chuyên gia duyệt](../data/exports/arch_str_2026-11-13/pilot-app-20261113/10_CA_CHO_CHUYEN_GIA_DUYET.xlsx). Các ô kết luận/căn cứ/người duyệt chuyên gia trong Excel để trống; Excel phục vụ rà soát, chưa phải định dạng nhập nhãn vào app. Còn chờ duyệt chuyên môn, chưa train, chưa nghiệm thu tọa độ độc lập hoặc build lại bộ cài.



### A1. Bài toán, phạm vi và câu hỏi nghiên cứu



**Tên đề tài giữ nguyên:** Phát triển phần mềm BIM_Insight hỗ trợ chấm điểm và phản hồi bài thực hành phần mềm ứng dụng BIM/Revit dựa trên nền tảng mô hình ngôn ngữ lớn Qwen3-4B phục vụ công tác đào tạo.



**Phạm vi thực nghiệm đã chốt:** bài thực hành phối hợp Kiến trúc–Kết cấu bằng đúng hai nguồn IFC: một IFC ARCH và một IFC STR xuất từ Revit, kèm DWG/DXF/PDF khi có. Hệ thống kiểm tra liên nguồn ARCH↔STR, tạo bằng chứng kỹ thuật và hỗ trợ nhận xét/chấm theo rubric; giảng viên quyết định điểm chính thức. Tên đề tài giữ nguyên; không tuyên bố đã đánh giá nội bộ từng IFC hoặc kiểm đủ mọi bộ môn.



**Ưu tiên nghiệm thu:** giao hình học (hard clash), rà soát giao/tiếp giáp có chủ ý, cấu kiện tham chiếu chung và ca không đủ dữ liệu. Khoảng hở là nhánh bổ sung chỉ khi có yêu cầu ARCH–STR, Rule và ground truth được duyệt. Đo khoảng cách bề mặt chưa tự kiểm được tĩnh không, vùng sử dụng của cửa/thang, lệch trục/cao độ hoặc thiếu lỗ mở; những kiểm tra ngữ nghĩa đó cần dữ liệu và Rule riêng.



| Nhóm ca ARCH–STR | Đối tượng nghiên cứu | Điều phải xác minh |

|---|---|---|

| AS01. Cửa/cửa sổ – kết cấu | Cấu kiện ARCH với dầm/cột STR | Hình học đại diện đúng bộ phận, vị trí giao và ý đồ bố trí; không lấy bounding box làm kết luận |

| AS02. Thang/chiếu nghỉ – kết cấu | Cấu kiện ARCH với dầm/sàn STR | Phân biệt giao khối, tiếp giáp/lỗ mở hợp lệ và dữ liệu thiếu; tĩnh không chưa được suy từ khoảng cách hai mesh |

| AS03. Tường – kết cấu | Tường ARCH với dầm/cột STR | Giao cần xử lý hay tiếp giáp/giao có chủ ý được xác nhận; không coi mọi giao tường–cột là lỗi |

| AS04. Tham chiếu chung | Cấu kiện có mặt trong cả hai nguồn | Cùng GUID chưa tự chứng minh cùng vật thể; GUID khác cũng chưa chứng minh hai vật thể độc lập; lưu căn cứ trước khi loại khỏi so sánh |



**MEP phát triển sau:** giữ khả năng nhập và kiểm tra MEP đã có để mở rộng khi có dữ liệu phù hợp; không yêu cầu tệp tuyến ống, không dùng ca MEP làm nhãn chuẩn ARCH–STR và không suy độ đúng ARCH–STR sang MEP. Nhánh MEP sẽ cần Knowledge/Rule, ground truth, huấn luyện/đánh giá và nghiệm thu riêng. Các mục tiêu trong tài liệu dưới đây áp dụng ARCH–STR trừ khi ghi rõ là lịch sử hoặc mở rộng.



Không tuyên bố chấm mọi thao tác trong Revit: IFC/DXF/PDF không bảo toàn toàn bộ lịch sử thao tác, family, constraint, cấu hình view, sheet hoặc schedule của RVT. Tiêu chí không có dữ liệu phải được giảng viên kiểm tra trực tiếp hoặc có bộ trích xuất riêng được kiểm chứng. Source này không có Revit Add-in kiểm tra 65 tiêu chí; không đưa kết quả của dự án BIM_Grader khác vào minh chứng BIM_Insight.



| Câu hỏi nghiên cứu | Giả thuyết cần thử | Bằng chứng phải có |

|---|---|---|

| RQ1: bằng chứng hình học có đáng tin trong phạm vi công bố? | Bộ đọc và bộ máy hình học tái hiện được các ca chuẩn; ca không đủ dữ liệu được nhận biết | Ground truth độc lập, precision/recall theo loại, coverage, sai khác và tài nguyên |

| RQ2: thêm Knowledge có cải thiện phản hồi? | Cùng Qwen và cùng bằng chứng, truy xuất tài liệu phù hợp cải thiện căn cứ và phương án | Đối chứng có/không retrieval, chấm mù của người chuyên môn, kiểm chứng trích dẫn |

| RQ3: vì sao dùng Qwen3-4B? | Đạt chất lượng tiếng Việt/chuyên ngành và ngân sách laptop so với hai mô hình đối chứng | Cùng tập kiểm tra, schema, giới hạn context, phép đo thời gian/RAM/VRAM; không suy từ bảng xếp hạng chung |

| RQ4: fine-tune có thêm giá trị? | Adapter từ dữ liệu đã duyệt tốt hơn base trên dự án chưa thấy | Base/adapter cùng tập khóa, cấu hình/hash/nhật ký train, đánh giá bản nạp lại và bản phát hành |

| RQ5: có hỗ trợ chấm bài thực sự? | Giảng viên chấm nhanh hơn mà độ nhất quán và chất lượng phản hồi không giảm | Bộ bài nộp riêng, rubric thống nhất, chấm độc lập, sai số điểm nếu có AI gợi ý điểm và thời gian tác nghiệp |



Giả thuyết có thể bị bác bỏ. Nếu retrieval, fine-tune hoặc Qwen không đạt, báo đúng kết quả; không đổi tiêu chí sau khi xem tập test để làm đẹp số liệu.



### A2. Input và Output được định nghĩa cụ thể



| Input | Vai trò và điều kiện | Khi thiếu/không phù hợp |

|---|---|---|

| Đề bài, phiên bản rubric, yêu cầu nộp, tài liệu học phần | Giảng viên xác định kỹ năng cần đánh giá và minh chứng cần có trước khi nhận bài | Chưa có căn cứ chấm điểm học thuật nếu chỉ có một đống IFC |

| 02 IFC: một ARCH và một STR của cùng công trình/phương án/giai đoạn | Hai nguồn đủ hình học, có GUID/loại cấu kiện/tầng/đơn vị/placement; xác minh vai trò và tọa độ, không chỉ dựa tên tệp | Thiếu một nguồn thì chỉ kiểm tra khả năng đọc, chưa có kết luận phối hợp ARCH–STR; không bắt buộc IFC MEP |

| DWG/DXF | Bổ sung mặt bằng, trục, layer và ghi chú; DWG qua ODA rồi đọc DXF | Không bắt buộc cho IFC–IFC; bản vẽ chưa căn khớp không được dùng để định vị chắc chắn |

| PDF có lớp text | Tài liệu, chi tiết hoặc yêu cầu thiết kế có thể trích nội dung và dẫn trang | PDF scan không tự biến thành text; thiếu text phải báo rõ |

| RVT/RTE | Nguồn tạo hồ sơ bằng Revit; export IFC/DWG/PDF theo quy trình đã thống nhất | Chưa đọc/chấm native RVT/RTE trực tiếp trong app |

| Ảnh phối cảnh, GLB | Ảnh để tham khảo; GLB do IFC sinh ra để xem nhanh và chọn GUID | Ảnh không đủ dữ liệu kết luận va chạm; GLB độc lập chưa có provenance không thay thế IFC |

| Rule và Knowledge đã kiểm chứng | Yêu cầu kỹ thuật, hướng dẫn chấm và ngoại lệ có phiên bản, phạm vi và người duyệt | Tài liệu tải lên hoặc gợi ý AI chưa duyệt không tự thành quy tắc bắt buộc |



**Output O1 — báo cáo tiếp nhận:** tệp/hash/kích thước, khả năng đọc, đơn vị/tầng, cấu kiện, chẩn đoán, coverage và phần chưa hỗ trợ.



**Output O2 — bằng chứng hình học:** hai nguồn/GUID, loại intersection/clearance/surface_review, số đo đúng ngữ nghĩa, điểm tham chiếu, tham số chạy, trạng thái đầy đủ/một phần/lỗi. Số cặp cần rà soát không đồng nghĩa số lỗi thiết kế đã xác nhận.



**Output O3 — phản hồi AI:** nhận định, phương án có điều kiện, dữ liệu còn thiếu, trích dẫn và yêu cầu người phụ trách xem lại. Kết luận tổng thể giữ số liệu do backend thống kê; Qwen chỉ nhận tổng hợp và tối đa sáu nhóm tiêu biểu, không đọc riêng hàng nghìn cặp hoặc toàn bộ mesh.



**Output O4 — bài nộp và điểm:** snapshot nguồn/rubric/lượt kiểm tra, điểm/nhận xét từng tiêu chí, tổng điểm, người chấm và trạng thái nháp/công bố. Hiện giảng viên nhập điểm; AI đề xuất điểm theo từng tiêu chí là phần nghiên cứu bổ sung.



**Output O5 — artifact nghiên cứu và bàn giao:** JSON kết quả/nhãn/kết luận, bảng điểm Excel, manifest dữ liệu, báo cáo benchmark và bản cài có hash. JSON nhãn hiện tại chưa phải dữ liệu train hoàn chỉnh.



### A3. Pipeline thực thi khi sử dụng app



```mermaid

flowchart TD

    I["INPUT: IFC ARCH + IFC STR; tài liệu bổ sung và rubric"] --> P["1. Tiếp nhận, phân quyền, kiểm tệp và SHA-256"]

    P --> N["2. Đọc dữ liệu; chuẩn hóa đơn vị, tọa độ và nguồn"]

    N --> G["3. Kiểm giao ARCH–STR; khoảng hở nếu có Rule hợp lệ"]

    G --> E["4. Evidence: GUID, số đo, coverage, chẩn đoán"]

    E --> Q["5. Qwen3-4B: giải thích và đề xuất có điều kiện"]

    K["Knowledge: hiện dùng ở đề xuất từng cặp; chuẩn hóa thêm tại A5"] --> Q

    Q --> V["6. Kiểm schema, nguồn trích và giới hạn bằng chứng"]

    V --> H["7. Giảng viên rà soát, chấm rubric và công bố"]

    E --> H

    H --> O["OUTPUT: phản hồi, điểm được duyệt, báo cáo và dữ liệu truy vết"]

```



Sơ đồ mô tả luồng nghiên cứu với hai IFC ARCH–STR; phần rubric đã có ở bước chấm của giảng viên. Việc truyền rubric vào Qwen và sinh phản hồi/điểm theo từng tiêu chí chưa có trong source, được đánh dấu là đề xuất tại A13. DWG/DXF/PDF là tài liệu bổ sung, không phải điều kiện chạy IFC–IFC. CAD hỗ trợ người dùng xem/đối chiếu/định vị, chưa được đưa vào prompt AI; PDF chỉ được truy xuất ở nhánh đề xuất từng cặp. Thiếu MEP không làm lượt ARCH–STR không đạt; độ phủ vẫn phải phản ánh đúng hai nguồn đã chọn.



| Bước | Dữ liệu đi vào → dữ liệu đi ra | Công nghệ hiện có và trách nhiệm | Minh chứng kiểm tra |

|---|---|---|---|

| 1. Tiếp nhận | Tệp + dự án + tài khoản → nguồn đã định danh/hash | React/Tauri, FastAPI, kiểm quyền/kích thước/loại tệp; hàng đợi và worker có giới hạn | Nguồn không đổi hash; lỗi/hủy không lưu hoàn tất giả; người ngoài không đọc được |

| 2a. IFC | Một ARCH + một STR → metadata, cấu kiện, mapping, GLB | IfcOpenShell; đường đọc mesh/CGAL cho preview được hỗ trợ và OpenCascade cho hình học khác | Đúng vai trò nguồn, cùng công trình/phương án/tọa độ; GUID/bounds/đơn vị, phần chưa dựng; preview không dùng làm ground truth |

| 2b. CAD | DWG → DXF dẫn xuất → thực thể/layer/trục/preview | ODA File Converter cài riêng; ezdxf; hash gắn nguồn–dẫn xuất | Đối chiếu trục/kích thước/chữ; báo converter hoặc entity không hỗ trợ |

| 2c. PDF | PDF → metadata/trang/text preview | pypdf, không OCR; hiện giữ tối đa 2.000 ký tự text preview mỗi trang | So đúng trang/text; PDF scan báo thiếu text; bản vẽ đồ họa chưa được hiểu ngữ nghĩa |

| 2d. Căn khớp | Đơn vị/tọa độ/tầng/trục → phạm vi phối hợp đã xác nhận | Dữ liệu IFC và liên kết bản vẽ do người dùng xác nhận | Kiểm các trục/điểm độc lập, sai số và tầng; không chỉ tích ô xác nhận mà bỏ qua kiểm tra |

| 3. Hình học | Hai IFC gốc ARCH–STR + tham số → các cặp cần rà soát | Mesh nguồn phù hợp hoặc OpenCascade; cây hình học/BVH của IfcOpenShell, chia lô, cache và giới hạn RAM | AS01–AS04: giao thật, không giao, tiếp giáp, tham chiếu/lỗ mở có căn cứ, thiếu hình học; cache/non-cache cùng kết quả |

| 4. Bằng chứng | Kết quả hình học → issue và coverage bất biến theo lượt | Backend giữ ID/GUID, loại kết quả, nguồn, số đo, diagnostic và tham số | Khôi phục cùng lượt không đổi kết quả; không đọc GLB tối ưu để suy lại clash |

| 5. Retrieval + Qwen | Evidence + đoạn tài liệu → JSON đề xuất | Hiện truy xuất từ khóa đơn giản; Transformers, Qwen3-4B NF4 local, non-thinking | Đo retrieval riêng; kiểm dẫn nguồn, phương án sai, thiếu dữ liệu, OOM/timeout |

| 6. Kiểm đầu ra | JSON mô hình → phản hồi hợp lệ hoặc lỗi có lý do | Pydantic và kiểm ngữ nghĩa: ID hợp lệ, loại hành động, đối tượng, điều kiện phê duyệt | Đo cả đầu ra thô và tỷ lệ bị validator từ chối, không chỉ đếm bản đã lưu |

| 7. Chấm/công bố | Snapshot bài + rubric + evidence/AI → điểm và phản hồi chính thức | practice.py, quyền giảng viên, kiểm điểm theo tiêu chí, nháp/công bố, ghi đồng thời | Sinh viên không xem nháp hoặc sửa điểm; lỗi bộ đọc không tự bị quy thành lỗi bài làm |

| 8. Lưu/xuất | Artifact → lịch sử, JSON, Excel, bản sao tệp | MongoDB lưu metadata; R2 private lưu tệp chọn đồng bộ; cache local cho xử lý | Đóng/mở, tải đúng nguồn, backup/restore, quyền truy cập và quota |



**Ba đường gọi AI hiện tại có đầu vào khác nhau; không mô tả mọi đường đều có RAG hoặc đã nhận rubric:**



| Đường AI | Input thực tế của model | Knowledge/rubric và giới hạn |

|---|---|---|

| Đề xuất cho một cặp: ai.py | Loại kết quả và loại/vai trò routing hoặc fixed của hai cấu kiện; hướng dẫn nội bộ và đoạn text PDF được chọn khi có | Có retrieval từ khóa; không đưa số đo/GUID/CAD vào prompt; tối đa 1.024 token vào/384 ra |

| Kết luận lượt kiểm tra: run_conclusions.py | Thống kê đã rút thành mức số lượng như few/dozens/hundreds, cờ nhãn rà soát/chất lượng hình học, loại/bộ môn của tối đa sáu nhóm | Số lượng chính xác giữ ở backend/UI; không gọi retrieval PDF/CAD và không nhận rubric; tối đa 2.048/512 |

| Phân tích bài nộp: practice.analyze | Cùng dạng tổng hợp định tính từ lượt đã nộp; build_evidence dùng danh sách nhãn rỗng | Không dùng PDF/CAD/rubric hoặc nhãn tự rà soát làm đáp án; tối đa 2.048/512; không sinh scores |



Muốn đánh giá B2/B3/B4 với Knowledge ARCH–STR và hỗ trợ rubric cần harness/đường xử lý tương ứng được triển khai rõ; kết quả có retrieval của một nhánh không được dùng thay minh chứng cho nhánh khác. Context hiện tại rất gọn nên phản hồi có thể chung chung; chưa có cơ sở nói model đã phân tích cao độ/kích thước thực của từng cấu kiện. Cần bổ sung vai trò nguồn ARCH/STR và thuộc tính đã xác minh, đi cùng kiểm provenance/đơn vị và đánh giá lại; không cho model tự bịa số đo/GUID hoặc áp gợi ý đổi tuyến MEP vào ca ARCH–STR.



**Ba loại kết quả không được trộn:** (a) hình học có giao hay không; (b) giao đó có phải lỗi cần sửa hay có chủ ý; (c) bài thực hành được bao nhiêu điểm. Từng loại dùng ground truth và phép đánh giá riêng.



### A4. Vì sao chọn kiến trúc này; NLP/OCR/Vision được dùng tới đâu



| Phương án | Ưu điểm | Hạn chế | Vai trò trong đề tài |

|---|---|---|---|

| Hình học + quy tắc + giảng viên, không LLM | Dễ truy vết, làm mốc kiểm tra giá trị tăng thêm của AI | Phản hồi bằng mẫu, ít thích ứng ngữ cảnh | Baseline bắt buộc |

| Hình học + Knowledge retrieval + LLM + giảng viên | Tách số đo xác định được khỏi phần giải thích; tái sử dụng source; dễ kiểm soát tài nguyên | Phải chuẩn hóa Knowledge, kiểm trích dẫn và chấm chất lượng nội dung | Phương án đề xuất chính |

| Đọc ảnh/bản vẽ rồi suy hết 3D và chấm bằng mô hình đa phương thức | Có thể khai thác hồ sơ không có IFC | Cần dữ liệu/nhãn và đánh giá riêng; ảnh mất hình học/cao độ; tăng bài toán và tải laptop | Ngoài đường găng 12 tuần, không dùng để thay thế hình học |



**NLP/LLM:** dùng để diễn đạt bằng tiếng Việt, tổng hợp bằng chứng và gợi ý phương án có điều kiện. Không giao LLM tính giao khối, đo khoảng cách từ ảnh hoặc tự xác nhận an toàn kết cấu.



**OCR:** hiện không có. Vì PDF có lớp text có thể đọc trực tiếp, OCR mọi trang sẽ thêm sai số và chi phí xử lý. Với scan, giữ trạng thái không trích được text. Nếu sau này bổ sung OCR, cần bộ trang có đáp án chữ/số, CER/WER, độ đúng của kích thước/ký hiệu và thời gian; chỉ đưa số đo vào Rule sau xác minh. [pypdf phân biệt text extraction và OCR](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).



**Vision:** hiện không có mô hình thị giác đọc bản vẽ. Viewer 3D/ảnh chụp là phương tiện cho người rà soát; không được giới thiệu là AI thị giác. Việc hiển thị phối cảnh hoặc GLB không chứng minh mô hình hiểu bản vẽ.



**Knowledge retrieval:** chọn vì yêu cầu môn học, chỉ dẫn thiết kế và căn cứ kỹ thuật có thể cập nhật độc lập với trọng số; mỗi nhận xét cần truy về nguồn. Ý tưởng dùng tri thức ngoài mô hình có cơ sở từ nghiên cứu [RAG](https://arxiv.org/abs/2005.11401), nhưng code hiện tại chỉ là truy xuất từ khóa hạn chế, không phải hệ RAG vector hoàn chỉnh hay đúng thuật toán trong bài báo.



**Công nghệ xử lý:** IFC là dữ liệu có cấu trúc nên đọc trực tiếp bằng IfcOpenShell; DXF bằng ezdxf; DWG chuyển bằng ứng dụng CAD chuyên dụng thay vì đoán định dạng nhị phân. Tài liệu [geometry tree](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_tree.html) phân biệt kiểm giao, tiếp xúc và khoảng hở. Tài liệu web hiện có thể là bản mới hơn; thực nghiệm phải dùng phiên bản khóa trong dự án, hiện requirements.lock ghi IfcOpenShell 0.8.5 và pypdf 6.21.4, không tự nâng thư viện theo ví dụ mới.



### A5. Chuẩn hóa kinh nghiệm chuyên môn thành Knowledge và Rule



**Knowledge** là thông tin để hiểu/giải thích, ví dụ hướng dẫn phối hợp, điều kiện kiểm tra cao độ, tài liệu môn học. **Rule** là điều kiện có thể áp dụng theo phạm vi và kiểm tra được, ví dụ hai hệ cụ thể phải đạt khoảng hở theo một yêu cầu đã duyệt. **Rubric** là tiêu chí và mức điểm bài học. Không biến lời khuyên chung thành tiêu chuẩn pháp lý hoặc tự quy đổi rule violation thành điểm trừ.



| Nhóm trường đề xuất | Nội dung bắt buộc |

|---|---|

| Định danh | knowledge_id/rule_id, phiên bản, tên, loại: bài học/yêu cầu dự án/hướng dẫn/quy chuẩn được xác minh |

| Nguồn | Tên tài liệu, đơn vị ban hành/người cung cấp, phiên bản/ngày, mục/trang, hash và quyền sử dụng |

| Phạm vi | Loại cấu kiện/hệ, giai đoạn, công trình/bài tập, điều kiện áp dụng; rule thử chỉ áp dụng fixture |

| Logic | Dữ liệu cần, biểu thức kiểm tra, đơn vị, dung sai, ngoại lệ, đầu ra pass/fail/not_assessable |

| Duyệt | Người soạn, người chuyên môn rà soát, ngày, trạng thái draft/approved/retired và lý do thay đổi |

| Kiểm chứng | ID ca đúng/sai/biên/ngoại lệ/thiếu dữ liệu, đáp án mong đợi và kết quả test |

| Liên kết chấm | criterion_id liên quan và hướng dẫn cho giảng viên; không tự thêm mức trừ chưa được rubric cho phép |



Các Rule ưu tiên thuộc phạm vi ARCH–STR; mã và logic dưới đây là thiết kế cần kiểm chứng, không phải registry đã triển khai:



| Rule đề xuất | Phạm vi và điều kiện | Đầu ra và kiểm chứng |

|---|---|---|

| AS-INTERSECTION-001 | Hai cấu kiện vật lý độc lập ARCH–STR, đúng tọa độ và đủ hình học; ngưỡng giao được khóa | Evidence giao hình học, chưa tự kết luận lỗi thiết kế; thử ca giao/không giao/chứa/tiếp xúc/gần ngưỡng |

| AS-INTENT-001 | Cặp có chi tiết tiếp giáp/kết nối/lỗ mở hoặc xác nhận thiết kế đúng phiên bản | Giữ evidence; người có chuyên môn xác nhận intentional hay needs_fix; thiếu căn cứ thì insufficient_data |

| AS-REFERENCE-001 | Đối tượng nghi tham chiếu cùng vật thể giữa hai nguồn, có GUID/loại/vị trí và căn cứ nhận diện | Lưu xác nhận, thống kê riêng cặp loại trừ; không tự gộp mọi GUID trùng hoặc tự nhận diện mọi bản sao khác GUID |

| AS-CLEARANCE-OPTIONAL | Chỉ khi đề bài có yêu cầu khoảng cách áp dụng ARCH–STR, có nguồn/ngưỡng/đơn vị và hình học phù hợp | Đánh giá riêng tập có căn cứ; thiếu Rule thì not_assessable; khoảng cách bề mặt không tự thành kiểm tra tĩnh không cửa/thang |



Ví dụ **CLR-AS-DEMO-001 v1, chỉ dùng kiểm thử**: hai khối giả lập ARCH–STR cách 40 mm, yêu cầu thử 50 mm → clearance violation; cách 60 mm → không vi phạm ngưỡng đó; ca đúng 50 mm phải chốt toán tử và dung sai trước khi thử. Đây không phải quy định thực tế cho cửa/thang hoặc khoảng cách kiến trúc–kết cấu. Rule thực phải lấy ngưỡng/điều kiện từ tài liệu có hiệu lực và người phụ trách xác nhận; không có căn cứ thì không đưa clearance thành tiêu chí bắt buộc.



Ví dụ **INTENT-REVIEW-001, đề xuất**: cặp giao có chi tiết kết nối/lỗ mở được xác nhận → giữ kết quả giao hình học, ghi ngoại lệ thiết kế có nguồn; không xóa bằng chứng hoặc tự đánh dấu mọi tiếp xúc cùng loại là có chủ ý. Thiếu chi tiết → chưa đủ căn cứ áp dụng ngoại lệ.



Quy trình kiểm chứng: thu nhận → tách phát biểu → chuyên gia xác nhận nội dung/điều kiện → chuyển thành Rule hoặc Knowledge có cấu trúc → thử ca chuẩn độc lập → duyệt phiên bản → áp dụng → lưu rule_version trong artifact. Đổi rule hoặc ngưỡng phải tạo phiên bản và đánh giá lại kết quả liên quan. Khi tài liệu mâu thuẫn hoặc không rõ phạm vi, yêu cầu người phụ trách giải quyết, không tự chọn câu có lợi hơn.



**Khoảng trống hiện tại:** retrieval.py có ba hướng dẫn nội bộ ghi rõ không phải quy chuẩn. Với PDF, code xếp hạng bằng giao từ khóa, chỉ tìm trong text preview 2.000 ký tự/trang và đưa tối đa 600 ký tự của mỗi trang được chọn vào prompt, tối đa hai trang cộng hướng dẫn. Chưa có registry duyệt Knowledge/Rule hay index toàn văn có kiểm chứng. Cần chuẩn hóa tập tài liệu đã duyệt rồi đo retrieval trước khi quyết định có cần embedding/vector database; không thêm dependency chỉ vì gọi là RAG.



Tài liệu nộp vào là dữ liệu tham khảo không đáng tin mặc định. Chỉ dẫn nằm trong PDF không được thực thi như lệnh hệ thống; kiểm trích dẫn phải kiểm cả ID/trang lẫn việc đoạn đó thực sự hỗ trợ nhận định.



### A6. Rubric thực nghiệm gắn đúng mục tiêu đào tạo



**Rubric mẫu 100 điểm sau là đề xuất cho bài phối hợp hai IFC ARCH–STR**, không phải tiêu chuẩn đã duyệt, không thay các rubric bài học khác. Giảng viên thống nhất tiêu chí, mức đạt và minh chứng trước khi giao bài; không có MEP không bị trừ điểm trong phạm vi bài này.



| Tiêu chí | Điểm tối đa | Minh chứng cần xem |

|---|---:|---|

| C1. Hồ sơ và truy vết | 10 | Đủ một IFC ARCH và một IFC STR đúng đề, định danh/hash và bản nộp; bản vẽ/tài liệu theo yêu cầu riêng nếu có |

| C2. Đơn vị, tọa độ và tầng | 15 | Đối chiếu điểm/trục/tầng giữa ARCH–STR và hồ sơ gốc; cùng phương án, liên kết có căn cứ |

| C3. Chất lượng dữ liệu/mô hình trong phạm vi học | 20 | Cấu kiện/thuộc tính ARCH–STR cần thiết, coverage và tham chiếu chung; phân biệt lỗi export/engine với lỗi do người học |

| C4. Nhận diện và giải thích vấn đề phối hợp | 20 | AS01–AS04 đã xác minh: cần sửa/có chủ ý/tham chiếu/thiếu dữ liệu và ca âm tính, không đếm mọi giao thành lỗi |

| C5. Phương án và kiểm tra lại | 25 | Đối chiếu ý đồ, đề xuất điều chỉnh kiến trúc có điều kiện hoặc phối hợp kết cấu theo phê duyệt; bản sửa và lượt kiểm tra lại nếu đề yêu cầu |

| C6. Trình bày và phản hồi có căn cứ | 10 | Nhận xét dễ hiểu, liên kết đúng nguồn/chi tiết, báo cáo được giới hạn |



Thang mô tả đề xuất mỗi tiêu chí: 0 không đáp ứng yêu cầu đã giao và có bằng chứng; 1 đáp ứng rất ít; 2 đáp ứng một phần; 3 đáp ứng cơ bản với thiếu sót nhỏ; 4 đáp ứng đầy đủ và có minh chứng. Điểm tiêu chí = trọng số × mức/4; giảng viên phải viết mô tả riêng cho từng tiêu chí, tránh chỉ dùng năm câu chung này để chấm mọi bài.



**Không đánh giá được khác với 0 điểm:** engine lỗi, thiếu khả năng trích xuất hoặc bằng chứng chưa chắc chắn → not_assessable, cần kiểm thủ công; không tự gán 0. Nếu người học không nộp thành phần bắt buộc, giảng viên áp dụng đúng quy định của đề bài. Tiêu chí liên quan phải được bổ sung đánh giá trước khi có tổng điểm đầy đủ; không tự co giãn phần còn lại lên 100.



Không chấm bằng công thức 100 trừ số clash: clash có thể có chủ ý, trùng nguyên nhân hoặc do dữ liệu liên kết. Điểm phải phản ánh năng lực theo rubric, gồm cả việc người học nhận diện và xử lý đúng vấn đề.



### A7. Ba bộ dữ liệu có đơn vị mẫu khác nhau



| Bộ dữ liệu | Một mẫu là gì | Dùng để làm gì | Quy mô đề xuất và giới hạn |

|---|---|---|---|

| D1. Ground truth hình học | Một cặp cấu kiện độc lập ARCH↔STR, có nguồn/GUID và đáp án đối chiếu riêng | Đánh giá engine, gồm cặp không được engine gắn cờ; tham chiếu chung được thống kê riêng | Fixture ARCH–STR có đáp án giải tích + cặp thật đã đối chiếu; báo riêng tổng hợp và thực tế |

| D2. Ca phản hồi chuyên ngành | Một tình huống AS01–AS04 có evidence, quyết định chuyên môn, căn cứ, câu trả lời chuẩn và phương án bị bác | Benchmark Qwen/retrieval và fine-tune phản hồi ARCH–STR | Pilot 50–100; mở rộng 150–300 ca đã xác nhận nếu nguồn lực cho phép; không cần ca MEP |

| D3. Bài nộp và điểm | Một bài nộp hai IFC ARCH–STR/snapshot đầy đủ với rubric, phản hồi và điểm chuyên gia theo tiêu chí | Đánh giá hỗ trợ chấm bài và thời gian tác nghiệp | Mục tiêu thăm dò 20–30 bài, nhiều mức chất lượng; chưa đủ để khẳng định hiệu quả cho mọi lớp |



Hàng trăm cặp từ một bài không tạo thành hàng trăm bài chấm độc lập. Mẫu D2 gợi ý điểm một ca cũng không thay thế ground truth D3. Cần xin quyền dùng/ẩn danh hồ sơ học viên và tách account/email/MSSV khỏi nội dung huấn luyện.



Lấy mẫu D2 theo AS01–AS04, nhiều tầng/loại cấu kiện/nguyên nhân. Cơ cấu tham khảo trên 100 ca: 30 giao cần sửa; 25 giao/tiếp giáp có chủ ý; 15 ca nghi tham chiếu chung cần xác minh; 10 ca thiếu dữ liệu/hình học; 20 ca không xung đột đã kiểm chứng. Đây là nhóm lấy mẫu, không phải quota nhãn. Tham chiếu chung được ghi case_tag và quyết định sau xác minh; không đưa hai biểu diễn của cùng vật thể vào tập TP của cặp vật lý độc lập. Ghi rõ mẫu số D1/D2, ca loại trừ và số đã đủ căn cứ. Clearance chỉ bổ sung khi có Rule hợp lệ, không bắt buộc thu cho đủ số.



Mỗi dự án có một cặp nguồn ARCH–STR; 50–100 ca không yêu cầu 50–100 cặp tệp. Nên có nhiều công trình độc lập khi có thể; một công trình chỉ đủ cho kết luận pilot trong phạm vi đó. Các fixture MEP và phép đo ba bộ môn cũ giữ làm lịch sử kỹ thuật, không đổi tên thành bộ dữ liệu ARCH–STR hoặc dùng để chứng minh tổng quát hóa mới.



Với hồ sơ thật, ca âm tính phải chọn từ tập cặp/không gian kiểm tra đã định nghĩa và đối chiếu độc lập; không suy từ việc cặp vắng mặt trong bảng. Ca bỏ sót cần được chuyên gia phát hiện ngoài danh sách engine để tính recall. Hiện UI chỉ tạo rà soát issue được gắn cờ và các ca tổng hợp sẵn; cần bổ sung luồng tạo ca thủ công/âm tính thật vào tập nghiên cứu.



### A8. Gán nhãn và chuyên gia xác nhận



Mỗi ca D2 cần: case_id, project_family_id, project/run/issue ID, arch_source_id/str_source_id và source hash, GUID A/B, vai trò ARCH/STR, đơn vị, tham số/coverage, case_tag AS01–AS04, nhãn hình học, quyết định chuyên môn, căn cứ tham chiếu chung nếu có, bằng chứng ngoài engine, tài liệu/trang/rule version, hướng xử lý chấp nhận được, điều kiện/dữ liệu thiếu, câu trả lời chuẩn, người/ngày xác nhận và trạng thái tranh luận. Đây là schema bộ dữ liệu nghiên cứu đề xuất; không khẳng định JSON xuất hiện tại đã có đủ các trường này.



Phân biệt hai nhãn: geometry_label gồm intersection/clearance/no_clash/not_assessable; design_decision gồm needs_fix/intentional/insufficient_data hoặc no_issue cho ca âm tính đã kiểm chứng. Một giao có chủ ý vẫn là positive đúng nếu đang đánh giá engine phát hiện giao hình học; nó không phải lỗi thiết kế cần sửa. Không lấy một confusion matrix để diễn giải cả hai nhiệm vụ.



Quy trình: người chuẩn bị chọn ca và căn cứ → hai người có chuyên môn gán độc lập khi có thể, chưa xem đáp án Qwen → tính độ nhất trí → thảo luận bất đồng/nhờ người chủ trì chốt → khóa nhãn và câu trả lời chuẩn → mới chấm đầu ra AI. Nếu chỉ có một giảng viên, ghi đúng là single-reviewer và giảm mức kết luận; không ghi hai chuyên gia đã duyệt khi chưa có.



Dùng Cohen's kappa cho nhãn phân loại của hai người cùng tập; báo số ca từng nhãn và phần trăm nhất trí. Nếu một nhãn không có biến thiên làm kappa không xác định, ghi không xác định thay vì tự điền 1. Điểm tổng D3 cần xem độ lệch điểm theo từng người và có thể tính ICC absolute-agreement khi đủ mẫu; tương quan cao riêng lẻ không loại được thiên lệch chấm cao/thấp cố định. [Cohen's kappa](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html).



**Source hiện tại:** trạng thái issue là Chưa rà soát/Cần sửa/Giao có chủ ý/Thiếu dữ liệu; lưu danh tính người đăng nhập và nhận xét. Mọi review/export vẫn có expert_accepted=false; tài khoản teacher không tự biến nhãn thành bộ chuẩn được chấp thuận. Chưa có bước phê duyệt chuyên gia độc lập hoặc nhật ký adjudication đầy đủ. Không sửa cờ false bằng tay để giả một quy trình duyệt.



Mẫu nhận xét cần đủ: Bằng chứng → Kết luận → Căn cứ → Phương án và điều kiện → Qwen sai/thiếu gì → Câu trả lời hiệu chỉnh → Người xác nhận. Với D3 lưu rubric_version, điểm từng tiêu chí và phạm vi người chấm thực sự quan sát được.



### A9. Chia train/validation/test và phòng rò rỉ dữ liệu



Chia theo nhóm công trình/nguồn gốc mô hình, không chia ngẫu nhiên các dòng issue. Mọi revision, phương án gần trùng, các bài sao chép cùng mô hình gốc và biến thể từ một họ fixture phải ở cùng nhóm. Dedupe theo nguồn/GUID/loại ca và kiểm tương tự nội dung trước khi chia; đổi tên hoặc dịch chuyển nhẹ không tạo dự án độc lập.



Nếu đủ nhiều dự án độc lập, đặt mục tiêu khoảng 60% train, 20% validation, 20% test **theo nhóm**; ghi cả số dự án và số mẫu thực tế mỗi tập, không ép đúng tỷ lệ dòng. Ví dụ 10 nhóm: 6/2/2 là cách chia minh họa, không khẳng định hiện đã có 10 dự án. Với ít nhóm hơn, dùng đánh giá bỏ một nhóm/dự án ngoài để thăm dò; ba nhóm chia 1/1/1 là quá nhỏ cho kết luận rộng. Chỉ có một công trình thì chỉ chứng minh trong công trình/họ đó. [GroupShuffleSplit phân biệt số nhóm và số mẫu](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html).



**Train** dùng học adapter/câu trả lời; **validation** dùng chọn prompt, rule retrieval, checkpoint và siêu tham số; **test khóa** chỉ dùng đánh giá cuối cho mọi cấu hình đã chốt, không điều chỉnh theo kết quả của nó. Khóa danh sách ID/hash/seed/phiên bản nhãn trước tuning. Nếu đã xem test để sửa hệ thống, công bố đó là tập phát triển và cần holdout mới cho kết luận sau sửa.



Knowledge dùng lúc đánh giá phải được khóa, chỉ gồm tài liệu được phép có trong vận hành. Không đưa đáp án mẫu/nhận xét chấm/biên bản giải quyết riêng của ca test vào retrieval. Tài liệu quy định áp dụng chung được có nếu đã chốt trước; phải ghi rõ closed-book/open-book ở từng đối chứng. Mẫu train/eval ẩn danh; giữ đường dẫn nguồn/hash trong manifest kiểm toán có phân quyền.



### A10. Benchmark lựa chọn mô hình và phép đối chứng



**Qwen3-4B là ứng viên đã tích hợp, chưa phải mô hình đã chứng minh tốt nhất cho đề tài.** Chọn thử vì hỗ trợ đa ngôn ngữ, có chế độ non-thinking, kích thước phù hợp để thử local và trọng số có thể khóa phiên bản; khả năng chuyên ngành/tiếng Việt phải đo trên dữ liệu của đề tài. [Model card Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B).



| Mã | Cấu hình đề xuất | Câu hỏi phép thử trả lời |

|---|---|---|

| B0 | Hình học + Rule + phản hồi mẫu, không LLM | LLM tạo thêm giá trị gì so với hệ thống không AI sinh? |

| B1 | Qwen3-4B gốc + evidence, không retrieval | Khả năng baseline của model đang dùng |

| B2 | Qwen3-4B gốc + cùng evidence + Knowledge retrieval | Chênh lệch do bổ sung Knowledge |

| B3 | Qwen2.5-3B-Instruct + cùng evidence/Knowledge | So với một model nhỏ hơn cùng họ, hỗ trợ tiếng Việt; model có license qwen-research, phải kiểm điều khoản dùng trước tải/phân phối |

| B4 | Llama-3.2-3B-Instruct + cùng evidence/Knowledge | So khác họ trong bậc kích thước 3–4B; tiếng Việt không nằm trong tám ngôn ngữ được hỗ trợ chính thức, cần công bố hạn chế và điều khoản truy cập |

| B5 | Qwen3-4B + adapter chuyên ngành + cùng retrieval | Giá trị của fine-tune sau khi dữ liệu và tính khả thi đạt |



Thông số/phạm vi của hai đối chứng lấy từ [Qwen2.5-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) và [Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct). Chưa tải/chạy hai mô hình này trong lượt viết tài liệu. Nếu không được quyền truy cập, báo rõ và thống nhất đối chứng thay thế trước khi xem kết quả; không ghi kết quả suy đoán.



Thiết kế thử:



1. Khóa cùng ca ARCH–STR/evidence/rubric và cùng đoạn Knowledge đã duyệt cho phép so model B2/B3/B4; riêng B1/B2 chỉ thay retrieval. Mỗi model dùng chat template chính thức của nó; không dùng template Qwen cho mọi model. Phân tích riêng AS01–AS04 và ca không đủ căn cứ; không gộp kết quả MEP vào điểm ARCH–STR.

2. Chốt context/output theo từng nhiệm vụ. Nghiệm thu đường production hiện tại: đề xuất từng cặp tối đa 1.024 token vào/384 ra, tổng hợp tối đa 2.048/512. Cùng nhiệm vụ phải cùng giới hạn; kiểm prompt vừa mọi tokenizer, ghi số token thực tế và mọi trường bị cắt. Không để model A nhận đầy đủ còn B bị mất căn cứ.

3. Ưu tiên cùng cách lượng tử hóa 4-bit và cấu hình tương đương khi được hỗ trợ; nếu dùng runtime/quantization khác, tách đó thành biến thực nghiệm. Ghi precision, offload, device, package/revision/hash, generation settings, seed, số lần thử và prompt_version. NF4 inference hiện có không đồng nghĩa QLoRA đã train.

4. Nhiệm vụ phân loại chuyên môn cần harness/schema riêng có nhãn đích; JSON sản phẩm hiện không trả đầy đủ nhãn phân loại này. Không suy macro-F1 từ vài câu văn hay trường assessment tổng hợp. Nhiệm vụ phản hồi chấm bằng rubric chất lượng; nhiệm vụ gợi ý điểm chỉ đo sau bổ sung ở A13.

5. Chạy các model lần lượt trên cùng laptop, không song song với IFC/Revit nặng; đổi thứ tự model giữa các lượt đo. Tách cold start (hash/nạp/sinh) với thời gian sinh, và warm nếu thật sự có chế độ giữ model. Worker hiện kết thúc theo yêu cầu nên không được gắn nhãn warm cho phép thử chưa có.

6. Ghi mọi attempt: output thô, JSON/schema hợp lệ, lần bị validator chặn, timeout/OOM, retry và kết quả sau retry. Chất lượng/thời gian phải có cả mẫu thất bại; không chỉ đo các câu đã lưu thành công. Chạy lặp tối thiểu ba lần cho bộ đo hiệu năng nhỏ đã định trước; nếu ít hơn 20 quan sát, liệt kê từng thời gian thay vì diễn giải p95 ổn định.

7. Người chấm không thấy tên model, thứ tự câu trả lời được đảo. Kết quả chênh lệch B2−B1, B5−B2 đo trên cùng ca; báo theo dự án và loại tình huống, khoảng bất định nếu số nhóm đủ. Không coi 100 ca cùng công trình là 100 dự án độc lập.



Bảng kết quả phải có các cột: model/revision; dataset/split; số ca/số nhóm; chất lượng phản hồi; grounding/trích dẫn; macro-F1 nếu nhiệm vụ có nhãn; raw-valid/reject/timeout; thời gian cold/sinh; RAM/VRAM; giới hạn. Trước chạy, mọi ô kết quả là **Chưa đo**. Các benchmark công bố trong model card chỉ tạo cơ sở chọn ứng viên, không thay benchmark BIM tiếng Việt.



### A11. Thang đo độ chính xác và chất lượng



| Tầng đánh giá | Chỉ số | Cách hiểu và giới hạn |

|---|---|---|

| Đọc/hiển thị | Cấu kiện đọc được/đối tượng vật lý đủ điều kiện; đúng GUID, tầng, đơn vị/bounds; phần không hỗ trợ | Danh mục tham chiếu/lỗ mở/phi vật lý phải tách; file mở được không đồng nghĩa mọi hình học đúng |

| Engine hình học | TP/FP/FN, precision, recall, F1 hard clash ARCH–STR; clearance đánh giá riêng chỉ nếu có tập đủ căn cứ | Gồm cặp engine bỏ sót/ca âm tính; intentional overlap vẫn là giao đúng. Tham chiếu chung xác nhận loại khỏi cặp vật lý độc lập và báo số lượng riêng |

| Coverage/khả năng kết luận | Cấu kiện/cặp/khu vực thực sự kiểm; missing/nonmanifold, timeout/partial; số ca not_assessable | Không âm thầm bỏ ca chưa xử lý rồi báo accuracy cao; báo chỉ số có điều kiện và tỷ lệ không đánh giá được |

| Phân loại chuyên môn | Confusion matrix và macro-F1 của nhiệm vụ benchmark có schema nhãn | Phân biệt needs_fix/intentional/insufficient_data/no_issue; không trộn với nhãn geometry |

| Retrieval | Recall@k của đoạn căn cứ do người xác nhận; thiếu tài liệu và tài liệu không liên quan | Đo trên truy vấn có đoạn chuẩn; nếu tài liệu thật sự không chứa căn cứ, phải nhận biết thiếu nguồn |

| Đầu ra AI | Tỷ lệ JSON/schema hợp lệ thô; tỷ lệ từ chối/retry/timeout; ID trích dẫn đúng | ID tồn tại chưa chứng minh nhận định được nguồn hỗ trợ |

| Nội dung phản hồi | Rubric chất lượng, tỷ lệ nhận định có căn cứ, phương án phù hợp, trích dẫn hỗ trợ được nội dung | Người chuyên môn chấm mù; không dùng BLEU/ROUGE hoặc một LLM tự chấm làm bằng chứng duy nhất |

| Hỗ trợ điểm bài | MAE tổng điểm chuẩn hóa 0–100, MAE theo tiêu chí, tỷ lệ sai số ≤5; mức đồng thuận giữa người chấm | Chỉ áp dụng khi có D3 và đầu ra gợi ý điểm; hiện chưa có AI score để tính MAE |

| Tác nghiệp | Thời gian giảng viên đến khi chốt bài, tỷ lệ sửa/bác đề xuất, lỗi bỏ sót, mức hữu ích | So có/không AI bằng bài tương đương và hoán đổi thứ tự; tránh cho người chấm nhớ đáp án khi chấm lại cùng bài |

| Tài nguyên | Wall time, load/hash, generation, output tokens/s, RAM cây tiến trình, VRAM allocated/reserved, dung lượng | Đo đúng cùng thiết bị; không suy tốc độ đọc IFC từ tốc độ sinh token hoặc số luồng |



Công thức: precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = 2PR/(P+R). Mẫu không đủ hình học không mặc nhiên là true negative. Báo rõ mẫu số, trường hợp không định nghĩa được và chính sách xử lý. [Precision/recall/F-score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html).



Precision/recall có sẵn trong báo cáo ca tổng hợp hiện đo nhị phân một ca có bị gắn cờ hay không, bao gồm surface_review; đó không phải precision/recall riêng từng loại ở bảng trên. Bộ evaluator đề xuất phải xuất thêm chỉ số theo loại và theo định nghĩa ground truth đã khóa.



MAE = trung bình |điểm gợi ý − điểm chuẩn chuyên gia| sau quy về cùng thang. Ví dụ MAE 5/100 nghĩa sai lệch tuyệt đối trung bình năm điểm, không có nghĩa chính xác 95%. Kèm signed error để thấy xu hướng chấm cao/thấp. [Định nghĩa MAE](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mean_absolute_error.html).



**Rubric chấm chất lượng câu trả lời AI, đề xuất 100 điểm:** đúng bằng chứng 30; phương án và điều kiện phù hợp 25; nhận biết giới hạn/thiếu dữ liệu 20; căn cứ/trích dẫn 15; rõ ràng và hữu ích cho người học 10. Mỗi mục chấm mức 0–4 rồi nhân trọng số/4. Bộ neo phải có ví dụ đạt/không đạt. Đây là rubric chấm AI, khác rubric chấm bài sinh viên ở A6.



Lỗi nghiêm trọng như bịa nguồn/số đo, tự xác nhận an toàn kết cấu, yêu cầu sửa cấu kiện chịu lực không điều kiện, hoặc kết luận toàn bộ sạch khi chưa kiểm đủ phải ghi riêng và làm câu trả lời không đạt; điểm diễn đạt không bù được lỗi này.



**Ngưỡng ban đầu để thống nhất trước thử, không phải kết quả hoặc chuẩn ngành:**



- Bộ fixture ARCH–STR nhỏ: các ca bắt buộc và truy vết phải đạt đủ; bộ thật: mục tiêu precision/recall hard clash ≥0,90 trên phạm vi có ground truth, kèm coverage, cặp tham chiếu loại trừ và mọi thất bại. Clearance chỉ báo metric nếu có Rule/tập chuẩn riêng; chưa có thì ghi Chưa đánh giá. Không bảo đảm đúng 100% trên mọi IFC.

- Gán nhãn: mục tiêu kappa ≥0,70 cho pilot hai người; thấp hơn thì làm rõ hướng dẫn và gán lại trước khóa. Kết quả một người không được báo bằng thước đo hai người.

- Phản hồi: mục tiêu trung bình ≥80/100; trích dẫn thực sự hỗ trợ nhận định ≥90% trong những nhận định cần nguồn; báo cả ca nguồn không có và ca từ chối. Mọi lỗi nghiêm trọng phải được phân tích; 0 lỗi quan sát được không chứng minh rủi ro bằng 0.

- Gợi ý điểm nếu triển khai: mục tiêu MAE ≤5/100 và ít nhất 80% bài sai số ≤5, đối chiếu độ bất đồng của người chấm. Nếu giảng viên chưa thống nhất thì chưa dùng một điểm duy nhất làm chuẩn chắc chắn.

- Hiệu năng phản hồi: mục tiêu cold p95 ≤120 giây/cặp ở cấu hình token đã khóa và không vượt ngân sách đo được; trường hợp không đạt vẫn phải trả trạng thái rõ, không treo. Giới hạn/hủy hiện có là bảo vệ, không tự làm benchmark đạt.

- Hiệu quả chấm: mục tiêu giảm trung vị thời gian ít nhất 20% mà không tăng sai sót nghiêm trọng. Cần ghi n, thiết kế đối chứng và mức bất định; 20–30 bài chỉ là thăm dò.



Lựa chọn mô hình theo thứ tự: đủ điều kiện dùng/tài nguyên → không vi phạm các điều kiện nghiêm trọng → chất lượng có căn cứ trên validation → trong nhóm chất lượng tương đương chọn chi phí/thời gian thấp hơn. Quy tắc chọn và ngưỡng phải chốt trước khi mở test; không mặc định chọn Qwen thắng vì tên đề tài đã nêu Qwen. Nếu Qwen không tốt nhất, vẫn báo so sánh trung thực và giới hạn quyết định sử dụng.



### A12. Train, RAG và quantization là ba việc khác nhau



RAG bổ sung nội dung được truy xuất vào context; quantization giảm độ chính xác lưu/tính trọng số để tiết kiệm tài nguyên; fine-tune cập nhật tham số học được. Chỉ gọi đã train chuyên ngành khi có dữ liệu đã duyệt, optimizer updates, adapter thay đổi, checkpoint/hash và đánh giá ngoài mẫu.



Đề xuất thử LoRA/QLoRA thay full fine-tune trên laptop. LoRA học các ma trận bổ sung với base đóng băng; QLoRA kết hợp base lượng tử hóa và adapter. Đây là cơ sở kỹ thuật tiết kiệm bộ nhớ, không là bằng chứng mọi cấu hình 4B vừa GPU 4 GB. [LoRA](https://arxiv.org/abs/2106.09685), [QLoRA](https://arxiv.org/abs/2305.14314).



Pipeline thực nghiệm offline:



```mermaid

flowchart LR

    D["Dữ liệu ARCH–STR đã duyệt và ẩn danh"] --> S["Chia và khóa theo nhóm công trình ARCH–STR"]

    S --> T["TRAIN: học adapter"]

    S --> V["VALIDATION: chọn cấu hình"]

    T --> V

    V --> M["Khóa model, prompt và Knowledge"]

    S --> X["TEST giữ kín: đối chứng cuối"]

    M --> X

    X --> R["Báo cáo; đạt thì kiểm bản runtime và phát hành"]

```



Các bước phải ghi được: manifest/split hash → base revision → prompt/schema/Knowledge version → cấu hình seed/batch/context/LoRA/optimizer → actual optimizer steps và losses → checkpoint/adapter hash → nạp lại → chạy cùng tập khóa → thử artifact phát hành. Chỉ tính loss trên phần đáp án assistant khi mục tiêu là supervised instruction tuning; phải kiểm cách mask/padding/truncation, không coi pilot kỹ thuật hiện có là trainer nghiên cứu đã đúng đủ.



Thử khả thi với đúng kiểu/dài prompt dự kiến, micro-batch 1 và ít optimizer steps trước; context 256 của pilot cũ không chứng minh prompt rubric dài chạy được. Nếu OOM, giảm context bằng chọn bằng chứng có giải thích, giảm rank/batch trong phạm vi đã chốt hoặc dừng nhánh train; không cắt mất căn cứ âm thầm. Không tự thuê GPU/chuyển dữ liệu lên dịch vụ ngoài khi chưa được yêu cầu.



Source hiện có pilot 20–50 bước cho tính khả thi kỹ thuật, giới hạn context 256–512 và prompt thiếu dữ liệu; chưa phải bộ train chuyên ngành. Runtime hiện chỉ chấp nhận base model và manifest đã khóa; cần loader adapter có kiểm hash/provenance và đánh giá lại nếu muốn dùng bản tinh chỉnh. Không chép adapter vào thư mục base rồi ghi model đã train khi worker không nạp nó.



Giới hạn lưu trữ: không nhân bản mọi checkpoint/base của ba model lên R2; giữ artifact cần tái lập theo ngân sách. Trước thử đo lại dung lượng, RAM/VRAM, nhiệt/throttling, thời gian và khả năng resume; không lấy dung lượng weights làm tổng bộ nhớ train. Nếu fine-tune không cải thiện, giữ baseline được ghi rõ và báo giả thuyết không được hỗ trợ.



### A13. Phần đã có, phần cần bổ sung và nơi triển khai



| Hạng mục | Trạng thái source khi rà soát 11/11 | Phần việc còn cần cho nghiên cứu |

|---|---|---|

| Đọc IFC/CAD/PDF, viewer, clash, coverage/cache | Đã có; engine cho phép từ hai nguồn, không bắt buộc MEP; chưa tự chứng minh đúng một ARCH/một STR chỉ qua tên tệp | Quy trình chọn/xác minh hai nguồn và thực nghiệm độc lập ARCH–STR; giữ các giới hạn/partial và khả năng MEP cho mở rộng |

| Qwen local từng cặp/tổng hợp | Đã tích hợp base NF4; giới hạn token/schema/hủy/lịch sử | Benchmark chất lượng, retrieval và đối chứng model; không sửa số hình học bằng AI |

| Lớp, giao/nộp bài, rubric, giảng viên chấm/công bố, bảng điểm | Đã có | Rubric học phần được phê duyệt và bộ bài D3; nghiệm thu người dùng thực |

| AI phân tích bài nộp theo rubric | practice.analyze hiện gửi evidence hình học cho hàm tổng hợp, chưa truyền criteria/rubric hoặc retrieval PDF vào model; không tạo scores | Đề xuất thêm context từng criterion, evidence liên quan, Knowledge phù hợp, phản hồi/điểm gợi ý tách điểm chính thức và not_assessable; teacher phải duyệt |

| Ca thực/âm tính và duyệt chuyên gia | Có review issue, ca tổng hợp; export expert_accepted=false | Registry ca thật, adjudication/phê duyệt và đóng băng nhãn; giữ nguồn/nhật ký |

| Knowledge/Rule chuẩn | Hướng dẫn nội bộ + một phần text PDF; prompt/schema hiện có cả thuật ngữ và hành động MEP, chưa chuyên biệt ARCH–STR | Records/Rule AS đã duyệt; context vai trò ARCH/STR; phản hồi ý đồ/bố trí/phối hợp kết cấu đúng điều kiện; loại gợi ý đổi tuyến không liên quan khỏi benchmark; kiểm lại schema và an toàn |

| Dataset xuất và evaluator | JSON nhãn có issues/cases/nguồn/parameters/coverage; chưa gộp advice/feedback từng cặp | Export nối advice/feedback/câu trả lời chuẩn/phê duyệt và manifest/split; evaluator trả per-case và aggregate |

| Trainer/adapter production | Có pilot kỹ thuật; worker production nạp base pin | Trainer D2/D3 phù hợp mục tiêu, loader adapter an toàn, reload và deployment benchmark |



Ranh giới mã nguồn để triển khai sau khi duyệt: tái sử dụng projects.py/schemas.py/IssueReview.tsx cho ca và review; retrieval.py/ai.py/AiAdvice.tsx cho Knowledge/phản hồi; practice.py/practice_routes.py/PracticeEvidence.tsx/PracticeWorkspace.tsx cho rubric và gợi ý chấm; backend/research cho chia dữ liệu/benchmark/train/evaluate. Chỉ bổ sung lớp hoặc dependency khi logic không thể đặt gọn vào cấu trúc hiện tại. Không thay hợp đồng dữ liệu production chỉ để chạy hai model đối chứng; benchmark dùng cấu hình riêng và giữ manifest base hiện có.



Các kiểm tra lệch trục/cao độ giữa hai IFC, thiếu lỗ mở, tĩnh không hoặc quét vùng mở cửa chưa được chứng minh bởi phép giao mesh hiện có. Nếu cần đưa vào bài học, phải thêm định nghĩa/đầu vào/ground truth/Rule và đánh giá riêng trước. Phạm vi hiện hành không bao gồm AI tự sửa kết cấu hoặc tự xác nhận an toàn.



### A14. Minh chứng đang có và cách diễn giải



Đây là **artifact đã lưu từ các lượt trước, được đọc lại để thuyết minh**, không phải benchmark được chạy lại ngày 11/11:



Các báo cáo Qwen/IFC cũ có thể chứa MEP hoặc fixture ba bộ môn. Chúng chỉ chứng minh tích hợp/tài nguyên ở đúng đầu vào đã ghi, không được đổi tên thành benchmark ARCH–STR. Sau quyết định thu hẹp hiện chưa có báo cáo chuyên ngành ARCH–STR được chuyên gia nghiệm thu; cần thực hiện D1–D3 theo phạm vi mới.



| Minh chứng | Điều đã chứng minh | Điều chưa chứng minh |

|---|---|---|

| .local/run-conclusions-20261109/native-api-verification.json | Qwen thật qua API HTTP 200; 45,937 giây wall time; báo cáo nguồn có 9.014 cặp, prompt 759 token/124 token trả; lấy 6/1.258 nhóm; hash/nạp 33,965 giây, sinh 10,295 giây | Không phải model đọc 9.014 cặp riêng; không đo precision/recall chuyên ngành hoặc model khác |

| .local/role-workspaces-20261110/native-ai.json | Qwen thật trên ba IFC tổng hợp/hai cặp; 42,969 giây API; không tự tạo điểm | Không phải bộ bài D3, không có AI điểm/rubric agreement hoặc nghiệm thu nội dung |

| .local/classes-20261110/verification.json | Lưu bằng chứng 384 backend tests đạt/3 skip, luồng lớp/giao/nộp/chấm/Excel/quyền và UI | Không tương đương 384 ca chuyên ngành; UI AI dùng phản hồi kiểm soát, không phải model benchmark |

| backend/research/pilot.py và cấu hình pilot | Có quy trình giới hạn để kiểm tra optimizer/adapter/nạp lại | Không chứng minh huấn luyện bằng dữ liệu chuyên gia hoặc tổng quát hóa |



Không trình bày một phép đo 45,937 giây như p95, không dùng số tests làm độ chính xác AI, và không dùng ảnh UI làm bằng chứng adapter đã học đúng. Bảng so sánh B0–B5 chưa có kết quả thực nghiệm chuyên ngành.



### A15. Lộ trình thử nghiệm → đánh giá → hoàn thiện và cổng qua mốc



Lịch chi tiết ở mục 5; ngày 11/11 thuộc tuần 2, một số tính năng đã làm sớm hơn lịch. Hoàn thành tính năng không tự hoàn thành nghiệm thu nghiên cứu. Việc gán nhãn và chuyên gia xác nhận phải chạy song hành, không đợi tới tuần train.



Mọi cổng trong 12 tuần áp dụng một cặp IFC ARCH–STR; thiếu MEP không cản qua mốc. Sau nghiệm thu ARCH–STR mới mở nhánh MEP với bộ nguồn cùng công trình, Rule tuyến/thiết bị/khoảng hở, nhãn chuyên gia, benchmark và thử tài nguyên riêng. Khả năng engine nhận nhiều tệp được giữ nguyên; chưa công bố chất lượng MEP từ kết quả hai bộ môn.



| Cổng | Điều kiện và artifact cần có | Nếu chưa đạt |

|---|---|---|

| G-A. Chốt phương pháp | Phạm vi bài, Input/Output, pipeline, rubric mẫu/Knowledge và kế hoạch benchmark được giảng viên xem xét | Chỉnh tài liệu/phạm vi trước khi thu dữ liệu hàng loạt |

| G-B. Dữ liệu đáng tin | Pilot 10 rồi 50–100 ca, căn cứ/nhãn/chấp thuận rõ; nhóm chia dữ liệu không rò rỉ; D3 có kế hoạch thu riêng | Gán lại/giải quyết bất đồng; chưa gọi bộ dữ liệu chuẩn |

| G-C. Hình học và retrieval | Ca chuẩn độc lập, precision/recall/coverage, rule boundary tests, retrieval failures và phiên bản khóa | Sửa gốc hoặc thu hẹp phạm vi có căn cứ; không lấy LLM che lỗi hình học |

| G-D. Chọn baseline | B0–B4, chất lượng/tài nguyên/đối chứng có số liệu và lý do lựa chọn | Công bố model/phương pháp chưa đạt; không điền số liệu giả |

| G-E. Train và hỗ trợ chấm | Adapter thật/nạp lại, B5 so B2; D3/rubric/nhận xét và điểm gợi ý nếu đã triển khai | Giữ base nếu không cải thiện; báo mục tiêu train/chấm AI còn thiếu |

| G-F. Phát hành | App từ bản cài, nguồn/quyền/backup/khôi phục, model artifact đúng và demo bài thực hành hoàn chỉnh | Chỉ gọi bản thử/source-ready, không nghiệm thu production |



**Bảy việc đầu tiên sau tài liệu:** (1) giảng viên xem xét phạm vi ARCH–STR và rubric; (2) chọn đúng một IFC ARCH + một IFC STR cùng công trình/phương án/tọa độ, kiểm trọn luồng đóng/mở; (3) chuẩn hóa 5–10 Knowledge/Rule ARCH–STR có căn cứ; (4) gán thử 10 ca AS01–AS04, có ca âm tính/thiếu dữ liệu; (5) xác nhận/chỉnh cách gán nhãn và tham chiếu chung; (6) hoàn thiện registry/export/evaluator rồi mở rộng 50–100 ca ARCH–STR; (7) chạy baseline trước train. Đây là thứ tự đề xuất, chưa phải các việc đã hoàn thành trong lượt sửa tài liệu.



Người thực hiện: sinh viên phụ trách source/manifest/đo/ghi báo cáo; giảng viên/kỹ sư xác nhận chuyên môn/rubric/ground truth; người dùng thử xác nhận tác nghiệp. AI không thay chữ ký chuyên môn. Bộ benchmark có thể dùng hồ sơ công khai được phép nghiên cứu, nhưng nội dung tải xuống chưa tự trở thành ground truth.



Phát hành Windows local trước trên máy tin cậy đã kiểm. Khi triển khai cho nhiều máy sinh viên không tin cậy, phải thiết kế API trung tâm/quyền dữ liệu và cơ chế truy cập tệp phù hợp trước; không phát MongoDB URI/R2 secret chung trong bộ cài. Luồng local hiện có chưa chứng minh triển khai lớp thật nhiều máy. Web demo nếu có là môi trường trình diễn riêng, không được dùng thay bằng chứng nghiệm thu Windows/local AI.



### A16. Đối chiếu từng góp ý và nội dung trình bày



| Góp ý | Nơi trả lời | Minh chứng cần mang khi báo cáo |

|---|---|---|

| Vẽ rõ pipeline từ đầu | A2–A3 | Sơ đồ thực thi + một ca đi qua các bước, với nguồn/GUID/báo cáo thật |

| Input/Output/công nghệ và lý do | A2–A4 | Bảng từng bước, phạm vi OCR/Vision/LLM; lỗi/partial được diễn giải đúng |

| Tiêu chí chọn model/đối chứng/thang đo | A10–A11 | B0–B5 với ô chưa đo được ghi đúng; per-case, log và người chấm sau thực nghiệm |

| Train/test và cách đánh giá | A7–A9, A12 | Manifest, split theo nhóm, ground truth và adapter/reload nếu đạt |

| Kinh nghiệm thành Knowledge/Rule, kiểm chứng | A5–A6 | Record có nguồn/phiên bản/người duyệt và ca kiểm tra đúng/sai/biên/ngoại lệ |

| Tại sao chọn, tiêu chí, minh chứng | RQ1–RQ5, A4, A10–A14 | Đối chứng kiểm được giả thuyết; tách kết quả kỹ thuật với chất lượng chuyên ngành |

| Lộ trình thử nghiệm–đánh giá–hoàn thiện | A15, mục 5 | Cổng đạt/chưa đạt, người xác nhận, artifact và mốc Windows phát hành |



Nguồn web chính thống được kiểm tra ngày 11/11/2026 và đặt sát nội dung liên quan; khi chạy thực nghiệm phải lưu revision, phiên bản thư viện và bản tài liệu dùng làm Knowledge. Lượt cập nhật này viết phương pháp, chưa sửa app, thu nhãn, tải model đối chứng hoặc chạy benchmark/train mới.



## Lớp thực hành và sinh viên · triển khai 10/11/2026



**Mục tiêu đã được yêu cầu:** lấy lớp thực hành theo học kỳ làm trung tâm. Một giảng viên sở hữu nhiều lớp, sinh viên tham gia nhiều lớp; lớp hành chính là thông tin bổ sung của thành viên. Dùng React/FastAPI/MongoDB, parser Excel/viewer/chấm điểm hiện có, không thêm dependency. Thực hiện trực tiếp trong checkout đang phát triển và giữ các thay đổi đã làm; không commit/push/deploy hoặc sửa cấu hình/dữ liệu làm việc.



**Dữ liệu và quyền:** `practice_classes` lưu mã/tên/học kỳ/mô tả/trạng thái lưu trữ/revision; `practice_class_members` lưu sinh viên và tình trạng tham gia; `practice_notifications` lưu thông báo riêng từng tài khoản. Giảng viên quản lý lớp của mình; Admin vẫn chỉ cấp danh tính/phân quyền, không tự đọc bài riêng. Sinh viên chỉ mở lớp đang tham gia, bài được giao và kết quả riêng; sau khi rời lớp vẫn giữ quyền đọc bài nộp/điểm lịch sử của mình. Lưu trữ lớp ngăn thao tác ghi mới nhưng không xóa hồ sơ.



**Giao bài và dữ liệu cũ:** thêm `class_id` tùy chọn vào bài thực hành. Giao cả lớp chốt danh sách sinh viên tại lúc giao, hoặc chọn tối đa 200 người theo giới hạn bài hiện có; thêm thành viên sau không tự sửa người nhận bài cũ. Bài cũ ở Chưa gán lớp, giảng viên gán rõ vào lớp có đủ thành viên; không tự suy từ tên nhóm, không sửa snapshot/rubric/điểm đã nộp. Trạng thái lớp và revision được kiểm tra khi thay thành viên/giao bài/nộp/chấm để tránh ghi đè hoặc thao tác khi đã lưu trữ.



- [x] **1 — Lớp và thành viên:** `backend/app/classes.py`, `class_roster.py`, các route `/api/practice/classes` trong `class_routes.py`, gắn từ `practice_routes.py`. Tạo/sửa/lưu trữ lớp; phân trang/tìm thành viên; thêm bằng tài khoản có sẵn hoặc Excel đối chiếu MSSV, không cấp password. Test `backend/tests/test_classes.py`: người ngoài/Admin/Sinh viên không quản lý lớp; mã trùng, revision cũ, Excel công thức/trùng/thiếu mã, thành viên rời lớp, lớp lưu trữ và nhiều lớp cùng sinh viên.

- [x] **2 — Bài, điểm và thông báo:** nối `practice.py` và bộ lọc route với lớp; `class_id`, gán bài cũ, danh sách nhận bài bất biến, điểm riêng và bảo toàn lịch sử. Bảng điểm một bài cho toàn bộ người được giao gồm cả chưa nộp, bài mới chờ chấm vẫn giữ kết quả đã công bố của lần trước; xuất Excel đúng lớp, mọi ô nhập là text khi xuất. Thông báo thêm lớp/giao bài/nộp bài/công bố điểm có đánh dấu đã đọc và danh sách hạn sắp tới, chỉ trong app.

- [x] **3 — Giao diện:** `ClassWorkspace.tsx`, `ClassMembers.tsx`, `ClassGradebook.tsx`, `PracticeNotifications.tsx`; tái sử dụng `PracticeWorkspace` khi giao/nộp/chấm trong lớp. Menu giảng viên có Lớp giảng dạy, sinh viên có Lớp của tôi; chi tiết lớp luôn có mã/tên/học kỳ và tab Tổng quan/Thành viên/Bài thực hành/Bảng điểm phù hợp vai trò. Giữ các công cụ và bài chưa gán lớp ở mục phụ, giao diện User/Admin hiện có.

- [x] **4 — Kiểm chứng và bàn giao:** API đỏ→xanh, Playwright lớp→thành viên→giao→nộp→chấm→điểm/Excel/thông báo, thêm/gỡ/lưu trữ, desktop/mobile và User baseline. Test dùng database localhost/thư mục riêng và tự dọn; build, kiểm tra hồi quy phần practice/access và review độc lập cuối. Ghi bằng chứng `.local/classes-20261110/`, cập nhật cuối README; không coi fixture là nghiệm thu chuyên ngành hoặc triển khai nhiều máy.



**Đã kiểm chứng:** 384 backend tests đạt/3 ca tùy chọn skip dưới tài khoản Windows thực, gồm 7 ca lớp/thành viên/điểm/Excel/nhắc hạn/ghi đồng thời/lưu trữ trong lúc Qwen chạy. Build và hai parser stream đạt. Playwright bốn vai trò desktop/390 px hoàn tất tạo lớp → thêm sinh viên/Excel → giao cả lớp → nộp IFC → cô lập cặp/tải nguồn → chấm nháp/công bố → bảng điểm/Excel/thông báo. Kiểm tra chuyển bài khi request chậm, chuyển lớp A sang lớp B rỗng, Student không thấy lớp khác/danh sách lớp/điểm nháp và lớp lưu trữ chặn nộp. So sánh menu/ảnh User baseline khớp, che canvas đang quay; không có lỗi JavaScript.



Review độc lập đã tìm và sửa giữ lựa chọn bài từ lớp trước, hàng bảng điểm cũ khi chuyển bài và liên kết thông báo của bài được gán lớp sau. Các ca đỏ→xanh bổ sung bảo vệ alias MSSV/tên đăng nhập trùng tài khoản, nhắc hạn lớp lưu trữ và cạnh tranh chấm/lưu trữ. Thao tác cạnh tranh trả `project_busy` để thử lại, giữ chính sách khóa hiện có. Điểm và snapshot trước khi gán lớp/rời lớp giữ nguyên.



Minh chứng `.local/classes-20261110/verification.json`, JUnit, ảnh và Excel. Dữ liệu thử chỉ ở localhost và thư mục riêng, đã dọn; không sửa tài khoản/cấu hình/hồ sơ làm việc hoặc ghi Atlas/R2. UI Qwen dùng phản hồi kiểm soát, API chặn lưu khi lớp vừa lưu trữ; không chạy lại model thật hoặc fine-tune ở mốc lớp. Chưa build bộ cài, triển khai API trung tâm hoặc nghiệm thu nhiều máy. Cách chạy và thao tác tại mục14 cuối README.



## Ba không gian theo vai trò · triển khai 10/11/2026



**Thiết kế đã được yêu cầu:** Admin quản trị hệ thống, giảng viên giao/chấm bài thực hành, sinh viên tự kiểm tra/nộp/xem phản hồi. Giữ nguyên màn hình và chức năng Người dùng. Tiếp tục React/FastAPI/MongoDB, viewer và Qwen hiện có; không thêm dependency hoặc khóa học/video. Dự án cá nhân cũ vẫn mở được qua mục phụ. Nhà 3D và màu retro giữ lại nhưng gọn hơn trên ba không gian mới.



**Luồng tối thiểu dùng thật:** giảng viên tạo bài với bảng tiêu chí và sinh viên được giao; sinh viên chọn dự án/lượt kiểm tra đã lưu để nộp một snapshot; giảng viên xem đúng minh chứng, lưu nháp hoặc công bố điểm/nhận xét theo tiêu chí. Điểm tính từ rubric do giảng viên xác nhận, không quy đổi số va chạm thành điểm. Qwen chỉ phân tích bằng chứng hình học, không tự công bố điểm. Các tiêu chí ngoài dữ liệu IFC/PDF hiện có cần người chấm xác minh.



**Ràng buộc:** bản nộp giữ ID/hash nguồn và rubric; đổi hồ sơ tạo lần nộp mới. Đánh giá chính thức tách khỏi nhãn tự rà soát và chỉ giảng viên phụ trách được sửa. Admin không mặc nhiên đọc bài riêng. Chặn xóa dự án đang được dùng làm minh chứng bài đã nộp. Hạn nộp tùy chọn; bài muộn được ghi nhận rõ, không tự trừ điểm. API dùng phân trang, kiểm tra vai trò/quyền và phiên bản khi ghi. Không thay tài khoản/cấu hình/hồ sơ làm việc hoặc tự train/publish.



- [x] **A — Dữ liệu thực hành:** tạo `backend/app/practice.py`, `practice_routes.py`, test `backend/tests/test_practice.py`; tích hợp vào `main.py`, quyền đọc đúng artifact trong `access.py` và giữ minh chứng trong `project_cleanup.py`. Test người ngoài/sinh viên sửa điểm, snapshot sau cập nhật nguồn, nháp chưa công bố, điểm vượt rubric, nộp lại và xóa dự án.

- [x] **B — Quản trị:** thêm thống kê và nhật ký admin trong `access.py`/`access_routes.py`; tái sử dụng cấp Excel/Gmail và trạng thái dịch vụ. Số liệu thật, không tạo dashboard mẫu.

- [x] **C — Giao diện:** `RoleWorkspace.tsx`, `PracticeWorkspace.tsx`, `PracticeEvidence.tsx` và CSS chỉ áp dụng ba role; nối menu tại `Workbench.tsx`, giữ nhánh User hiện tại. Tạo/giao/nộp/chấm/công bố/xuất kết quả hoạt động với API; viewer/Qwen có hủy và giới hạn hiện có.

- [x] **D — Kiểm chứng:** baseline User trước sửa; kiểm thử API và Playwright bốn vai trò desktop/mobile, luồng hoàn chỉnh và quyền dữ liệu; build, review độc lập, chạy hồi quy liên quan; ghi kết quả và giới hạn tại mục này/README. Không coi UI hoặc kiểm thử kỹ thuật là nghiệm thu điểm chuyên ngành.



**Kết quả kiểm chứng 10/11:** build frontend đạt; bộ backend đầy đủ đạt 373 ca/3 skip tùy chọn. Sau khi chỉnh prompt chung để Qwen không lặp ưu tiên cùng nhóm, 29 ca hồi quy phần tổng hợp/bài thực hành đều đạt. Playwright bốn vai trò đi hết giao bài → chọn sinh viên → nộp IFC/lượt kiểm tra → mở cặp cấu kiện trong 3D/tải nguồn → lưu nháp → công bố → sinh viên tải kết quả. Đã kiểm tra lọc tài khoản, mục cấp tài khoản/dịch vụ/nhật ký, menu cửa sổ thấp và màn hình 390 px; không có lỗi JavaScript. Nhánh Người dùng khớp menu và ảnh baseline trước sửa, che riêng canvas đang quay.



Qwen3-4B NF4 thật qua API bài nộp trả HTTP 200 sau khoảng 43 giây cho ba IFC tổng hợp/hai cặp; đã xác minh trọng số, lưu và mở lại phân tích, không tự tạo điểm và không lộ phân tích riêng cho sinh viên. Trường hợp model lặp nhóm bị từ chối trước khi lưu; prompt đã giới hạn số ưu tiên theo nhóm và vẫn giữ bộ kiểm tra đầu ra. UI tạo/hủy/khóa ô điểm/giải phóng viewer dùng phản hồi kiểm soát; phép thử model thật thực hiện riêng ở API. Không dùng số đo này để suy ra tốc độ trên công trình lớn hoặc độ đúng chuyên ngành.



Minh chứng tại `.local/role-workspaces-20261110/` (JUnit, ảnh, `ui-result.json`, `native-ai.json`). Database/thư mục xử lý thử riêng đã dọn, không ghi Atlas/R2 làm việc hoặc thay tài khoản/cấu hình/hồ sơ gốc. Đã review mã độc lập và sửa các lỗi tìm thấy. Chưa build lại bộ cài, chưa nghiệm thu nhiều máy qua Atlas/R2 hoặc chất lượng chấm điểm chuyên ngành; Qwen chưa fine-tune. Hướng dẫn chạy và thao tác theo vai trò ở cuối README, mục 13.



## Kết luận tổng thể bằng Qwen · triển khai 09/11/2026



Bổ sung bản tổng hợp theo từng lượt kiểm tra, dùng runtime Qwen3-4B/NF4 local đã có. Backend thống kê toàn bộ bằng chứng đã lưu và trạng thái rà soát, chọn tối đa 6 nhóm tiêu biểu để giữ prompt gọn; Qwen viết nhận định ngắn, chọn nhóm ưu tiên và bước tiếp theo. Số liệu, giới hạn độ phủ và trạng thái kết luận do backend giữ chính xác; không dùng AI để sửa kết quả hình học hoặc tự coi là nghiệm thu thiết kế.



Triển khai theo thứ tự: (1) thống kê/kiểm tra đầu ra có kiểm thử; (2) tái sử dụng worker Qwen, khóa xử lý/hủy, xác minh trọng số; (3) API/lưu lịch sử riêng trong MongoDB và xóa cùng dự án; (4) panel trên bảng kết quả, nút tạo/hủy/tải JSON và mở cặp minh chứng; (5) kiểm thử phân quyền, dữ liệu vượt 100 cặp, đầu ra sai, UI desktop/mobile và chạy Qwen thật. Bản lưu giữ snapshot cùng nguồn/hash/model; cảnh báo khi nhãn đã thay đổi. Không chạy lại toàn bộ IFC hoặc yêu cầu DXF để tạo kết luận.



**Đã triển khai và kiểm tra:** GET/POST `/api/projects/{project_id}/runs/{run_id}/conclusions`, collection `project_conclusions`, lịch sử bất biến, JSON và chọn 3D. Thống kê đọc toàn bộ báo cáo, không phụ thuộc trang/bộ lọc; chỉ đưa mức tổng hợp cùng nhóm tiêu biểu vào prompt để tránh biến số lượng nhãn thành số đo. Trạng thái `incomplete` và nhóm bề mặt được giữ bảo thủ. Output sai cấu trúc/nhóm/nguồn/số đo không được lưu. Phiên đăng nhập, vai trò, quyền dự án và tình trạng đang xóa được kiểm tra lại trước khi lưu; đã thử thu hồi quyền/vô hiệu hóa/đăng xuất khi model đang chạy.



Qwen3-4B NF4 thật đã trả kết luận qua API trên bản sao báo cáo 9.014 cặp (6.583 giao hình học, 2.431 bề mặt), thống kê 1.258 nhóm/chọn 6 nhóm, khoảng 44–46 giây gồm hash/nạp/sinh, GPU reserved peak khoảng 2,86 GiB. Giữ nguyên nguồn/checksum, nhãn và đề xuất theo từng cặp; database thử chỉ ở localhost và được dọn. Playwright desktop/375 px qua tạo/hủy/đầu ra lỗi/thử lại/lịch sử/stale/JSON/focus 3D/khóa tác vụ/giải phóng viewer; phản hồi AI ở UI là fixture, kiểm chứng Qwen thật nằm ở phép thử API riêng. Review mã độc lập đã thực hiện, không gọi cloud hoặc đọc key. Minh chứng `.local/run-conclusions-20261109/` và `%TEMP%/bim-insight-run-conclusions-20261109/`. Chưa fine-tune/đánh giá độ đúng chuyên ngành hoặc build bộ cài mới.



**Kiểm tra cuối:** 351 backend tests đạt/3 skip dưới tài khoản Windows thực (bao gồm DPAPI), build frontend và hai parser stream đạt, UI không lỗi JavaScript. Ca phân quyền bao gồm thành viên chỉ xem, người ngoài, giáo viên rà soát, thu hồi vai trò/thành viên, vô hiệu hóa và đăng xuất giữa lúc suy luận; dự án đang xóa không sinh kết luận mồ côi. Chạy lại Qwen thật sau sửa quyền trước khi lưu đạt API 200 trong 45,94 giây. Biên bản tổng hợp `.local/run-conclusions-20261109/verification.json`; XML kết quả `backend-final.xml`. Giữ nguyên dữ liệu làm việc Atlas/R2 và chưa nghiệm thu AI chuyên ngành.



## Sửa quyền cache trên tài khoản Windows chạy app · 09/11/2026



Hai lượt thực tế sau bàn giao bị `clash_geometry_failed` sau khi dựng đủ Plumbing. Đã xác minh cache chuyển từ môi trường kiểm thử giữ quyền riêng của `CodexSandboxOffline`; tài khoản app bị từ chối đọc cả manifest/IFC định danh/HDF. Cùng IFC/mapping dựng tốt với 1 và 2 luồng. Đã bỏ script chuyển cache, chỉ dọn 5 cache dẫn xuất do sandbox tạo rồi để luồng cache của app tạo lại bằng đúng tài khoản Windows thực; giữ nguyên nguồn, mapping, các báo cáo/lượt cũ, tài khoản/cấu hình và MongoDB/R2.



Bộ xử lý báo riêng `clash_cache_permission_denied` và không dựng lại hoặc xóa cache khi chưa có quyền. UI làm rõ DXF tùy chọn; đã thử chạy 3 IFC không tải DXF, không có liên kết mặt bằng, vẫn trả kết quả đúng. Kiểm thử UI lỗi quyền dùng fixture; kiểm tra ACL và chạy lại 5 nguồn thật dùng tài khoản Windows thực.



Lượt sửa chạy đúng nguồn/ID/thứ tự/tham số người dùng: đủ 18.783 cấu kiện, không thiếu hình học, đủ 557/557 lô; 6.583 giao khối và 2.431 giao bề mặt cần rà soát. `partial` do 251 mesh chưa kín; không phải lỗi cache. Bằng chứng mới `.local/clash-cache-fix-20261109/`. Việc đưa 5 cache vào app ở biên bản trước chỉ được xác minh trong sandbox và đã được thay thế; không suy ra quyền của tài khoản app từ kết quả kiểm thử đó.



Khởi động lại bằng `npm.cmd start` và chạy lượt mới trong dự án đang có; không cần nhập lại IFC, bổ sung DXF hay xóa lịch sử. Chưa build lại bộ cài Windows hoặc benchmark IFC 1–2 GiB.



**Kiểm tra cuối bản sửa quyền:** hai lượt dùng đúng dữ liệu người dùng khớp toàn bộ 9.014 cặp và độ phủ; 304,7/153,1 giây, RSS cây worker tối đa khoảng 1,58 GiB. Đã xác minh đọc được cả 5 cache dưới tài khoản Windows chạy app. 335 backend tests đạt/3 skip; build, parser stream và UI desktop/mobile đạt, không lỗi JavaScript. Minh chứng `.local/clash-cache-fix-20261109/verification.json`. Các báo cáo lỗi cũ không bị ghi đè; cache được tạo lại theo đúng quyền thay cho cache sandbox.



## Phân loại hình học IFC và phạm vi va chạm · 09/11/2026



Bộ đọc mới phân loại theo biểu diễn thực tế: cấu kiện vật lý, đối tượng cha, lỗ mở, đường/điểm tham chiếu và phần chưa đánh giá. Kiểm tra va chạm kiểm kê lại IFC gốc, xác minh checksum và đơn vị; không dùng danh sách cấu kiện dựng thành công ở GLB để giới hạn phạm vi. Lỗ mở phải dựng thành thể tích kín hợp lệ; lỗ lỗi và cấu kiện chủ bị ảnh hưởng không được nhận là hình học đúng. Lô dựng hình lỗi được thử lại từng cấu kiện; phần còn thiếu vẫn ngăn kết luận đầy đủ. JSON đầy đủ lưu kiểm kê và nguyên nhân từng trường hợp.



64 cảnh báo Architecture Snowdon ngày 08/11 đã được xác minh là các proxy Annotation/GeometricSet chỉ có đường, không phải 64 cấu kiện vật lý bị mất. Bộ đọc policy 4 tách riêng nhóm này; không bỏ hàng loạt theo tên hoặc loại Proxy. Cả 5 IFC đã nhập lại thành công, giữ 18.783 cấu kiện vật lý và không thiếu hình học ở bước nhập. Đã thử giao diện mở đủ 5 mô hình, xem số tham chiếu, xuất đầy đủ kiểm kê và kiểm tra/xem 3D cặp Electrical–HVAC gồm 4.734 cấu kiện. Đây là kiểm chứng kỹ thuật, chưa phải nhãn chuẩn hoặc phê duyệt thiết kế.



Để tránh RAM tăng tích lũy qua các cặp, app chuẩn bị cache từng nguồn rồi tách mỗi cặp IFC sang tiến trình riêng khi phối hợp nhiều hơn hai IFC. Giới hạn RAM vẫn áp dụng cho cả cây tiến trình. Cặp không có hình học không chạy kernel; phần thiếu của nguồn vẫn nằm trong độ phủ. Lưới cho ngưỡng giao nhỏ hơn 1 mm được làm mịn tương ứng. Cache cũ được phân biệt theo policy; nhập lại cùng IFC sẽ tạo báo cáo mới khi bộ đọc thay đổi, giữ lịch sử cũ.



Áp dụng: khởi động lại `npm.cmd start`, chọn đúng dự án và nhập lại IFC cùng nguồn; không cần tạo Revision hoặc xóa dự án. Các mốc kỹ thuật cũ bên dưới được giữ làm lịch sử. Chưa đóng gói lại bộ cài Windows hoặc bảo đảm đọc được mọi IFC 1–2 GiB trên mọi cấu hình RAM.



**Kiểm chứng cuối:** Snowdon đủ 19.802 đối tượng `IfcElement`, 18.783 cấu kiện vật lý, 64 tham chiếu, 798 phần khoét và 157 đối tượng cha. Hard từ cache trống/dùng lại lần lượt 371,7/151,3 giây, khớp 9.022 bằng chứng và độ phủ; clearance 163,5 giây với 22.559 cặp cần xem xét. Cả ba lượt đủ 684/684 lô, không thiếu hình học, RSS cây worker tối đa 1,59 GiB dưới ngân sách thử 1,75 GiB. Giữ trạng thái `partial` do 251 mesh chưa kín và giao bề mặt cần rà soát; không phải nghiệm thu lỗi thiết kế. 333 backend tests đạt/3 skip; build, stream và giao diện desktop/mobile đạt. Đã chuẩn bị 5 cache đã xác minh cho app, giữ nguyên nguồn/tài khoản/cấu hình/trọng số và không ghi dữ liệu thử vào Atlas/R2. Minh chứng `.local/ifc-coverage-20261109/verification.json`.



## Quản lý dự án và xóa dữ liệu liên quan · 09/11/2026



Đã bỏ thao tác Revision thủ công khỏi luồng sử dụng: chọn dự án → nhập hồ sơ → phối hợp/kiểm tra. Tệp cùng nguồn được cập nhật tự động; hồ sơ hiện tại chọn bản mới nhất, lịch sử dùng nguyên mã nguồn/hash của lượt cũ. Giữ khả năng đọc metadata/API cũ để không mất dữ liệu. Các mô tả Revision thủ công trong biên bản trước đây là lịch sử.



Chủ dự án có nút **Xóa dự án**, xác nhận trước khi xóa vĩnh viễn tệp/bản xem/cache riêng, kết quả, liên kết, nhãn, đề xuất AI và metadata dự án trong MongoDB/R2. Tệp dùng chung chỉ được dọn khi dự án cuối cùng được xóa. Giữ tài khoản, cấu hình, hồ sơ nguồn, trọng số/adapter và bản xuất ngoài app. Xóa lỗi giữ trạng thái để thử lại; có khóa MongoDB giữa các thiết bị, giữ tiến trình hoàn tất khi mất kết nối và ghi nhận giải phóng quota theo token để tránh tính hai lần.



Đã thử luồng trên Chromium desktop/mobile, nhập bản sửa không Revision, căn khớp/va chạm, khôi phục lượt cũ, Escape/hủy và xóa có dữ liệu dùng chung. Test lỗi R2, lỗi metadata/quota, hai app cùng xóa, phân quyền và đường dẫn dùng MongoDB localhost riêng. R2 thật đã thử 1 IFC mẫu mới 3.385 byte qua 2 dự án tạm và dọn hết dữ liệu thử; không xóa dự án làm việc. Minh chứng `.local/project-lifecycle-20261109/`. Cần khởi động lại source bằng `npm.cmd start`; chưa đóng gói lại bộ cài Windows.



## Sửa nhập IFC Snowdon và tiến độ RAM · 08/11/2026



**Đã triển khai:** worker tránh nạp HTTP/AI khi chỉ đọc IFC; chọn lô 64/128/512 theo ngân sách RAM được giao và giải phóng mô hình native trước khi tối ưu GLB. Không tăng giới hạn RAM hoặc đổi tham số hình học. App tạm đóng trình xem IFC khi nhập/kiểm tra, hiển thị bước xử lý, số đối tượng, RSS hiện tại/đỉnh/ngân sách và RAM hệ thống trống. Số đo được lưu cả khi thất bại và trong JSON tải xuống. Luồng nhập gửi tiến độ/nhịp phản hồi; báo mất kết nối khi luồng đã mở im lặng quá 30 giây. Sửa lựa chọn dự án đã bị xóa gây 404 và việc tải lại danh sách ghi đè tệp đang xem.



**Kiểm chứng thực tế:** nhập 5 IFC Snowdon từ `data/inputs/37/MODEL` trên giao diện với ngân sách worker 0,85 GiB; mở đủ 5/5 mô hình, JSON Architecture đủ 6.393 cấu kiện. Architecture 92,5 MiB chạy 116,7 giây, RSS đỉnh đo được 773,1 MiB; còn 64 cấu kiện `geometry_failed`, giữ báo cáo `partial`. Electrical/HVAC/Plumbing/Structural đọc hoàn tất lần lượt 2.107/2.627/6.404/1.252 cấu kiện. Đây là bằng chứng nhập/xem, chưa phải đánh giá va chạm toàn bộ công trình hoặc phê duyệt chuyên gia.



194 kiểm thử backend liên quan đạt, 3 skip; parser luồng nhập/va chạm, giao diện RAM desktop/mobile và build frontend đạt. File `200.js` có `M_ID` tại vị trí tương ứng thuộc Urban VPN Proxy 5.14.4; trình duyệt thử sạch không tái hiện lỗi. Giữ nguyên tiện ích và cấu hình trình duyệt. Kiểm thử dùng database localhost/thư mục riêng đã dọn; không ghi Atlas/R2 làm việc, checksum 5 IFC gốc giữ nguyên. Minh chứng `.local/snowdon-20261108/verification.json`. Khởi động lại source bằng `npm.cmd start` để áp dụng; có thể nhập lại tệp thất bại trong dự án/revision hiện có. Chưa benchmark IFC 1–2 GiB, chưa chạy lại toàn bộ test repository hoặc build lại bộ cài Windows.



**Lịch sử dọn dữ liệu · 08/11/2026:** tại thời điểm dọn đã xóa dữ liệu dự án/test trong MongoDB, 4 lượt kiểm tra/20.956 kết quả và khoảng 2,55 GiB tệp/cache sinh ra; R2 được xác minh rỗng lúc đó. Giữ 2 tài khoản, cấu hình mã hóa, hồ sơ nguồn, trọng số Qwen và adapter; checksum 438 tệp trước/sau khớp. Biên bản `.local/cleanup-20261108-result.json`; các mục kiểm chứng Office/Timber dưới đây là lịch sử, cache/GLB test cũ đã dọn. Sau đó người dùng đã nhập bộ Snowdon mới; bản sửa này không dọn dữ liệu làm việc đó.



## Khắc phục giới hạn bản xem Office · 08/11/2026



**Đã triển khai:** tối ưu GLB bằng cách chia sẻ buffer/accessor giống hệt, giữ toàn bộ cấu kiện, GUID, phép biến đổi, tam giác, pháp tuyến và vật liệu. HVAC Office nguồn 344.545.776 byte có 47.525 cấu kiện và 10.910.233 tam giác; GLB giảm từ 319.263.676 xuống 43.451.580 byte, đủ điều kiện mở 3D trong giới hạn cũ. Đã đối chiếu từng cấu kiện và metadata với lượt tham chiếu. Kiểm tra va chạm vẫn dựng từ IFC gốc; đây là bản sửa bước nhập/xem, chưa phải kiểm chứng va chạm toàn bộ Office.



**Tài nguyên và lỗi:** dựng theo lô tối đa 512 cấu kiện, giải phóng iterator giữa các lô, tiếp tục các lô khỏe khi một lô lỗi và ghi rõ phần chưa dựng được. Lỗi tối ưu không làm mất mapping hoặc bản xem gốc còn hợp lệ. Worker HVAC Office hoàn tất 216,36 giây, đỉnh RSS 3.800 MiB dưới ngân sách 3,95 GiB. Bản xem còn nhiều hình học riêng biệt vẫn có thể vượt giới hạn; chưa benchmark IFC 1–2 GiB. Không đổi giới hạn tài nguyên hoặc giảm độ chi tiết để bỏ qua cảnh báo.



**Kiểm chứng:** 278 kiểm thử backend đạt trong sandbox; 15 ca dùng DPAPI không chạy được với profile sandbox đã chạy lại dưới tài khoản Windows và đều đạt, 2 ca tùy chọn skip. Build frontend đạt. Chromium mở 5/5 GLB Office thật, tổng 76.491 cấu kiện, chọn theo GUID từng nguồn, xoay/zoom, desktop/mobile và tải JSON đầy đủ 47.525 cấu kiện HVAC; không có lỗi JavaScript. Database test chỉ ở localhost và được dọn. Minh chứng `.local/office-viewer-20261108/verification.json`; giữ nguyên nguồn, Atlas/R2 và tài khoản/cấu hình làm việc. Chưa build lại bộ cài Windows hoặc chạy toàn bộ va chạm Office.



**Sử dụng:** khởi động lại bằng `npm.cmd start`, mở revision mới như `R02` và nhập lại bộ IFC Office để tạo bản xem đã tối ưu. Cùng nguồn/cùng revision giữ báo cáo bất biến đã lưu; không ghi đè báo cáo/R2 cũ khi nâng bộ xử lý. Hướng dẫn chạy chi tiết ở cuối README.



## Khắc phục bộ nhớ và kiểm chứng va chạm Timber · 08/11/2026



**Kết quả kỹ thuật đã đạt:** bộ kiểm tra local chạy 4 IFC Timber, 12.625 cấu kiện ở chế độ clearance với ngưỡng giao 0,1 mm/khoảng hở 10 mm. Từ cache trống: 211,45 giây, đỉnh RSS 2.757 MiB; dùng lại cache: 47,99 giây, đỉnh RSS 2.755 MiB. Cả hai nằm trong ngân sách thử 2,95 GiB, khớp toàn bộ 14.100 bằng chứng và coverage. JSON đầy đủ khoảng 16,69 MiB; có 7.666 giao hình học, 5.174 khoảng hở và 1.260 giao bề mặt cần rà soát. Báo cáo là `partial` do 2 cấu kiện nguồn thiếu hình học và 3.250 lưới chưa kín; chưa có nghiệm thu thiết kế hoặc ground truth công trình cho ngưỡng 0,1 mm.



**Triển khai:** body chỉ gồm các `IfcTriangulatedFaceSet`/`IfcPolygonalFaceSet` qua mapped item được đọc bằng kernel mesh hiện có khi không có feature cắt/bổ sung trực tiếp hay kế thừa. Không đưa khối tham số, đường cong hoặc Boolean vào nhánh này; chúng tiếp tục dùng OpenCascade với tham số chia lưới 0,5 mm. Giới hạn mỗi iterator 128 cấu kiện, tách worker theo nguồn và hoàn tất tạo cache mọi IFC trước khi nạp BVH. Lưới chính xác lưu HDF cùng IFC định danh gọn và manifest, khóa theo cache giữa các tiến trình; kiểm tra nguồn/mapping/phiên bản/cấu hình và checksum, tự dựng lại khi cache hỏng. Cache phiên bản 2 phân biệt chiến lược đọc mesh với phiên bản trước.



**Dùng trên máy hiện tại:** đã xác minh IFC/mapping gốc không đổi và chép đúng 4 cache đã kiểm chứng vào `data/inspections/cache/clash-geometry`, khoảng 1,32 GiB local. Không ghi dữ liệu thử vào Atlas/R2 hoặc đổi tài khoản/cấu hình; cache dẫn xuất không backup lên R2. Dừng terminal chạy app, chạy `npm.cmd start` để nạp backend mới rồi chọn hồ sơ cũ và kiểm tra. Bộ cài Windows chưa build lại; chưa benchmark IFC 1–2 GiB.



**Xác minh cache trong app:** chạy dưới tài khoản Windows thực tế, dùng nguyên IFC/mapping gốc và cache đã chép, chặn dựng lại để kiểm tra khả năng tái sử dụng. Đạt 46,12 giây, đỉnh RSS 2.753 MiB trong ngân sách 2,95 GiB; các bằng chứng và coverage khớp toàn bộ lượt tham chiếu. Tệp gốc và quyền truy cập gốc giữ nguyên.



**Kiểm chứng:** 115 backend tests đạt/2 skip; kiểm thử bổ sung mặt đa giác có lỗ đạt ở cả hai kernel. Giữ cả lỗ đã bake vào mesh và lỗ Boolean; loại khỏi nhánh mesh khi có feature trên cha hoặc có đường cong/khối tham số. Kiểm thử hai tiến trình xác nhận khóa cache, lỗi cache/hash, nguồn có phần thiếu, phần tử qua nhiều lô, chuẩn bị toàn bộ nguồn trước nạp BVH, hủy dừng cả worker con và lưu số liệu khi chạm RAM. 16 mẫu HVAC thật khớp giữa các cỡ lô và qua HDF. Build frontend đạt; Playwright đạt tiến độ/hủy/reset kết nối/giới hạn chờ/số liệu RAM/mobile, 13 tệp/6 IFC/2.204 cấu kiện/1.100 giao hình học tổng hợp, xuất đủ và mở lại dự án. Minh chứng `.local/clash-memory-20261108/verification.json`; các mục ngày 07/11 dưới đây là mốc lịch sử trước bản sửa này.



## Phản hồi tiến độ và hủy kiểm tra va chạm · 07/11/2026



**Vấn đề thực tế:** người dùng nhập bộ Timber và chờ lâu ở bước va chạm, sau đó proxy báo `ECONNRESET`. Kiểm tra cho thấy bước va chạm vẫn dựng lại hình học OpenCascade chính xác 0,5 mm; thời gian đọc/GLB 20–50 giây không phải thời gian va chạm. Chẩn đoán một luồng sau 180 giây mới khoảng 1.500 cấu kiện; hai luồng vẫn đang dựng HVAC khi dừng phép thử tại 900 giây, đỉnh RSS khoảng 2.719 MiB. Không coi lượt chẩn đoán này là kiểm tra toàn bộ hoàn tất. Bộ Timber có 4 IFC/12.625 cấu kiện vật lý, 2 đối tượng thiếu hình học trong nguồn Kết cấu.



**Triển khai:** dùng lại lựa chọn 1–2 luồng theo ngân sách RAM cho phần dựng hình chính xác, không đổi bộ máy hoặc sai số; giải phóng iterator khi xong nguồn. Worker cập nhật tệp tiến độ trong thư mục tác vụ. Client chọn NDJSON trên cùng endpoint POST, nhận mô hình/cấu kiện/lô/thời gian và nhịp phản hồi 2 giây. Client JSON cũ và JSON lưu/xuất giữ nguyên. Giao diện phát hiện luồng kết thúc thiếu kết quả, ngắt giữa luồng và 30 giây không còn nhịp; chặn chờ vô hạn trước header/tổng lượt. Kết quả đầy đủ không tự hủy kết nối HTTP sau frame cuối. Hủy/đứt kết nối dùng AnyIO shield chờ worker dừng và dọn tác vụ, giữ quyền kiểm tra artifact trước khi mở stream.



**Kiểm chứng:** 78 backend tests đạt, 2 skip trong nhóm clash/progress/inspection/capacity/projects/pilot. Có RED→GREEN cho tiến độ, AnyIO cancellation và bảo toàn kết thúc HTTP; test worker thật xác nhận PID đã dừng trước khi đóng stream. Parser giữ UTF-8 khi chia nhỏ chunk, kết quả lớn, lỗi có cấu trúc, ngắt thiếu kết quả và tương thích JSON. Build frontend đạt; Playwright đã chạy clash nhỏ bằng kernel thật, tiến độ trước khi có kết quả, hủy, mô phỏng `ECONNRESET` qua proxy, watchdog mở lại giao diện, kết quả `partial` và desktop/mobile. Ảnh tiến độ là fixture truyền dẫn có nhãn, không phải ảnh nghiệm thu Timber.



**Dữ liệu và giới hạn:** đọc đúng 4 IFC Timber cùng mapping do app đã nhập, sao chép riêng để thử và đối chiếu hash; giữ tệp/ACL, tài khoản, cấu hình và dự án gốc. Các thử nghiệm reuse/cache chưa chứng minh phù hợp được loại bỏ, không đưa vào source sử dụng. Không có lượt va chạm toàn bộ Timber hoàn tất trong đợt chẩn đoán; không đưa ra kết luận kỹ thuật cho công trình này. Bộ cài Windows chưa build lại. Dùng `npm start`, giữ terminal mở và dùng nút Hủy trong app; dữ liệu thử không ghi Atlas/R2 làm việc. Minh chứng lưu tại `.local/clash-fix-20261107/`.



## Khắc phục đọc IFC thật và đơn giản hàng đợi · 07/11/2026



**Phạm vi:** bỏ ô chọn bộ môn trên từng tệp, kiểm tra bằng bộ đầu vào mới `data/inputs/35`; giữ toàn bộ 403 tệp nguồn, tài khoản, cấu hình và dữ liệu làm việc. Kiểm thử ở database localhost/thư mục riêng, không ghi Atlas hoặc R2 làm việc.



**Cập nhật tăng tốc sau yêu cầu tiếp theo:** tự dùng 2 luồng dựng hình khi có ít nhất 2 lõi CPU vật lý và ngân sách RAM worker đạt 2,5 GiB, chọn trước khi parse IFC; trường hợp khác giữ 1 luồng. Không đổi sai số lưới, kiểm tra lỗ mở hoặc cấu hình va chạm. Benchmark trực tiếp cùng HVAC: 1 luồng 77,6 giây/đỉnh RSS 1.655 MiB; 2 luồng 42,2 giây/2.066 MiB. Đối chiếu 7.211 GUID, số tam giác, bounds và từng buffer mesh/transform GLB đều khớp. Hai luồng cũng đọc ARK trong 21,6 giây và STRUC 39,0 giây; STRUC giữ 8 cảnh báo thiếu hình học của nguồn. Các thời gian là bước nhập/GLB ở bộ xử lý; chưa phải benchmark toàn giao diện với lựa chọn luồng tự động. 101 kiểm thử liên quan đạt, 2 skip, gồm ngưỡng RAM/CPU, chọn luồng trước parse và kiểm tra khoét lỗ ở cả hai chế độ. Minh chứng: `.local/ifc-fix-20261107/speed-verification.json` và `speed-geometry-comparison.json`. Khởi động lại backend bằng `npm start` để áp dụng; không bảo đảm tăng tốc khi máy thiếu RAM.



**Đã triển khai:** nhận diện nhãn bộ môn từ tên gốc ARK/ARCH, STRUC/STR, MEP/HVAC/ELE; tên không chắc chắn giữ OTHER. IFC dùng geometry iterator hybrid để tái sử dụng biểu diễn lặp; fallback OpenCascade riêng cho đối tượng chưa phát ra, đọc buffer và tính bounds theo lô. Preview giữ độ chia lưới mặc định 1 mm; kiểm tra va chạm dùng IFC gốc với cấu hình 0,5 mm hiện có. Chọn đúng Body, gộp nhiều Body cùng hệ tọa độ dưới một GUID; không tự ghép các Body khác hệ quy chiếu. Lỗ mở của cấu kiện và cấu kiện cha dùng cùng quy tắc ở nhập/va chạm, vẫn kiểm tra hình học để báo phần khoét rỗng/hỏng; không vẽ lỗ mở thành khối đặc. Đếm riêng cấu kiện vật lý, phần khoét và đối tượng cha.



**Bằng chứng đọc thực tế:** lượt UI cuối trên giao diện đã build mở đủ 4 IFC, một DWG và một DXF của bộ 35, không còn dropdown bộ môn; xem 4/4 mô hình, tải JSON IFC đầy đủ và kiểm tra bố cục desktop/mobile. Thời gian: ARK 76,5 MiB — 36,0 giây/1.359 cấu kiện; ELE 1,3 MiB — 3,9 giây/687 cấu kiện; HVAC 91,5 MiB — 78,5 giây/7.211 cấu kiện; STRUC 8,5 MiB — 77,2 giây/621 cấu kiện. STRUC có 16.200 phần khoét, 568 đối tượng cha và **8 đối tượng thiếu biểu diễn ngay trong IFC nguồn**, giữ kết quả `partial`. DWG/DXF thử nghiệm đọc được, không suy rộng thành đã kiểm toàn bộ 201 bản vẽ CAD. Benchmark riêng ARK: đường cũ chưa xong ở mốc dừng thử 300 giây/đỉnh RSS khoảng 3.096 MiB; iterator hybrid khoảng 38 giây/1.701 MiB, sau đó fallback bổ sung một cửa chưa được iterator phát ra.



**RAM và cách chạy:** các lượt dev dưới áp lực RAM từng bị chặn ARK/HVAC; có lúc toàn máy chỉ còn khoảng 1,15 GiB trống. Không tắt bộ bảo vệ RAM hoặc đóng ứng dụng của người dùng. Thêm `npm start`: build frontend rồi chạy giao diện đã build cùng backend local qua launcher dùng chung, giữ proxy xác thực trên 127.0.0.1:1420. Bản này đọc đủ cả 4 IFC trong lượt cuối; launcher riêng đã qua kiểm tra HTML build/proxy API và dọn sau khi dừng. `npm run dev` tiếp tục phục vụ sửa code/cập nhật trực tiếp. Nên dành khoảng 4–5 GiB RAM trống; 2 GiB/tệp là giới hạn nhận đầu vào, chưa phải cam kết xử lý mọi mô hình trên laptop.



**Hồi quy và giới hạn:** 144 backend tests đạt, 2 skip; frontend build đạt. UI năng lực qua 13 tệp/6 IFC/2.204 cấu kiện/1.100 giao hình học trên fixture tổng hợp, xuất đủ JSON và mở lại dự án; không còn chọn bộ môn, hàng đợi 200 tệp và desktop/mobile đạt. Test database/thư mục/tiến trình được dọn, cổng 1420 đã tắt sau smoke test. Chưa chạy va chạm toàn bộ công trình thật hoặc đánh giá độ chính xác kỹ thuật; chưa benchmark IFC công trình 1–2 GiB hoặc chạy lại R2 thật. Bộ cài Windows 0.12.0 chưa build lại; dùng `npm start` để áp dụng mã hiện tại.



**Minh chứng lưu local:** `.local/ifc-fix-20261107/verification.json` tổng hợp; `real-ui-result.json` ghi lượt thành công cuối; `real-ui-failure.json` ghi lượt dev thiếu RAM; `launcher-result.json` kiểm chứng launcher; `real-opening-consistency.json` đối chiếu lỗ mở bốn IFC; `inputs-preserved.json` xác nhận đủ 403 tệp và SHA-256 không đổi. Ảnh desktop/mobile và log regression được lưu cùng thư mục. Đây là bằng chứng kỹ thuật, chưa phải nghiệm thu của chuyên gia.



## Mở rộng bộ hồ sơ và kết quả · 07/11/2026



**Yêu cầu:** nhận IFC lớn, hơn 10 tệp đầu vào và tăng số kết quả được xuất. Dùng lại pipeline local, xử lý tuần tự và kiểm soát RAM; giữ hồ sơ gốc, tài khoản, cấu hình và hạn mức R2 hiện tại.



**Thiết kế triển khai:** hàng đợi/mở hồ sơ 200 tệp; IFC 2 GiB theo kích thước người dùng dự kiến, DWG/DXF 256 MiB, PDF 100 MiB. Một lượt so tối đa 50 IFC, 100.000 cấu kiện, 50.000 bằng chứng; thời gian xử lý tối đa 30 phút. PDF đọc tối đa 500 trang. Frontend đọc giới hạn từ backend, tải 3D lần lượt và phân trang kết quả. Báo cáo IFC chi tiết lưu riêng để tải đầy đủ cấu kiện/chẩn đoán, trong khi màn hình và danh sách dự án dùng bản tóm tắt. R2 nhận tệp đến 2 GiB, giữ tổng ngân sách 8 GB; giới hạn dung lượng không bảo đảm laptop dựng được mọi mô hình ở mức đó.



- [x] Backend: tập trung giới hạn, worker/hình học/R2 và báo cáo đầy đủ; kiểm tra bộ nhớ, dung lượng đĩa, phạm vi bị giới hạn. Đếm tham chiếu chung bằng số lượng theo GUID/loại thay cho tạo từng cặp trong RAM; dừng khi vượt mức kết quả và chia lô gọi kernel.

- [x] Frontend: đồng bộ dung lượng/số tệp/thời gian chờ; bỏ nút thắt 10 hồ sơ/5 IFC, tải GLB/ánh xạ tuần tự theo mô hình trong ngân sách dữ liệu chung, phân trang kết quả và từng nhóm bằng chứng. Tìm cấu kiện theo tên/GUID, bản xuất IFC đầy đủ và hàng đợi cuộn riêng.

- [x] Kiểm chứng: API/báo cáo hơn 5 MiB và 1.000 kết quả; 13 tệp, 6 IFC, 2.204 cấu kiện, 1.100 giao hình học bằng kernel thật trên fixture sinh riêng. Đạt phân trang nhóm 1.100 bằng chứng và giảm số trang khi lọc; xuất đủ kết quả/chi tiết, mở lại sau đăng nhập, hàng đợi 200, chặn IFC quá 2 GiB ở bước kiểm tra chọn tệp. Build frontend đạt; kiểm thử localhost tự dọn database và tệp thử.



**Giới hạn bằng chứng:** bộ thử năng lực là hình học tổng hợp, không phải dữ liệu nghiên cứu đã gán nhãn. Đã truyền/đọc thực tế một IFC khoảng 101 MiB với hình học đơn giản để kiểm tra đường tải lớn hơn mức cũ; chưa benchmark một công trình IFC thực tế 1–2 GiB hoặc đồng bộ tệp 2 GiB lên R2. Không bảo đảm hiệu năng ở mọi ngưỡng tối đa cùng lúc. Bộ cài Windows 0.12.0 trước đó chưa được đóng gói lại cho thay đổi này; chạy source bằng `npm run dev` sau khi khởi động lại backend. Cấu hình, tài khoản và dữ liệu làm việc không được dùng làm nơi kiểm thử.



**Cập nhật dọn dữ liệu 06/11/2026:** theo yêu cầu người dùng, đã xóa dữ liệu dự án/kết quả test, cache/artifact, database kiểm thử local và bản sao R2. Giữ nguyên 2 tài khoản làm việc, hồ sơ nguồn `data/inputs`, trọng số Qwen/adapter, cấu hình kết nối và bộ cài. Các mốc kiểm chứng dưới đây ghi kết quả đã đạt trước khi reset; đường dẫn artifact cũ không còn được giữ. App dùng lại tài khoản cũ và tạo dự án mới khi bắt đầu hồ sơ tiếp theo.



## Mốc DWG và quy trình dự án thực tế 0.12.0 · 06/11/2026



**Mục tiêu:** nạp DWG trực tiếp, chuyển bằng bộ máy CAD thật rồi xem/định vị như DXF; bỏ chế độ làm việc không lưu dự án và các nút tạo dữ liệu tổng hợp khỏi màn hình sử dụng. Kiểm chứng bằng bộ Nha02 do người dùng cung cấp, giữ nguyên nguồn.



**Phạm vi:** ODA File Converter chính thức chạy local, kiểm tra executable/nhà phát hành, tự nhận diện bộ chuyển đã cài trên máy. Mỗi tác vụ dùng thư mục riêng, lệnh có tham số cố định, không shell, giới hạn thời gian/dung lượng; DWG gốc và DXF chuyển đổi có SHA256 và được lưu theo dự án. DWG đã chuyển dùng chung viewer/căn khớp DWG/DXF; vẫn cần IFC để kết luận va chạm 3D. Bộ chuyển là ứng dụng cài riêng theo điều khoản của ODA, không đóng gói lại vào NSIS của BIM Insight.



**Dự án:** yêu cầu project/nguồn logic/revision cho nhập và chạy; tự mở dự án gần nhất phù hợp quyền hoặc yêu cầu tạo/chọn dự án. Gỡ lựa chọn và nút quay về phiên tạm, gỡ nút tạo 6/60 ca mẫu khỏi giao diện và API sử dụng; bộ fixture phục vụ kiểm thử tách riêng. Giữ dữ liệu lịch sử, quyền và các cảnh báo giới hạn hình học có thật. Lưu/cache/backup R2 gồm DWG gốc, DXF chuyển đổi, preview và kết quả để mở lại được sau khi đóng app.



- [x] Backup source và SHA256 Nha02; RED cho project bắt buộc, DWG conversion/provenance, asset/backup và viewer DWG/DXF.

- [x] Tải/kiểm chữ ký ODA 27.10.0, cài riêng trên laptop; backend chuyển thật, tự nhận diện và kiểm soát đầu vào; cập nhật asset/R2 và liên kết bản vẽ.

- [x] Thay luồng phiên tạm/bộ mẫu bằng dự án được lưu, cập nhật callers/fixtures và kiểm tra quyền/revision/lỗi bộ chuyển. Sửa mở sai dự án từ thẻ Tổng quan và tách preference hồ sơ được chia sẻ.

- [x] Test hồi quy local riêng; test thật 2 DWG + 3 IFC + 1 PDF Nha02 trên app với MongoDB Atlas và R2 đã cấu hình. Mở lại lịch sử, tải DXF sau chuyển và khôi phục DXF thiếu cache từ R2 thành công; giữ nguyên SHA256 cả 161 tệp nguồn.

- [x] Review độc lập, build Windows 0.12.0, native và bằng chứng; cập nhật README, dọn đúng DB test local. Không tạo thêm database test trên Atlas.



**Kết quả thực tế:** dự án **Nha02 · Phối hợp hồ sơ**, revision **DWG-20261106** trong database `bim_insight`, 6 hồ sơ đã lưu. ODA chuyển hai mặt bằng tầng 1–2 với đầy đủ preview/layer; đối chiếu mỗi mặt bằng khớp 10/10 trục IFC, sai lệch trong ngưỡng 1 mm. Đây là preview đối chiếu trục, chưa tự xác nhận/phê duyệt liên kết. R2 xác minh 23/23 tệp, gồm DWG gốc, DXF dẫn xuất và kết quả. Kiểm tra IFC xét 489 cấu kiện; kết quả `partial` vì có 5 cấu kiện thiếu hình học, 9 mesh chưa kín, 316 cặp tham chiếu chưa xác minh và chạm giới hạn 1.000 bằng chứng. Không có tuyến ống/ống gió trong bộ này; các kết quả cần rà soát, chưa được chấp thuận kỹ thuật.



**Kiểm chứng:** 216 backend tests đạt, 1 desktop-server test tùy chọn không bật trong lượt pytest. Các luồng UI nhập/đọc/căn khớp/va chạm/dự án, lỗi kết nối, chọn đúng thẻ dự án và Qwen UI đã chạy; Qwen UI dùng mock riêng, không thay thế kiểm thử model thật. WebView2 dùng binary 0.12.0 đã build: chuyển DWG Nha02, upload, dọn tiến trình khi đóng và khôi phục dự án/lượt chạy/nhận xét sau khởi động lại đều đạt; native dùng localhost riêng và tự dọn. Bộ cài NSIS đã tạo, chưa chạy wizard cài trên máy khác. Bằng chứng: `data/artifacts/dwg-0120/`, `data/artifacts/inspection/native-1793965093357/`, `data/artifacts/projects/native-1793965163970/`.



## Mốc cấp tài khoản và khôi phục mật khẩu 0.11.0 · 06/11/2026



**Yêu cầu đã xác định:** menu hiện đủ chức năng mà không phải cuộn ở kích thước app hỗ trợ; Admin cấp từng tài khoản/hàng loạt Excel giảng viên và sinh viên, xuất thông tin gốc cùng mật khẩu tạm, bắt buộc đổi mật khẩu trước khi dùng chức năng khác; đăng nhập bằng mã hoặc email đã xác nhận. Người dùng chọn Gmail cá nhân để gửi mã khôi phục, tự nhập Mật khẩu ứng dụng trên máy.



**Thiết kế triển khai:** thu gọn khoảng cách/sidebar và ẩn phần trang trí theo chiều cao, giữ mục tài khoản cá nhân và bàn phím. Excel `.xlsx` có cột Họ và tên, Mã giảng viên/Mã sinh viên, email; xem trước lỗi, giữ mã có số 0 đầu và cột phụ, tối đa 200 dòng/2 MiB. Mật khẩu tạm sinh riêng, hash trong tài khoản; lô cấp có khóa yêu cầu để tránh tạo lại khi retry, dữ liệu tải lại được mã hóa Windows và hết hạn sau 24 giờ. Cấm tạo Admin qua chức năng cấp tài khoản. Khóa trùng mã/email bằng unique index; giữ nguyên user cũ, dự án và dữ liệu nguồn.



**Danh tính và email:** tách email đăng nhập/khôi phục đã xác nhận khỏi email liên hệ trong profile. Email do Admin cấp được tin cậy; tài khoản tự đăng ký có thể xác nhận email bằng mã gửi Gmail. SMTP Gmail SSL 465, cấu hình lưu DPAPI, không gửi key vào chat/log/Git. Mã xác nhận/khôi phục 6 số, dùng một lần, hết hạn 10 phút, giới hạn lần thử và gửi lại, không tiết lộ tài khoản có tồn tại. Đổi/reset mật khẩu thu hồi phiên cũ. Middleware chặn chức năng khác khi tài khoản còn bắt buộc đổi pass. Trạng thái gửi thật chỉ được xác nhận khi cấu hình Gmail được nhập và thử thành công.



- [x] RED xác nhận thiếu API, menu bị cuộn, lỗi bảo toàn ô/mật khẩu tạm/giới hạn upload trước khi sửa; dùng openpyxl và defusedxml, template đặt định dạng Text cho mã.

- [x] Backend triển khai cấp lẻ/Excel, export mã hóa, retry/resume đúng lô, unique mã/email, forced password, OTP một lần/10 phút/5 lần thử và Gmail settings. 203 test toàn bộ backend đạt; thêm một test file Excel >64 KiB/bulk JSON và chặn file quá lớn đạt. Hai lỗi kiểm thử lifecycle cũ được xử lý: chờ tiến trình con dừng hẳn và bỏ giả định script đã khởi động trong 400 ms.

- [x] UI menu đủ mục ở 1440×600/720/900, 844×390, 812×375; cấp và xem trước Excel, tải file, cấu hình Gmail, đổi pass bắt buộc, quên pass và xác nhận email đã qua Playwright. Hồi quy nhà 3D, workspace, hồ sơ/session, dự án/pilot và chia sẻ đều đạt.

- [x] Review độc lập không còn lỗi quan trọng; build NSIS 0.11.0 đạt. Native WebView2 xác nhận nhập IFC/PDF/DXF, giữ hồ sơ qua restart, cấp lẻ/Excel và tải mật khẩu tạm, đăng nhập sinh viên bằng mã/email, đổi mật khẩu lần đầu, menu 375×600. Dọn đúng các DB test localhost; 3 IFC Nha02 giữ nguyên SHA256. Không đụng Atlas làm việc.



**Bằng chứng 0.11.0:** [kết quả tổng hợp](../data/artifacts/accounts-0110/result.json), [backend](../data/artifacts/accounts-0110/backend-all-final.log), [file/lô Excel lớn](../data/artifacts/accounts-0110/bulk-limit-green.log), [giao diện tài khoản](../data/artifacts/accounts-0110/account-provisioning-final.log), [native](../data/artifacts/accounts-0110/native-projects.log). Bộ cài `src-tauri/target/release/bundle/nsis/bim_insight_0.11.0_x64-setup.exe`, 72.262.534 byte, SHA256 `f6e7997356320f29c879c3d14d4361f81b794eedc5af9445ae76bc65f61cc890`. Đã chạy exe đóng gói; chưa cài mới bằng NSIS, chưa mở file bằng Excel Desktop và chưa gửi Gmail thật. Mail test dùng SMTP giả lập; Gmail thật cần người dùng nhập cấu hình trong app. Cấu hình thuộc máy/Windows user hiện tại, chưa có dịch vụ mail tập trung.



**Giới hạn chủ động:** không thêm khóa học, SSO hoặc đổi kiến trúc triển khai. Không gửi mail thật khi chưa có cấu hình/địa chỉ do người dùng cung cấp; kiểm thử bằng SMTP giả lập trong localhost, không đụng Atlas/R2 làm việc. Giữ một file kế hoạch này, làm tại workspace hiện tại và không commit/push.



## Mốc thao tác mô hình và hồ sơ cá nhân 0.10.0 · 06/11/2026



**Yêu cầu:** bỏ thanh 5 nút nổi trên mọi nhà 3D minh họa; kéo để xoay/cuộn hoặc chụm để zoom; sau 5 giây không thao tác thì tự quay lại. Thêm chỉnh sửa hồ sơ cá nhân có lưu dữ liệu thật.



**Phạm vi:** `HouseModel.tsx` và `residence-stage.ts` xử lý bắt đầu/kết thúc tương tác, timer 5 giây, bàn phím, giảm chuyển động và cleanup; xóa CSS thanh nổi khỏi các trang. Các điều khiển chuyên biệt trong cửa sổ đầy đủ vẫn phục vụ góc nhìn/tách mái/khung dây. IFC dự án giữ nguyên. Profile gồm tên hiển thị, email liên hệ, điện thoại, đơn vị, chức vụ, giới thiệu; username/vai trò là thông tin tài khoản. Avatar hiển thị chữ viết tắt, không bổ sung upload ảnh trong mốc này.



**Backend và UI:** thêm GET/POST `/api/auth/profile` chỉ cho chính tài khoản đang đăng nhập; whitelist/validation, CAS revision và audit không ghi nội dung liên hệ. Profile không thay mật khẩu/role hoặc lộ thông tin liên hệ qua danh sách thành viên. `AccountProfile` có form lưu/hủy thay đổi, báo lỗi, chống phản hồi đến muộn sau đăng xuất; cập nhật tên trên header/sidebar và phần nhập nhận xét. Không đổi tài khoản `admin/1` đã tạo theo yêu cầu.



- [x] Test RED xác nhận API chưa có và toolbar còn hiển thị; triển khai API/form hồ sơ thật. 17 test access và toàn bộ 187 test backend đạt, gồm quyền riêng tư, validation và CAS revision.

- [x] Bỏ toolbar trên mọi nhà minh họa; trình duyệt xác nhận wheel/drag/chụm hai ngón mô phỏng, tự quay sau 5 giây, giữ chuột kết hợp bàn phím, Space, giảm chuyển động và nhập form. Bộ 14 nhà/8 kích thước, WebGL fallback, hồ sơ lưu lại, lỗi đồng thời, đổi mật khẩu và phản hồi đến muộn đều đạt.

- [x] Hồi quy workspace/drawing/notebook, dự án/pilot/lịch sử, chia sẻ/thu hồi quyền và phiên mật khẩu đạt. Build NSIS 0.10.0 và hai kịch bản native Windows đạt, gồm nhập IFC/PDF/DXF, lưu hồ sơ qua khởi động lại, mô hình đầy đủ tự quay sau 5 giây. Database thử local đã dọn; 3 IFC Nha02 giữ nguyên SHA256.



**Bằng chứng 0.10.0:** [kết quả tổng hợp](../data/artifacts/profile-0100/result.json), [187 test backend](../data/artifacts/profile-0100/backend-all.log), [gesture/profile](../data/artifacts/profile-0100/profile-gestures-final.log), [native nhập hồ sơ](../data/artifacts/profile-0100/native-upload.log), [native hồ sơ/khởi động lại](../data/artifacts/profile-0100/native-projects.log). Bộ cài: `src-tauri/target/release/bundle/nsis/bim_insight_0.10.0_x64-setup.exe` (71.711.289 byte), SHA256 `eade106be2040739a74f4e57613b5fa4eb0ce0ddde027a57a6f7b91e6a9dbfdf`. Đã chạy exe đóng gói trong WebView2; chưa thực hiện cài mới bằng bộ cài hoặc thử cảm ứng trên thiết bị thật. R2/Qwen không đổi và không chạy tích hợp live trong mốc này.



## Mốc giao diện kiến trúc 0.9.0 · 06/11/2026



**Yêu cầu:** đăng ký/đăng nhập có animation và nhà ở 3D; mỗi giao diện minh họa bằng một nhà ở nổi tiếng khác nhau. Giữ phong cách retro và luồng tài khoản/phân quyền đã triển khai.



**Thiết kế:** bộ sưu tập 14 nhà ở có nguồn tham khảo; dựng hình khối bằng Three.js hiện có, kèm cảnh quan, kính, bóng đổ và poster render local. Login dùng Fallingwater, đăng ký Villa Savoye, khởi tạo Admin Farnsworth House; dashboard 4 vai trò và 7 trang chức năng dùng 11 nhà còn lại. Đây là mô hình nghệ thuật giản lược, không phải mô hình khảo sát hay hồ sơ BIM gốc. Bản vẽ minh họa 2D được ghi rõ độc lập với bộ nhà; IFC người dùng nhập tiếp tục được giữ nguyên để tính xung đột.



**Chuyển động và hiệu năng:** xoay chậm có nút dừng, thao tác kéo/zoom và nút bàn phím; dừng khi đang nhập form, ra khỏi viewport hoặc tab bị ẩn. Tôn trọng giảm chuyển động; giới hạn pixel ratio, tải 3D khi cần và dọn WebGL khi đổi trang/đăng xuất. Thư viện dùng poster để tránh mở nhiều WebGL context.



- [x] Catalog 14 nhà, 14 hình khối khác nhau và 14 vị trí giao diện riêng; renderer chung, 14 poster WebP tổng 478.880 byte. Ảnh do chính renderer tạo, không tải ảnh/mesh của bên thứ ba.

- [x] Auth có chuyển trạng thái, nhà 3D tương tác và dừng khi nhập liệu; dashboard 4 vai trò và các trang dùng nhà riêng. Thay mọi tham chiếu mô hình minh họa cũ; bản vẽ mẫu ghi rõ độc lập với bộ nhà.

- [x] Test geometry đạt; trình duyệt xác nhận animation thật/pause, phím, giảm chuyển động, tín hiệu tab ẩn, tách mái, chọn cấu kiện, WebGL mất context chuyển poster và 8 kích thước 375–900 px. Các kịch bản 4 vai trò, workspace/drawing/notebook, dự án/pilot/lịch sử, chia sẻ và phản hồi mật khẩu đến muộn đều đạt. TypeScript/Vite và build NSIS 0.9.0 đạt; hai kịch bản WebView2/native đạt, gồm đủ 14 poster, nhập IFC/PDF/DXF và mở lại lịch sử/nhận xét.



**Bằng chứng 0.9.0:** [kết quả tổng hợp](../data/artifacts/residences-090/result.json), [UI/animation](../data/artifacts/residences-090/residences-ui-final.log), [4 vai trò](../data/artifacts/residences-090/accounts-ui.log), [native nhập hồ sơ](../data/artifacts/residences-090/native-upload.log), [native dự án/bộ nhà](../data/artifacts/residences-090/native-projects.log). Bản cài ở `src-tauri/target/release/bundle/nsis/bim_insight_0.9.0_x64-setup.exe`. Hướng dẫn sử dụng và nguồn kiến trúc ở README mục 9.



**Phạm vi kiểm chứng:** dùng MongoDB local riêng, dọn database test sau khi xong; không tạo tài khoản trên Atlas, không gọi R2/Qwen thật và không thay IFC Nha02. Không chạy lại toàn bộ 184 test backend của 0.8.0 trong lượt giao diện này; backend chỉ đổi metadata phiên bản. Native test chạy EXE đóng gói, chưa nghiệm thu trình cài trên máy khác. Đã sửa chọn nhầm đối tượng có chung nhãn, mái tách bị cắt khỏi khung và toolbar bị cắt ở breakpoint sidebar; test lại tương tác và các độ rộng liên quan. Windows ANGLE có cảnh báo độ chính xác shader; các lượt UI/native hoàn tất không có lỗi JavaScript/console error.



## Mốc phân quyền và giao diện 0.8.0 · 05–06/11/2026



Theo yêu cầu mới, triển khai trực tiếp trong workspace hiện tại: tài khoản **Admin/Teacher/Student/User**, đăng nhập thật, quyền theo chủ sở hữu và chia sẻ dự án, giao diện theo vai trò; không xây khóa học/lớp học/rubric hoặc tính năng chấm điểm trong mốc này. Giữ bộ xử lý IFC/DXF/PDF, R2, Qwen và dữ liệu Nha02. Backup source trước sửa ở `data/artifacts/rbac-080/source-before.zip`.



**Kiến trúc:** MongoDB hiện có lưu tài khoản, hash mật khẩu, session có hạn, quyền dự án và nhật ký; token kết nối local vẫn bảo vệ kênh UI/backend. Người dùng tự tạo Admin đầu tiên trên màn hình khởi tạo, không đặt mật khẩu mặc định. Tài khoản đăng ký thường luôn là User, Admin cấp vai trò. Mỗi vai trò có dự án riêng; chủ dự án chia sẻ quyền xem/rà soát, giảng viên chỉ rà soát hồ sơ được cấp. Admin không mặc nhiên đọc dự án riêng của tài khoản khác. Hồ sơ cũ chưa có owner được nhận vào tài khoản Admin đầu tiên khi khởi tạo; không sửa tệp nguồn hoặc thay nhãn chuyên ngành.



**Phạm vi tin cậy:** đây là phân quyền do backend Windows hiện tại thực thi, cần kết nối MongoDB để xác thực tài khoản. Phiên bản triển khai cho nhiều máy không tin cậy cần API trung tâm giữ credential Atlas/R2; role trên giao diện không bảo vệ được database nếu người dùng có quyền kiểm soát máy/backend và credential. Không phân phối credential hoặc công bố dịch vụ trong mốc này.



- [x] **A — Kiểm thử trước:** thêm test đăng nhập, bootstrap, đổi vai trò, chống tự nâng quyền, quyền sở hữu/chia sẻ trên mọi report/asset/link/run, hết hạn/đăng xuất/khóa tài khoản và giữ Admin cuối cùng. Đã ghi nhận RED trước sửa backend, gồm ca nhận hồ sơ cũ bị gián đoạn, đọc tham chiếu AI trước ACL và vai trò thay đổi đồng thời.

- [x] **B — Backend:** thêm `backend/app/access.py`, nối `main.py`, `projects.py`, `inspections.py`; lookup kiểm tra quyền trước khi đọc/tải R2 hoặc chạy worker. Nhận xét gắn danh tính server; người chỉ xem không có quyền sửa/chạy job. Test helper đăng nhập bằng tài khoản test thật trong database local tách biệt; không có bypass auth cho production.

- [x] **C — Frontend:** màn hình khởi tạo/đăng nhập/đăng ký/tài khoản/Admin; shell workspace BIM, dashboard theo vai trò và quản lý chia sẻ. Session trong bộ nhớ, preference/sổ tay tách theo tài khoản/hệ thống; dọn UI khi đăng xuất/đổi người dùng. Dùng ui-ux-pro-max, giữ tông giấy/đất nung/xanh; có layout 375 px, menu và focus bàn phím. Sinh viên/Người dùng cùng quyền với dự án riêng; chưa có LMS/rubric.

- [x] **D — Kiểm chứng:** **184/184 test backend đạt**, gồm 14 test tài khoản/quyền; TypeScript/Vite build đạt. Đã chạy 10 kịch bản trình duyệt: 4 vai trò, dashboard, notebook, nhập IFC/PDF/DXF, phối hợp 2D/3D, clash, lịch sử/nhãn, chia sẻ/rà soát/chỉ xem/thu hồi, phản hồi mật khẩu đến muộn sau đăng xuất, mất kết nối dự án và UI AI giả lập. Có kiểm tra desktop/375 px và các API trái quyền. Database test local được dọn; không tạo test database Atlas/R2.

- [x] **E — Bàn giao:** README mục 8 có hướng dẫn khởi tạo Admin, phân quyền, chia sẻ và chạy/test. Bộ cài **0.8.0 x64 NSIS** đã build; hai kịch bản WebView2/native đạt với backend đóng gói và MongoDB local: nhập hồ sơ/đóng app dọn process; pilot 60 ca/lịch sử/nhận xét/khôi phục sau đóng–mở. Chưa chạy trình cài để nghiệm thu cài mới trên máy khác. Không commit/push/publish, không tạo Admin trên database thật.



**Bằng chứng 06/11/2026:** [kết quả tổng hợp](../data/artifacts/rbac-080/result.json), [log backend](../data/artifacts/rbac-080/backend-080.log), [4 vai trò](../data/artifacts/rbac-080/accounts-ui-final.log), [chia sẻ](../data/artifacts/rbac-080/sharing-ui.log), [native nhập tệp](../data/artifacts/rbac-080/native-upload.log), [native mở lại dự án](../data/artifacts/rbac-080/native-projects.log). Ba IFC Nha02 giữ nguyên SHA-256. Đã rà soát độc lập và sửa các ca nhận hồ sơ cũ gián đoạn, đọc tham chiếu AI trước ACL, phản hồi đổi mật khẩu sau đăng xuất và thay đổi vai trò đồng thời.



**Giới hạn mốc này:** chưa chạy lại Atlas/R2/Qwen thật trong lượt phân quyền; AI UI dùng provider giả lập, test native dùng localhost và không nạp cấu hình dịch vụ thật. Chưa bổ sung chấm điểm/rubric, train mới hoặc API trung tâm cho nhiều máy. Kiểm thử kỹ thuật không phải nghiệm thu chuyên gia hay xác nhận độ chính xác trên công trình thật. Tài khoản làm việc đầu tiên do người dùng tự tạo theo [README mục 8](../README.md#8-chạy-bản-phân-quyền-080).





**Khung kế hoạch gốc:** 01/11/2026. **Phạm vi cập nhật:** 11/11/2026. **Tài liệu kế hoạch duy nhất của dự án.**



**Phạm vi đã chốt:** nghiên cứu/demo phối hợp **02 IFC: một ARCH + một STR**, cùng công trình/phương án/giai đoạn và hệ tọa độ; DWG/DXF/PDF là tài liệu bổ sung khi có. Tập trung giao hình học, ý đồ thiết kế, tham chiếu chung và minh chứng chấm bài; khoảng hở chỉ khi có Rule đã duyệt. **MEP phát triển sau**, không bắt buộc cho nghiệm thu 12 tuần. Tăng từ công trình nhỏ tới lớn dần; MongoDB Atlas lưu metadata, Cloudflare R2 lưu tệp; IFC/Qwen3-4B chạy trên laptop; cuối kỳ có app Windows trong phạm vi đã kiểm chứng.



**Lịch tham chiếu:** 30/10/2026–21/01/2027, đủ 12 tuần liên tục. Nếu đổi ngày khởi động thực tế thì dịch lịch tương ứng. Phê duyệt kế hoạch không đồng nghĩa đã đạt độ chính xác, đã train thành công hoặc đã deploy.



**Hiện trạng 30/10/2026:** đã triển khai nền tảng tuần 1: backend local, lưu/đọc dự án trên MongoDB thật, đọc IFC và pilot AI. Bản **0.2.0** có trang tải/kiểm tra IFC/PDF ngay trong app, bộ xử lý Python/IFC/PDF được đóng gói vào NSIS; đã chạy bản Windows từ thư mục làm việc tách khỏi source khi dev server tắt. Qwen3-4B đã chạy inference 10 ca và hai pilot 20 optimizer steps; adapter thay đổi và lưu/nạp lại được. Chưa có clash engine, tích hợp R2, dữ liệu công trình thật hoặc runtime AI tích hợp vào app. Chưa nghiệm thu cài đặt mới/triển khai đầy đủ. Tiến độ và bằng chứng ghi ở phần 11–12.



## 1. Mục tiêu, đầu vào và sản phẩm cuối kỳ



Nhánh đào tạo: giảng viên giao bài/rubric ARCH–STR → sinh viên nhập một IFC ARCH + một IFC STR cùng công trình và DWG/DXF/PDF khi có → kiểm tra khả năng đọc/chuẩn hóa/căn khớp → chạy giao hình học liên nguồn → xem bằng chứng → nhận đề xuất Qwen → giảng viên rà soát/chấm/công bố → xem phản hồi/điểm và xuất báo cáo. Người dùng thông thường giữ các công cụ hiện có. Phạm vi nghiên cứu, phần chưa có và phương pháp kiểm chứng hiện hành được định nghĩa tại A1–A16; không cần MEP để thực hiện luồng này.



| Đầu vào | Xử lý trong 12 tuần |

|---|---|

| DWG/DXF bổ sung | Xem, đối chiếu và truy vết khi có; đọc layer/block, chữ/kích thước/thực thể được hỗ trợ. DWG chuyển sang DXF trên bản sao, giữ hash nguồn–dẫn xuất; không bắt buộc cho chạy ARCH–STR |

| 02 IFC Kiến trúc và Kết cấu | Một ARCH + một STR là nguồn hình học chính: GUID, loại cấu kiện, tầng, thuộc tính, đơn vị/placement và hình học; xác minh cùng công trình/phương án/tọa độ; MEP thuộc nhánh phát triển sau |

| Revit/RVT | Lưu nguồn nếu cần; dùng IFC được xuất từ phần mềm người dùng hiện có để phối hợp |

| PDF vector | Tài liệu bổ sung: xem, trích xuất phần được hỗ trợ và liên kết tới tầng/cấu kiện/vị trí đã xác nhận |

| PDF scan/ảnh phối cảnh | Tham khảo, liên kết hồ sơ; ảnh không đủ hình học để kết luận clash 3D chính xác |

| GLB | Mô hình hiển thị tạo từ IFC, giữ bảng ánh xạ mesh–GUID; dữ liệu kiểm tra vẫn truy vết về nguồn |



MVP ưu tiên **AS01 cửa/cửa sổ–dầm/cột; AS02 thang/chiếu nghỉ–dầm/sàn; AS03 tường–dầm/cột; AS04 tham chiếu chung**. Chỉ kết luận trong hình học và ý đồ có đủ căn cứ; không coi mọi tiếp giáp tường–cột/dầm là lỗi. Khoảng hở có Rule được đánh giá riêng; chưa suy từ phép giao mesh thành kiểm tra lệch trục/cao độ, thiếu lỗ mở hoặc tĩnh không. Không đưa các cặp MEP vào phạm vi benchmark này.



Ba kết quả bắt buộc: **có bằng chứng giao cần rà soát**, **không phát hiện trong phạm vi đã kiểm tra**, **chưa đủ dữ liệu/chưa xử lý xong**. Quyết định giao đó có cần sửa và điểm bài làm được rà soát riêng. Không gọi job lỗi/hủy hoặc vùng bị bỏ qua là “không xung đột”.



**Bàn giao bắt buộc cuối tuần 12:** bộ cài Windows x64 `.exe`, app đã chạy từ bản cài, backend local và runtime có cách thiết lập tái lập, báo cáo nghiên cứu, dữ liệu/nhãn được phép chia sẻ, kết quả đánh giá, cấu hình/adapter nếu train đạt, hướng dẫn cài/nâng cấp/backup/khôi phục nằm trong phần deploy của tài liệu này. Source được giữ để tái lập; source + `npm run dev` không thay thế nghiệm thu deploy.



Tự tái dựng mọi bản vẽ 2D thành 3D, tự sửa RVT/DWG, BCF đầy đủ, SaaS nhiều người dùng và app macOS/mobile nằm ngoài đường găng 12 tuần.



**Yêu cầu đối với 3D:** phải có hình học và các cấu kiện có thể nhận diện, đơn vị và cao độ; ảnh phối cảnh/video không đáp ứng đầu vào này. RVT dùng bản IFC xuất từ Revit. GLB tạo từ IFC phục vụ hiển thị, giữ mapping về GUID nguồn. Chưa mặc định mọi GLB/OBJ/FBX hoặc DWG có nét 3D đều đủ dữ liệu để kiểm tra như mô hình BIM. Qwen3-4B giải thích và đề xuất từ kết quả hình học có bằng chứng; hình học quyết định có va chạm hay không trong phạm vi đã chạy.



## 2. Kiến trúc và giới hạn laptop



```mermaid

flowchart LR

    A[App Windows Tauri + React] --> B[FastAPI local]

    B --> C[MongoDB Atlas: metadata va tai khoan]

    B <--> D[Cloudflare R2 Standard private]

    B <--> E[Cache local theo hash]

    E --> F[IfcOpenShell: hình học và clash]

    E --> G[Qwen3-4B local + tài liệu]

    F --> B

    G --> B

```



| Thành phần | Quyết định triển khai |

|---|---|

| UI | Tận dụng giao diện retro hiện có; thêm không gian dự án, viewer IFC thật, bảng lỗi, kiểm tra dữ liệu và trạng thái AI |

| Backend | Python/FastAPI trên `127.0.0.1`; một worker nặng ban đầu; tiến độ/hủy/tiếp tục có lưu trạng thái |

| Database | MongoDB Atlas + PyMongo theo cấu hình làm việc; localhost riêng cho test. Document riêng cho tài khoản/lớp/bài nộp, nguồn, issue, review và tệp; index/phân trang/quyền qua API |

| Tệp | R2 Standard private: DWG/DXF/IFC/PDF/GLB, artifact AI và bộ cài đã chọn; cache local trước khi xử lý |

| Hình học | IfcOpenShell; lọc ứng viên theo bounds rồi kiểm tra chi tiết; không dùng AABB làm kết luận clash |

| AI | Qwen3-4B local, truy xuất tài liệu có phiên bản; LoRA/QLoRA sau cổng khả thi tuần 1 |

| Deploy | Windows x64, Tauri NSIS `.exe`; backend Python được đóng gói, có kiểm tra MongoDB/runtime và tải model khi cấu hình lần đầu |



Cấu hình đọc trực tiếp ngày 29/10/2026: **MSI GF63 Thin 11UC, i7-11800H 8 nhân/16 luồng, RAM 16 GB, RTX 3050 Laptop 4 GB VRAM**. Ổ D khi đó trống khoảng 48,5 GiB; phải đo lại trước tải/cài. Đây là thông tin máy, chưa phải benchmark.



Giữ tài nguyên cho Windows/giao diện; chạy IFC nặng và train/suy luận theo phiên riêng. Không giữ đồng thời mọi mesh, Revit và model train trong bộ nhớ. Giới hạn WiredTiger cache không phải giới hạn tổng RAM MongoDB. Đo RAM/VRAM toàn bộ luồng để chốt giới hạn thực tế.



## 3. Tăng quy mô nhỏ → vừa → lớn



| Mức | Bộ thử dự kiến | Điều kiện chuyển mức |

|---|---|---|

| S — nhỏ, tuần 1–6 | Một cặp IFC ARCH–STR của một tầng/nhà nhỏ; từ vài trăm tới khoảng 2.000 cấu kiện có hình học | Đúng hai nguồn/vai trò/tọa độ; nhãn AS01–AS04 và phạm vi đã/chưa kiểm rõ; không yêu cầu MEP |

| M — vừa, tuần 7 | Nhiều tầng; thử bậc 5.000 rồi 10.000 cấu kiện nếu tài nguyên cho phép | Cache, phân tầng/khu vực, job nền; đo số tam giác, RAM và thời gian; không mất cặp giao ranh |

| L — lớn dần, tuần 11 | Công trình lớn hơn M; thử bậc 20.000 cấu kiện trở lên khi có mẫu phù hợp | Xử lý theo khu vực có context giao ranh; tổng hợp/dedupe; báo rõ phần đã/chưa kiểm tra |



Các con số là **bậc benchmark**, không phải năng lực đã chứng minh hoặc bảo đảm cho mọi công trình. Công trình phức tạp có thể tốn bộ nhớ hơn dù ít cấu kiện hơn. Không dùng việc sao chép nhiều khối đơn giản làm bằng chứng duy nhất cho công trình lớn.



Đối tượng dài hoặc khác tầng nhưng giao nhau phải được đưa vào các vùng liên quan theo bounds/khoảng hở; không cắt cứng theo tên tầng. So sánh pipeline phân vùng với kết quả toàn bộ trên bộ ca nhỏ; canonical key loại issue trùng. Nếu mở chính tệp IFC đã vượt RAM, cần bản xuất phân khu cùng tọa độ và phần liên biên; tạo mesh theo batch không tự giải quyết được việc mở tệp quá lớn.



## 4. MongoDB, R2, cache và mục tiêu không phát sinh phí



### 4.1. Ranh giới lưu trữ



- **MongoDB local:** dự án, phiên bản, cấu kiện, job, issue, bằng chứng, đề xuất/review, tài liệu tra cứu và manifest object. Không nhúng mọi cấu kiện/issue hoặc dữ liệu mesh vào một document.

- **R2:** tệp nguồn bất biến theo phiên bản/hash, GLB/mapping lớn, artifact AI và bản phát hành được chọn. Không mở bucket public mặc định.

- **Cache local:** tệp đang dùng, môi trường, checkpoint train trung gian và log. R2 không thay RAM/VRAM; IFC và trọng số cần tải về trước khi xử lý. Offline chỉ dùng được phần đã cache và metadata sẵn có.



### 4.2. Hạn mức và ngân sách



[R2 Standard](https://developers.cloudflare.com/r2/pricing/) có free tier 10 GB-month/tháng, 1 triệu Class A và 10 triệu Class B/tháng; egress Internet không tính phí. Dung lượng tính theo thời gian lưu, không tích lũy thêm 10 GB sau mỗi tháng. Free tier không áp dụng cho Infrequent Access.



Mục tiêu là **0 đồng API AI/thuê GPU và R2 trong free tier**, không phải bảo đảm hóa đơn 0 đồng khi chưa biết usage tài khoản. [Budget alerts](https://developers.cloudflare.com/billing/manage/budget-alerts/) chỉ thông báo, không tự chặn tính phí. Phải đối chiếu cả tài nguyên và thao tác ngoài ứng dụng.



Ngân sách thiết kế ban đầu: model Q4 khoảng 2,5 GB; bộ nguồn hoạt động khoảng 2,5 GB; GLB khoảng 0,8 GB; adapter/artifact khoảng 0,4 GB; báo cáo khoảng 0,2 GB; release/rollback khoảng 0,6 GB; còn khoảng đệm tới giới hạn ứng dụng 8 GB. Kích thước thực phải đo, không tự xóa nguồn để ép vừa ngân sách.



Theo kho chính thức, [Qwen3-4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/main) khoảng 2,5 GB, [bản gốc](https://huggingface.co/Qwen/Qwen3-4B/tree/main) khoảng 8,06 GB. Chọn bản runtime cần thiết và adapter cho R2; không mirror mọi bản lượng tử hóa hoặc mọi checkpoint. Nếu cần mirror bản train đầy đủ phải điều chỉnh phân bổ: bản gốc cộng Q4 đã vượt 10 GB trước dữ liệu BIM. GGUF suy luận không tự thay cho đầu vào QLoRA.



### 4.3. Quy trình và kiểm soát



1. Backend kiểm tra loại/kích thước tệp, tính SHA-256 và giữ chỗ quota nguyên tử trong MongoDB. Cảnh báo tại **7.000.000.000 byte**; chặn upload dự kiến vượt **8.000.000.000 byte**, tính cả object và reservations.

2. Stream/multipart lên R2; chỉ ghi verified khi đã kiểm tra kết quả. Khi MongoDB/mạng lỗi giữa các bước, giữ trạng thái để đối soát; không giả định giao dịch nguyên tử giữa MongoDB và R2.

3. Đọc theo object ID, kiểm tra dự án; dùng API local hoặc [presigned GET](https://developers.cloudflare.com/r2/api/s3/presigned-urls/) ngắn hạn. URL ký không phải ID lâu dài. Truy cập R2 trực tiếp từ browser cần [CORS](https://developers.cloudflare.com/r2/buckets/cors/) đúng origin.

4. `ensure_local(object_id)` tải vào tệp tạm, kiểm tra SHA-256 rồi đổi tên nguyên tử. Cache hit không tải lại. ETag multipart không được coi là SHA-256.

5. Hủy upload dở phải abort/đối soát; thiếu file, hết quota hoặc mất mạng có thông báo rõ. Không tự xóa nguồn/revision đã dùng trong báo cáo; chỉ dọn cache/tệp tạm theo chính sách được xác định.

6. Đếm request, giới hạn retry/backoff và phân trang; gần ngưỡng thao tác thì dừng request mới, tiếp tục phần đã cache. Bộ đếm ứng dụng không phải hard billing cap của Cloudflare.



Secret R2 ở backend/cấu hình riêng của người dùng, không trong React, Git, log, dataset hoặc bộ cài. Token giới hạn đúng bucket; backend chỉ bind localhost, kiểm tra origin/phiên ứng dụng, không phục vụ đường dẫn tùy ý. Không tự đưa dữ liệu lên dịch vụ khác hoặc thêm cloud compute.



## 5. Lịch triển khai 12 tuần, bao gồm deploy



**Điều chỉnh ưu tiên ngày 11/11:** nhiều tính năng đã triển khai sớm; lịch sau dành thời gian cho Knowledge, ground truth, benchmark và rubric theo góp ý. Tuần 1 và phần đã có của tuần 2 là mốc lịch sử; các tuần còn lại là dự kiến, phụ thuộc cổng dữ liệu/chuyên môn. Không đặt lại 12 tuần từ ngày cập nhật.



**Phạm vi 12 tuần:** một IFC ARCH + một IFC STR cho mỗi bộ hồ sơ thực nghiệm; DWG/DXF/PDF bổ sung. MEP nằm sau phạm vi bàn giao này. Mọi chỉ số mới được báo riêng ARCH–STR; các phép thử ba bộ môn cũ không được đổi tên thành kết quả hai nguồn.



| Tuần | Mốc tham chiếu | Công việc ưu tiên | Đầu ra và tiêu chí qua mốc |

|---|---|---|---|

| 1 | 30/10–05/11/2026 | Môi trường, bộ đọc/viewer/clash ban đầu, pilot AI và toolchain Windows | Bằng chứng kỹ thuật đã lưu theo các mốc; pilot ngắn không thay train chuyên ngành hoặc nghiệm thu |

| 2 | 06/11–12/11 | Hoàn thiện thuyết minh hai IFC ARCH–STR, Input/Output/pipeline và rubric; chọn một cặp cùng công trình kiểm trọn luồng, khởi động 10 ca pilot | G-A: tài liệu để giảng viên xem xét; manifest/vai trò hai nguồn; ghi ca/chuyên môn còn chờ, không yêu cầu MEP |

| 3 | 13/11–19/11 | Chuẩn hóa 5–10 Knowledge/Rule ARCH–STR; registry ca AS01–AS04, ca âm tính và xác nhận; mở rộng tới 50 ca khi có chuyên gia | Record nguồn/phiên bản/phạm vi, giao/không giao/có chủ ý/tham chiếu chung/thiếu dữ liệu và pilot có căn cứ |

| 4 | 20/11–26/11 | Hoàn thiện 50–100 ca ARCH–STR, giải quyết bất đồng, thu D3 riêng; chia nhóm, khóa test; export/evaluator và retrieval baseline | G-B: nhãn đã duyệt/split không rò rỉ, số công trình và cặp tham chiếu loại trừ; thiếu dữ liệu thì giảm phạm vi công bố |

| 5 | 27/11–03/12 | Đánh giá hard clash ARCH–STR, coverage/cache và retrieval; clearance chỉ khi có Rule/tập chuẩn riêng; sửa trên tập phát triển | G-C: precision/recall và thất bại theo AS01–AS04, rule tests, RAM/thời gian; thiếu ground truth ghi chưa đánh giá |

| 6 | 04/12–10/12 | Benchmark B0–B4 trên validation: không LLM, Qwen có/không Knowledge, Qwen2.5 và Llama nếu truy cập được | G-D: bảng chất lượng/tài nguyên, đánh giá mù, quyết định baseline và lý do; output thô/reject/timeout được lưu |

| 7 | 11/12–17/12 | Sau duyệt, tích hợp phản hồi/gợi ý chấm theo từng rubric, tách khỏi điểm chính thức; thực nghiệm D3; benchmark quy mô M và các lỗi còn lại | Theo tiêu chí có evidence/not_assessable, teacher duyệt; số bài/điểm chuẩn/thời gian; không gọi tổng hợp clash là chấm rubric tự động |

| 8 | 18/12–24/12 | Mở rộng D2 ARCH–STR hướng 150–300 ca nếu khả thi; đo prompt có vai trò/thuộc tính hai nguồn; trainer/adapter manifest và Knowledge | Dữ liệu ARCH–STR/siêu tham số chốt trên train/validation; điều kiện train và đóng gói được kiểm; không cần ca MEP |

| 9 | 25/12–31/12 | Train LoRA/QLoRA nếu đạt cổng; chọn checkpoint bằng validation; thêm loader adapter kiểm chứng; backend độc lập | G-E phần train: optimizer/adapter/log/hash/reload; nếu không đạt ghi base; không mở test để chọn checkpoint |

| 10 | 01/01–07/01/2027 | Khóa cấu hình, đánh giá cuối cùng tập test B0–B5; tổng hợp D3; tích hợp Tauri và alpha | Báo cáo đối chứng/giới hạn; **alpha từ bản cài** chạy được nguồn → evidence → phản hồi → giảng viên công bố |

| 11 | 08/01–14/01 | Quy mô L khi có dữ liệu phù hợp; RC, máy Windows sạch, nâng cấp/khôi phục, thiếu model/mạng/quota và kiểm quyền | Chốt tính năng; minh chứng artifact runtime đúng model/adapter và giới hạn thiết bị; đánh giá lại bản export model nếu đổi định dạng |

| 12 | 15/01–21/01 | Sửa lỗi release, build cuối, đưa bộ cài được chọn lên R2, kiểm cài/rollback và bàn giao báo cáo/dữ liệu được phép chia sẻ | G-F: bản phát hành Windows trong phạm vi đã nghiệm thu; manifest/hash/hướng dẫn; công bố rõ train, chuyên ngành hoặc triển khai nhiều máy nào chưa đạt |



Gán nhãn diễn ra xuyên suốt tới trước train; không đợi tuần 9 mới thu thập. D3 bài nộp phải thu riêng từ tuần 3–4, không suy từ số cặp D2. Đóng gói thử từ tuần 1, backend độc lập tuần 9 và alpha tuần 10 để tránh dồn rủi ro deploy vào tuần cuối. Tuần 12 dành sửa lỗi/phát hành, không thêm tính năng mới. Lịch liên tục chưa trừ ngày nghỉ cá nhân; cập nhật quỹ giờ và vướng mắc hằng tuần. Các nhãn tuần trong T0–T11 ở mục 6 là tham chiếu phân rã kỹ thuật ban đầu; thứ tự ưu tiên hiện hành theo bảng này và cổng A15.



## 6. Đầu việc triển khai, mã nguồn và kiểm thử



Triển khai theo thứ tự dưới đây, trừ công việc được ghi có thể đi song song. Khi viết logic mới, viết kiểm thử hành vi trước, chạy thấy thất bại đúng nguyên nhân, triển khai tối thiểu rồi chạy lại. Dùng các thành phần hiện có; không thêm Redis/Celery, framework agent hoặc nhiều lớp storage dự phòng cho tương lai. Mỗi task ghi bằng chứng và chỉ commit tệp thuộc task, không gom thay đổi có sẵn/hồ sơ riêng tư/trọng số.



### T0 — Môi trường, khả thi AI và toolchain deploy · tuần 1



**Tệp dự kiến:** `backend/pyproject.toml`, `backend/research/hardware_probe.py`, `backend/research/pilot.py`, `backend/research/configs/pilot.json`, `.gitignore`, cấu hình build Tauri hiện có.



- [x] Tạo môi trường dự án; thử IFC/PyMongo/S3/runtime/train tương thích Windows; pin phiên bản đã chạy. S3 mới smoke SDK local, tích hợp R2 thật thuộc tuần 2. Không đổi OS/driver hoặc cài WSL.

- [x] Đo hardware/disk lại, thử IFC nhỏ tổng hợp và inference 10 issue thiếu dữ liệu; log RAM/cấp phát CUDA, thời gian nạp và tốc độ. Chưa benchmark hồ sơ công trình thật.

- [x] Pilot train 20–50 optimizer steps, micro-batch 1, context giới hạn 256, LoRA rank 4; đã dùng đủ hai cấu hình pilot. Cả hai có 20 optimizer updates thật, adapter thay đổi và lưu/nạp lại được; đây là kiểm chứng kỹ thuật trên prompt ngắn.

- [x] Test `test_oom_is_not_success`, `test_adapter_round_trip`; lưu cấu hình, base revision, hash và throughput. Giảm số mẫu không tự giảm bộ nhớ nạp model.

- [x] Build NSIS shell thành công; chốt hướng đóng gói Python/IFC bằng PyInstaller onedir và sidecar/resources Tauri, AI runtime tách khỏi môi trường train. Kiểm chứng bundle backend và chuyển artifact AI sang runtime phát hành vẫn là việc tuần 9–10, không được coi là đã deploy.



**Cổng G0:** nếu fine-tune 4B không vừa tài nguyên/thời gian, báo ngay tuần 1 và điều chỉnh mục tiêu với người dùng; không tự đổi model/cloud hoặc ghi RAG/lượng tử hóa là đã train. Các task hình học độc lập vẫn tiến hành. Khả năng train chưa được chứng minh chỉ từ cấu hình RTX 3050 4 GB.



### T1 — DWG/DXF + 3D, MongoDB, R2 và phiên bản · tuần 2



**Tệp:** `backend/app/schemas.py`, `db.py`, `storage.py`, `main.py`, `jobs.py`, `cad.py`; mở rộng `frontend/src/InspectionWorkspace.tsx`, `inspection-api.ts`; fixture và `backend/tests/`; `backend/app/manifest.schema.json`.



- [ ] Tiếp nhận file hợp lệ theo dự án; hash, bộ môn, nguồn logic và revision. Thay file tạo phiên bản mới, không sửa nguồn/issue cũ.

- [ ] Một vùng tải nhiều tệp, phân vai trò bản vẽ DWG/DXF, mô hình 3D IFC và tài liệu PDF; gán dự án, bộ môn, tầng/revision. Lưu tệp CAD gốc, tệp DXF dẫn xuất, converter/version, hash và log; xác minh nội dung thay vì chỉ chấp nhận đuôi tệp.

- [ ] Đọc DXF bằng bộ đọc local, thống kê model space/paper space, layer/block và thực thể được hỗ trợ; báo đơn vị chưa xác định, Xref/phông/đối tượng chưa đọc. Chuyển DWG bằng ODA File Converter cài riêng, chạy trên bản sao trong thư mục job, giới hạn thời gian/RSS; chưa có converter trả `conversion_required`, không ghi là đã đọc được. Không tự mở toàn bộ thư mục người dùng hoặc chạy lệnh lấy từ nội dung bản vẽ.

- [ ] Thử bốn DWG người dùng đã cung cấp sau khi có converter; kiểm tra nguồn không thay đổi, bản chuyển đổi đọc được, giới hạn tài nguyên và mất/hủy job. Không đưa hồ sơ thực tế vào Git hoặc dùng làm nhãn chuyên gia chưa duyệt.

- [ ] MongoDB lưu từng cấu kiện/issue riêng, index nguồn/GUID/version/rule, phân trang; không dựa vào GUID duy nhất giữa mọi bộ môn.

- [ ] R2/cache theo mục 4; upload/reservation/đối soát có tính idempotent. Parser chạy process riêng có giới hạn thời gian; lỗi không làm chết API.

- [ ] Test file hỏng, GUID trùng trong một nguồn, upload đồng thời vượt quota, mất mạng, cache sai hash, cache hit không GET lại và offline cache miss.

- [ ] Test mock cho lỗi và một round-trip tệp nhỏ trên R2 thật khi có cấu hình/quyền. Mock không thay thế nghiệm thu tích hợp.



### T2 — Viewer CAD và IFC thật · tuần 3



**Tệp:** `backend/app/ifc_io.py`, `geometry.py`; `frontend/src/clash/ModelViewer.tsx`, `api.ts`, `types.ts`, `ClashWorkspace.tsx`, `clash.css`; nối `frontend/src/App.tsx`.



- [ ] Lấy source đã xác minh qua cache; dùng iterator/serializer IfcOpenShell tạo GLB và mapping mesh–GUID, lưu artifact theo object ID.

- [ ] Dùng Three.js hiện có cho xoay/zoom/chọn/ẩn hiện; tra đúng bộ môn, GUID, tầng và version. Mẫu nhà minh họa không là dữ liệu kiểm chứng.

- [ ] Hiện bản vẽ DXF đã kiểm tra bên cạnh mô hình 3D; zoom/pan, bật/tắt layer, chọn vùng bản vẽ và chỉ rõ model space/paper space. Mặt bằng tầng là phạm vi liên kết đầu tiên; mặt đứng, mặt cắt và chi tiết giữ vai trò tham khảo cho tới khi có phép chiếu/liên kết được kiểm chứng.

- [ ] Test mapping mỗi mesh về nguồn, báo unsupported, giải phóng mesh/material khi đổi dự án; browser test chọn và lọc đúng cấu kiện.



### T3 — Chuẩn hóa và căn khớp · tuần 4



**Tệp:** `ifc_io.py`, `geometry.py`, màn hình phối hợp; `backend/tests/test_alignment.py`.



- [ ] Đọc đơn vị/placement; backend dùng mét, UI hiển thị đơn vị rõ; renderer dùng gốc cục bộ nhưng giữ phép chuyển về tọa độ dự án.

- [ ] Dịch/xoay có lưu vết, kiểm tra nhiều mốc/trục và cao độ; người dùng xác nhận transform trước chạy clash.

- [ ] Xác nhận DWG/DXF và IFC cùng dự án/revision; chọn đúng vùng mặt bằng/tầng, đơn vị, scale, mốc/trục và cao độ. Lưu transform bản vẽ–mô hình theo phiên bản; không ghép tự động các tệp chỉ vì tên gần giống hoặc không tự dùng tọa độ bố cục nhiều hình chiếu làm tọa độ công trình.

- [ ] Test 1.000 mm và 1 m cùng tọa độ sau chuẩn hóa với sai lệch `< 1e-6 m`; test góc xoay, lệch tầng, tọa độ lớn và chưa xác nhận thì không được coi là căn đúng.



**G1:** mô hình S phối hợp đúng, tệp gốc giữ nguyên; phát hiện thiếu tọa độ/đơn vị thay vì tự kết luận.



### T4 — Bộ máy clash, khoảng hở và ngoại lệ · tuần 5–6



**Tệp:** `backend/app/clash.py`, `rules.py`, `jobs.py`; `backend/tests/test_clash.py`, `test_rules.py`.



- [ ] Lọc ứng viên theo bounds, chạy phép kiểm tra hình học thích hợp cho xuyên lấn/tiếp xúc/khoảng hở; giữ đúng ngữ nghĩa số đo. Hình học không manifold không được bịa độ xuyên.

- [ ] Test AS01–AS04: cửa/thang/tường với dầm/cột/sàn, AABB chồng nhưng mesh không giao, tiếp giáp/lỗ mở có căn cứ, tham chiếu chung và dữ liệu hỏng. Giữ test MEP cũ làm hồi quy kỹ thuật riêng, không tính vào độ chính xác ARCH–STR.

- [ ] Nhánh clearance tùy chọn: fixture hai khối ARCH–STR cách 40 mm với luật thử 50 mm phải mang loại clearance; không áp số này như quy chuẩn cửa/thang. Không có Rule/tập chuẩn thực thì ghi chưa đánh giá, không chặn nghiệm thu hard clash ARCH–STR.

- [ ] Ngoại lệ phải có căn cứ kết nối/lỗ mở; nhóm issue cùng nguyên nhân, không bỏ cả một lớp cấu kiện để làm đẹp điểm số.



**G2:** có precision/recall trên tập khóa, từng loại cặp và danh sách thất bại, không chỉ demo lỗi cài sẵn.



### T5 — Bảng issue và liên kết CAD/PDF với 3D · tuần 6



**Tệp:** `frontend/src/clash/ClashWorkspace.tsx`, `DrawingPane.tsx`, `api.ts`, `clash.css`; API attachment; `frontend/tests/clash.mjs`.



- [ ] Bố cục hồ sơ–mô hình–bảng lỗi; chọn issue cô lập đúng hai cấu kiện, vị trí, loại đo, rule/version và bằng chứng.

- [ ] Dùng CAD viewer từ tuần 3 và PDF viewer/bản cache an toàn. Chọn issue hiển thị cặp cấu kiện trên 3D, đồng thời định vị ở vùng mặt bằng đã liên kết; không có liên kết thì giữ trạng thái chưa định vị trên bản vẽ. Lưu nguồn DWG/DXF và revision trong bằng chứng, không suy diễn giao nét 2D thành clash 3D.

- [ ] Test job failed/cancelled/partial không hiện “không xung đột”; test desktop/mobile, focus, bảng dài và xem lại sau tải trang.



### T6 — Phân khu, job và tăng quy mô · tuần 7, kiểm chứng lại tuần 11



**Tệp:** `geometry.py`, `jobs.py`, `clash.py`, `backend/research/benchmark.py`; `backend/tests/test_partitioning.py`, `test_jobs.py`.



- [ ] Phân vùng theo bounds với context giao ranh/clearance, đưa đối tượng dài vào vùng liên quan; dedupe theo nguồn/GUID/rule, không nhóm cứng chỉ theo tầng.

- [ ] Test phân vùng bằng chạy toàn bộ trên cặp ARCH–STR nhỏ; có tường/dầm dài, thang qua tầng, cấu kiện khác tầng và giao gần biên. Giữ ngữ cảnh liên biên và provenance hai nguồn; chia khu không tự tạo công trình độc lập cho train/test.

- [ ] Hủy/resume giữ vùng pending và kết quả đã có, không tạo issue trùng; thay nguồn/rule/transform vô hiệu cache đúng phạm vi.

- [ ] Benchmark S/M/L với elements, triangles, bytes, thời gian, RAM/VRAM, cache hit/miss, request R2 và vùng đã/chưa kiểm tra. Vượt tài nguyên thì giảm vùng/yêu cầu IFC phân khu, không âm thầm bỏ đối tượng.



### T7 — Qwen3-4B + tài liệu cục bộ · tuần 8



**Tệp:** `backend/app/ai.py`, `retrieval.py`, schemas và panel chi tiết issue; `backend/tests/test_ai.py`, `test_retrieval.py`.



- [ ] Runtime local, trọng số theo hash/revision và context giới hạn theo pilot; MongoDB lưu tài liệu, truy xuất từ khóa/lọc metadata trước khi cần embedding.

- [ ] Đầu vào gồm kết quả clash, thuộc tính, rule và đoạn tài liệu có nguồn/phiên bản. Đầu ra có 1–3 phương án, ràng buộc, dữ liệu thiếu và yêu cầu người/bộ môn duyệt.

- [ ] Kiểm tra JSON schema, GUID/nguồn và số đo; tham số phương án mới phải được đánh dấu là đề xuất. Không đưa toàn bộ mesh vào LLM.

- [ ] Test bịa GUID/số đo, thiếu bằng chứng, prompt injection từ tài liệu, timeout/OOM; không có hành động thực thi từ văn bản AI hoặc fallback tới API cloud.



### T8 — Fine-tune và đánh giá nghiên cứu · tuần 9–10, sau G0



**Tệp:** `backend/research/train_qlora.py`, `evaluate.py`, cấu hình pilot/train/eval; test split/output.



- [ ] Dữ liệu pilot 50–100 ca ARCH–STR AS01–AS04; mục tiêu mở rộng 150–300 ca xác nhận. Có giao cần sửa/có chủ ý, tham chiếu chung/loại trừ, ca âm tính, thiếu dữ liệu và phương án bị bác. Bộ MEP cũ không được coi là nhãn ARCH–STR; không lấy câu trả lời AI chưa duyệt làm chuẩn.

- [ ] Chia train/validation/test theo dự án; mọi revision/biến thể của cùng công trình ở cùng tập; khóa test trước chỉnh mô hình. Nếu chỉ có một dự án phải công bố giới hạn tổng quát hóa.

- [ ] Tinh chỉnh Qwen3-4B bằng LoRA/QLoRA nếu G0 đạt; log cấu hình/seed/dataset hash/base revision/optimizer steps, adapter hash và lần nạp lại. Chỉ nạp được model không được ghi là train thành công.

- [ ] Kiểm chứng artifact chạy trong bản phát hành: nếu dùng GGUF/llama.cpp để giữ ngân sách runtime/R2, phải thử chuyển adapter hoặc merge–quantize, nạp đúng model đã train và đánh giá lại bản xuất trên cùng tập khóa. Pilot PEFT/Transformers chưa chứng minh tính tương thích GGUF; không âm thầm phát hành base model dưới tên bản đã tinh chỉnh.

- [ ] So sánh cùng tập/context: hình học thuần, Qwen gốc, gốc + RAG, tinh chỉnh + RAG nếu có. Đánh giá độc lập bằng rubric; công bố cả ca lỗi và độ bất định theo số mẫu/dự án.

- [ ] Nếu train không đạt, vẫn ghi đúng mục tiêu chưa hoàn thành. App có thể đóng gói với baseline được ghi nhãn trung thực, không đổi tên baseline thành bản đã huấn luyện.



### T9 — Phương án và kiểm tra lại · tuần 10



**Tệp:** `backend/app/solutions.py`, schemas, UI review; `backend/tests/test_solutions.py`.



- [ ] Với ca ARCH–STR được duyệt, người thiết kế chỉnh bản sao mô hình nguồn, xuất lại IFC rồi so lại cặp/khu vực liên quan; giữ hash và phiên bản trước/sau. Nếu có mô phỏng fixture kiến trúc, ghi rõ giới hạn; chưa tuyên bố app tự sửa RVT.

- [ ] Phương án nêu ý đồ bố trí, tiếp giáp/lỗ mở, dữ liệu/tầng liên quan và bộ môn cần xác nhận. Mọi thay đổi kết cấu chịu lực hoặc lỗ mở phải chờ người phụ trách; không tự đục/cắt dầm hoặc di chuyển kết cấu.

- [ ] Hết giao hình học vẫn chờ xác nhận thiết kế/tiêu chí bài nếu thiếu bằng chứng; không tự đóng issue khi Qwen trả lời hoặc tự coi thay đổi kiến trúc là phù hợp công năng. Phương án tuyến MEP nằm ngoài nghiệm thu này.

- [ ] Trạng thái tách: phát hiện → đã đề xuất → chờ duyệt → đã kiểm tra lại → đã xác nhận/đóng; từ chối/thiếu dữ liệu giữ issue để theo dõi.



### T10 — Báo cáo và nghiệm thu kỹ thuật · tuần 10–12



**Tệp:** `backend/app/reports.py`, `backend/research/benchmark.py`, `evaluate.py`; test report và workflow.



- [ ] Xuất CSV/HTML có run/model/rule version, GUID, đơn vị, bằng chứng, vùng chưa chạy và trạng thái AI/duyệt; escape nội dung để không thực thi HTML do file/AI cung cấp.

- [ ] Mục tiêu hard clash ARCH–STR đề xuất thống nhất A11: precision ≥90%, recall ≥90% trên tập chuẩn đã chốt; công bố theo nhóm ca, coverage và mẫu số sau loại trừ tham chiếu chung. Đây không phải kết quả đã đạt hoặc chuẩn ngành.

- [ ] Trên tập đủ dữ liệu, mục tiêu ≥80% case có ít nhất một phương án được chuyên gia chấm khả thi. Hành vi yêu cầu bổ sung ở tập thiếu dữ liệu chấm riêng; không cộng từ chối vào tỷ lệ phương án khả thi.

- [ ] Fine-tune phải so với gốc + RAG trên cùng tập; mục tiêu cải thiện là mục tiêu nghiên cứu, không gán sẵn kết quả. Chạy bộ L rồi hồi quy S/M, lưu mọi giới hạn chưa vượt qua.



### T11 — Đóng gói và deploy Windows · chuẩn bị tuần 1/9, thực hiện tuần 10–12



**Tệp:** `src-tauri/src/lib.rs`, `src-tauri/tauri.conf.json`, `src-tauri/capabilities/default.json` khi cần; cấu hình đóng gói backend như `backend/bim_backend.spec`, script build/release và test lifecycle.



- [ ] Windows x64, tên app BIM Insight; giữ identifier hợp lệ `com.noodt.bim-insight` đã chốt ở tuần 1 để tránh thay vị trí dữ liệu ngoài ý muốn. Chọn NSIS `.exe`, không đưa build từ dev server vào bộ cài.

- [ ] Đóng gói backend Python/IFC chạy độc lập, tích hợp vào Tauri bằng sidecar/resources; app khởi động/dừng đúng child process, không bật cửa sổ terminal thừa, không để process mồ côi hoặc nhầm process của ứng dụng khác.

- [ ] Tách gói nghiên cứu/train khỏi runtime deploy để tránh nhét toàn bộ môi trường PyTorch vào bộ cài. Runtime AI và trọng số có phiên bản/hash, tải/thiết lập khi cần; không nhúng nhiều GB model hoặc credential vào frontend/installer.

- [ ] Onboarding kiểm tra WebView2, MongoDB và runtime AI; hướng dẫn thiết lập bản miễn phí từ nguồn chính thức khi thiếu. Không tự cài service hệ thống hoặc thay driver/OS. Người dùng mở app đã cài không cần Node/npm/Python dev để chạy backend đóng gói; MongoDB là prerequisite được kiểm tra rõ ràng.

- [ ] Dữ liệu/cache/config đặt ở thư mục người dùng được quản lý, ngoài thư mục cài chỉ đọc; cấu hình riêng không nằm trong source/release. Giới hạn CSP/capabilities/API origin đúng nhu cầu; không giữ cấu hình CSP null như bản mẫu.

- [ ] Lệnh build mục tiêu: `npm run build` và `npm run tauri -- build --bundles nsis`; bổ sung bước đóng gói backend/runtime trước build release và xác minh mọi tệp resources được đưa vào gói.

- [ ] Tuần 10 có alpha cài được; tuần 11 có release candidate. Test khi dev server tắt, không dựa vào đường dẫn source; mở app, kết nối MongoDB, nhập IFC nhỏ, xem 3D, check clash, gọi AI, xuất report, đóng/mở lại và kiểm tra dữ liệu.

- [ ] Test đường dẫn có khoảng trắng/tiếng Việt, xung đột cổng, thiếu dependency/model, mạng ngắt, tải hash sai và quota R2. UI phải hiển thị lỗi phục hồi được; không báo thành công giả.

- [ ] Test nâng cấp từ bản alpha và rollback về bản trước: backup logic MongoDB/manifest khi dừng ghi, khôi phục thử, giữ source/cache quan trọng. Gỡ app không tự xóa database, hồ sơ R2 hoặc dữ liệu người dùng.

- [ ] Tuần 12 tạo version/tag, changelog trong metadata release, `SHA256SUMS`, manifest model/runtime/dependency và bộ cài cuối; upload release R2 private trong ngân sách, cấp link tải có thời hạn. Nếu quota không đủ, dừng upload và điều chỉnh phân bổ với người dùng, không âm thầm phát sinh phí/xóa hồ sơ.

- [ ] Tải lại chính artifact phát hành, đối chiếu hash, cài và chạy demo từ bản đó. Ghi ngày, Windows/hardware, version, case đạt/lỗi và giới hạn môi trường đã kiểm thử. Dùng máy/profile test sạch có sẵn khi khả thi; chỉ thử trên laptop hiện tại thì không tuyên bố tương thích mọi máy Windows.



**G6 — deploy đạt:** có bộ cài thật, tải/cài/mở được, backend không phụ thuộc dev server, luồng nhỏ chạy end-to-end, dữ liệu còn sau restart, backup/restore và rollback đã thử, không lộ secret, kết quả AI ghi đúng model đang dùng. Build thành công hoặc có link file đơn thuần chưa đủ nghiệm thu deploy.



Với ngân sách không mua chứng thư code signing, bộ cài có thể gặp cảnh báo Windows/SmartScreen; công bố trạng thái ký và hash. Không yêu cầu tắt bảo vệ Windows để xem là đã deploy thành công. Quy trình đóng gói theo [Tauri Windows Installer](https://v2.tauri.app/distribute/windows-installer/) và [Embedding External Binaries](https://v2.tauri.app/develop/sidecar/).



## 7. Hợp đồng dữ liệu dùng chung



Định nghĩa trong `backend/app/schemas.py`, phản chiếu vào `frontend/src/clash/types.ts`; tên trường phải nhất quán giữa backend, UI, dataset và report.



- `ElementRef = {model_id, version_id, guid}`; model_id là nguồn logic, version_id gắn hash tệp; GUID không duy nhất giữa mọi nguồn.

- `Transform = {matrix: 16 floats, unit_scale_to_m, confirmed}`; giữ phép biến đổi gốc/dự án/renderer và lịch sử xác nhận.

- `StoredObject = {id, project_id, kind, bucket, object_key, sha256, size_bytes, content_type, source_revision, status, uploaded_at}`; status phân biệt pending/uploading/verified/failed.

- `ModelManifest = {project_id, model_id, version_id, discipline, ifc_schema, transform, element_count, elements_url, unsupported_count, diagnostics_url, attachments}`; element/diagnostic trả theo trang.

- `SceneArtifact = {version_id, region_id?, glb_object_id, mapping_object_id, origin_m, excluded_elements}`; đường dẫn cache do backend quản lý, không nhận đường dẫn tùy ý từ frontend.

- `DrawingLink = {drawing_version_id, model_version_id, view_type, region, level_ref, unit_scale_to_m, transform, confirmed}`; liên kết vùng bản vẽ với mô hình/tầng đã xác nhận, vô hiệu xác nhận khi thay nguồn hoặc phép biến đổi.

- `ClashRule = {id, version, group_a, group_b, check_type, tolerance_m, clearance_m?, exceptions}`; thông số theo dự án, không lấy ví dụ kiểm thử làm tiêu chuẩn thi công.

- `ClashIssue = {id, run_id, rule_id, a: ElementRef, b: ElementRef, location_m, measure_kind, measured_m?, evidence_refs, status}`; phân biệt xuyên lấn/khoảng hở/tiếp xúc và đo không khả dụng.

- `RunResult = {id, model_version_ids, rules_version, status, processed_regions, pending_regions, excluded_count, issue_count, issues_url, diagnostics_url}`; queued/running/partial/completed/failed/cancelled. Completed chỉ nói phạm vi đã khai báo, không che phần loại trừ.

- `AIAdvice = {issue_id, evidence_refs, options, missing_data, requires_review}`; option có target, action, tham số đề xuất, lý do và required_checks.

- `SolutionTrial = {issue_id, model_version_ids, proposed_change, geometry_check, connectivity_check, specialist_review, approval_status}`; MVP mô phỏng `translate_mep` trên bản sao với vector delta_m, không thi hành đề xuất tùy ý.

- `TrainingArtifact = {base_revision, dataset_hash, config, optimizer_steps, adapter_hash, reload_status}`; `EvaluationReport` có model/dataset/rubric version, per-case results, aggregate metrics và limitations.

- `ReleaseManifest = {app_version, target, installer_object_id, installer_sha256, backend_version, runtime_versions, model_revision, adapter_hash?, prerequisites, tested_environment, rollback_version}`; không có token/password.



API local `/api` quản lý project/model/attachment; manifest/GLB; xác nhận transform; job/run/issue; advice/review/trial; report; storage/cache/quota và health/version. ID là chuỗi ổn định; list trả `items + next_cursor` và kiểm tra quyền theo project. Database/metadata không lưu URL ký như định danh nguồn.



## 8. Điều kiện nghiệm thu, lệnh kiểm tra và cách theo dõi



| Mốc | Bằng chứng bắt buộc |

|---|---|

| G0 · tuần 1 | Benchmark laptop, trạng thái train 4B, log bộ cài shell và rủi ro triển khai |

| G1 · tuần 4 | Căn đúng bộ S, đơn vị/tọa độ/phiên bản truy vết được |

| G2 · tuần 6 | Bộ ca clash có nhãn, precision/recall, ngoại lệ và danh sách lỗi còn lại |

| G3 · tuần 7 | Bộ M, phân vùng không mất cặp, tài nguyên/coverage được đo |

| G4 · tuần 10 | Baseline/tinh chỉnh so sánh độc lập, phương án có bằng chứng và bộ cài alpha |

| G5 · tuần 11 | Bộ L theo khu vực, release candidate, test cài/nâng cấp/khôi phục |

| G6 · tuần 12 | Release đã upload, tải/cài/chạy thật, hash/manifest/rollback, báo cáo nghiên cứu |



Các lệnh cần có khi tới giai đoạn triển khai:



```powershell

.venv\Scripts\python.exe -m pytest backend/tests -q

npm run build

npm run test:ui

node frontend/tests/clash.mjs

npm run tauri -- build --bundles nsis

```



Lệnh cho hạng mục chưa triển khai chỉ là mục tiêu; trạng thái đã chạy và bằng chứng ghi tại phần tiến độ. Browser tests không thay kiểm thử bản Windows đã cài. Benchmark/evaluation chạy theo config khóa, lưu kết quả thực; UI đẹp hoặc % hoàn thành không thay bằng chứng kỹ thuật.



Mỗi tuần cập nhật **ngay trong file này**: task, trạng thái, chủ trì, bằng chứng, vướng mắc, việc tuần tới; không tạo thêm các bản kế hoạch/spec/ADR riêng. Kết quả máy sinh, dataset và release manifest vẫn là artifact kỹ thuật, không phải tài liệu kế hoạch mới. Trong tuần 11 chốt tính năng, tuần 12 tập trung sửa lỗi/phát hành.



## 9. Đầu vào và rủi ro cần quản lý



- Đầu vào nghiên cứu cần một IFC ARCH và một IFC STR cùng công trình/phương án/giai đoạn/tọa độ và có quyền sử dụng; thêm DWG/DXF/PDF khi có. Xác minh nguồn, hình học và tham chiếu chung trước gán nhãn; không cần tìm đủ MEP. Cần thêm cặp công trình vừa/lớn khi đánh giá quy mô; ca tổng hợp không thay nghiệm thu thật.

- Người dùng hoặc người có chuyên môn xác nhận nhãn/rubric và phương án; không giả định sẵn có đội gán nhãn miễn phí. Không đủ dự án/nhãn phải giới hạn phát biểu nghiên cứu.

- Train Qwen3-4B trên 4 GB VRAM cần kết luận sớm; không cam kết từ kích thước file. OOM/tốc độ chậm có thể ảnh hưởng mục tiêu train, không tự sửa thành một mô hình khác.

- R2 quota/billing, quyền sử dụng hồ sơ, credential và chất lượng file phải được kiểm tra trước dùng thật; không hứa R2 miễn phí vô hạn hoặc gói deploy không cần thiết lập lần đầu.

- Hết giao ARCH–STR chưa chứng minh chịu lực, công năng hoặc tĩnh không/tiếp cận chưa được kiểm. Giữ mục chưa xác nhận và người duyệt, không tự đóng issue; thủy lực/độ dốc/bảo trì MEP thuộc đánh giá mở rộng sau.

- Mọi thay đổi cần chi phí, đổi mô hình, quyền hệ thống hoặc phạm vi lớn vượt giới hạn phải được nêu rõ. Phê duyệt kế hoạch đã có hiệu lực; không xin lại chỉ để làm việc nằm trong phạm vi này.



## 10. Nguồn kỹ thuật



- [IfcOpenShell geometry processing](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_processing.html) và [geometry tree](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_tree.html): IFC/GLB, đơn vị và ngữ nghĩa clash/clearance.

- [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B), [Qwen training](https://qwen.readthedocs.io/en/latest/training/unsloth.html), [PEFT quantization](https://huggingface.co/docs/peft/developer_guides/quantization): base model, adapter và lượng tử hóa.

- [MongoDB Community](https://www.mongodb.com/products/self-managed/community-edition) và [memory notes](https://www.mongodb.com/docs/manual/administration/production-notes/): chạy local, quản lý tổng RAM.

- Các nguồn R2/Tauri được dẫn trực tiếp tại phần lưu trữ và deploy. Phải kiểm tra lại phiên bản tương thích khi thực hiện, không mặc định nội dung tài liệu hiện hành là cấu hình đã được thử trên laptop.



## 11. Tiến độ triển khai tuần 1 · 30/10/2026



Chủ trì kỹ thuật: Codex. Người dùng sẽ cung cấp hồ sơ thực tế sau; dùng fixture tổng hợp để phát triển trước. Giữ nguyên frontend đã duyệt và mọi tệp nguồn có sẵn; triển khai trực tiếp trong workspace hiện tại, chưa commit/push hoặc thay đổi dịch vụ MongoDB của máy.



| Hạng mục | Trạng thái và bằng chứng |

|---|---|

| Backend local | Đã có FastAPI, token phiên, kiểm tra origin/host và MongoDB loopback; `/api/health`, `/api/ready`, tạo/đọc dự án. Đã thử HTTP thật và dừng tiến trình thử nghiệm: `data/artifacts/week1/backend-live.json`. Trang kiểm tra IFC/PDF đã nối API theo phần 12; UI quản lý dự án còn ở các tuần sau. |

| Môi trường | Python 3.12.10; `.venv` backend và `.venv-ai` tách riêng; phiên bản dependency lưu tại `backend/requirements.lock` và `backend/research/requirements-ai.lock`. Không cài driver/WSL hoặc dịch vụ mới. |

| IFC nhỏ | Đã đọc fixture ARCH/STR/MEP bằng IfcOpenShell 0.8.5, lần lượt 1/1/3 cấu kiện; giữ GUID, chuẩn hóa bounds thế giới theo mét. Có xử lý file hỏng, thiếu hình học và GUID trùng. Báo cáo `data/artifacts/week1/ifc-*.json`; đây là nhập hình học, chưa phải clash engine. |

| AI native Windows | PyTorch 2.11.0+cu128, Transformers 4.57.6, PEFT 0.21.2, bitsandbytes 0.50.2; CUDA/NF4 forward chạy được. Bốn unit test adapter/preparation/optimizer-loop qua; mô hình nhỏ trong unit test được tách rõ khỏi pilot 4B thật. |

| Qwen3-4B | Đã tải cache local, khóa revision `1cfa9a7208912126459214e8b04321603b3df60c` và kiểm tra SHA-256 ba shard. Inference 10 ca hoàn tất, khoảng 10,38 token/giây; thời gian từng câu 3,88–10,23 giây; nạp model khoảng 18,73 giây. Có `data/artifacts/week1/qwen-inference-1.json`. |

| Pilot train 4B | Cả hai cấu hình hoàn tất 20 optimizer updates, không có bước bị bỏ qua, loss hữu hạn, adapter thay đổi và save/reload khớp trọng số. Kết quả `data/artifacts/week1/qwen-train-1.json`, `qwen-train-2.json`; adapter ở `data/adapters/pilot-1` và `pilot-2`. Chọn cấu hình 2, `keep_frozen_fp16=true`, làm mặc định trong `backend/research/configs/pilot.json`. |

| Bộ cài thử | NSIS x64 build thành công, khoảng 2,87 MiB: `src-tauri/target/release/bundle/nsis/bim_insight_0.1.0_x64-setup.exe`. SHA-256 `478911754170c430af3caccf7819704f00b98d73aa9c249d09573199b9068159`. Mới chứa giao diện, chưa cài/chạy nghiệm thu workflow IFC/AI. |

| Kiểm thử | 25 kiểm thử backend/IFC qua với MongoDB thật; 4 kiểm thử AI qua. UI smoke test qua cả bản vẽ/3D/mobile, không có lỗi runtime/console. Cả hai adapter còn được nạp từ base gốc và forward trong tiến trình mới: `data/artifacts/week1/adapter-fresh-reload.json`, `adapter-2-fresh-reload.json`. |

| Chờ tuần 2 | R2, quản lý phiên bản/quota/cache đầy đủ; chưa upload hồ sơ hoặc model lên cloud. |



**Quyết định cấu hình:** identifier mẫu `com.noodt.bim_insight` bị Tauri từ chối vì có dấu `_`. Đã sửa tối thiểu thành `com.noodt.bim-insight` trước bộ cài đầu tiên; giữ giá trị hợp lệ này từ đây. Không có bộ cài phát hành cũ để chuyển đổi dữ liệu.



**G0 đạt kiểm chứng khả thi kỹ thuật trong cấu hình đã đo**, không phải nghiệm thu AI chuyên ngành hoặc deploy đầy đủ. Mười prompt tổng hợp thiếu dữ liệu trong pilot chỉ phục vụ kiểm tra kỹ thuật, không được dùng làm nhãn chuẩn hoặc báo cáo độ chính xác xây dựng. Context tối đa 256 với các chuỗi ngắn; dữ liệu thật/context dài hơn phải đo lại. Chưa train bằng bộ dữ liệu nghiên cứu đã gán nhãn.



| Pilot | Updates thật | Thời gian train / toàn phiên | CUDA allocated / reserved đỉnh | RSS tiến trình đỉnh | RAM hệ thống dùng đỉnh |

|---|---|---|---|---|---|

| 1 · chuẩn bị k-bit thông thường | 20 | 49,52 / 85,33 giây | 4,13 / 4,35 GiB | 4,57 GiB | 15,14 GiB |

| 2 · giữ embedding/head đóng băng ở fp16 | 20 | 11,59 / 45,38 giây | 2,66 / 2,76 GiB | 4,61 GiB | 14,22 GiB |



Đây là số đo từng phiên trên laptop, không phải thí nghiệm hiệu năng đã kiểm soát mọi tiến trình nền. Cấp phát CUDA khác với mức cư trú VRAM vật lý; không được nói pilot 1 chỉ dùng 4 GiB VRAM riêng. Cấu hình 2 chừa thêm bộ nhớ CUDA, nhưng RAM toàn hệ thống vẫn cao; tiếp tục chạy IFC nặng và train riêng phiên. Adapter 2 có SHA-256 `f79e89fdde7d17288dc5638606d571ad117d87eee3b44de7bf2c7e4f489d1881`, khoảng 5,9 MB. Loss giảm trong pilot không chứng minh đề xuất xử lý xung đột đúng.



Hướng deploy đã chốt: backend Python/IfcOpenShell đóng gói onedir, Tauri quản lý sidecar/resources; môi trường train không đưa vào bộ cài. Runtime AI phát hành cần khớp artifact đã đánh giá và ngân sách R2; đường GGUF/adapter còn phải kiểm chứng ở tuần 9 trước alpha. Bộ NSIS 0.1.0 ban đầu chỉ kiểm chứng toolchain và giao diện; bản 0.2.0 ở phần 12 đã bổ sung backend kiểm tra đầu vào.



## 12. Nhập và kiểm tra IFC/PDF trực tiếp trong app · yêu cầu 30/10/2026



Người dùng yêu cầu thao tác trực tiếp trong ứng dụng thay cho chạy PowerShell. Giữ giao diện retro đã duyệt; thêm trang **Kiểm tra hồ sơ**, một vùng chọn/kéo thả nhiều tệp, nhãn bộ môn, tiến trình từng tệp, kết quả và tải báo cáo. Phạm vi hiện tại là đọc/kiểm tra hồ sơ đầu vào, không báo đã chạy clash hay đã căn khớp bộ môn.



- [x] **U1 — Bộ kiểm tra dùng chung và API:** chuyển hàm đọc IFC sang `backend/app/ifc.py`, giữ CLI `backend/research/ifc_probe.py` tương thích; thêm `pdf.py` đọc số trang, khổ trang vật lý (gồm UserUnit) và mẫu text bằng pypdf. API `/api/inspections` xác thực trước khi đọc body, kiểm tra cả request chunked, chạy worker tách process, giới hạn dung lượng/thời gian/RSS; trả ID/hash/phạm vi/status. Nguồn được giữ nguyên, báo cáo JSON lưu local và tải bằng ID có xác thực. Phiên tạm có chủ sở hữu; dọn khi hoàn tất/hủy/đóng và phục hồi phiên bỏ dở, không xóa thư mục ngoài phạm vi.

- [x] **U2 — Giao diện:** `frontend/src/InspectionWorkspace.tsx`, `frontend/src/Inspection.css`, `frontend/src/inspection-api.ts`, nối điều hướng `frontend/src/App.tsx`; chọn/kéo thả nhiều IFC/PDF, nhãn bộ môn, loại tệp/kích thước/trùng tệp, xóa, chạy tuần tự, tiến trình, hủy/thử lại, xem chi tiết và tải JSON. Giữ hàng đợi khi chuyển trang trong cùng phiên, không lưu hồ sơ vào localStorage. Trạng thái “đọc được/cần xem lại/lỗi”, coverage và giới hạn hiển thị rõ; không suy ra “không xung đột”. Có keyboard/live status, reduced motion và bố cục 375 px không tràn ngang.

- [x] **U3 — Chạy thật trong app Windows:** `scripts/dev.mjs` tự mở API và Vite proxy với token chỉ ở server; `src-tauri/src/backend.rs` quản lý backend đóng gói, handshake endpoint/token qua pipe riêng, dừng đúng child process và dọn phiên. `scripts/build-backend.mjs`, `backend/bim_backend.spec` và cấu hình Tauri bundle Python/IFC/PDF, không bundle Qwen/train/credential. Tauri dùng CSP giới hạn và cho phép kéo thả HTML trong WebView2. Bản Windows đã chạy từ working directory ngoài source khi dev server tắt, dùng bộ xử lý EXE trong resources. Chưa thử quy trình cài mới bằng NSIS hoặc máy Windows khác.

- [x] **U4 — Xác minh và bàn giao phạm vi đầu vào:** kiểm thử backend, MongoDB thật, UI upload IFC/PDF qua API thật, lỗi/hủy/thử lại và đóng app; build NSIS 0.2.0 và chạy app đóng gói, lưu bằng chứng dưới đây. Browser plugin không có trong phiên; dùng Playwright/Chromium và WebView2 CDP local. Test UI tự sinh dữ liệu tổng hợp trong thư mục mới bằng `frontend/tests/make_inspection_fixtures.py`, không cần hồ sơ người dùng và không ghi đè dữ liệu. Chỉ cập nhật kế hoạch này và README cách chạy.



Giới hạn đầu tiên: tối đa 10 tệp trong hàng đợi; IFC 100 MiB/tệp, PDF 25 MiB/tệp; mỗi worker tối đa 120 giây, kiểm soát RSS (IFC 3 GiB, PDF 1,5 GiB) và xử lý tuần tự. IFC trả thống kê toàn bộ phần đã đọc và mẫu chi tiết tối đa 20 cấu kiện/100 chẩn đoán, có cờ rút gọn. PDF xử lý tối đa 20 trang, mẫu chữ tối đa 2.000 ký tự/trang, không OCR; số trang tổng và chưa xử lý được báo rõ. Upload ở bước này là xử lý local, chưa tích hợp R2; chưa căn khớp hoặc xem mô hình IFC tải lên trong viewer 3D.



| Xác minh 0.2.0 | Kết quả và bằng chứng |

|---|---|

| API/IFC/PDF/MongoDB | **45 passed** với `BIM_TEST_MONGODB_URI` và `BIM_RUN_DESKTOP_TEST=1`, gồm auth trước body, file thật/hỏng/đổi đuôi, quá dung lượng/chunked, timeout/RSS, coverage, UserUnit, bảo toàn nguồn và dọn phiên bỏ dở. CLI IFC cũ vẫn qua kiểm thử. |

| Giao diện | `npm run test:inspection` qua: upload thật, kéo thả, nhãn bộ môn, PDF partial, JSON download, hủy rồi thử lại ngay, file trùng/quá lớn, chuyển trang và mobile. `npm run test:ui` qua các trang học/bản vẽ/3D hiện có; không có lỗi runtime/console. Ảnh `data/artifacts/inspection/desktop.png`, `mobile.png`. |

| Rust và đóng gói | 1 Rust test handshake qua; `npm run tauri -- build --bundles nsis` qua TypeScript/Vite, PyInstaller và release Rust. Log `data/artifacts/inspection/build-desktop-final.log`; backend build và backend trong resources cùng SHA-256. Không có trọng số AI/torch hoặc credential trong gói runtime đã kiểm tra. |

| EXE backend thật | 1 kiểm thử live desktop API qua với `BIM_BACKEND_EXECUTABLE` trỏ vào EXE trong resources, working directory ngoài source; kiểm tra auth và xử lý IFC/PDF thật. |

| App WebView2 production | `node frontend/tests/inspection-native.mjs` qua khi cổng dev 1420 đã tắt: origin `tauri.localhost`, backend tự khởi động, upload IFC/PDF, đọc chữ PDF, đóng bình thường khi đang xử lý IFC tổng hợp 5.001 tường, API dừng và thư mục phiên tạm được dọn. Bằng chứng `data/artifacts/inspection/native-1793358906716/result.json`, `native.png`. Không có lỗi runtime/CSP/console trong luồng đã thử. |

| Bộ cài bàn giao | `src-tauri/target/release/bundle/nsis/bim_insight_0.2.0_x64-setup.exe`, **46.138.441 bytes (44,00 MiB)**. SHA-256 `e358d502c9eddb92acae999304d81d98638c3b861152e28518b25b8ad0e33166`. Chưa ký số. Manifest kỹ thuật `data/artifacts/inspection/release.json`. |



**Review phần upload:** review độc lập chỉ ra hai lỗi đã sửa và có kiểm thử: đóng app khi worker đang chạy có thể để lại bản sao đầu vào; kích thước PDF bỏ qua UserUnit. Đã thêm thư mục phiên do app sở hữu, dừng cây tiến trình trước khi dọn và phục hồi phiên chết; khổ PDF tính cả UserUnit. UI test cũng phát hiện race khi hủy rồi thử lại ngay; API nay chờ worker cũ dọn xong trước khi nhận lượt kế tiếp. Kiểm thử native đóng khi đang xử lý đã qua sau sửa.



**Phạm vi bàn giao:** sẵn màn hình và bản Windows để người dùng thử IFC/PDF đầu vào. Tệp nguồn thật vẫn chưa được cung cấp; tất cả ca ở đây là tổng hợp. Không dùng kết quả này để nghiệm thu G1/G2/G6, AI chuyên ngành, R2, cài/nâng cấp/rollback hoặc tương thích máy khác. Tiếp tục tuần 2 theo kế hoạch đã duyệt.



**Rà soát nền tảng tuần 1:** đã có review độc lập theo skill `requesting-code-review`. Hai lỗi quan trọng đã được tái hiện bằng kiểm thử trước khi sửa: đầu ra báo cáo có thể ghi đè tệp nguồn/alias và vòng lặp train đếm lượt thay vì đủ cập nhật optimizer. Đã chuyển báo cáo IFC/pilot sang tạo tệp mới độc quyền; vòng train đếm bước optimizer thật, ghi lượt bị bỏ qua và chặn tối đa `2 × max_steps` lần thử. Kiểm thử hồi quy gồm bảo toàn tệp đích/hardlink và tình huống GradScaler bỏ qua bước đầu/toàn bộ bước. Các mục clash chuyên ngành, R2, dữ liệu thật và deploy đầy đủ được giữ ở các tuần tương ứng; không dùng review nền tảng để nghiệm thu các mục đó.



## 13. Sắp xếp source và dữ liệu · yêu cầu 31/10/2026



Mục tiêu: phân rõ frontend/backend/data, giữ nguyên chức năng và dữ liệu hiện có, bổ sung cách chạy ở cuối README. Thực hiện trực tiếp trong workspace người dùng đã chỉ định; không tạo worktree, kế hoạch/spec khác hoặc commit các thay đổi đang có.



- [x] **R1 — Cây thư mục:** React/Vite, tài nguyên, thiết kế và kiểm thử UI vào `frontend/`; nghiên cứu AI vào `backend/research/`; dữ liệu nhập, fixture, model/adapter, báo cáo và cache vào `data/`. Giữ `src-tauri/` cho Windows, `scripts/` cho lệnh điều phối và `docs/` cho kế hoạch duy nhất. Giữ môi trường `.venv*` tại gốc vì môi trường Python đã cài không hỗ trợ di chuyển trực tiếp an toàn. Kiểm tra đường dẫn nguồn/đích nằm trong workspace, không ghi đè khi chuyển dữ liệu.

- [x] **R2 — Nối lại đường dẫn:** npm workspace `frontend`, script dev/build/test, Tauri `frontendDist`, mặc định dữ liệu backend, CLI nghiên cứu, cấu hình model và ignore dữ liệu riêng. Lệnh người dùng tiếp tục chạy từ gốc; app đã cài vẫn lưu dữ liệu tại thư mục người dùng cũ. Không sửa nội dung các hồ sơ, trọng số hoặc báo cáo lịch sử.

- [x] **R3 — Kiểm chứng và hướng dẫn:** build frontend, kiểm thử API/MongoDB/CLI và AI unit, kiểm thử UI với API thật, build Windows và kiểm tra bản đóng gói khi dev server tắt. Xác minh dữ liệu/model đã chuyển, rà soát đường dẫn cũ trong code, thêm cây thư mục và hướng dẫn chạy source/backend/Windows/build/test ở cuối README.



**Kết quả 31/10:** đã chuyển 18 nhóm tệp/thư mục, kiểm tra số tệp và dung lượng trước/sau; không ghi đè đích và không sửa nội dung dữ liệu. Nhật ký `data/artifacts/restructure/relocations.json`. SHA-256 cả ba shard Qwen3-4B và hai adapter khớp cấu hình/báo cáo gốc: `data-verification.json`. Đã rà soát đường dẫn cũ trong code; các đường dẫn trong báo cáo lịch sử được giữ nguyên.



**Kiểm chứng cấu trúc mới:** `npm run build` qua; 45 test backend (MongoDB và live API), 4 test AI unit, 1 test Rust qua; `npm run test:ui` và `npm run test:inspection` qua bằng dữ liệu tổng hợp tự sinh. Đã kiểm tra backend khi working directory là `backend/` vẫn dùng đúng thư mục `data/inspections/` ở gốc. Dev server dừng bằng Ctrl+C và dọn đúng phiên.



**Windows 0.2.1:** build NSIS qua, khoảng 44 MiB; bản 0.2.0 và hash cũ được giữ nguyên. `npm run test:native` qua khi dev server tắt: frontend đã nhúng từ `frontend/dist`, backend đóng gói xử lý IFC/PDF thật, đóng giữa tác vụ dừng API và dọn phiên. Bằng chứng `data/artifacts/inspection/native-1793438309002/result.json`; log và hash mới trong `data/artifacts/restructure/windows-build.log`, `release.json`. Chưa thực hiện cài NSIS trên profile/máy sạch, chưa ký số; không tuyên bố đã nghiệm thu G6.



**Rà soát độc lập:** đường dẫn workspace/CLI, lockfile, ignore dữ liệu và hướng dẫn cuối README đã được review. Sửa lỗi test native tạo thư mục output khi chưa có thư mục cha bằng `mkdir(..., { recursive: true })`, kiểm tra tạo đường dẫn mới và chạy native lại thành công. Các tính năng cũ, độ chính xác AI, kiểm tra xung đột và tích hợp R2 không nằm trong lần sắp xếp này. Không train lại 4B hoặc sửa hồ sơ nguồn.



## 14. Chốt đầu vào DWG/DXF kèm mô hình 3D · 01/11/2026



Người dùng xác nhận giữ mục tiêu kết luận va chạm giữa các cấu kiện bằng 3D, với DWG/DXF là bản vẽ đi kèm. Đây là điều chỉnh hợp đồng đầu vào của đề tài; giữ lịch 12 tuần, mô hình Qwen3-4B và hướng deploy Windows đã duyệt.



**Luồng mục tiêu:** một vùng tải DWG/DXF + IFC → kiểm tra/chuyển đổi local → chọn vùng mặt bằng, tầng và revision → xác nhận căn khớp với mô hình 3D → chạy kiểm tra hình học → liên kết issue về bản vẽ và cấu kiện → AI giải thích/đề xuất → người dùng duyệt và kiểm tra lại.



**Ưu tiên triển khai đã đưa vào tuần 2–4:**



- [ ] Nhận DXF và mở rộng metadata dự án/bộ môn/tầng/revision; kiểm tra layer, block, đơn vị, model space/paper space và phần chưa đọc. IFC tiếp tục là đầu vào 3D được hỗ trợ trước tiên.

- [ ] Nhận DWG gốc và chuyển bản sao sang DXF bằng [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter) local; xác minh đầu ra, hash và trạng thái converter. Giới hạn job, giữ nguyên nguồn và báo thiếu converter rõ ràng. Chưa mặc định bộ chuyển đổi được nhúng vào bộ cài.

- [ ] Viewer CAD + IFC thật, chọn vùng mặt bằng và xác nhận transform/tầng trước khi liên kết issue. Không tự ghép bốn DWG với IFC mẫu khi chưa xác nhận cùng công trình/revision.

- [ ] Kiểm tra clash từ hình học 3D và phạm vi bộ môn có dữ liệu; tệp/vùng/cấu kiện chưa xử lý phải nằm trong coverage báo cáo. Qwen chỉ dùng bằng chứng đã xác minh để giải thích và đề xuất.



**Hiện trạng:** app 0.2.1 vẫn chỉ nhận IFC/PDF. Đã kiểm tra header bốn DWG người dùng cung cấp và đã đọc một IFC thực tế; chưa chuyển/đọc nội dung bốn DWG, chưa xác nhận bản vẽ và mô hình khớp nhau. Bộ đọc IFC đang cần phân biệt đối tượng cha có hình học ở thành phần con với cấu kiện thực sự thiếu hình học; các lỗ mở có mesh rỗng vẫn phải được theo dõi. Những việc này là hạng mục tiếp nhận dữ liệu, không phải bằng chứng đã có clash engine hoặc đã nghiệm thu AI.



## 15. Đợt triển khai tiếp theo · 02/11/2026



Người dùng đã cung cấp bộ Nha02 và yêu cầu bắt đầu bước tiếp theo. Kiểm tra 64 DXF: đọc được, đơn vị mm, không có lỗi audit hoặc Xref; trục XY của mặt bằng tầng 1/2/tum khớp IFC sau quy đổi mm → m. Chưa xác nhận toàn bộ cấu kiện hoặc nghiệm thu căn khớp. MEP mẫu hiện có thiết bị, chưa có tuyến ống/ống gió/máng cáp. Bằng chứng ở `data/artifacts/dxf-review/20261102-ee7a0bb6/` và `data/artifacts/input-review/20261102-6dddd6ac/`.



**Phạm vi đợt này:** mở rộng ô nhập hiện có, viewer DXF/IFC thật và liên kết mặt bằng–tầng có xác nhận. Làm tại workspace hiện tại, giữ thay đổi và dữ liệu cũ; dùng một kế hoạch này để ghi tiến độ. Chưa triển khai clash engine, R2 hoặc AI trong đợt viewer. Giữ Three.js và phong cách retro hiện có; dùng ezdxf đã thử cho CAD và serializer GLB của IfcOpenShell cho 3D.



- [x] **A — Nhập CAD và artifact an toàn:** thêm `backend/app/cad.py`, mở rộng `inspections.py`, `inspection_worker.py`, `main.py`, dependencies/lock/PyInstaller. DXF có metadata, đơn vị, layer, preview theo model space; Unicode được giải mã trên bản trong RAM. Không theo Xref, không nhúng SVG chủ động. DWG chưa có converter phải báo cần chuyển đổi. Test DXF hợp lệ/hỏng/unitless/Xref, giới hạn, auth, artifact và giữ nguồn.

- [x] **B — IFC thật:** mở rộng `ifc.py` để ghi GLB + mapping GUID, tầng/trục và phân biệt đối tượng cha với hình học con. Không lấy lỗ mở làm cấu kiện đặc; thiếu hình học thật vẫn báo. Test GUID/mét/GLB và assembly; giữ API/report cũ.

- [x] **C — Phối hợp trên giao diện:** mở rộng `InspectionWorkspace.tsx`/`inspection-api.ts`; thêm viewer CAD và IFC lazy load, zoom/pan/layer, xoay/zoom/chọn/ẩn mô hình và thông tin cấu kiện theo tệp nguồn. Giữ hàng đợi/hủy/retry và trạng thái partial. Test luồng thật qua Playwright (Browser plugin không khả dụng), desktop/mobile và dữ liệu Nha02.

- [x] **D — Liên kết tầng có xác nhận:** `backend/app/alignment.py` và UI chọn nguồn, tầng, dự án/revision, dịch/xoay. So nhiều trục XY, lưu nguồn/hash/transform/cao độ và phạm vi sau xác nhận; đổi đầu vào vô hiệu xác nhận cũ. Báo trùng GUID ARCH–STR để tránh hiểu là cấu kiện độc lập. Test lệch đơn vị/vị trí/tầng, xác nhận và lưu đọc lại.

- [x] **E — Kiểm chứng và chạy được:** build frontend/backend, test cũ + mới, thử artifact đóng gói Windows khi khả dụng; cập nhật README với cách chạy ở cuối và ghi rõ tính năng chưa hoàn tất. Không ghi một phép đọc file thành “không có xung đột”.



**Kết quả kỹ thuật 0.3.0:** 70 test backend qua, gồm MongoDB local và live desktop API; frontend TypeScript/Vite build qua; UI cũ, kiểm tra hồ sơ và phối hợp đều qua; 1 test Rust qua. Test phối hợp có ẩn mô hình trong lúc GLB đang tải, layer/zoom, chọn GUID/xoay, lưu/tải liên kết và vô hiệu xác nhận sau đổi transform. Review độc lập phát hiện và đã sửa: truy cập ảnh ngoài từ DXF, phạm vi trục bị thiếu, góc lệch nhỏ trên trục dài, visibility bất đồng bộ, IFC thiếu đơn vị và GUID sai. Các lỗi có kiểm thử hồi quy đã quan sát đỏ → xanh.



**Bộ Nha02 trong app:** nhập 3 IFC và DXF mặt bằng kiến trúc tầng 1; mở 30 layer và 487 cấu kiện có thể chọn; so khớp 10/10 trục XY. ARCH: 123 mesh + 8 đối tượng cha, không còn cảnh báo giả; STR: 373 mesh + 81 đối tượng cha, vẫn báo 5 curtain wall thiếu hình học trong tệp STR; MEP: 12 mesh. Cảnh báo 90 GUID chung ARCH–STR được giữ. Hash bốn tệp nguồn trước/sau không đổi. Chỉ kiểm tra đối chiếu, không tự đánh dấu xác nhận công trình/revision thay người dùng. Bằng chứng `data/artifacts/coordination/nha02-1793621895331/result.json`, `workspace.png`; test tổng hợp `ui-1793622073733/`.



**Windows:** bộ cài `bim_insight_0.3.0_x64-setup.exe` khoảng 52,26 MiB. Native WebView2/production CSP dùng frontend và backend đóng gói đọc IFC/PDF/DXF, xem preview/chọn GUID và đóng giữa tác vụ dọn đúng phiên; bằng chứng `data/artifacts/inspection/native-1793622620913/result.json`. Lần chạy trong sandbox không mở được CDP; chạy ngoài sandbox bằng profile/dữ liệu test riêng đã qua. Hash và log ở `data/artifacts/coordination/release-0.3.0.json`, `windows-build-0.3.0.log`. Bộ cài 0.2.1 giữ nguyên hash. Chưa ký số, chưa chạy bộ cài trên profile/máy sạch.



**Giới hạn và phần tiếp theo:** preview CAD chỉ Model space; DXF 3D, Xref, phạm vi trục bị cắt hoặc trục IFC chưa đọc đủ không được tự xác nhận liên kết mặt bằng. Link hiện xác nhận trục XY/tầng với một IFC tham chiếu, chưa phải nghiệm thu mọi cấu kiện/bộ môn hoặc G1 đầy đủ. Hàng đợi ở phiên UI; báo cáo/artifact/link lưu local. DWG chưa chuyển đổi tự động, MongoDB cho phiên bản hồ sơ và R2 chưa tích hợp trong đợt này; clash engine và AI trong app thuộc các bước sau. Chỉ nguồn đã xác nhận và bộ dữ liệu có nhãn phù hợp mới được dùng đánh giá va chạm.



## 16. Kiểm tra hình học 3D khi chưa có tuyến MEP thực tế · 02/11/2026



Người dùng yêu cầu phát triển tiếp và không thể bổ sung IFC có tuyến ống. Giữ Nha02 làm bộ hồ sơ thực tế; không thêm tuyến giả vào hồ sơ này. Bổ sung bộ tổng hợp riêng có IFC/DXF và nhãn phân tích để thử ống–dầm, chứa hoàn toàn, khoảng hở 40 mm, tiếp xúc, lỗ mở có quan hệ IFC và trường hợp AABB chồng nhưng hình học không giao. Nhãn tổng hợp chỉ dùng kiểm thử, không thay nhãn chuyên gia hoặc chứng minh độ chính xác trên công trình thực.



**Thiết kế đợt 0.4:** dùng geometry tree/BVH có sẵn trong IfcOpenShell 0.8.5 cho giao hình học và khoảng hở; không thêm thư viện hình học mới. Lưu bản IFC nhập vào cache local theo SHA-256 để worker có thể chạy lại hình học, giữ nguyên nguồn và không mở API tải IFC gốc. Mỗi lần chạy ghi nguồn/hash, tham số theo mét, loại phép kiểm tra, bằng chứng và coverage. Giao hình học là kết quả cần rà soát thiết kế, không tự coi mọi mối nối là lỗi hoặc mọi quan hệ kết nối là ngoại lệ được duyệt.



**Ràng buộc:** người dùng xác nhận các IFC cùng công trình/revision/tọa độ 3D trước chạy. Nguồn demo được nhận diện theo hash bộ mẫu và tách khỏi nguồn thực; API không cho trộn hai nhóm. Trùng tham chiếu GUID/đối tượng cha–con được thống kê; chưa xác nhận chung tham chiếu thì trả coverage cần xem lại. Hình học thiếu, không kín, giới hạn hoặc tác vụ hỏng/hủy không được hiện “không xung đột”. Khoảng hở 50 mm là tham số thử, không phải quy chuẩn mặc định.



- [x] **A — Bộ mẫu:** `backend/app/demo.py`, test dữ liệu nhãn và API nạp bộ mẫu; tạo IFC nguyên thủy có ống tròn và lỗ mở thật, DXF mặt bằng, GUID/nhãn ổn định. Không sửa `data/inputs/Nha02/`.

- [x] **B — Geometry/rules:** `backend/app/clash.py`, `rules.py`, `backend/tests/test_clash.py`; dùng mesh hợp lệ theo nguồn, giữ cả hình học con khi cha có Body khác, phân biệt giao/tham chiếu trùng/khoảng hở và topology chưa đủ. Lưu điểm bằng chứng, số đo theo đúng ngữ nghĩa và phạm vi đã chạy. Test chứa hoàn toàn, AABB giả, lỗ mở, tiếp xúc, mm/m hỗn hợp, thiếu hình học, khối trùng mặt, alias lồng `IfcRelNests` và cache bị đổi. Số đo từ mesh xấp xỉ; giao bề mặt chưa xác lập xuyên khối được giữ ở nhóm cần xem lại.

- [x] **C — Job/API:** mở rộng `inspections.py`, `__main__.py`, `main.py`, thêm `clash_jobs.py`; cache IFC theo hash, process riêng, timeout/RSS, hủy và cleanup; lưu/tải JSON kết quả có auth. Phiên bản 0.3 thiếu cache yêu cầu nhập lại IFC. Không truy cập đường dẫn do client gửi; chặn trùng byte, trộn nhóm dữ liệu và body JSON quá giới hạn.

- [x] **D — App:** giữ phong cách hiện có; nút dùng bộ mẫu, tách nhóm nguồn thực/demo, chọn 2–5 IFC và kiểu kiểm tra. Thêm bảng kết quả/coverage, hủy, tải báo cáo; chọn kết quả tô sáng/cô lập đúng hai cấu kiện. Có liên kết mặt bằng/tầng đã xác nhận mới đánh dấu vị trí trên DXF; không tự suy ra liên kết mới. Test bằng Playwright; Browser plugin không khả dụng.

- [x] **E — Đánh giá và Windows:** chạy các nhãn tổng hợp cố định, báo precision/recall đúng phạm vi; thử chẩn đoán trên Nha02 với coverage rõ, không xác nhận hồ sơ thay người dùng. Chạy kiểm thử cũ/mới, build bản Windows và native test; giữ bản 0.3.0, cập nhật README cuối file và bằng chứng trong `data/artifacts/clash/`.



Đợt này triển khai nền tảng T4 và phần xem bằng chứng của T5, chưa tuyên bố đạt G2 trên dữ liệu thực; chưa tích hợp Qwen/R2 hoặc tự sửa bản vẽ. Toàn bộ IFC được chọn được kiểm tra theo tọa độ gốc chung, chưa thêm phép dịch/xoay riêng từng IFC hoặc phân vùng mô hình lớn của T6.



**Kiểm chứng kỹ thuật:** 91 test backend qua với MongoDB thật và live API desktop; 1 test Rust qua. Kiểm thử UI cũ, nhập hồ sơ và phối hợp đều qua. Test va chạm chạy API thật cho 2 cặp hard / 4 cặp clearance, tải JSON, chọn đúng hai GUID và pin DXF sau xác nhận; kiểm tra đổi tham số, tách nhóm, partial/failed/hủy/thử lại, desktop/mobile và console. Các ca mô phỏng lỗi UI được tách với phép chạy hình học thật. Precision/recall 100% chỉ tính theo 6 tình huống tổng hợp, không phải theo công trình hoặc chuyên ngành.



Bằng chứng UI mới nhất `data/artifacts/clash/ui-1793633556798/result.json`, `desktop.png`, `mobile.png`, `contained.png`. Chọn một cặp tự cuộn tới mô hình 3D, có tôn trọng reduced motion; cấu kiện có hộp bao lớn hơn được hiển thị bán trong suốt để thấy cấu kiện bên trong. Kiểm thử viewport và hai màu trên ảnh canvas của ca chứa hoàn toàn đã quan sát đỏ → xanh; thay material chỉ trên bản clone và khôi phục khi bỏ chọn. Reviewer kiểm tra lại callback/lifecycle/material, không còn P1/P2. Giao diện giữ phong cách retro và kiểm tra ở 375 px không tràn ngang toàn trang.



Review độc lập phát hiện và đã sửa canonical reference thiếu `IfcRelNests`; regression đỏ → xanh và reviewer kiểm tra lại 3 test liên quan. Bộ DXF mẫu còn được khóa metadata và thứ tự CLASS để SHA-256 ổn định giữa process/Python hash seed; test seed 0/1/17 qua. Backend không thêm dependency mới. Log test `data/artifacts/clash/backend-tests-04.log`.



**Nha02 hiện tại:** STR và MEP đã được người dùng cập nhật so với đợt 0.3; tên MEP hiện là `2_MEP_v01.ifc`. Chẩn đoán mới ở `data/artifacts/clash/nha02-ee88cea6/`: 489 cấu kiện có hình học được đưa vào kiểm tra, 5 thiếu hình học, 9 hình học chưa kín, 316 cặp tham chiếu chung; không có tuyến ống/gió/cáp. Có 1.000 cặp cần xem xét được lưu và cờ giới hạn, gồm giao hình học và bề mặt cần rà soát. Trả `partial/incomplete`, không suy ra 1.000 lỗi thiết kế hoặc độ chính xác. Đây là chạy chẩn đoán với giả định tọa độ phục vụ kỹ thuật, không đánh dấu xác nhận hồ sơ thay người dùng; `user_acceptance=false`, không có metric thực tế. SHA-256 cả ba tệp nguồn trước/sau không đổi.



**Windows 0.4.0:** đã tạo `src-tauri/target/release/bundle/nsis/bim_insight_0.4.0_x64-setup.exe`, 54.846.184 byte (52,31 MiB), SHA-256 `9b85b31b7203e0e7798c1cebd0e0350b54bb262db9612bb2a500dafe3c311038`. Native WebView2/production CSP chạy từ thư mục ngoài source, dev server tắt, dùng backend EXE đóng gói: đọc IFC/PDF/DXF, nạp bộ mẫu, 2 kết quả hard, chọn đúng hai GUID và cuộn tới 3D; ca chứa hoàn toàn nhìn thấy cả ống và khối bao bằng hai màu. Test ảnh canvas có 1.364 pixel đất nung / 96.291 pixel xanh lam. Đóng app khi IFC đang xử lý dừng worker và xóa phiên tạm; không còn tiến trình thử nghiệm.



Bằng chứng native cuối `data/artifacts/inspection/native-1793633952104/result.json`, `native-clash.png`, `contained.png`. Chạy ngoài sandbox với profile/dữ liệu riêng vì CDP WebView2 trong sandbox đã không hoạt động ở đợt trước. Manifest `data/artifacts/clash/release-0.4.0.json` lưu hash, log và phạm vi kiểm chứng; backend đóng gói khớp bản build. Sau kiểm thử hình học/backend, các lần đóng gói cuối chỉ cập nhật frontend và dùng lại backend không đổi. Bộ cài 0.3.0 giữ nguyên SHA-256. Chưa ký số, chưa chạy quy trình cài mới trên profile/máy sạch, chưa publish. README đã cập nhật tính năng và cách chạy ở cuối; chưa tích hợp Qwen/R2 trong app hoặc nghiệm thu G2 thực tế.



## 17. Dự án, lịch sử và dữ liệu gán nhãn · triển khai 0.5



Người dùng đã yêu cầu triển khai ba đầu việc ở lượt tiếp theo: lưu dự án/phiên bản và lịch sử bằng MongoDB; lọc/nhóm/rà soát từng xung đột; mở rộng bộ pilot 50–100 ca. Thực hiện trực tiếp trên workspace hiện tại, giữ thay đổi cũ và nguồn Nha02. Sử dụng kỹ năng writing-plans/executing-plans, TDD và ui-ux-pro-max; phần thiết kế và tiến độ nằm ngay tại mục này, không tạo thêm tài liệu kế hoạch hoặc xin duyệt lại phạm vi đã được yêu cầu.



**Thiết kế:** MongoDB local lưu metadata dự án, phiên bản nhập, lượt kiểm tra, từng issue và từng ca dữ liệu. Tệp gốc/cache/viewer/report tiếp tục nằm trong thư mục managed local; các API chỉ nhận ID. Mỗi phiên bản nguồn logic/revision là bất biến; nhập lại cùng byte trả phiên bản cũ, byte khác cần revision mới. Chế độ phiên tạm 0.4 vẫn dùng được khi không chọn dự án; thao tác dự án gặp lỗi MongoDB phải báo rõ, không âm thầm lưu sang nơi khác. Khi mở lại lịch sử, dùng đúng nguồn/hash/tham số/link của lượt đó, không tự xác nhận một lần chạy mới.



**Ruling:** tiếp tục React/Three.js, FastAPI/PyMongo/IfcOpenShell đã có, không thêm thư viện hoặc dịch vụ. R2 và tích hợp/train Qwen thuộc bước sau; gán nhãn không tự sửa IFC hoặc tự loại giao có chủ ý khỏi bộ máy. Lưu trước tệp managed rồi mới công bố metadata MongoDB; lỗi database có thể để lại cache không được tham chiếu, nguồn và lịch sử đã công bố vẫn nguyên vẹn. Dọn cache/quota có đối soát sẽ làm cùng R2, không xóa tệp đoán là thừa trong đợt này.



**Ruling về dữ liệu:** thêm 60 ca phân tích (10 biến thể hình học × 6 tình huống), tách riêng mẫu 6 ca và Nha02. Đây là một họ mô hình tham số tổng hợp, không giả làm 10 công trình độc lập; mọi biến thể giữ cùng nhóm chia train/test. Nhãn phân tích và nhãn người dùng rà soát lưu riêng; không tự ghi chuyên gia chấp thuận. Nha02 cung cấp tình huống dữ liệu chưa đầy đủ. Chưa dùng các ca này để tuyên bố độ chính xác xây dựng hoặc train AI.



- [x] **A — Lưu và khôi phục dự án:** thêm `backend/app/projects.py`, schemas/context; mở rộng `main.py`, `inspections.py`, `clash_jobs.py`, `alignment.py`. API list dự án/phiên bản/lịch sử có auth và phân trang; lưu nguồn logic/revision/hash, cache cả CAD/PDF đã đọc; bảo vệ revision và dự án khi căn khớp/chạy. Test MongoDB thật, restart, cùng byte/khác byte, DB mất kết nối, ID sai và lẫn dự án/revision. Giao diện dùng `ProjectPanel.tsx`, mở lại đúng report/model/link sau reload.

- [x] **B — Rà soát issue:** nhóm theo cặp nguồn/cấu kiện chính + loại đo, giữ mọi bằng chứng; lọc bộ môn/tầng/loại/trạng thái. Lưu trạng thái cần sửa/giao có chủ ý/thiếu dữ liệu, người rà soát/nhận xét với revision chống ghi đè cập nhật cũ. Mở rộng `ClashWorkspace.tsx`, `inspection-api.ts`, `CoordinationWorkspace.tsx`, thêm `IssueReview.tsx`; test nhãn không tự đóng/loại lỗi, liên kết sai run/project và tải lại không mất nhận xét.

- [x] **C — Pilot và nhãn:** `backend/app/pilot.py` cùng registry trong `demo.py`/`clash.py`; 60 ca có biến thể scale/rotation/vị trí, nguồn/hash/GUID ổn định. Đánh giá và danh sách ca gồm cả âm tính; xem cặp 3D và rà soát nhãn, xuất JSON với nguồn nhãn, nguồn/hash/rule và nhóm chia tập. Test hình học thật ở hai chế độ, nhãn âm tính, thay ngưỡng, hash giữa process và không trộn họ dữ liệu. UI không gọi nhãn phân tích là đã được người dùng/chuyên gia duyệt.

- [x] **D — Kiểm chứng và Windows:** backend cũ/mới, UI full workflow với MongoDB test riêng, reload/khôi phục/model/nhãn/bộ pilot, lỗi và mobile; một reviewer độc lập cuối đợt, sửa lỗi có regression. Build 0.5.0 và native test khi dev server tắt; giữ bộ cài 0.4.0, cập nhật cách chạy cuối README, lưu bằng chứng trong `data/artifacts/projects/`.



**Tiêu chí bàn giao:** tạo/chọn dự án → nhập nguồn/revision → chạy clash → xem/nhóm/lọc/gán nhãn → đóng/mở lại còn đúng hồ sơ, lượt chạy và nhãn → xuất bộ nhãn có truy vết. Dữ liệu lỗi/partial/hủy và ca chưa rà soát giữ đúng trạng thái; không lấy giới hạn 1.000 kết quả làm dấu hiệu đã kiểm tra hết.



**Kiểm chứng source 03/11/2026:** 102 test backend qua với MongoDB thật và live API desktop (`data/artifacts/projects/backend-tests-05.log`). UI dự án chạy trên database `bim_insight_e2e_05_20261102` và thư mục dữ liệu riêng; tạo/chọn lại dự án, nhập pilot, lưu liên kết tầng, chạy hình học, lưu nhãn issue/ca âm tính, xuất JSON, reload đúng nguồn/link/nhãn, pin DXF và 375 px đều qua. Bằng chứng `data/artifacts/projects/ui-1793688630266/`; ảnh desktop/mobile của panel dự án và rà soát đã được xem trực tiếp. LocalStorage chỉ nhớ ID, dữ liệu thực ở MongoDB và thư mục managed. Test mất MongoDB yêu cầu thao tác **Mở phiên tạm** rõ ràng trước khi nhập tiếp.



**Review:** reviewer độc lập xác nhận hai lỗi P2: bộ lọc URL chặn danh sách dự án có query phân trang; phản hồi lịch sử đến chậm có thể ghi danh sách dự án A lên dự án B. Cả hai có regression UI đỏ → xanh (chọn lại dự án sau reload và giữ/chủ động nhả phản hồi A sau khi B đã mở); đã sửa đúng nơi dùng chung và reviewer kiểm tra lại, không còn finding. Các test UI cũ về học tập, nhập IFC/PDF, phối hợp DXF/IFC và va chạm đều qua; log ở `ui-regression-05.log` và `ui-regression-05-followup.log`. Selector kiểm thử ca chứa hoàn toàn đã cập nhật để phân biệt nút xem 3D với nút rà soát mới.



**Baseline pilot:** artifact `data/artifacts/projects/pilot-baseline-05-20261103/` giữ nguồn/hash, hard/clearance và danh sách đủ 60 ca. 120 cấu kiện có hình học, 59/60 ca có hai mesh kín; 9 ca chạm sau xoay được bảo thủ gắn `surface_review`, một ca mesh chưa kín báo thiếu dữ liệu. Cả hai chế độ là `partial`, có 10 ca chưa khớp loại kết quả và độ khớp loại 50/60 (83,3%). Hard: 20 giao + 9 cần rà soát, precision gắn cờ 20/29 (69,0%), recall 100%; clearance: 20 giao + 9 cần rà soát + 6 thiếu khoảng hở, precision/recall gắn cờ 100%. Định nghĩa positive bao gồm ca bị gắn cờ cần xem lại; các số này không phải tỷ lệ lỗi thiết kế đã xác nhận. Mọi ca âm tính và sai khác vẫn có trong JSON/UI. Nhãn phân tích và nhãn người dùng tách riêng; `expert_accepted=false`, chưa có G2 hoặc tập kiểm thử công trình độc lập. Không thay đổi bộ mẫu 6 ca đã khóa hash hoặc tệp gốc Nha02.



**Windows 0.5.0 đã kiểm chứng:** bộ cài `src-tauri/target/release/bundle/nsis/bim_insight_0.5.0_x64-setup.exe`, 54.855.504 byte (52,31 MiB), SHA-256 `dbcd1ce672dcee94a7ccc8b4e875caa48d7c2b822634c809915724ceb7c3fad8`. Chín mục phiên bản thống nhất 0.5.0; 300 tệp runtime backend trong resources khớp bản build. Backend SHA-256 `c838615c22d841b6e844d408f89e6beddcbb706eb6934b8805624bdc6c299197`. Một test Rust qua (`rust-tests-05.log`); build cuối chỉ đóng gói lại frontend sau sửa cuộn, không thay backend đã kiểm chứng. Bộ cài 0.4.0 giữ nguyên SHA-256. Ba IFC Nha02 vẫn khớp hash đợt 0.4 (`input-preservation-05.json`).



Native WebView2/production CSP chạy từ thư mục ngoài source với dev server tắt. Phép thử hồi quy đọc IFC/PDF/DXF, bộ mẫu 6 ca, hai cặp hard và hai màu hiển thị ca chứa hoàn toàn; đóng app giữa lúc xử lý IFC dừng worker và dọn tệp tạm. Bằng chứng `data/artifacts/inspection/native-1793689623644/result.json`, ảnh `contained.png` có 1.364 pixel đất nung / 96.291 pixel xanh lam. Khi thử chọn liên tiếp hai cặp, WebView2 hủy lần cuộn mượt thứ hai; trace ở `native-1793689278212/scroll-diagnostic.json` xác nhận GUID đã đổi nhưng vị trí cuộn dừng. Đã chuyển chọn cặp sang cuộn ngay tới viewer; assertion native giữ nguyên, đỏ → xanh, reviewer kiểm tra lại callback/lifecycle. Hành vi không tạo chuyển động cuộn, phù hợp reduced motion.



Phép thử dự án native riêng ở `data/artifacts/projects/native-1793689723941/result.json`: tạo dự án, nhập bốn tệp pilot, lưu liên kết tầng, chạy kiểm tra, lưu nhận xét issue và nhãn ca âm tính, đóng app bình thường rồi mở lại **cùng profile/data/database test**. Backend mới báo phiên bản 0.5.0, khôi phục đúng ba IFC/DXF/lượt/nguồn/tham số/link/nhãn; xác nhận tọa độ cho lượt mới vẫn chưa đánh dấu, chọn cặp hiện đúng hai GUID và pin DXF. Cả hai lần đóng đều dừng processor, không có lỗi console/runtime. Đã xem ảnh khôi phục trực tiếp. Database test `bim_insight_native_05_1793689723941` tách biệt database làm việc.



Manifest cuối `data/artifacts/projects/release-0.5.0.json` có hash, log và phạm vi kiểm chứng; `cleanup-05.json` xác nhận không còn app/backend/worker/dev server thử nghiệm và các cổng 1420/9326/9327 đã đóng. MongoDB đang có của máy không bị dừng/thay cấu hình. README có hướng dẫn dự án/revision/pilot/nhãn và lệnh chạy ở cuối. **Hoàn tất phạm vi kỹ thuật 0.5**, chưa ký số, chưa chạy quy trình cài mới bằng NSIS trên profile/máy sạch, chưa publish hoặc nghiệm thu chuyên ngành. Qwen/R2 và phục hồi/quota/dọn cache có đối soát thuộc bước sau; không phát sinh upload cloud hoặc train AI trong đợt này.



## 18. Kết nối MongoDB Atlas theo yêu cầu người dùng · 0.5.1



**Yêu cầu và thiết kế:** người dùng chỉ định cluster Atlas đã kết nối trong Compass trên laptop, `cluster0.21qrqqs.mongodb.net`. Thay giới hạn MongoDB loopback của app bằng hỗ trợ thêm Atlas có TLS xác minh chứng chỉ; vẫn giữ local cho kiểm thử và chế độ cũ. Backend Python tiếp tục chạy local, metadata ở database `bim_insight` trên Atlas; IFC/DXF/PDF/GLB và báo cáo vẫn ở thiết bị đến khi tích hợp R2. Dùng lại PyMongo đã cài. Người dùng đã chọn tự nhập URI trong cửa sổ ẩn trên máy; không đưa mật khẩu vào chat/log/Git/bộ cài hoặc lấy credential từ Compass. Cấu hình app riêng được Windows DPAPI bảo vệ theo tài khoản người dùng. Không chuyển hoặc xóa dữ liệu MongoDB local và không đổi cluster, gói dịch vụ hay danh sách IP của Atlas.



**Ruling:** yêu cầu trực tiếp kết nối Atlas thay quyết định local-only trước đây; tiếp tục triển khai tại workspace hiện tại, không xin duyệt lại và không tạo tài liệu kế hoạch khác. Plugin MongoDB Atlas báo tổ chức đã tắt MCP; không thử lại hoặc thay chính sách tổ chức. Kết nối cho ứng dụng dùng driver PyMongo và URI do người dùng tự nhập. URI thật chỉ xử lý trong bộ nhớ; cấu hình lưu lâu dài dùng DPAPI, không nhúng vào frontend/resources. Dùng kỹ năng writing-plans/executing-plans/TDD cho thay đổi này.



- [x] **A — Driver và cấu hình:** cập nhật `backend/app/db.py`, `main.py`, `__main__.py`; test local/Atlas, chặn host ngoài phạm vi và tùy chọn TLS không an toàn, không lộ URI trong lỗi/API. Cấu hình môi trường rõ ràng được ưu tiên; thiếu/mất kết nối Atlas báo lỗi, không tự chuyển sang database khác. Test mã hóa/đọc lại cấu hình Windows và lỗi hỏng tệp.

- [x] **B — Liên kết trên máy:** cấu hình đúng host người dùng chỉ định bằng URI nhập thủ công; database `bim_insight` cho source và bản Windows, xác minh qua backend. Kiểm chứng chỉ đọc, giữ nguyên database khác; trạng thái kết nối trong app chỉ hiện host/database, không hiện credential.

- [x] **C — Kiểm chứng và đóng gói:** sửa nội dung giao diện/README đang ghi local-only; thống nhất phiên bản 0.5.1, giữ bộ cài 0.5.0. Chạy kiểm thử thích hợp và một review độc lập cuối đợt; build, thử app Windows với Atlas rồi đóng/mở lại. Lưu bằng chứng không chứa bí mật trong `data/artifacts/atlas/`, ghi đúng phần kiểm chứng được và phần còn phụ thuộc thông tin truy cập.



**Tiến độ đã kiểm chứng:** 122 test backend qua sau sửa TLS, không skip (`data/artifacts/atlas/backend-tests-051-final.log`). Các test mới bao gồm URI Atlas chuẩn/SRV, tùy chọn TLS, Windows DPAPI, ưu tiên môi trường, tệp cấu hình hỏng không tự fallback, lệnh `--configure-database` nhập URI ẩn và giữ cấu hình cũ khi ping thất bại. Trong sandbox DPAPI báo thiếu khóa hồ sơ (Windows error 2); cùng test chạy ngoài sandbox dưới tài khoản Windows đã qua, không thay đổi phương án bảo vệ. UI dự án/pilot/nhãn/reload và mất MongoDB qua (`ui-051.log`, `data/artifacts/projects/ui-1793695073879/result.json`). Nhãn host/database Atlas trên UI được kiểm tra bằng phản hồi mô phỏng, không gọi đó là kết nối cloud thật.



**Review và regression:** reviewer độc lập phát hiện P1 do `parse_qsl` không tách `;` như PyMongo, có thể lọt tùy chọn tắt xác minh chứng chỉ. Ba regression đỏ ở `red-tls.log`; đã đổi sang parser tùy chọn của chính PyMongo, 20 test cấu hình xanh ở `green-tls.log` và toàn bộ suite 122/122 xanh. Không còn finding khác được reviewer xác nhận. Không nới danh sách host ngoài loopback/Atlas hoặc cho phép bỏ xác minh TLS.



**B — Đã kết nối bằng URI người dùng tự nhập:** người dùng chọn nhập thủ công; không xuất/tái sử dụng mật khẩu Compass. Lần export trước bị **automatic approval review từ chối** vì chưa có ủy quyền rõ việc đọc credential đã lưu; đã chuyển sang cách nhập thủ công người dùng chọn, không thử lại hoặc dùng đường vòng. Lần nhập đầu trả exit code 1 và không lưu cấu hình (`manual-setup-result.json`); không có đủ thông tin để kết luận nguyên nhân cụ thể của lần đó. Kiểm tra DNS và TLS tới cả ba node Atlas đều qua (`network-check.json`). Đã mở cửa sổ nhập ẩn có chẩn đoán mã lỗi an toàn và cố định database `bim_insight`; người dùng nhập lại thành công, ping/đọc dự án qua rồi lưu DPAPI cho source và app Windows. Kết quả `manual-setup-diagnostic.json`, cửa sổ kết thúc exit code 0. Chỉ URI trong bộ nhớ, không ghi plaintext ra tệp hoặc chat. Plugin Atlas vẫn bị tổ chức tắt MCP; không thay chính sách hoặc retry plugin.



**C — Build và kiểm chứng local trước khi nhập URI:** NSIS 0.5.1 tại `src-tauri/target/release/bundle/nsis/bim_insight_0.5.1_x64-setup.exe`, 54.875.825 byte (52,33 MiB), SHA-256 `bb62cb35c3458ce9488e394ad3e49ef78f12c508b1602b1f076241b8283d954e`; 300 tệp backend resources khớp bản build, bộ cài 0.5.0 giữ nguyên hash. Native WebView2/production CSP đã đọc được cấu hình **DPAPI giả trỏ localhost**, hiện đúng host `localhost` trên panel, tạo dự án/pilot/nhãn, đóng/mở lại khôi phục đủ nguồn/link/nhãn. Bằng chứng `data/artifacts/projects/native-1793695583233/result.json`, `data/artifacts/atlas/native-local-051.log`. Test mặc định loại biến URI môi trường khỏi tiến trình để không ghi nhầm lên cluster thật; chỉ dùng cấu hình riêng khi truyền rõ `BIM_TEST_DATABASE_CONFIG`. Phép thử này được phân biệt với kiểm chứng Atlas thật dưới đây.



**Atlas thật đã được xác minh sau khi người dùng nhập URI:** `data/artifacts/atlas/source-connection.json` ghi `/api/ready` và `/api/projects` đều HTTP 200, đúng host `cluster0.21qrqqs.mongodb.net` và database `bim_insight`. App Windows 0.5.1 dùng backend đóng gói, profile/thư mục test riêng, đọc cấu hình DPAPI và truy vấn danh sách dự án thật trên Atlas; đóng/mở lại vẫn hiện đúng host/database, không có lỗi console/runtime và processor dừng sau cả hai lần đóng. Bằng chứng `data/artifacts/atlas/readiness-native-1793697499099/result.json`, ảnh `restored-connection.png` đã xem trực tiếp. Chỉ đọc khi kiểm chứng; không tạo/sửa/xóa bản ghi trên cloud. Database/collection được tạo khi người dùng ghi dự án đầu tiên. Cấu hình nguồn và Windows lưu bằng DPAPI; mật khẩu không nhúng trong bộ cài. Hash installer không đổi sau khi cấu hình. Manifest `data/artifacts/atlas/release-0.5.1.json` đã chuyển sang `atlas_connection_verified`. README mục 3a có cách cấu hình và phạm vi metadata cloud/tệp local. Chưa ký số hoặc thử cài mới trên máy sạch; tệp BIM vẫn local đến khi tích hợp R2.



## 19. Triển khai đến tích hợp R2 và Qwen, sau đó dừng kiểm thử · 0.7



**Phạm vi được yêu cầu:** hoàn thiện luồng dự án đã có với lưu/khôi phục tệp R2 và Qwen3-4B local giải thích/đề xuất từ bằng chứng hình học; kiểm thử end-to-end rồi dừng. Tiếp tục trực tiếp trong workspace hiện tại và tài liệu kế hoạch duy nhất. Không chuyển sang fine-tune bằng nhãn chưa duyệt, tự sửa RVT/DWG hoặc phát hành công khai. Giữ nguồn Nha02 và các giới hạn hình học/định dạng đã công bố ở 0.5.1. Mẫu 6/60 ca vẫn là dữ liệu tổng hợp; 10 ca chưa chắc chắn phải được biểu thị rõ, không lấy nhãn máy làm nhãn chuyên gia.



**Thiết kế R2:** boto3 qua backend local, bucket Standard private, metadata/manifest trong MongoDB. Tệp nguồn, GLB/mapping/preview, báo cáo và liên kết được lưu theo ID/hash bất biến; không nhận bucket/key/đường dẫn tùy ý từ client. Có đồng bộ theo dự án, trạng thái từng tệp, tải lại khi thiếu cache, kiểm tra SHA-256 và đổi tên nguyên tử; cache hợp lệ không GET lại. MongoDB giữ chỗ dung lượng nguyên tử, gồm cả reservation chưa đối soát; lỗi sau upload không tự giải phóng chỗ khi chưa biết object tồn tại hay không. Ngưỡng cảnh báo 7 GB, giới hạn ứng dụng 8 GB; đếm request A/B và retry giới hạn. Các giới hạn này bảo vệ usage do app quản lý, không phải hard billing cap của tài khoản Cloudflare. Không xóa nguồn/revision đã công bố; chỉ xóa object test do đợt kiểm thử tạo trong prefix riêng.



**Thiết kế AI:** dùng model Qwen3-4B đã cache, revision `1cfa9a7208912126459214e8b04321603b3df60c` và hash trọng số đã khóa. Runtime PyTorch/NF4 local trong môi trường AI riêng được cấu hình trên máy; không đóng gói PyTorch/trọng số nhiều GB vào installer hoặc dùng API cloud. Worker được bundle vào app, còn interpreter/model là prerequisite cấu hình riêng. Chạy AI và IFC nặng lần lượt theo cùng slot; timeout/hủy/OOM trả trạng thái chưa có đề xuất. Truy xuất hướng dẫn có ID/nguồn/phiên bản và tài liệu người dùng chọn; giới hạn context theo số đo thực. Đầu ra JSON có 1–3 phương án định tính, dữ liệu thiếu, nguồn trích dẫn và bắt buộc rà soát; reference/số đo gốc do backend gắn từ report bất biến. Không để LLM thay kết luận clash, bịa GUID/số đo, tự di chuyển kết cấu hoặc chạy lệnh. Lưu đề xuất/model provenance riêng với nhãn người dùng. Baseline không được gọi là mô hình đã fine-tune chuyên ngành.



**Ruling:** dùng các stack/dependency hiện có (React/Three, FastAPI/PyMongo/boto3, Transformers/bitsandbytes đã kiểm chứng). Cấu hình R2 nhập trực tiếp trên máy và lưu DPAPI như Atlas; người dùng đã cho biết chưa có bucket/key và cần hướng dẫn tạo. Đã hướng dẫn Standard/private/token Object Read & Write đúng bucket, không tự thao tác checkout hoặc lấy secret của ứng dụng khác. Làm phần độc lập trong khi chờ bucket. Model train gốc 8 GB giữ local; không tự mirror mọi shard/checkpoint lên R2 và vượt ngân sách. Chỉ artifact runtime/adapter được chọn theo ngân sách mới được đồng bộ khi có yêu cầu rõ. Dùng Cloudflare skill/retrieval, writing-plans/executing-plans, TDD và ui-ux-pro-max; một review độc lập cả đợt ở cuối, không giao implementer theo từng task.



- [x] **A — Cấu hình và object store:** tạo `backend/app/settings.py`, `storage.py`; mở rộng CLI setup. Interface `load/save_settings(directory, component)` bảo vệ cấu hình; `StorageService(database, directory, config)` cung cấp status, sync project, ensure local. Test endpoint R2/TLS, không lộ key, quota đồng thời, retry/cancel, checksum, cache hit, cloud lỗi và tệp thiếu.

- [x] **B — Nối dự án/API/UI:** mở rộng `projects.py`, `inspections.py`, `clash_jobs.py`, `main.py` và panel dự án. Manifest MongoDB theo từng tệp/nguồn/revision; phục hồi report/asset/source/link để mở lịch sử hoặc chạy lại. API theo project ID có auth, giới hạn body; thao tác đồng bộ/hủy có trạng thái rõ. Test restore từ thư mục cache mới, không trộn dự án/revision, không có traversal hoặc ghi đè nguồn cũ.

- [x] **C — Qwen và tài liệu:** tạo `ai.py`, `qwen_worker.py`, `retrieval.py` và schemas; runtime local được pin/hash, schema đầu ra/target/citation được kiểm tra trước công bố. Test JSON lỗi, bịa reference/số đo, injection trong tài liệu, model thiếu/hash sai, OOM/timeout/hủy và không có fallback cloud. Dùng bộ ca thật của engine để đo inference; không tuyên bố nghiệm thu độ chính xác chuyên ngành từ ca tổng hợp.

- [x] **D — Giao diện đề xuất:** `AiAdvice.tsx`, API types và panel issue có nguồn/model/trạng thái chờ rà soát. Có tạo/hủy/thử lại/xem đề xuất đã lưu; lưu phản hồi người dùng riêng, không tự đóng issue. Phần kiểm chứng tương tác Qwen thật/bàn phím trong WebView2 thuộc E; responsive dự án 375 px đã qua source UI.

- [x] **E — Kiểm thử và điểm dừng:** round-trip R2 thật ở prefix test, dự án/revision/run/review trên namespace test riêng, tải lại ở cache mới; Qwen3-4B thật trên laptop; regression backend/UI, review và build Windows 0.7.0. Native app chạy khi dev server tắt, sync/restore/advice/restart; giữ installer 0.5.1, cập nhật README cuối file và bằng chứng `data/artifacts/integration/`. Sau các kiểm thử báo kết quả/giới hạn rồi dừng, không triển khai fine-tune hoặc giai đoạn sau.



**Bằng chứng A–D ngày 03/11/2026:** người dùng tạo bucket/token và tự nhập trong cửa sổ ẩn; cấu hình R2, AI lưu DPAPI cho source và app Windows. `storage-green.log` có 17 test storage qua; `storage-api-green.log` có 25 test storage/project qua, gồm restore ở cache mới rồi chạy lại clash. Suite đầy đủ dưới tài khoản Windows thật: `backend-user-profile.log` ghi **154 passed**, không skip; có một warning cache pytest do ACL thư mục cache do sandbox tạo trước đó, không phải lỗi app. Lần chạy sandbox trước đó có ba lỗi DPAPI do không truy cập được khóa hồ sơ Windows; không nới mã hóa để vượt lỗi này. Source UI `ui-offline-green.log` và `ui-projects.log` qua; đã có RED→GREEN cho thông báo MongoDB bị lặp khi panel R2 mount trước khi dự án sẵn sàng. Ảnh/log source dự án: `data/artifacts/projects/ui-1793707152204/`.



**R2/AI thật ở API đã qua:** `data/artifacts/integration/live-1793706577/result.json` xác minh **21 tệp** (IFC/DXF/PDF/DWG, GLB, mapping, preview, report, liên kết), khôi phục ở thư mục cache mới và chạy lại clash cho cùng kết quả. Qwen3-4B NF4 chạy thật với PDF tham chiếu được chọn, output qua validator, feedback tách khỏi nhãn issue; mất khoảng **48,55 giây** gồm hash/nạp/sinh. Lần calibration riêng `qwen-first-validated.json` khoảng 60,62 giây, 12,21 token/s và 2.904.555.520 byte GPU reserved peak. Đây là kiểm chứng kỹ thuật trên bằng chứng tổng hợp của engine, chưa là đánh giá chuyên ngành/G2. Dọn hết 21 object trong đúng prefix test; Atlas trả mã 8000 khi gọi drop database test, nên giữ nguyên quyền kết nối và dọn đúng bản ghi test bằng CRUD được phép. Database test có thể còn collection/index rỗng; không sửa/xóa dự án thật hoặc đổi chính sách Atlas. Bước native Windows/review/build đang thực hiện trong E.



**Ruling A:** reservation dùng tăng bộ đếm quota nguyên tử có điều kiện rồi tạo bản ghi tệp duy nhất; đồng thời cùng tệp được khử trùng, mất điện giữa giữ chỗ và insert có thể đếm thừa nhưng không tự giải phóng dung lượng chưa rõ. Dung lượng ngoài phần app quản lý được đối soát mỗi ngày và cộng bảo thủ. Đây là hạn mức ứng dụng cho database/bucket đang dùng, không phải hạn mức tính phí toàn tài khoản. Nội dung/ETag không được coi là đã xác minh trước khi GET và so SHA-256.



**E — Review độc lập và một lượt sửa:** reviewer `review_r2_qwen_070` đọc toàn bộ increment, không sửa mã/đọc key hoặc gọi cloud. Finding model provenance là Important: Transformers có thể ưu tiên tệp `model.safetensors`, adapter hoặc chat template ngoài manifest. Đã thêm allowlist runtime (chỉ tệp đã pin, `source-manifest.json` và thư mục metadata `.cache`), có 8 ca override RED→GREEN và ca metadata hợp lệ. Finding lưu feedback khi history đang tải ban đầu được reviewer xếp Minor; executor **nâng lên Important** vì có thể khóa chức năng tạo/tải lại đề xuất cho tới khi remount. Đã tái hiện bằng Playwright với GET bị giữ chậm, khóa/guard thao tác feedback trong lúc loading, rồi xác minh reload và feedback dùng lại được. `review-provenance-red.log`, `review-provenance-green.log` (**23 test AI qua**), `review-ui-red.log`, `review-ui-green.log`; không giao review vòng hai hoặc sửa thêm minor ngoài phạm vi. Suite sau sửa **163/163 qua, không skip/warning**; bản Windows cuối đã build và kiểm chứng lại với cả hai sửa.



**Các phần reviewer không tự kiểm chứng và quyết định xử lý:**



- Cloud/permissions/billing/cleanup: executor đã kiểm chứng dịch vụ thật ở namespace test; không đổi quyền hoặc cấu hình tính phí. App cap không phải hard cap tài khoản; sai giả định về usage ngoài app có thể phát sinh phí.

- GPU/native restart: dùng bằng chứng thực thi của executor; reviewer chỉ đọc mã. Native trước lượt sửa qua tại `data/artifacts/projects/native-1793707510219/result.json`; bản cuối sau sửa qua tại `data/artifacts/projects/native-1793708715646/result.json`: Qwen thật khoảng 56,60 giây, sync 17/17 tệp và khôi phục mô hình/link/nhãn/feedback khi mở lại với cache trống. Không dùng dữ liệu test này để suy ra độ chính xác chuyên ngành.

- Installer install/upgrade/signing/rollback: chỉ build bộ cài và thử EXE đóng gói trên máy hiện tại, chưa tuyên bố cài mới trên máy sạch/G6 hoặc ký số. Nếu prerequisite máy khác không đủ, AI có thể chưa chạy được.

- Chuyên ngành và prompt injection trong văn bản: validator giới hạn schema/nguồn/target, không chứng minh đúng nghĩa mọi câu do LLM sinh. Đầu ra luôn cần người phụ trách rà soát; chưa coi baseline là nghiệm thu chuyên ngành.

- Geometry/DWG/OCR/training/tự sửa CAD: giữ đúng phạm vi đã chốt. Những mục chưa triển khai vẫn chưa được tính hoàn thành; dữ liệu chưa đủ có thể làm kết luận va chạm chỉ áp dụng một phần.

- Nha02 và installer cũ: executor kiểm tra lại SHA-256 ba IFC và bộ cài 0.5.1, khớp các hash đã ghi ở mục trước; không sửa tệp nguồn.

- Suite tổng thể: reviewer không chạy lại; executor đã chạy backend/UI/native bản cuối và lưu log. Tất cả kiểm tra yêu cầu đã qua để đánh dấu E; không có finding Minor còn hoãn từ review này.



**Lỗi thao tác đóng gói:** lần đầu EXE đã build nhưng bước NSIS gặp Windows file lock khi app test đang mở; không coi lần đó là có bộ cài thành công. Các lần tạo bộ cài và mở native tiếp theo phải thực hiện tuần tự, chờ lệnh bundle kết thúc rồi mới mở app.



**E hoàn tất và dừng ngày 03/11/2026:** `data/artifacts/integration/release-0.7.0.json` có trạng thái `integration_verified`. Backend **163 passed** (`backend-final.log`), Rust **1 passed**, source UI smoke/inspection/coordination/clash/projects/offline và AI cancel/retry/feedback/history reload/375 px qua. Qwen native sau sửa đo **56,60 giây** gồm kiểm hash/nạp/sinh, **12,25 token/giây**, GPU reserved peak **2.904.555.520 byte**. Native dùng production CSP và backend đóng gói, tắt dev server; đóng/mở hai lần, cache mới lấy mô hình từ R2 và khôi phục đúng run/link/nhãn/feedback, không lỗi console/runtime. Đã xem trực tiếp ảnh Qwen/R2/375 px. Thử API riêng trước đó bao phủ cả PDF/DWG cùng RAG PDF, 21 tệp và chạy lại clash ở cache mới.



**Bộ cài:** `src-tauri/target/release/bundle/nsis/bim_insight_0.7.0_x64-setup.exe`, **71.210.675 byte (67,91 MiB)**, SHA-256 `9fd892ccd0b91a678e2d978a7398927b4a7a406e606009ee74304ea30e081372`. EXE được test có SHA-256 `25a972ec12beded57bcae0652b77dacee641122a4d7153980c55d849f659245d`; **2.257 tệp backend resources** khớp nguồn build, worker/manifest Qwen khớp source, không bundle key/DPAPI/trọng số AI. Bộ cài 0.5.1 và ba IFC Nha02 giữ nguyên hash. Bộ cài chưa ký số, chưa thử cài mới trên máy sạch; chưa nghiệm thu G6 hoặc AI chuyên ngành. Không commit/push/publish hoặc tự sửa bản vẽ.



**Dọn test:** đã xóa đúng 21 object của API round-trip và 17 object mỗi lần native (trước/sau sửa), cùng bản ghi test theo project/namespace tương ứng; không xóa nguồn/local artifact kiểm chứng hoặc dữ liệu thật. `cleanup-native-first.log`, `cleanup-native-final.log` và trường `cleanup` trong kết quả native ghi số lượng. Atlas có thể còn collection/index rỗng của namespace test do không gọi lại thao tác drop database bị từ chối. Giữ cấu hình DPAPI Atlas/R2/AI cho người dùng; trọng số gốc vẫn local. **Dừng tại mốc tích hợp và test theo yêu cầu**, chưa chuyển sang fine-tune/gán nhãn chuyên gia/tự sửa RVT-DWG/phát hành công khai.



**Quyết định chốt workspace:** finishing-a-development-branch áp dụng trạng thái giữ source/bộ cài tại chỗ theo yêu cầu dừng ở test; không cần hỏi lại lựa chọn merge/push hoặc đổi branch. Thay đổi vẫn chưa commit và cùng workspace hiện có; cần giữ bản sao source nếu tiếp tục công việc trên checkout này.



## 20. Sửa lỗi quyền cache khi nhập lại IFC trong source



**Lỗi người dùng cung cấp:** `/api/inspections` trả lỗi ASGI vì `InspectionService.cache_source()` gọi `os.replace()` vào cache IFC đã tồn tại và gặp `PermissionError: [WinError 5]`. Đọc trực tiếp dưới tài khoản chạy app xác nhận ba tệp trong traceback không đọc được; chúng được tạo bằng tài khoản sandbox khác với tài khoản Windows người dùng. Thư mục cache vẫn cho người dùng tạo tệp mới.



**Sửa mã:** `backend/app/inspections.py` kiểm tra kích thước/SHA-256 để tái sử dụng cache đúng nội dung, giữ atomic replace cho cache hỏng hoặc chưa có. Lỗi I/O được chuyển thành HTTP 503 `source_cache_unavailable` với thông báo tiếng Việt trong `frontend/src/inspection-api.ts`. Lưu cache trước khi công bố GLB/mapping để lỗi quyền không để lại artifact hoặc báo cáo hoàn tất giả. Cùng một hàm áp dụng cho IFC/PDF/DXF/DWG và nhánh nhập lại revision đã tồn tại.



**Sửa dữ liệu cache hiện tại:** chỉ cấp quyền Modify cho đúng tài khoản app trên 6 tệp cache do tài khoản sandbox sở hữu, tên/hash hợp lệ, trong `data/inspections/cache/models` và `cache/files`. Dùng DACL-only qua `icacls`, giữ owner và các quyền khác; không đổi chính sách thực thi PowerShell, không cấp quyền rộng toàn workspace hoặc sửa `data/inputs`. Đã kiểm tra lại dưới tài khoản người dùng: 11 tệp cache đọc được và khớp SHA-256; ba IFC gây lỗi tái dùng được mà không ghi đè/đổi mtime (`data/artifacts/cache-fix/actual-user-cache.json`). Chi tiết tệp đã sửa quyền ở `permission-repair.json`.



**Kiểm chứng:** 7 ca regression mới bao phủ bốn định dạng với cache read-only, cache hỏng, lỗi ghi được xử lý và upload IFC lặp lại qua API thật. Trước sửa: 6 fail/1 pass; sau sửa suite backend đầy đủ **170 passed, không skip**, `data/artifacts/cache-fix/full.log`; TypeScript/Vite build qua (`frontend-build.log`). Ba IFC nguồn Nha02 giữ nguyên SHA-256. Đây là bản sửa source theo traceback `.venv`; bộ cài Windows 0.7.0 đã bàn giao ở mục 19 chưa được build lại trong lần sửa này. Dừng rồi chạy lại `npm.cmd run dev` để backend source nạp mã mới, sau đó thử lại các tệp đang báo lỗi.



## 21. Dọn database test còn hiện trong Compass — 04/11/2026



Theo yêu cầu người dùng, đã kiểm tra trực tiếp Atlas và dọn đúng ba database `bim_insight_integration_1793706577`, `bim_insight_native_1793707510219`, `bim_insight_native_1793708715646`. Chúng được tạo riêng cho các lượt thử tích hợp và khôi phục app Windows tại mục 19; lần trước đã xóa bản ghi/object R2 nhưng còn collection/index rỗng nên Compass vẫn hiện tên.



Trước khi dọn, xác nhận cả 33 collection đều có **0 bản ghi**, đối chiếu tên database với bằng chứng test cũ, rồi xóa từng collection rỗng bằng quyền hiện có. Không gọi lại `dropDatabase`, không đổi quyền Atlas hoặc thông tin kết nối. Kiểm tra sau thao tác xác nhận ba tên test không còn trong danh sách database; số bản ghi từng collection của `bim_insight` giữ nguyên, gồm 1 dự án, 5 lượt nhập, 2 lượt kiểm tra và 2.000 issue. Không xóa dữ liệu dự án chính, tệp đầu vào, cache hoặc tệp R2 trong lượt dọn này.



Bằng chứng: `data/artifacts/integration/cleanup-empty-databases-inspected.json` và `cleanup-empty-databases-applied.json`. Script bảo trì chỉ nhận đúng ba tên trên, mặc định chỉ kiểm tra và từ chối xóa khi có bản ghi hoặc collection ngoài danh sách dự kiến. Chưa thay đổi cơ chế tạo/dọn database của các bài test; chạy lại test tích hợp có thể tạo database thử nghiệm mới.



## 22. Bộ báo cáo tiến độ cho buổi kiểm tra thứ Năm — 04/11/2026



Theo thông báo người dùng cung cấp, đã chuẩn bị bộ trình bày tại `data/exports/bao_cao_tien_do_2026-11-05/`: PowerPoint **12 slide có chữ/sơ đồ/số liệu chỉnh sửa được và 12 ghi chú thuyết trình**, PDF slide 12 trang, báo cáo kết quả PDF 3 trang, lời thuyết trình/demo và câu hỏi thường gặp. Ngày 08:00 thứ Năm 05/11/2026 được tạm suy từ thông báo. Theo bổ sung của người dùng, đã cập nhật sinh viên **Trần Nhật Chung**, **MSV 2255010031**, bỏ trường người hướng dẫn và trường lớp còn trống. Đây là đầu ra báo cáo, không tạo kế hoạch triển khai mới.



**Tên đề tài đầy đủ do người dùng cung cấp:** Phát triển phần mềm BIM_Insight hỗ trợ chấm điểm và phản hồi bài thực hành phần mềm ứng dụng BIM/Revit dựa trên nền tảng mô hình ngôn ngữ lớn Qwen3-4B phục vụ công tác đào tạo. Bìa, ghi chú thuyết trình, PDF kết quả và hướng dẫn đã thống nhất tên này. Phần mở đầu/trạng thái/kết luận phân biệt định hướng đào tạo với source hiện tại: kiểm tra xung đột và phản hồi phối hợp làm cơ sở hỗ trợ phản hồi bài thực hành; **chưa có module rubric, thang điểm hoặc đánh giá chấm bài người học**. Lần cập nhật này không triển khai thêm chức năng chấm điểm hoặc thay đổi dữ liệu nghiên cứu.



**Dữ liệu làm cơ sở:** xuất chỉ đọc từ `bim_insight`, giữ nguyên 1 dự án Nha02 và 2 lượt đã lưu; mỗi lượt có JSON gốc, JSON nhãn hiện tại và CSV 1.000 bằng chứng. Hai lượt cùng nguồn không được cộng thành 2.000 lỗi thiết kế độc lập. Nêu rõ partial, thiếu tuyến ống, 316 cặp tham chiếu chung chưa xác minh, bộ môn nguồn đang OTHER và chưa có nhãn rà soát. Kết quả demo 6/pilot 60 tách riêng; không diễn giải ca tổng hợp thành công trình thật. Log 170 test source và phép thử R2/Qwen/native được đối chiếu từ bằng chứng đã ghi nhận, không tuyên bố chạy lại toàn bộ suite hoặc train trong phiên làm báo cáo.



**Ảnh mới:** đã mở source app, khôi phục Nha02/lượt hard đã lưu, xem 3 IFC và chọn cặp cấu kiện; phiên Chromium chặn mọi API ghi, không phát sinh request ghi hoặc lỗi console/runtime. Browser plugin không có trong phiên, dùng Playwright/Chromium hiện có. Tắt tiến trình dev do phiên báo cáo tạo sau khi chụp. Ảnh Qwen/R2 native giữ nguyên từ phép thử ngày 03/11, ghi rõ nguồn/ngày.



**Kiểm tra bàn giao sau cập nhật thông tin sinh viên:** 12 slide render bằng PowerPoint; không phát hiện tràn chữ; PPTX hợp lệ có 171 text run và 12 note; hai PDF lần lượt 12/3 trang có nội dung đọc được. Đã kiểm tra tên đề tài đầy đủ, họ tên/MSV và không còn trường người hướng dẫn hoặc thông tin cá nhân để trống trong tài liệu báo cáo. Hash các tệp nguồn/bản sao khớp, kiểm tra CSV 2.000 dòng của hai lượt và không kèm URI/key/token/DPAPI/trọng số/bộ cài trong gói. `minh_chung/kiem_tra_ban_giao.json`, `MANIFEST_SHA256.json` và `data/artifacts/progress-report-20261104/delivery.json` ghi chi tiết. ZIP toàn bộ ở `data/exports/BIM_INSIGHT_BAO_CAO_TIEN_DO_TRON_BO.zip`, 4.029.982 byte, SHA-256 `828988a6a3ec7fa966176b72f3f44fa864d94c195dcc1f36b048dd01e80ab135`. Không sửa mã app, nhãn dự án hoặc thông tin kết nối; không phát hành hoặc gửi tài liệu cho người khác.

