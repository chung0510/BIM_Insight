> Tài liệu lưu trữ trước ngày 25/12/2026. Hướng dẫn sử dụng hiện hành nằm ở [README gốc](../../README.md). Các kết quả và giới hạn bên dưới thuộc từng mốc lịch sử; không thay thế trạng thái nghiệm thu hiện tại. Đường dẫn trong khối lệnh vẫn tính từ thư mục gốc dự án.

# BIM Insight — Tự kiểm và phản hồi bài thực hành Revit 65

**Luồng RVT gốc · 14/12/2026:** Add-in đã đổi sang **mở RVT → tự kiểm/xuất JSON → vào app chọn chính RVT đó và JSON vừa xuất**. Nếu cần lưu thay đổi, chọn **Lưu vào tệp hiện tại và tiếp tục**; Hủy thì không ghi nguồn. Lệnh tự kiểm không tự chuyển sang bản sao. Đã cài Add-in mới, kiểm Revit thật và nhập/tải/mở lại qua app đạt. [Minh chứng](../../data/exports/revit65_original_source_2026-12-14/README.md). JSON cũ gắn với bản sao vẫn cần đúng nguồn cũ; để dùng RVT gốc hãy tự kiểm và xuất JSON mới bằng Add-in đã cập nhật.

**Cập nhật 14/12/2026 — adapter Revit 500 mẫu đã hoạt động trong app chạy từ source.** Đã kiểm thực tế qua giao diện: một tiêu chí dùng adapter mới, đối chiếu bằng Qwen gốc, hai tiêu chí dùng base và phân tích tổng thể 65 mục; lưu vào Supabase, đăng nhập mới và mở lại đúng model/phiên bản. Điểm và nguồn giữ nguyên. [Minh chứng tích hợp](../../data/exports/revit65_adapter500_integration_2026-12-14/README.md), [biên bản](../../data/artifacts/revit65-adapter500-integration-20261214.json), [bảng tiến độ hiện hành](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md).

**Dùng ngay:** chạy `npm run dev` từ thư mục gốc, mở **Revit 65** → mở lượt tự kiểm → chọn một tiêu chí → để **Tự động theo tiêu chí đã chọn** → **Phân tích bằng Qwen**. Kết quả mới hiển thị **500 mẫu · revit65-feedback-500-20261214**. Chọn 2–8 tiêu chí hoặc **Toàn bộ 65 tiêu chí** dùng Qwen gốc + RAG. Adapter ARCH–STR được giữ riêng. Đây là thử nghiệm nhãn AI; chưa phải xác nhận độ chính xác chấm thiết kế độc lập hoặc bộ cài Windows mới.

**Lịch sử bảng tiến độ 03/12/2026:** đã khóa **5 CAL + 20 TEST**; tiếp tục đóng các gate dữ liệu và nghiệm thu. Xem [bảng bảy giai đoạn và checklist](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md#bảng-tiến-độ-đối-chiếu-kế-hoạch-15-tuần--cập-nhật-03122026).

**Bổ sung đầu ra tuần 1–7 · 03/12/2026:** [kết quả và minh chứng](../../data/exports/revit65_week01_07_2026-12-03/KET_QUA.html), [hồ sơ dữ liệu/dẫn nguồn](../../data/exports/revit65_week01_07_2026-12-03/DATASET.md). Đã xuất bản số liệu nghiên cứu giảm định danh **1.625 dòng/25 công trình**, giữ 25 nhãn AI có căn cứ, 300 điểm rà soát và 118 điểm máy chưa rõ giữ `null`; TEST không vào train. Có hai bộ phiếu chấm độc lập, mỗi bộ 1.625 dòng trống. Kiểm Supabase thật: 7 bảng bật RLS, 98 quyền bảng của hai vai trò công khai bị từ chối, RPC chỉ backend gọi; service role bỏ qua RLS nên quyền theo tài khoản/lớp vẫn do backend kiểm. Lượt Chrome mới qua nhập/xuất, R2 phục hồi cache, giao/nộp/nháp/công bố/phân quyền; EXE vừa build đã chạy thật bằng Tauri/WebView2 qua gateway local. Không dùng các kết quả này thay cho hai giảng viên thật, xác minh đầy đủ phạm vi mô hình hoặc một lượt native–nộp bài liên tục: lần đọc RVT mới bị ngưỡng RAM chặn. Nguồn, rubric, manifest và dữ liệu làm việc có sẵn được giữ nguyên; dữ liệu nghiệm thu đã dọn theo đúng ID.

**Sửa lỗi MongoDB tái diễn · 03/12/2026:** màn hình đăng nhập tự thử lại sau 5 giây khi lỗi tạm thời, thử ngay khi có mạng/quay lại cửa sổ, hủy lượt đọc treo sau 15 giây và dừng kiểm tra khi form đã sẵn sàng. Lỗi xác thực/quyền/cấu hình MongoDB được phân biệt, không tự gửi lại đăng nhập hoặc thao tác ghi. Người dùng đã cho phép và xác nhận quy tắc Atlas `0.0.0.0/0` Active, không hết hạn để tránh phụ thuộc IP mạng động; TLS, xác thực, URI và dữ liệu giữ nguyên. Đã kiểm HTTP Atlas thật trả 200 và giao diện tự phục hồi sau một lỗi 503 được tạo có kiểm soát. Sau khi cập nhật source, khởi động lại dev server một lần để nạp phần backend mới; xem mục 3a về cấu hình và phạm vi bảo mật.

[Biên bản và ảnh kiểm chứng lỗi kết nối](../../data/artifacts/mongodb-reconnect-20261203/KET_QUA.html): trên đúng app `127.0.0.1:1420`, health/tài khoản/readiness đều 200 và form đăng nhập hiển thị. Bảy ca giao diện đạt, gồm deadline thực khoảng 15,8 giây; build đạt. Đối chiếu đủ 845 ca backend qua hai lượt: **836 đạt, 9 bỏ qua**. Lượt đầu gặp một kỳ vọng Revit cũ về Building Story; chỉ sửa kiểm thử để giữ đúng quy tắc tiếp nhận hiện hành và xác nhận M01 sai vẫn 0 điểm, không sửa rule/nguồn. Hai báo cáo thô được giữ; không coi đó là một lệnh chạy toàn bộ đã xanh. Kiểm thử tự phục hồi riêng: `npm run test:account-reconnect` (API giả có kiểm soát, không ghi dữ liệu thật).

**Nghiệm thu app CAL7 mới nhất · 03/12/2026:** [báo cáo và ảnh thật](../../data/exports/revit65_live_acceptance_2026-12-03/KET_QUA.html), [biên bản/checksum](../../data/artifacts/revit65-live-acceptance-20261203.json). **Đã giải quyết đăng nhập 503** sau khi thêm IP hiện tại vào Atlas; API tài khoản và đăng nhập thật thành công. Lượt Chrome đã qua nhập/xuất hồ sơ, giao/nộp, nháp/công bố, phân quyền, R2 khôi phục tệp thiếu cache, Qwen tổng thể lưu Supabase và mở lại. Qwen gốc mất khoảng 102 giây, không đổi điểm/bật adapter; thiếu căn cứ vẫn chưa có tổng /100. Native HTTP → Revit 2027 → 65 mục → Supabase đã đạt ở lượt riêng; lần mở RVT bổ sung bị ngưỡng RAM chặn, nên không coi đây là một lần native–UI liên tục. Đã dọn đúng dữ liệu nghiệm thu; hai tài khoản/bốn dự án và checksum nghiệp vụ gốc giữ nguyên, kiểm lại 25 nguồn/cặp report và 39 tệp minh chứng. Chưa nghiệm thu bản cài trên Windows sạch, tải lớn hoặc độ chính xác chuyên môn trên 20 TEST.

**Kiểm thử thành phần và rà soát CAL trước khi khôi phục Atlas · 03/12/2026:** mở [kết quả, căn cứ và 5 cặp JSON–RVT để nhập app](../../data/exports/revit65_e2e_domain_2026-12-02/KET_QUA_NGHIEM_THU.html). Đã chạy lại CAL7 qua helper native của app với Revit 2027 thật: đủ 65 mục, 48 mục máy đánh giá được, khoảng 90 giây, nguồn giữ nguyên; [biên bản](../../data/exports/revit65_e2e_domain_2026-12-02/native-helper-validation-20261203.json). Đối chiếu riêng dữ kiện đã lưu trên 5 CAL: **206/260 ô kiểm được, 206 khớp, 54 chưa kiểm**; 29 ô trong số đã kiểm được xác nhận chưa đánh giá được. Đây là đối chiếu rule dùng chung dữ liệu extractor, chưa phải độ chính xác chuyên môn độc lập. Công cụ tham chiếu V1 từng dùng sai mã category cửa/cửa sổ; V2 đã sửa theo metadata RevitAPI, không sửa rule/điểm máy. Đã rà 13 mục × 5 CAL, tạo **25 nhãn AI có điểm và 40 mục null** trong sidecar và bản sao JSON nhập app; không sửa 325 điểm rà soát null ở các báo cáo native gốc. Nhãn mới chỉ dùng hiệu chỉnh, không train hoặc đánh giá TEST độc lập. **Qwen3-4B gốc + RAG đã phân tích tổng thể CAL7 thật**, JSON/grounding hợp lệ ngay lần 1, khoảng 108 giây gồm nạp/hash (61 giây sinh nội dung); [biên bản](../../data/exports/revit65_e2e_domain_2026-12-02/qwen-component-20261203.json). Không sửa điểm hoặc thay adapter. Ở mốc kiểm thử thành phần này, Chrome mở UI nhưng đăng nhập còn lỗi Atlas TLS/503; các kiểm thử mới qua tài khoản/R2/Supabase được ghi riêng ngay phía trên.

**Bộ CAL/TEST hiện hành sau khi chạy 1.rvt · 02/12/2026:** đã đọc xong `D:\bổ sung\1.rvt` bằng Revit 2027 và bổ sung **TEST-020**. Hiện **5/5 CAL + 20/20 TEST đã khóa thành viên nguồn**, không còn vị trí thiếu. Giữ nguyên 24 nguồn/vai trò trước đó và tệp gốc 2018; cặp RVT 2027–JSON 2.2/bridge 2.1 đã qua SHA-256 sau đóng nguồn. Mở [bộ hiện hành và cặp RVT–JSON](../../data/exports/revit65_test_final_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [manifest](../../data/datasets/revit65_cal_test_final_2026-12-02/manifest.json), [khóa chia tập](../../data/datasets/revit65_cal_test_final_2026-12-02/split-freeze.json), [audit](../../data/exports/revit65_test_final_2026-12-02/acceptance/acceptance-summary.json), [biên bản kiểm chứng](../../data/artifacts/revit65-test-final-verification-20261202.json). **Giới hạn nguồn TEST-020:** Revit báo tự xử lý family cửa “Deslizante con cubrejuntas” bị `Extrusion is too thin` bằng `Delete Element(s)` khi nâng 2018 → 2027. Chưa xác minh hình học tương đương bản gốc hoặc cấu kiện bị ảnh hưởng; chỉ dùng đúng snapshot 2027 và giữ [cảnh báo chuyển đổi](../../data/exports/revit65_test_final_2026-12-02/private/models/ADD01/conversion-warning.json). Nhật ký quan sát không xác định người đóng cảnh báo; không ghi nhận đó là thao tác tự động của hệ thống. Đây là khóa ứng viên dữ liệu theo API, chưa phải nghiệm thu đủ đề/phase/công năng hay điểm chuẩn. Không thấy trùng với 60 nguồn đã đối chiếu; chưa chứng minh tuyệt đối độc lập kiến trúc. Tệp này đã chấm được 51/52 mục máy; 13 mục rà soát giữ null. Toàn bộ 25 report còn **325 điểm rà soát null**, chưa có MAE/F1/ICC hoặc độ chính xác mới. Ba nguồn bổ sung đọc nền chưa xuất/kiểm ảnh hoặc PDF; cần làm tiếp minh chứng và nhãn CAL, kiểm phạm vi, chuẩn bị điểm đối chiếu trước benchmark TEST. Lượt thử có thu bớt trang RAM của riêng Revit bằng API Windows, giữ ngưỡng bộ nhớ và không đóng ứng dụng khác; đây là minh chứng cho một tệp, chưa phải bảo đảm mọi mô hình. 65 tiêu chí/trọng số/rule giữ nguyên; điểm native của snapshot không được tự đổi. TEST chỉ dùng đánh giá, không train/hiệu chỉnh/chọn checkpoint; đợt này không infer Qwen, kích hoạt adapter, ghi cloud hoặc import bằng tài khoản app thật.

**Lịch sử bổ sung trước khi chạy xong 1.rvt · 02/12/2026:** nhận 3 RVT từ `D:\bổ sung`; đã trích xuất nền và xác thực **2/3**. Giữ 5 CAL và 17 TEST trước đó, bổ sung **2 nguồn**, hiện **5/5 CAL và 19/20 TEST**, còn **1 vị trí**. `2.rvt` = TEST-018, `3.rvt` = TEST-019; `1.rvt` chưa đọc xong vì chạm ngưỡng RAM, chưa chiếm TEST-020. Mở [bộ hiện hành và đúng cặp RVT–JSON](../../data/exports/revit65_test_supplement_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [manifest](../../data/datasets/revit65_cal_test_supplement_2026-12-02/manifest.json), [khóa chia tập](../../data/datasets/revit65_cal_test_supplement_2026-12-02/split-freeze.json), [audit](../../data/exports/revit65_test_supplement_2026-12-02/acceptance/acceptance-summary.json). **Hai nguồn mới được đọc bằng Revit API ở chế độ nền; chưa xuất/kiểm ảnh 3D hoặc PDF.** Dữ kiện native có cơ sở hai tầng và không thấy trùng qua đối chiếu 58 nguồn cũ; đây chưa phải chứng nhận đầy đủ đề hoặc độc lập kiến trúc tuyệt đối. Có **312 điểm rà soát còn null** trong bộ nguồn hiện hành; không có điểm chuẩn hay MAE/F1/ICC mới. Nguồn mới chưa thêm marker; TEST chỉ dùng đánh giá, không train/hiệu chỉnh/chọn checkpoint. Giữ nguyên ba tệp gốc, 65 tiêu chí/điểm máy và toàn bộ gói cũ. [Minh chứng kiểm nguồn/dọn tiến trình](../../data/artifacts/revit65-test-supplement-verification-20261202.json). Để đọc nốt tệp lớn và xuất hình ảnh, cần thêm RAM trống; không hạ ngưỡng an toàn hoặc tự đóng ứng dụng của người dùng.

**Lịch sử tiếp nhận 22 RVT trước đợt bổ sung · 02/12/2026:** đã tiếp nhận **22 RVT** từ `D:\test`, chạy Revit 2027 và kiểm nguồn được **22/22**, xuất **488 PNG và 47 trang PDF** nguyên trạng. Giữ **5/5 CAL** và TEST-001/002 = 27/24; bổ sung **15 nguồn TEST**, hiện có **17/20 TEST**, còn **3 công trình**. Mở [danh sách tại thời điểm tiếp nhận và cặp RVT–JSON](../../data/exports/revit65_test_intake_2026-12-02/BO_CAL_TEST_HIEN_HANH.html), [kết quả từng tệp](../../data/exports/revit65_test_intake_2026-12-02/intake-catalog.csv), [manifest mới](../../data/datasets/revit65_cal_test_2026-12-02/manifest.json), [biên bản khóa](../../data/datasets/revit65_cal_test_2026-12-02/split-freeze.json). Tách riêng các tệp chưa phù hợp/đủ cơ sở phạm vi: **1.rvt, 11.rvt, 12.rvt, 13.rvt, 15.rvt, 21.rvt, 22.rvt**; không lấp slot bằng công trình sai phạm vi hoặc trùng nguồn. Đã đối chiếu lineage với corpus phát triển, CAL và các lần tiếp nhận cũ; sửa bộ so trùng để GUID phiên bản rỗng của RVT cũ không bị xem là cùng công trình. **Building Story không chặn tiếp nhận**; 65 tiêu chí, điểm máy, tệp gốc và các manifest cũ giữ nguyên. Đây là khóa nguồn, chưa phải chứng nhận đầy đủ đề hoặc bộ điểm chuẩn: **286 mục rà soát trong các report native còn null**, chưa có MAE/F1/ICC. Nguồn mới chưa thêm marker, chỉ dùng đánh giá, không dùng train/hiệu chỉnh/chọn checkpoint. Chưa import bằng tài khoản app thật hoặc ghi cloud trong đợt này. [Audit](../../data/exports/revit65_test_intake_2026-12-02/acceptance/acceptance-summary.json) và [minh chứng kiểm nguồn/test](../../data/artifacts/revit65-test-intake-verification-20261202.json) ghi kết quả thực tế. Các gói phía dưới là lịch sử trước phiên bản này.

**Lịch sử chốt CAL/TEST · 01/12/2026:** **5/5 CAL** gồm CAL1, CAL2, CAL5, CAL6, CAL7; **2/20 TEST** gồm 27.rvt và 24.rvt, còn **18 TEST** cần bổ sung. Mở [danh sách đã khóa và đúng cặp RVT–JSON](../../data/exports/revit65_cal_test_2026-12-01/BO_CAL_TEST_DA_CHOT.html), [manifest](../../data/datasets/revit65_cal_test_2026-12-01/manifest.json), [biên bản chia tập theo chỉ đạo người dùng](../../data/datasets/revit65_cal_test_2026-12-01/split-freeze.json). **Building Story không còn chặn tiếp nhận CAL/TEST hoặc khớp template**; M01, toàn bộ 65 tiêu chí, điểm máy và tệp nguồn giữ nguyên. Bộ mới khóa vai trò dữ liệu, chưa chứng nhận đủ công năng, điểm chuẩn hay độ chính xác. TEST không dùng hiệu chỉnh/train/chọn checkpoint; ghi rõ 27/24 đã được xem khi tiếp nhận và có nhận xét AI trước khóa. [Audit hiện hành](../../data/exports/revit65_cal_test_2026-12-01/acceptance/acceptance-summary.json) xác nhận 7 vị trí đã nhận, 18 TEST còn trống; 91 điểm rà soát trong 7 report native còn null và 12 nhận xét AI cũ của 27/24 giữ riêng để tham khảo. Những gói bên dưới là lịch sử trước quyết định chốt này.

**Lịch sử tiếp nhận mô hình từ `D:\CAL` trước quyết định chốt · 01/12/2026:** mở [bộ mô hình, JSON và bản vẽ ban đầu](../../data/exports/revit65_calibration_2026-12-01/MO_BO_HIEU_CHINH.html). Đã chạy Revit 2027 cho **7/7 RVT**; chọn **CAL1, CAL2, CAL5, CAL6, CAL7**, giữ CAL3/CAL4 dự phòng. Năm bản sao marker có 91 PNG và PDF một trang của CAL7; mỗi JSON 2.1 phải nhập cùng đúng RVT 2027 được liên kết. Từng cờ Level, hình học và 52 kết quả máy giữ nguyên khi gắn marker; cả bảy tệp gốc khớp SHA-256. [Manifest tiếp nhận cũ](../../data/datasets/revit65_calibration_2026-12-01/manifest.json) được giữ nguyên làm lịch sử; trạng thái tiếp nhận hiện hành theo bộ CAL/TEST ở trên. CAL4 trùng byte `D:\1\31.rvt`. Chưa train, chưa nhập qua tài khoản app thật, chưa công khai mô hình. Chi tiết tại [kế hoạch](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md#bổ-sung-bộ-hiệu-chỉnh-từ-dcal--01122026).

**Đã gắn marker và xuất bản vẽ nguyên trạng · 01/12/2026:** mở [bộ kết quả mới và các cặp RVT–JSON nhập app](../../data/exports/revit65_marker_original_2026-12-01/MO_KET_QUA.html). Đã chạy Revit 2027 thật cho cả hai bản sao: `27.rvt` có 27 PNG và PDF 9 trang; `24.rvt` có 12 PNG, không có Sheet nên không có PDF bộ tờ. Giữ nguyên chữ/khung tên, hình học, từng cờ Level, 52 kết quả máy và byte hai RVT gốc. Bản 24 có tham chiếu ngoài không tìm thấy, xuất bằng nội dung đã lưu/cache. Trong **Revit 65**, ghép JSON mới với đúng **RVT đã gắn marker** liên kết trong bộ này. 103 test Python và 18 kiểm tra corpus đạt; đây chưa phải lượt import qua tài khoản thật. Marker không làm các lỗi rubric thành đạt; tổng /100 và 14 mục thiếu căn cứ vẫn `null`. Minh chứng/hash ở [biên bản](../../data/exports/revit65_marker_original_2026-12-01/delivery.json).

**Tiếp nhận 27/24 và nhãn AI · 01/12/2026:** [báo cáo và JSON nhập app trước khi gắn marker](../../data/exports/revit65_candidate_intake_2026-12-01/TIEP_NHAN_27_24.html), [Excel 26 mục rà soát](../../data/exports/revit65_candidate_intake_2026-12-01/BIM_Insight_Tiep_nhan_va_nhan_AI_27_24_2026-12-01.xlsx). Người dùng xác nhận được cấp hai mô hình và đây là hai công trình khác nhau. Có 12/26 nhãn AI có điểm, 14 mục còn `null`; giữ nguyên 52 kết quả máy và không có tổng /100. JSON của gói cũ vẫn ghép với RVT 2027 của gói 30/11. Gói marker mới ở trên giữ lại đúng 12 nhận xét AI kèm truy vết nguồn cũ–mới; chưa đưa 27/24 vào train hoặc nhận slot TEST chính thức. Những lượt bị chặn RAM trước đó được giữ làm lịch sử, đã có lượt native thành công tiếp theo.

**Rà soát 14 RVT còn lại trong `D:\1` · 30/11/2026:** [báo cáo có ảnh native](../../data/exports/revit65_D1_review_2026-11-30/RA_SOAT_14_RVT.html) và [Excel từng tệp](../../data/exports/revit65_D1_review_2026-11-30/BIM_Insight_Ra_soat_14_RVT_2026-11-30.xlsx). Đã thử đủ 14, có 11 capture hợp lệ; ưu tiên `27.rvt`, dự phòng `24.rvt`, `31.rvt` còn điều kiện công năng; `7.rvt` cùng nhóm development bộ 04. Các gói RVT 2027–JSON khớp hash nằm trong `data/exports/revit65_D1_review_2026-11-30/private/models/`. Bảy tệp ngoài phạm vi, ba tệp chưa xác nhận vì lỗi native/RAM; chưa nhận slot CAL/TEST chính thức hoặc train mới. Cả 14 bản gốc giữ nguyên SHA-256.

**Chốt đặc tả tuần 1–2 · 30/11/2026:** [đặc tả kỹ thuật V1 trong kế hoạch](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md#chốt-đặc-tả-kỹ-thuật-tuần-12--30112026) thống nhất phạm vi nhà hai tầng, template/quy ước, pipeline, ma trận quyền, schema và rubric. AI chốt kỹ thuật theo ủy quyền; việc kiểm Revit/Qwen thật, dữ liệu độc lập và nghiệm thu sản phẩm được ghi riêng, không suy từ trạng thái đóng đặc tả.

**Chốt phương án còn lại · 30/11/2026:** [bản tổng hợp có nguồn](../../data/exports/revit65_decisions_2026-11-30/CHOT_PHUONG_AN.html) và [Excel tra cứu](../../data/exports/revit65_decisions_2026-11-30/BIM_Insight_Chot_phuong_an_2026-11-30.xlsx) ghi 18 quyết định về dữ liệu/nhãn, 13 mục rà soát, benchmark, Qwen và nghiệm thu; kèm ánh xạ đủ 65 tiêu chí, audit mới 18 RVT và nguồn ứng viên mô hình. Các mục tiêu đánh giá được phân biệt với kết quả đã đo; xem phần tương ứng trong file kế hoạch duy nhất.

**Phạm vi hiện hành · 24/11/2026:** `RVT → Revit 2027/Add-in → 65 điều kiện → điểm và minh chứng → app → Qwen phản hồi`. Giữ 31 tiêu chí bản vẽ/60 điểm và 34 tiêu chí mô hình/40 điểm; Qwen không thay điểm. Luồng IFC ARCH–STR cũ vẫn sử dụng được. [Mục 27](#27-hoàn-thiện-theo-kế-hoạch-15-tuần--24112026) hướng dẫn tính năng mới, template, RVT trực tiếp, RAG, điều chỉnh điểm và gateway Windows. [Báo cáo Word hiện hành](../../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.docx) đối chiếu source với [kế hoạch 15 tuần](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md); tên file kế hoạch cũ được giữ để bảo toàn liên kết.

**Chính sách duyệt hiện hành · 22/11/2026:** người dùng ủy quyền **Codex AI tự rà soát và duyệt trong dự án**, không chờ giảng viên. Bộ 65 tiêu chí/ngưỡng/trọng số/SHA V1 giữ nguyên; chính sách duyệt được ghi riêng. Tự kiểm cá nhân sử dụng các nhận xét có điểm đúng mốc và căn cứ trong JSON; mục chưa đủ minh chứng giữ null, kèm lý do. Người/AI rà soát được ghi rõ, không giả chữ ký hoặc xác nhận kiểm chứng độc lập. Luồng tài khoản/lớp và lịch sử công bố vẫn được bảo vệ theo quyền hiện có.

**Tự kiểm một lần bấm · bản hiện hành:** bấm **BIM Insight → Tự kiểm 65 tiêu chí** là Add-in tự chuẩn bị nguồn nếu cần, chấm và lưu JSON trước khi hiện bảng. Không cần lưu bản sao hoặc kiểm tra lại bằng tay. Chọn **Mở thư mục kết quả** để lấy JSON; bảng ghi RVT phải nhập cùng JSON. Thư mục mặc định **Documents/BIM Insight/Revit Reviews**. Nếu phải tự lưu RVT do mô hình có thay đổi/chưa lưu/phiên bản lệch, tệp gốc được giữ nguyên và phiên Revit tiếp tục trên RVT mới; bảng báo rõ đường dẫn. Mục 23 cuối file hướng dẫn luồng này.

**Bộ 04 đã rà soát:** JSON cũ `D:\BIMInsight-7d8f50f0.json` có `is_modified=true`, `version_matched=false`; giữ lại để đối chiếu. Bộ dùng được: [04-BIMInsight.rvt](../../data/inputs/04/revit2027/04-BIMInsight.rvt), [JSON đã rà soát theo ủy quyền](../../data/exports/revit04_2026-11-22/review-delegated.json), [HTML nhận xét](../../data/exports/revit04_2026-11-22/review-delegated.html). Mục 22 hướng dẫn nhập bộ cố định này.

**Luồng Revit 65 đã tích hợp · 22/11/2026:** vào **Revit 65** trong app để nhập JSON Add-in + RVT/PDF, tự kiểm, nộp theo lớp, chấm 13 mục thủ công, lưu nháp/công bố phản hồi từng phần và xem đề xuất Qwen. MongoDB giữ tài khoản/quyền/lớp/bài nộp; Supabase project **BIM_Grader** giữ kết quả/lịch sử điểm/phản hồi private; R2 giữ tệp. Luồng IFC ARCH–STR hiện có được giữ nguyên. Xem cách chạy và tệp thử ở **mục 21 cuối README**; [kế hoạch hiện hành](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md).

**Bản Duplex phát triển mới:** [RVT đã chỉnh riêng](../../data/inputs/duplex_two_story/reference2027/duplex-two-story-ai-development-reference.rvt), [JSON native mở lại kiểm chứng](../../data/exports/revit_duplex_reference_2026-11-22/native-report-reopened.json), [PDF 11 trang A2](../../data/exports/revit_duplex_reference_2026-11-22/DUPLEX_AI_DEVELOPMENT_REFERENCE_A2.pdf). Máy trả 51 đạt/1 chưa đạt, **75,5/76,5 điểm tự động**, 13 mục chờ rà soát; không có tổng /100. Giữ nguyên nguồn, rubric và 65 ID cấu kiện gốc; không xóa 10 in-place để làm tăng điểm. Đây là bản AI dựng để phát triển, còn lỗi bố trí một số nhãn/chữ và các giả định vật liệu cần rà soát; không phải mô hình chuẩn hay bài của sinh viên.

**Snapshot trước train ngày 22/11:** [manifest](../../data/datasets/revit65_development_2026-11-22/manifest.json) và [readiness](../../data/datasets/revit65_development_2026-11-22/dataset/readiness.json) giữ nguyên 130 bản ghi development từ hai biến thể của **một công trình**. Tại mốc này Revit dùng Qwen gốc. **Trạng thái mới ngày 24/11:** đã train/kích hoạt adapter Revit riêng cho phản hồi một tiêu chí bằng nhãn AI theo ủy quyền; tổng thể hoặc nhiều tiêu chí dùng base và RAG. Đây là thử nghiệm dữ liệu yếu, không thay cho bộ test độc lập. Xem mục 25–27; adapter ARCH–STR vẫn tách riêng.

**Kiểm chứng mốc 22/11:** luồng một lần bấm có **67 core check/59 test Python liên quan đạt**, build/giao diện bốn vai trò đạt; bốn ca native có JSON hợp lệ ngay trong lượt kiểm tra và qua validator backend. Đợt sửa nhập bộ 04 trước đó có 110 test liên quan đạt và đã xác minh Chromium/API/Mongo/Supabase/R2 thật. Đợt tích hợp đầy đủ trước đó có 579 test đạt/3 skip và chạy Qwen GPU/lưu/mở lại; xem [biên bản](../../data/exports/revit65_rollout_2026-11-22/BAN_GIAO.html). Số test phần mềm không phải độ chính xác chuyên môn của AI.

**AI rà soát theo ủy quyền · 22/11/2026:** đã xem cả 13 mục rà soát trên Duplex bằng 15 hình quan sát Revit và thuộc tính native; chấm được 8 mục, 5 mục còn thiếu bằng chứng. Phần AI đã chấm **2,75/15**; ghép phần máy thành **36,25/83,5 trên 56/65 mục**, chưa có tổng /100. Supabase giữ 8 nhận xét AI và cả 13 quyết định, không sửa điểm máy/nguồn hoặc chuyển thành nhãn chuyên gia. Xem [báo cáo và minh chứng](../../data/exports/revit_duplex_ai_review_2026-11-22/RA_SOAT_13_TIEU_CHI.html), [Excel 65 mục](../../data/exports/revit_duplex_ai_review_2026-11-22/DUPLEX_AI_RA_SOAT_65.xlsx), [đọc lại cloud](../../data/exports/revit_duplex_ai_review_2026-11-22/cloud-verification.json). Bảng nhập chuẩn lưu dữ kiện máy và các nhận xét riêng để giữ lịch sử; giao diện tự kiểm hiện áp dụng thêm `delegated_assessment` từ `local_manual_reviews`, không bắt buộc tài khoản giảng viên duyệt lại.

**Bộ hiện hành · ARCH–STR/Qwen · 17/11/2026:** Knowledge v3 có **13 thẻ/18 nguồn**; bộ V5 có **97 train / 54 development validation**, 16 dạng phản hồi train. Đã train đủ **hai epoch/98 cập nhật**, mỗi epoch dùng đủ 97 mẫu. **Chưa kích hoạt candidate:** chưa đạt điều kiện checklist thiếu bằng chứng ở hai ca; cấu hình app giữ adapter pilot cũ. Adapter mới nằm riêng ở `data/adapters/arch-str-feedback-v2`. Kết quả và lệnh tái lập ở mục 18 cuối README; chưa dùng development validation làm độ chính xác chuyên gia. Mục 16–17 giữ lịch sử JP/pilot ngày 13–14/11.

**Phạm vi luồng IFC · cập nhật 11/11/2026:** thực nghiệm với **02 IFC: một ARCH + một STR** cùng công trình/phương án và hệ tọa độ; DWG/DXF/PDF bổ sung khi có. Tập trung giao hình học, ý đồ thiết kế, tham chiếu chung và phản hồi/chấm bài theo rubric. **MEP là hướng phát triển tiếp theo**, không bắt buộc cho nghiệm thu hiện tại; khả năng xử lý MEP đã có được giữ nguyên. Kế hoạch/Rule/dữ liệu/benchmark hiện hành ở [bản thuyết minh](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md); [bản Word trên máy](../../data/exports/thuyet_minh_2026-11-11/BIM_Insight_Thuyet_minh_phuong_phap.docx) cùng phạm vi. Các kết quả MEP trong biên bản cũ là lịch sử kỹ thuật, chưa chứng minh độ chính xác ARCH–STR.

**Cập nhật source ARCH–STR · 13/11/2026:** đã tích hợp 10 thẻ Knowledge có 13 nguồn gốc, hiển thị nguồn trích dẫn và trạng thái chờ chuyên gia duyệt trong phản hồi Qwen. App hiển thị số nguồn IFC thay vì dùng số tuyến ống để đánh giá một hồ sơ ARCH–STR; không còn yêu cầu dữ liệu MEP cho các cặp xây dựng đã nhận diện. Xem kết quả, bộ ứng viên và cách chạy tại mục 15 cuối README. Bản Word hiện lưu thuyết minh phương pháp ngày 11/11; kết quả thực thi ngày 13/11 nằm trong kế hoạch và biên bản bàn giao.

**Ba không gian theo vai trò · 10/11/2026:** Admin quản trị tài khoản/dịch vụ; giảng viên giao bài có tiêu chí, mở minh chứng và công bố đánh giá; sinh viên tự kiểm tra, nộp hồ sơ và xem phản hồi. Giao diện Người dùng giữ nguyên. Xem luồng sử dụng mới tại mục 13 ở cuối README; tài khoản, cấu hình và hồ sơ hiện có được giữ lại.

**Bản web thử nghiệm Render Free:** xem [hướng dẫn deploy](../../docs/DEPLOY_RENDER.md) và Blueprint [render.yaml](render.yaml). Bản này có giới hạn upload 20 MiB, tệp lưu tạm và chưa có DWG/Qwen/Gmail SMTP.

**Tách giao diện để mở trang trước khi API thức dậy:** xem [hướng dẫn Static Site](../../docs/DEPLOY_STATIC_RENDER.md) và [render-static.yaml](render-static.yaml). Giữ backend hiện có; cấu hình đúng `BIM_FRONTEND_ORIGIN` cho URL frontend mới.

## Kiểm tra DWG/DXF, IFC, PDF và va chạm 3D ngay trong app

**Kết luận tổng thể · Qwen3-4B · 09/11/2026:** mở lượt kiểm tra đã lưu, tìm khung **Kết luận tổng thể** phía trên bộ lọc/bảng rồi bấm **Tạo kết luận tổng thể**. App thống kê mọi cặp đã lưu, kể cả các trang chưa mở; bộ lọc trên bảng không làm đổi phạm vi. Qwen nhận mức tổng hợp và tối đa 6 nhóm tiêu biểu để viết nhận định, ưu tiên xử lý và bước tiếp theo. Số liệu chính xác và giới hạn hình học được hiển thị riêng. Không cần chạy lại IFC hoặc thêm DXF.

Kết luận có lịch sử trong MongoDB (`project_conclusions`), nút tải JSON và mở cặp minh chứng trong 3D. Thay nhãn rà soát sẽ làm bản cũ có cảnh báo cần cập nhật; không sửa lịch sử, kết quả hình học hoặc bộ nhãn. Người có quyền rà soát mới được tạo; thành viên chỉ xem có thể đọc bản đã lưu. Kiểm tra lại phiên đăng nhập/quyền trước khi lưu sau suy luận; xóa dự án xóa cả kết luận. Trong lúc Qwen chạy, app tạm giải phóng viewer và khóa tác vụ IFC/AI khác; có nút hủy.

Đã thử API bằng Qwen thật trên GPU RTX 3050 Laptop với bản sao báo cáo **9.014 cặp** (6.583 giao hình học, 2.431 bề mặt cần rà soát), khoảng **44–46 giây** gồm kiểm hash/nạp/sinh. Giữ trạng thái chưa đủ cơ sở vì hình học chưa kín; không biến số cặp thành số lỗi thiết kế đã xác nhận. UI desktop/375 px đã kiểm tra tạo/hủy/thử lại, JSON, lịch sử, cảnh báo nhãn thay đổi và chọn 3D bằng fixture phản hồi AI; phép thử GPU/API dùng model thật. Bằng chứng tại `.local/run-conclusions-20261109/`. Model gốc NF4 **chưa fine-tune**, kết luận cần người phụ trách rà soát. Áp dụng source mới bằng `Ctrl+C` rồi `npm.cmd start`; chưa build lại bộ cài Windows.

Kiểm chứng cuối phần kết luận: **351 backend tests đạt, 3 skip**, build frontend và hai parser stream đạt; UI desktop/375 px không có lỗi JavaScript. Chạy lại UI bằng `npm.cmd run test:conclusions` với Chromium theo cấu hình kiểm thử hiện có; script dùng database localhost riêng và tự dọn. Biên bản tổng hợp: `.local/run-conclusions-20261109/verification.json`.

**Sửa quyền cache Windows · 09/11/2026:** hai lượt người dùng lưu sau đó bị `clash_geometry_failed` ở Plumbing dù 6.404 cấu kiện đã dựng xong. Nguyên nhân là cache chuyển từ môi trường kiểm thử giữ DACL riêng của `CodexSandboxOffline`; tài khoản Windows chạy app không đọc hoặc thay thế được cache. IFC Plumbing được xác minh dựng thành công với cả 1 và 2 luồng. Đã bỏ cách chuyển cache này, chỉ xóa đúng 5 cache dẫn xuất do sandbox tạo và tạo lại qua luồng cache của app dưới tài khoản Windows thực; không sửa IFC, mapping, báo cáo cũ, tài khoản, cấu hình hoặc dữ liệu MongoDB/R2.

Lỗi đọc/ghi cache thiếu quyền nay được báo riêng bằng `clash_cache_permission_denied`, dừng trước khi dựng lại tốn thời gian và không tự xóa thư mục không có quyền. Giao diện ghi rõ **Kiểm tra trực tiếp IFC · DXF không bắt buộc**. Có thể chạy va chạm khi chỉ nhập các IFC cùng công trình/hệ tọa độ; DXF chỉ bổ sung đối chiếu mặt bằng.

Sau sửa quyền, đã chạy lại đúng 5 nguồn/ID/tham số của lượt người dùng: 18.783 cấu kiện, không thiếu hình học, 557/557 lô, 6.583 giao khối và 2.431 cặp bề mặt cần xem lại. Kết quả vẫn `partial` do 251 mesh chưa kín, không còn lỗi cache. Bộ kiểm thử giao diện xác nhận chạy thật 3 IFC không có DXF và hiển thị đúng thông báo quyền trên desktop/mobile; tình huống lỗi quyền ở UI dùng fixture, còn ACL và bộ Snowdon được kiểm tra dưới tài khoản Windows thực. Minh chứng mới ở `.local/clash-cache-fix-20261109/`; số đo/việc chuyển cache trong biên bản trước bên dưới là lịch sử, không dùng để suy ra quyền truy cập của tài khoản app.

**Dùng lại:** dừng app cũ bằng `Ctrl+C`, chạy `npm.cmd start`, mở dự án hiện tại và bấm **Chạy kiểm tra va chạm**. Không cần nhập lại IFC hoặc thêm DXF. Các lượt lỗi cũ vẫn giữ nguyên trong lịch sử; kết quả mới được lưu thành lượt mới.

Kiểm tra cuối: hai lượt đúng nguồn người dùng cho cùng 9.014 cặp cần xem lại, không thiếu hình học; lượt tạo lại cache 304,7 giây, lượt dùng lại 153,1 giây, RSS cây worker cao nhất khoảng 1,58 GiB. 335 backend tests đạt/3 skip, build và hai parser stream đạt. `npm.cmd run test:cache-permissions` kiểm tra luồng UI không DXF, thông báo lỗi quyền, desktop/mobile và không có lỗi JavaScript. Chi tiết `.local/clash-cache-fix-20261109/verification.json`.

**Phân loại IFC và phạm vi va chạm · 09/11/2026:** bộ đọc phân biệt cấu kiện vật lý, đối tượng cha, lỗ mở và đường/điểm tham chiếu. Chỉ tách riêng proxy có biểu diễn tham chiếu được xác định chỉ gồm đường/điểm, kể cả qua mapped item; không bỏ hàng loạt theo tên hoặc `IfcBuildingElementProxy`. Đối tượng khai báo Body nhưng không có bề mặt/khối vẫn được báo chưa đánh giá. JSON đầy đủ giữ kiểm kê từng đối tượng cùng GUID, loại, trạng thái và nguyên nhân lỗi.

Bước va chạm kiểm kê lại **IFC gốc**, xác minh checksum/đơn vị và chọn cấu kiện độc lập với bản xem GLB. Lỗ mở phải dựng được thể tích kín hợp lệ; lỗ mở lỗi và cấu kiện chủ bị ảnh hưởng được đánh dấu chưa đánh giá, không nhận khối tường chưa khoét làm kết quả đúng. Lô dựng hình lỗi được thử lại từng cấu kiện; phần thất bại còn lại ngăn kết luận đầy đủ. Mesh hở, tham chiếu chung chưa xác minh và giới hạn kết quả vẫn được báo riêng. Ngưỡng giao dưới 1 mm dùng lưới mịn hơn tương ứng; đây vẫn là kiểm tra trên lưới tam giác, không phải chứng nhận thiết kế chính xác tuyệt đối.

Cache hình học dùng policy 4. Khi kiểm tra nhiều IFC, app chuẩn bị cache từng nguồn rồi chỉ nạp **hai nguồn của một cặp** vào cây hình học. Với nhiều hơn hai IFC, mỗi cặp chạy trong tiến trình riêng và kết thúc trước cặp kế tiếp để Windows thu hồi bộ nhớ native. Giữ các giới hạn RAM/thời gian và số liệu đo, không tăng RAM vô hạn. Đủ mọi cặp có hình học mới được coi là hoàn tất; nguồn thiếu hình học hoặc chạm giới hạn vẫn là chưa đầy đủ.

**Áp dụng trên hồ sơ đã nhập:** dừng app cũ bằng `Ctrl+C`, chạy `npm.cmd start`, chọn đúng dự án rồi nhập lại IFC cùng tên nguồn. Cùng nội dung nhưng báo cáo dùng bộ đọc cũ sẽ được xử lý lại thành báo cáo mới; hồ sơ hiện tại cập nhật, lịch sử cũ và checksum nguồn được giữ nguyên. Không cần tạo Revision hoặc xóa dự án. 64 cảnh báo Architecture Snowdon trong bảng ngày 08/11 bên dưới đã được xác định là đường tham chiếu và được tách riêng ở bộ đọc mới.

**Kiểm chứng bản sửa:** cả 5 IFC Snowdon nhập thành công, mở được 5/5 mô hình trong app. Kiểm kê đủ 19.802 đối tượng `IfcElement`: 18.783 cấu kiện vật lý, 64 tham chiếu, 798 phần khoét và 157 đối tượng cha; không thiếu hình học khi chạy va chạm. Lượt hard từ cache trống hoàn tất 684/684 lô so sánh sau 371,7 giây; dùng lại cache mất 151,3 giây và khớp toàn bộ 9.022 bằng chứng/độ phủ. Clearance 1 mm / 50 mm hoàn tất 163,5 giây, thu được 22.559 cặp cần xem xét. RSS đỉnh của cây worker tối đa 1,59 GiB, dưới ngân sách thử 1,75 GiB; đây không phải tổng RAM cả trình duyệt/app. Kết quả giữ `partial` vì 251 mesh chưa kín và có giao bề mặt cần rà soát, không phải lỗi thiếu cấu kiện hoặc bị dừng RAM; các cặp chưa được chuyên gia xác nhận là lỗi thiết kế.

333 kiểm thử backend đạt, 3 ca tùy chọn skip; DPAPI được kiểm tra bằng tài khoản Windows với dữ liệu giả. Build, hai bộ kiểm thử stream và giao diện desktop/mobile đạt: thống kê tham chiếu, JSON đầy đủ, 3D cặp va chạm thật, nhập lại nguồn, mở lịch sử và xóa dự án thử có tệp dùng chung. 5 cache từng được chuyển vào app ở lượt này nhưng chưa được kiểm tra bằng quyền Windows thực; cách chuyển đó đã được sửa trong mục mới ở trên. Không ghi dự án thử vào Atlas/R2; giữ nguyên hồ sơ gốc, tài khoản, cấu hình và trọng số. Minh chứng lịch sử `.local/ifc-coverage-20261109/verification.json`. Chưa benchmark IFC 1–2 GiB, chưa build lại bộ cài hoặc có nghiệm thu chuyên gia.

**Quản lý dự án đơn giản hơn · 09/11/2026:** đã bỏ thao tác chọn/nhập Revision ở dự án, nhập tệp, căn khớp và kiểm tra va chạm. Chọn dự án rồi nhập tệp; bản cập nhật cùng nguồn tự trở thành hồ sơ hiện tại. Nội dung cũ và nguồn/hash của từng lượt kiểm tra được giữ để mở lại lịch sử. Metadata phiên bản cũ vẫn đọc được; các hướng dẫn Revision thủ công trong biên bản lịch sử phía dưới không còn áp dụng cho giao diện hiện tại.

**Xóa dự án:** trong **Dự án và lịch sử**, chọn dự án mình sở hữu → **Xóa dự án** → xác nhận **Xóa toàn bộ dự án**. App xóa hồ sơ đã nhập, GLB/DXF sinh ra, báo cáo, liên kết, kết quả, nhãn/nhận xét, đề xuất AI và metadata gắn với dự án; dọn cache riêng cùng các bản sao R2. Tệp dùng chung được giữ tới khi dự án cuối cùng được xóa. Tài khoản, cấu hình, hồ sơ gốc trong `data/inputs`, trọng số/adapter và bản xuất do người dùng lưu ngoài app được giữ nguyên. Đây là thao tác xóa vĩnh viễn; nếu mạng hoặc tệp đang mở làm gián đoạn, dự án giữ trạng thái chờ xóa để thử lại.

Xóa và đồng bộ R2 được tuần tự hóa qua MongoDB giữa các thiết bị. Khi app báo đang bận, đợi tác vụ kết thúc rồi thử lại; sau một tiến trình bị tắt đột ngột, khóa hết hạn sau tối đa 2 phút. Chi phí dung lượng trong app chỉ giảm một lần cho mỗi blob đã dọn, kể cả khi thử lại sau lỗi. `DeleteObject` không trừ ngân sách A/B nội bộ vì là [thao tác miễn phí của R2](https://developers.cloudflare.com/r2/pricing/).

Đã thử giao diện desktop/mobile: nhập bản sửa cùng nguồn, căn khớp/va chạm không nhập Revision, mở lại lượt cũ, hủy xác nhận bằng Escape và xóa dự án nhưng giữ tệp dùng chung của dự án khác. Đã thử R2 thật với **1 IFC mẫu mới 3.385 byte và 2 dự án thử**: xóa dự án đầu giữ blob, xóa dự án cuối dọn blob/quota; dữ liệu thử được dọn. Không xóa dự án đang làm việc của người dùng. Minh chứng backend/R2 ở `.local/project-lifecycle-20261109/`; kiểm thử trình duyệt dùng MongoDB localhost riêng, ảnh trong thư mục tạm Windows `bim-insight-project-lifecycle-20261109`.

**Sửa nhập IFC Snowdon và tiến độ RAM · 08/11/2026:** worker chỉ nạp phần xử lý cần thiết; tự chọn lô 64/128/512 cấu kiện theo ngân sách RAM, dùng 1–2 luồng và giải phóng mô hình IFC native trước khi tối ưu GLB. Giữ giới hạn an toàn và tham số dựng hình. Trong lúc nhập hoặc kiểm tra va chạm, app tạm đóng trình xem IFC để dành bộ nhớ, sau đó mở lại. Giao diện hiển thị bước xử lý, số đối tượng, RAM worker đang dùng/đỉnh, ngân sách và RAM hệ thống còn trống; cả báo cáo thất bại và JSON tải xuống đều giữ số đo. Đây là RSS được lấy mẫu, không phải toàn bộ RAM của app hoặc bảo đảm đọc mọi tệp trong mọi tình trạng bộ nhớ.

Nhập tệp hỗ trợ tiến độ NDJSON, nhịp phản hồi mỗi 2 giây và báo gián đoạn nếu luồng đã mở mất nhịp 30 giây; API JSON cũ vẫn hoạt động. Đã sửa khôi phục lựa chọn dự án bị xóa để tránh 404, đồng thời giữ đúng tệp người dùng đang chọn khi danh sách dự án tải lại.

Đã thử **5 IFC thật trong `data/inputs/37/MODEL` qua giao diện**, giới hạn worker 0,85 GiB, mở đủ 5/5 mô hình và xuất JSON Architecture đủ 6.393 cấu kiện:

| IFC Snowdon | Thời gian worker | Đỉnh RSS đo được | Cấu kiện đọc được | Kết quả |
| --- | ---: | ---: | ---: | --- |
| Architecture · 92,5 MiB | 116,7 giây | 773,1 MiB | 6.393 | `partial`, 64 cấu kiện chưa dựng được hình học |
| Electrical | 5,8 giây | 188,2 MiB | 2.107 | `completed` |
| HVAC | 8,5 giây | 188,9 MiB | 2.627 | `completed` |
| Plumbing | 28,1 giây | 312,8 MiB | 6.404 | `completed` |
| Structural | 9,5 giây | 148,7 MiB | 1.252 | `completed` |

Đây là bước nhập/xem, chưa phải kết luận va chạm toàn bộ Snowdon. 194 kiểm thử backend liên quan đạt, 3 ca tùy chọn skip; hai bộ kiểm thử đọc luồng, giao diện desktop/mobile và build frontend đạt. Trình duyệt thử sạch không có lỗi JavaScript. File `executors/200.js` có `M_ID` tại vị trí tương ứng trong ảnh thuộc **Urban VPN Proxy 5.14.4**; có thể tạm tắt tiện ích ở `chrome://extensions` rồi tải lại localhost để xác nhận trong trình duyệt đang dùng. Không sửa tiện ích/cấu hình trình duyệt.

Kiểm thử dùng database localhost/thư mục riêng đã dọn, không ghi Atlas/R2 làm việc; checksum cả 5 IFC gốc trước/sau khớp. Minh chứng và ảnh: `.local/snowdon-20261108/verification.json`. Chưa benchmark IFC 1–2 GiB hoặc build lại bộ cài Windows. Để áp dụng source mới, dừng terminal app cũ bằng `Ctrl+C`, chạy `npm.cmd start`, rồi nhập lại Architecture trong đúng dự án; lượt thất bại không khóa phiên bản nguồn.

**Lịch sử dọn dữ liệu · 08/11/2026:** tại thời điểm dọn đã xóa tệp nhập/kết quả/cache test, gồm 4 lượt kiểm tra, 20.956 kết quả và khoảng 2,55 GiB dữ liệu sinh ra; MongoDB không còn dữ liệu dự án và R2 được xác minh rỗng lúc đó. Sau đó người dùng đã nhập bộ Snowdon mới. Giữ nguyên 2 tài khoản, cấu hình, hồ sơ `data/inputs`, trọng số `data/models` và adapter `data/adapters`; 438 tệp được đối chiếu checksum trước/sau đợt dọn. Bản sao tài khoản được mã hóa DPAPI. Biên bản ở `.local/cleanup-20261108-result.json`; tóm tắt kiểm chứng trước đây được giữ trong `.local/cleanup-20261108/`. Các số đo và đường dẫn artifact Office/Timber phía dưới là lịch sử: cache/GLB test đã được dọn, lượt nhập/kiểm tra sau tạo lại.

**Sửa giới hạn bản xem IFC Office · 08/11/2026:** gộp các buffer hình học và accessor giống hệt trong GLB, giữ nguyên từng GUID, phép biến đổi, vị trí đỉnh, chỉ số tam giác, pháp tuyến và vật liệu. Trên HVAC Office 328,6 MiB/47.525 cấu kiện/10.910.233 tam giác, bản xem giảm từ **304,5 MiB xuống 41,4 MiB** và mở được trong ngân sách cũ; không tăng giới hạn RAM/trình xem hoặc giảm chi tiết hình học. Phép kiểm tra va chạm tiếp tục dùng IFC gốc.

Bước nhập dựng tối đa 512 cấu kiện mỗi iterator và giải phóng cache chuyển đổi giữa các lô; một lô lỗi được ghi nhận riêng, các lô sau vẫn được đọc. Lỗi tối ưu GLB giữ lại mapping và bản xem gốc còn hợp lệ. Lượt worker HVAC Office hoàn tất trong **216,36 giây**, đỉnh RSS **3.800 MiB**, ngân sách thử **3,95 GiB**; đây là số đo khi nhập, chưa phải thời gian chạy va chạm hoặc bảo đảm tốc độ cho mọi IFC.

Đã đối chiếu toàn bộ 47.525 cấu kiện trước/sau tối ưu; mở **5/5 mô hình Office, 76.491 cấu kiện** trên giao diện, chọn cấu kiện từng nguồn, xoay/zoom và xem desktop/mobile; xuất JSON đủ 47.525 cấu kiện HVAC. Backend: **278 ca đạt trong sandbox**, **15 ca DPAPI đạt khi chạy lại dưới tài khoản Windows**, 2 ca tùy chọn skip; build frontend đạt. Test chỉ dùng MongoDB localhost riêng; giữ nguyên Atlas/R2, tài khoản và cấu hình làm việc. Minh chứng: `.local/office-viewer-20261108/verification.json`. Các GLB còn nhiều hình học riêng biệt vẫn có thể chạm ngân sách; chưa benchmark IFC 1–2 GiB hoặc đóng gói lại Windows cho bản sửa này.

**Khắc phục RAM và tốc độ va chạm · 08/11/2026:** đọc lưới tam giác/đa giác có sẵn trong IFC bằng bộ đọc mesh, kể cả qua `IfcMappedItem`; chỉ áp dụng khi body không có hình học khác hoặc các feature cắt/bổ sung trên chính nó hay đối tượng cha. Đường cong, khối tham số và Boolean tiếp tục dùng OpenCascade với tham số chia lưới 0,5 mm. Mỗi iterator xử lý tối đa 128 cấu kiện. App dựng và lưu xong từng nguồn trong tiến trình riêng trước khi nạp lưới vào cây kiểm tra, tránh cộng dồn bộ nhớ dựng IFC và bộ nhớ so sánh.

**Đo trên 4 IFC Timber thật:** 12.625 cấu kiện, chế độ giao/khoảng hở với ngưỡng giao 0,1 mm và khoảng hở 10 mm. Lượt chưa có cache mất **211,45 giây**, lượt dùng lại cache **47,99 giây**; RAM cao nhất ghi nhận **2.757 MiB**, dưới ngân sách thử cố định **2,95 GiB**. Hai lượt khớp toàn bộ **14.100 cặp cần rà soát** và coverage; JSON đầy đủ khoảng 16,69 MiB. Báo cáo vẫn là `partial`: 2 cấu kiện nguồn thiếu hình học và 3.250 lưới chưa kín. Đây là kết quả hình học để rà soát, chưa phải lỗi thiết kế đã được chuyên gia xác nhận hoặc kiểm chứng độ chính xác 0,1 mm của công trình.

Cache hình học nằm tại `data/inspections/cache/clash-geometry`, dùng dấu vết IFC, mapping, phiên bản cache/bộ đọc và cấu hình dựng lưới để kiểm tra trước khi dùng lại. Cache hỏng được dựng lại; có khóa tệp giữa các tiến trình khi tạo cache. Cache phiên bản 2 thay thế cách xử lý cũ; chỉ lưu local, không đăng ký backup R2. Trên máy hiện tại đã chuẩn bị đúng 4 cache Timber, khoảng 1,32 GiB; IFC/mapping gốc được đối chiếu SHA-256 và giữ nguyên. Khi dừng vì RAM, báo cáo mới lưu mức sử dụng đo được, ngân sách và thời gian; giao diện phân biệt lịch sử lượt thất bại.

Đã chạy lại bằng chính cache trong thư mục app dưới tài khoản Windows đang sử dụng: **46,12 giây**, không dựng lại nguồn, kết quả/coverage khớp các lượt trên. Các số đo này là bộ kiểm tra hình học local; thời gian mở giao diện, lưu dự án hoặc đồng bộ mạng có thể cộng thêm.

Kiểm chứng: 115 kiểm thử backend đạt, 2 skip; thêm kiểm thử mặt đa giác có lỗ đạt ở cả hai bộ đọc. Giao diện đạt thử tiến độ/hủy/mất kết nối/số liệu RAM; bộ thử năng lực tổng hợp đạt 13 tệp, 6 IFC, 2.204 cấu kiện, 1.100 giao hình học và xuất đủ JSON. 16 mẫu hình học HVAC thật khớp giữa các cỡ lô và khi đọc lại cache. Minh chứng: `.local/clash-memory-20261108/verification.json`. Chưa benchmark IFC 1–2 GiB hoặc đóng gói lại bộ cài Windows cho bản sửa này.

**Phản hồi khi kiểm tra va chạm · 07/11/2026:** app hiển thị mô hình đang dựng, số cấu kiện/lô đã xử lý, thời gian và số bằng chứng đang thu thập. API gửi tiến độ cùng nhịp phản hồi mỗi 2 giây; nếu luồng bị ngắt hoặc mất nhịp 30 giây, giao diện báo mất kết nối và mở lại thao tác. Có giới hạn chờ trước khi nhận phản hồi và giới hạn tổng thời gian. Hủy/đóng kết nối chờ tiến trình worker dừng và dọn thư mục tác vụ. Lượt có kết quả hoàn chỉnh để kết nối HTTP kết thúc bình thường. Bộ kiểm tra dùng 1–2 luồng tùy RAM, giữ OpenCascade/sai số dựng lưới 0,5 mm; JSON lưu dự án/tải xuống giữ định dạng hiện có. Đã thử tiến độ trực tiếp, hủy, ngắt kết nối giữa luồng và kết quả một phần trên giao diện desktop/mobile; kiểm thử worker thật xác nhận không còn tiến trình sau khi hủy.

Đọc/xem IFC và tính va chạm là hai bước khác nhau. Mốc 07/11 đã dừng phép đo ở 15 phút khi còn dựng HVAC; mốc 08/11 phía trên đã chạy hết hình học đọc được của bộ Timber và trả báo cáo với phần thiếu được ghi rõ. Tiến độ kỹ thuật không phải kết luận không có xung đột. Bằng chứng cũ ở `.local/clash-fix-20261107/`; không ghi dữ liệu thử vào Atlas/R2 làm việc.

Bản **0.12.0** nhập DWG và chuyển sang DXF bằng ODA File Converter trên máy; xem layer, tải DXF sau chuyển và lưu nguồn/hash/kết quả trong dự án. Mọi lượt nhập mới yêu cầu dự án và nguồn logic; cập nhật tệp được quản lý tự động; đã bỏ phiên làm việc không gắn dự án cùng các nút sinh bộ mẫu khỏi giao diện/API sử dụng. Giữ phân quyền, cấp tài khoản Excel, đổi mật khẩu bắt buộc, khôi phục Gmail, hồ sơ cá nhân, 14 nhà 3D tương tác, R2 và Qwen local. Hướng dẫn DWG và chạy app ở cuối README.

- Hàng đợi nhập không yêu cầu chọn bộ môn. Backend nhận diện từ tên gốc: ARK/ARCH → Kiến trúc, STRUC/STR → Kết cấu, MEP/HVAC/ELE → Cơ điện; tên không rõ hoặc chứa nhiều nhóm được lưu là OTHER và vẫn được xử lý. Đây là nhãn tổ chức hồ sơ, không xác nhận nội dung hay căn khớp tọa độ.
- IFC: schema, số cấu kiện vật lý, loại/GUID, hình học, bounds theo mét và phần không đọc được; số lỗ mở/phần khoét được thống kê riêng. Màn hình tóm tắt tối đa 20 cấu kiện/100 chẩn đoán; nút Tải báo cáo JSON xuất toàn bộ chi tiết đã đọc, không cắt theo số mẫu trên màn hình. Chi tiết lưu thành asset riêng, được backup/khôi phục cùng dự án.
- PDF: tổng số trang, khổ trang vật lý, xoay trang và mẫu chữ trích xuất trong tối đa 500 trang đầu. Trang chưa xử lý hoặc không lấy được chữ được ghi rõ; chưa có OCR.
- DXF: metadata, đơn vị, layer/block/layout, chữ Unicode và preview Model space; zoom/pan, tìm và bật/tắt layer. Không tự đọc Xref, ảnh hoặc tài liệu ngoài. Đối tượng chưa hỗ trợ, lỗi audit và giới hạn preview được báo rõ. Preview tối đa 200.000 path/64 MiB; bảng layer giữ trạng thái hiển thị của nguồn.
- IFC thật: GLB có GUID theo nguồn, xoay/zoom/chọn cấu kiện, khung dây và bật/tắt từng mô hình. Đối tượng cha có hình học ở thành phần con được thống kê riêng; lỗ mở không được vẽ như khối đặc. Cấu kiện sai GUID hoặc thiếu đơn vị chiều dài không được tự coi là hợp lệ. GLB giữ vertex cục bộ và placement để giảm mất chính xác ở tọa độ lớn; renderer dùng gốc chung cục bộ.
- Liên kết tầng: chọn DXF, IFC tham chiếu, dự án, tầng và dịch/xoay; so nhiều trục độc lập trong sai số 1 mm trên cả hai đầu trục. Phải xác nhận cùng công trình/đúng tầng trước khi lưu liên kết nguồn–hash–transform–cao độ. Thay đầu vào hoặc transform xóa xác nhận đang hiển thị. Đây là phạm vi trục XY/tầng; không xác nhận mọi cấu kiện hoặc toàn bộ các bộ môn.
- Va chạm: giao hình học (hard) và khoảng hở (clearance) bằng lưới tam giác IfcOpenShell, giữ lỗ mở thật; AABB chỉ dùng tìm ứng viên. Chọn kết quả để tới 3D, tô hai màu và cô lập đúng cặp nguồn/GUID; cấu kiện lớn hiển thị bán trong suốt để thấy cấu kiện nằm bên trong. Có gợi ý xử lý theo quy tắc, coverage và báo cáo JSON lưu local; điểm được chiếu lên DXF khi có liên kết đúng nguồn/tầng đã xác nhận.
- Fixture kiểm thử tổng hợp chỉ dành cho bộ test offline, không sinh từ màn hình sử dụng. Báo cáo lịch sử có nguồn tổng hợp vẫn giữ nhãn xuất xứ; không được coi là đánh giá độ chính xác trên công trình thực.
- Dự án: lưu nguồn logic/hash và lịch sử chạy; cùng nội dung mở lại tệp đã lưu, nội dung mới tự cập nhật hồ sơ hiện tại. Mỗi lượt lịch sử dùng đúng nguồn và tham số của lượt đó. Có phân trang, chọn tối đa 200 hồ sơ để phối hợp; một lượt chạy mới vẫn cần xác nhận tọa độ. Trình xem tải lần lượt, ngân sách tổng dữ liệu GLB và ánh xạ 512 MiB; GLB mỗi mô hình tối đa 256 MiB, ánh xạ 64 MiB. Mô hình vượt giới hạn GLB vẫn có thể kiểm tra va chạm nếu ánh xạ và bản nguồn hợp lệ.
- Rà soát: lọc bộ môn/tầng/loại/trạng thái, nhóm theo cặp cấu kiện chính và giữ mọi bằng chứng. Lưu nhận xét/người rà soát/trạng thái riêng với kết quả hình học; cập nhật cũ bị chặn để tránh ghi đè nhãn mới. Xuất bộ nhãn JSON có nguồn/hash/ca âm tính và xuất xứ nhãn.
- Pilot kiểm thử offline: 60 ca phân tích có biến thể kích thước, góc xoay và vị trí. Nhãn người dùng chưa rà soát được giữ tách biệt. Bộ máy hiện báo 10 ca cần rà soát/thiếu dữ liệu, gồm bề mặt chạm xoay và một mesh chưa kín; kết quả là `partial`. Các biến thể thuộc cùng một họ mô hình, không phải 10 công trình độc lập hoặc dữ liệu chuyên gia đã duyệt.
- DWG: tự tìm ODA File Converter đã cài chính thức, kiểm chữ ký nhà phát hành; chuyển bản sao trong tiến trình riêng với tham số cố định, tối đa 10 phút và DXF đầu ra 256 MiB. Lưu DWG gốc, DXF, SHA-256 và phiên bản bộ chuyển; xem/căn khớp bằng luồng CAD chung. Thiếu bộ chuyển hoặc chuyển lỗi được báo rõ, không coi header là kết quả kiểm tra nội dung.
- Tối đa 200 tệp trong hàng đợi; IFC 2 GiB, DWG/DXF 256 MiB, PDF 100 MiB mỗi tệp. Xử lý tuần tự, tối đa 30 phút/tệp hoặc lượt kiểm tra hình học; có thể hủy. Ngân sách worker tối đa 8 GiB, đồng thời không quá nửa RAM vật lý và chừa khoảng 1 GiB RAM khả dụng khi bắt đầu (sàn worker 0,5 GiB). Kiểm tra chỗ trống đĩa trước khi xử lý. Dung lượng tệp được nhận không bảo đảm mọi hình học phức tạp đều xử lý được trên laptop; cần chia phạm vi khi thiếu tài nguyên.

**Tối ưu IFC và kiểm thử bộ 35 · 07/11/2026:** bước nhập dùng geometry iterator hybrid để tái sử dụng hình học lặp, chỉ thử lại riêng đối tượng chưa dựng được; đọc buffer và tính bounds theo lô để giảm cấp phát RAM. Giữ sai số dựng lưới preview mặc định 1 mm; va chạm vẫn dựng lại từ IFC gốc bằng cấu hình riêng 0,5 mm. Chọn Body vật lý, giữ đầy đủ nhiều Body cùng hệ tọa độ và áp dụng cùng quy tắc cho lỗ mở ở bước nhập/va chạm. Lỗ mở vẫn được kiểm tra hình học dù không vẽ thành khối đặc; lỗi được báo thiếu hình học.

**Tăng tốc tiếp:** bước nhập tự chọn 2 luồng khi có ít nhất 2 lõi CPU vật lý và ngân sách worker đạt 2,5 GiB; quyết định trước khi đọc mô hình. Khi ít RAM dùng 1 luồng, giữ nguyên bộ bảo vệ tài nguyên. Benchmark bộ xử lý trên cùng tệp HVAC: 77,6 giây/1 luồng → 42,2 giây/2 luồng; đỉnh RSS tăng từ 1.655 lên 2.066 MiB. Kiến trúc đo được 21,6 giây và Kết cấu 39,0 giây khi dùng 2 luồng. Đã đối chiếu đủ 7.211 cấu kiện HVAC: cùng GUID, tam giác, bounds và dữ liệu mesh/transform GLB theo GUID; không đổi độ chi tiết hoặc cấu hình va chạm. 101 kiểm thử liên quan đạt, 2 skip. Đây là số đo bộ xử lý; thời gian trên giao diện còn phụ thuộc RAM trống, tải CPU và tải 3D. Bằng chứng ở `.local/ifc-fix-20261107/speed-verification.json`.

Đã thử 4 IFC thật trong `data/inputs/35/MODEL` cùng một DWG và một DXF trên giao diện đã build: ARK 36 giây, ELE 4 giây, HVAC 79 giây, STRUC 77 giây; hiển thị 4/4 mô hình và tải JSON đầy đủ. STRUC có 8 đối tượng thiếu hình học ngay trong nguồn nên báo `partial`. Các lượt dev chịu áp lực RAM đã bị chặn ở ARK/HVAC; dùng `npm start` để chạy giao diện đã build cùng backend, giảm bộ nhớ của môi trường phát triển. Chừa khoảng 4–5 GiB RAM trống trước khi thử bộ này. Cả 403 tệp đầu vào giữ nguyên SHA-256; 144 backend tests đạt, 2 skip, kiểm thử giao diện 13 tệp/2.204 cấu kiện/1.100 giao hình học tổng hợp đạt. Chưa benchmark công trình thật 1–2 GiB; bộ cài Windows chưa build lại. Bằng chứng và giới hạn từng lượt ở `.local/ifc-fix-20261107/verification.json` và kế hoạch duy nhất bên dưới.

“Đọc được” và “Đã lưu liên kết tầng” chưa có nghĩa là không xung đột. Lần chạy va chạm cần xác nhận các IFC cùng công trình/hệ tọa độ gốc. Bản này chỉ so giữa các tệp, tối đa 50 IFC/100.000 cấu kiện/50.000 kết quả mỗi lượt; thiếu hình học, bề mặt chưa kín, tham chiếu chung chưa xác minh, giới hạn hoặc lỗi được báo là chưa đầy đủ. Chạm giới hạn kết quả sẽ dừng thu thập, giữ các kết quả đã có và đánh dấu `partial`; danh sách và các nhóm bằng chứng hiển thị 100 mục mỗi trang, JSON xuất toàn bộ kết quả đã lưu. Báo cáo chi tiết/đầu ra worker tối đa 128 MiB, báo cáo dự án tối đa 256 MiB; chạm giới hạn phải chia phạm vi, không được coi là kiểm tra hoàn chỉnh. Bề mặt trùng/giao chưa xác lập mức xuyên khối được đưa vào nhóm cần xem lại. Số đo xấp xỉ từ mesh; chỉ số giao của bộ máy không phải khoảng dịch chuyển tối ưu. Khoảng hở do người dùng chọn, không mặc định là quy chuẩn. Giao có chủ ý và đề xuất Qwen cần người thiết kế xem xét. Qwen hiện dùng model gốc NF4, chưa fine-tune chuyên ngành. Các mô hình trong thư viện học tập vẫn là minh họa.

**Đầu vào mục tiêu đã chốt ngày 01/11/2026:** bản vẽ **DWG/DXF kèm mô hình 3D**, ưu tiên IFC. Bản vẽ dùng để đối chiếu và định vị; mô hình 3D có cấu kiện, đơn vị và cao độ dùng để tính va chạm. Các nguồn cần cùng dự án và xác nhận căn khớp. DWG sẽ được chuyển thành DXF local trên bản sao; Qwen3-4B giải thích/đề xuất từ kết quả hình học. Xem tiến độ trong [kế hoạch 12 tuần duy nhất](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md).

Bản đóng gói tự chạy bộ xử lý local và không cần Python/Node/npm hay nhập token kỹ thuật. Giữ nguyên tệp nguồn; các bản xử lý tạm được dọn khi xong/hủy/đóng app, phiên bỏ dở được dọn khi khởi động lại. IFC đọc được được giữ trong `cache/models/<SHA-256>.ifc` để chạy lại va chạm; CAD/PDF nhập vào dự án có cache riêng trong `cache/files/`. Báo cáo, artifact xem, liên kết và kết quả va chạm lưu trong `reports/`, `assets/`, `links/`, `clashes/` tại `%LOCALAPPDATA%\com.noodt.bim-insight\inspections`. Metadata, nhãn, tài khoản và phiên đăng nhập ở MongoDB local hoặc Atlas theo cấu hình, mặc định database `bim_insight`. Cần sao lưu cả database và thư mục dữ liệu. LocalStorage chỉ giữ preference và sổ tay theo tài khoản/hệ thống; token đăng nhập chỉ nằm trong bộ nhớ. Hàng đợi chỉ giữ trong phiên giao diện; báo cáo 0.3 thiếu cache cần nhập lại IFC. MongoDB cần kết nối để đăng nhập, xác thực quyền và lưu lịch sử. Từ 0.12.0 không còn lựa chọn phiên tạm; mất kết nối dự án sẽ chặn nhập mới và cho phép tải lại/chọn dự án khác.

## Chạy từ source

A Vietnamese BIM workspace with a warm retro architecture-studio design, account roles, private project sharing and interactive Three.js models. Built on React, TypeScript, Vite and Tauri.

```sh
npm install
# Set up the backend .venv below before the first run.
npm run dev
```

Open http://127.0.0.1:1420. `npm run dev` starts both the local processor and Vite; the browser proxy keeps its authentication token on the server. For the desktop app, use `npm run tauri dev` with the Tauri Rust prerequisites installed. `npm run dev:ui` is a UI-only preview without file inspection.

The experience includes two sample lessons, local learning progress, course search, a construction quiz and a notebook with text export. The drawing library contains eight sample sheets across architecture, structure, MEP and 3D perspectives, with filtering, zoom, SVG/image download and links to related models.

Fourteen original procedural residence studies replace the generic decorative houses. The shared Three.js viewer supports orbit/zoom, pause, roof separation, camera presets, wireframe and component selection. Authentication, four role dashboards and seven workspace pages use distinct residences. Gallery posters are rendered from the same geometry, bundled locally and used as fallback if WebGL is unavailable. These are artistic massing studies; uploaded IFC models and engineering checks are separate.

Notes and workspace preferences are stored on the current device under the signed-in account. Library drawings and procedural models are illustrations; real project files are opened in the inspection workspace.

```sh
npm run build
npx playwright install chromium
npm run test:ui
npm run test:inspection
npm run test:coordination
npm run test:clash
```

Use the isolated test-server and account setup in section 8 before UI tests; never use the working database. An existing Chromium executable can be supplied through `PLAYWRIGHT_CHROMIUM_EXECUTABLE`. Checks cover roles, sharing, drawing/3D interactions, account-scoped notes, inspection and responsive layouts. Evidence goes into the ignored `data/artifacts/` folder.

The single implementation plan is [Kế hoạch triển khai 12 tuần](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). Version 0.8.0 adds real account roles and project access control to private R2 sync/recovery and local Qwen3-4B NF4 advice. Real-project acceptance, specialist fine-tuning and engineering AI evaluation remain pending. Fonts and architectural imagery are bundled locally; the 3D module loads only when opened, with a static image fallback when WebGL is unavailable.

## Local backend — week 1

Use Python 3.12 x64 and either MongoDB Community or your configured Atlas cluster. Run from the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps -e ./backend
.venv\Scripts\python.exe -m app
```

The standalone CLI API binds to `127.0.0.1:8765`. `GET /api/health` reports process status; `GET /api/ready` checks MongoDB. Protected routes require the local Bearer token from the ignored `data/runtime/backend-token` file plus `X-BIM-Session` returned by `/api/auth/login`. Bootstrap/register/login/state require the local Bearer token only; registration always creates User accounts. The normal UI starts its own processor on a free loopback port and supplies both headers. Do not start the standalone CLI separately for normal app use, or expose these tokens.

Authenticated clash endpoints: `GET /api/inspections/demo`, `POST /api/inspections/clashes` and `GET /api/inspections/clashes/{id}`. Requests select inspection IDs, mode, thresholds and explicit coordinate/shared-reference confirmations; arbitrary source paths are rejected. The job verifies cached source hashes and runs in a separate process with the same timeout, memory and cancellation controls as inspection.

Optional environment variables are `BIM_MONGODB_URI` (default `mongodb://127.0.0.1:27017`), `BIM_DATABASE` (default `bim_insight`), `BIM_DATA_DIR` (managed inspection data directory) and CLI `BIM_API_TOKEN` (at least 32 characters). The backend accepts loopback MongoDB or Atlas hosts under `.mongodb.net` with verified TLS; unsafe TLS options are rejected. Explicit URI environment configuration takes priority over the saved Windows DPAPI configuration. The backend rejects unknown browser origins and reports database failures as errors. Uploads use `POST /api/inspections`; authenticated JSON downloads use `GET /api/inspections/{id}/report`.

```powershell
$env:BIM_TEST_MONGODB_URI = 'mongodb://127.0.0.1:27017'
$env:BIM_RUN_DESKTOP_TEST = '1'
.venv\Scripts\python.exe -m pytest backend/tests -q
```

The API/account suite needs local MongoDB. Set `BIM_TEST_MONGODB_URI=mongodb://127.0.0.1:27017` for the optional integration checks and `BIM_RUN_DESKTOP_TEST=1` for the live ephemeral-port processor check. Fixtures use and remove isolated test databases. UI tests need the isolated dev server, `BIM_UI_TEST=1` and test accounts described in section 8; synthetic IFC/PDF fixtures preserve existing source files.

## IFC and AI feasibility checks

These commands generate technical artifacts in ignored directories. Use a new fixture directory; the generator refuses to overwrite existing inputs.

```powershell
.venv\Scripts\python.exe -m backend.research.hardware_probe
.venv\Scripts\python.exe -m backend.research.make_fixture data/fixtures/my-first-house
.venv\Scripts\python.exe -m backend.research.ifc_probe data/fixtures/my-first-house/MEP.ifc --output data/artifacts/week1/ifc-mep.json
```

The IFC probe preserves source files and reports GUIDs, types, world bounds in metres, triangle counts, exclusions and import failures. It does **not** detect clashes. Generated fixtures are labelled synthetic; the pipe is a rectangular envelope and the data has no engineering acceptance. IFC and pilot reports require a new `.json` destination and never overwrite existing files, including hardlink aliases; choose a new report path for each run.

Keep the AI environment separate from the backend:

```powershell
python -m venv .venv-ai
.venv-ai\Scripts\python.exe -m pip install torch==2.11.0+cu128 --index-url https://download.pytorch.org/whl/cu128
.venv-ai\Scripts\python.exe -m pip install -r backend/research/requirements-ai.lock
.venv-ai\Scripts\python.exe -m pytest backend/research/tests -q
.venv-ai\Scripts\python.exe -m backend.research.pilot download --output data/artifacts/week1/qwen-download.json
.venv-ai\Scripts\python.exe -m backend.research.pilot inference --output data/artifacts/week1/qwen-inference.json
.venv-ai\Scripts\python.exe -m backend.research.pilot train --output data/artifacts/week1/qwen-train-1.json --adapter-dir data/adapters/pilot-1
```

The approved `Qwen/Qwen3-4B` revision and weight hashes are pinned in `backend/research/configs/pilot.json`. The full training base downloads about 8 GB into `data/models`; this is local storage, not an R2 upload. Inference/training use only the local files after hash verification and do not execute remote model code. Leave enough disk space and run heavy IFC and AI tasks separately.

The pilot uses ten synthetic missing-data prompts to check runtime behaviour, and 20 optimizer steps to test training feasibility. These prompts are **not expert-labelled research data** and the pilot measures no engineering accuracy. Training succeeds only when optimizer updates occurred, losses are finite, the adapter changed, and its weights survive save/reload. GradScaler skips are counted separately; the loop allows at most twice the requested update count in attempts. OOM, missing dependencies or exhausting that limit produce a failed JSON result. The adapter unit tests use a tiny random Qwen3 model and cannot establish that the full 4B model fits the laptop.

On 30 October 2026, both full Qwen3-4B pilot configurations completed 20 real updates and adapter round trips. The chosen default keeps frozen embedding/head weights in fp16 (`keep_frozen_fp16=true`): observed CUDA allocation peaked at about 2.66 GiB, compared with 4.13 GiB for standard k-bit preparation. Process RSS peaked at about 4.61 GiB and total system RAM usage at 14.22 GiB. These short-prompt, batch-1 results do not guarantee longer-context training or engineering accuracy; run heavy IFC and AI tasks separately. Detailed evidence and remaining deployment work are recorded in the single plan.

To rebuild the Windows app and its IFC/PDF processor (Windows x64, Python 3.12 backend environment and Rust/Tauri prerequisites):

```powershell
npm.cmd run tauri -- build --bundles nsis
Get-FileHash src-tauri/target/release/bundle/nsis/bim_insight_0.4.0_x64-setup.exe -Algorithm SHA256
```

The build runs TypeScript/Vite and PyInstaller before Tauri packages the local processor. Training dependencies and Qwen weights are excluded from this runtime. After building, `node frontend/tests/inspection-native.mjs` generates its own synthetic IFC/PDF inputs and tests the production WebView2 app from a separate working directory, including normal window closure during processing and temporary-file cleanup. Its results go to `data/artifacts/inspection/native-*`; the app under test runs its packaged processor.

The bundle identifier is `com.noodt.bim-insight`. Build and native app tests do not by themselves establish a successful fresh installation or complete BIM/AI deployment. The installer is unsigned. Current inspection evidence is in `data/artifacts/inspection/`, and earlier hardware/AI evidence in `data/artifacts/week1/`; implementation status stays in the single plan linked above.

## Cấu trúc thư mục và cách chạy — cập nhật 02/11/2026

```text
BIM_Insight/
├── frontend/                 # Giao diện React/Vite
│   ├── src/                  # Trang, component, CSS, kết nối API
│   ├── public/               # Ảnh, favicon và tài nguyên tĩnh
│   ├── tests/                # Kiểm thử UI và app Windows
│   ├── design-system/        # Tài liệu thiết kế giao diện
│   ├── package.json          # Dependency và lệnh riêng frontend
│   └── vite.config.ts        # Cấu hình Vite; dist/ sinh khi build
├── backend/
│   ├── app/                  # FastAPI, MongoDB, đọc IFC/PDF, worker
│   ├── research/             # Pilot Qwen3-4B, cấu hình và test AI
│   ├── tests/                # Kiểm thử API/IFC/PDF/MongoDB
│   ├── requirements.lock     # Dependency Python đã khóa phiên bản
│   └── bim_backend.spec      # Đóng gói bộ xử lý bằng PyInstaller
├── data/                     # Dữ liệu local, được loại khỏi Git
│   ├── inputs/               # Đặt IFC/PDF/DXF/GLB cần thử tại đây
│   ├── fixtures/             # Dữ liệu IFC tổng hợp để kiểm thử
│   ├── models/               # Trọng số Qwen3-4B
│   ├── adapters/             # Adapter từ các pilot train
│   ├── inspections/          # Báo cáo, viewer/link/clash, cache IFC, phiên tạm
│   ├── artifacts/            # Log, ảnh kiểm thử, benchmark, bằng chứng
│   ├── cache/                # Cache công cụ và Hugging Face
│   ├── build/                # Tệp trung gian PyInstaller
│   └── runtime/              # Token backend CLI, không chia sẻ
├── src-tauri/                # Vỏ app Windows/Rust, resources và bộ cài
├── scripts/                  # Điều phối dev và build backend
├── docs/                    # Một kế hoạch triển khai 12 tuần
├── .venv/                   # Môi trường Python backend của máy
├── .venv-ai/                # Môi trường AI riêng của máy
├── package.json              # Lệnh dùng chung, npm workspace frontend
├── package-lock.json         # Lockfile npm duy nhất
└── README.md
```

Hai môi trường Python giữ tại gốc vì venv đã cài không hỗ trợ di chuyển trực tiếp. `node_modules/`, `frontend/dist/`, `src-tauri/target/` và `src-tauri/binaries/` là thư mục do công cụ sinh. Dữ liệu cũ đã chuyển vào `data/`; nội dung báo cáo lịch sử vẫn ghi đường dẫn tại thời điểm chạy.

### 1. Chuẩn bị lần đầu hoặc trên máy mới

Dùng PowerShell tại **thư mục gốc** cho các lệnh dưới đây. Cần Node.js từ 22.12, Python **3.12 x64**; app Windows từ source/build cần thêm Rust, MSVC Build Tools, Windows SDK và WebView2. MongoDB local hoặc Atlas phải kết nối được để xác thực tài khoản và quản lý dự án, kể cả khi dùng phiên tạm.

```powershell
Set-Location 'D:\dowload\BIM_Insight'
npm.cmd install
if (-not (Test-Path '.venv\Scripts\python.exe')) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\backend
```

Máy này đã có môi trường; những lần sau chỉ cần chạy mục 2 hoặc 3. Npm ở gốc tự cài dependency cho workspace `frontend/`. Chế độ local mặc định cần MongoDB đang chạy tại `127.0.0.1:27017`; để dùng Atlas đã có, cấu hình theo mục 3a.

### 2. Chạy nhanh giao diện và backend để phát triển

```powershell
npm.cmd run dev
```

Mở **http://127.0.0.1:1420** → **Kiểm tra hồ sơ** → chọn/kéo thả DXF/IFC/PDF → chọn bộ môn → **Bắt đầu kiểm tra**. Kéo xuống khu vực **Phối hợp bản vẽ và mô hình** để mở layer và 3D. Lệnh tự mở backend local và proxy có xác thực; giữ terminal này mở, nhấn **Ctrl+C** để dừng. Báo cáo ở `data/inspections/reports/`.

Với bộ Nha02: nhập DXF **Floor Plan – MẶT BẰNG KIẾN TRÚC TẦNG 1** và IFC ARCH/STR/MEP; điền dự án, chọn IFC ARCH tham chiếu và tầng **TẦNG 1 · 0.000 m**, giữ dịch X/Y và góc xoay bằng 0 rồi bấm **So trục XY**. Kiểm tra phạm vi trước khi tự đánh dấu xác nhận và lưu. Trùng GUID giữa ARCH–STR được báo trên màn hình; liên kết trục chưa phải kết quả kiểm tra va chạm.

**Thử va chạm khi chưa có IFC tuyến ống:**

1. Bấm **Dùng bộ mẫu tổng hợp** ở ô nhập → **Bắt đầu kiểm tra** để đọc 4 tệp mẫu. Hàng đợi cần còn ít nhất 4 chỗ; tệp của bạn được giữ nguyên.
2. Trong nhóm **Bộ mẫu tổng hợp**, kéo xuống **Kiểm tra va chạm 3D**. Giữ 3 IFC, kiểm tra mô hình chung rồi đánh dấu xác nhận công trình/hệ tọa độ → **Chạy kiểm tra va chạm**.
3. Mặc định tìm được 2 cặp giao. Đổi chế độ sang **Giao và khoảng hở**, giữ 50 mm rồi chạy lại: 4 cặp, gồm khoảng cách xấp xỉ 40 mm. Bấm số cặp để xem hai cấu kiện trong 3D; tải báo cáo bằng nút JSON.
4. Muốn đánh dấu trên DXF: điền dự án bộ mẫu, chọn IFC STR và tầng DEMO Level 1, giữ dịch/xoay 0, so trục rồi tự xác nhận/lưu liên kết. Chạy lại va chạm, chọn cặp để xem điểm chiếu XY trên mặt bằng.

Chọn **Hồ sơ của bạn** để kiểm tra Nha02 riêng; xác minh tọa độ và bộ nguồn trước khi chạy. Không có tuyến ống thì app chỉ kiểm tra cấu kiện thực sự có trong IFC, và báo chưa đánh giá hệ tuyến còn thiếu. Tham chiếu dùng chung chỉ được bỏ qua sau khi bạn đã xác minh; kết quả hình học và gợi ý theo quy tắc cần người thiết kế rà soát. Đổi nguồn/tham số/liên kết làm kết quả đang xem hết hiệu lực. Hủy rồi chạy lại được; bản IFC đã cache và báo cáo hoàn tất vẫn được giữ.

Các lệnh `npm.cmd` chạy được cả khi PowerShell chặn script `npm.ps1`.

**Lưu dự án và thử pilot 60 ca:**

1. Mở **Dự án và lịch sử** → nhập tên → **Tạo dự án** (hoặc chọn dự án có sẵn). Dự án được chọn trước khi nhập tệp để gắn đúng metadata.
2. Bấm **Dùng bộ pilot 60 ca** → **Bắt đầu kiểm tra**. App đọc 3 IFC và 1 DXF; chọn nhóm pilot để mở riêng với hồ sơ thật/bộ mẫu 6 ca. Giữ nguồn logic mặc định hoặc đặt tên dễ nhận diện như `ARCH`, `STR`, `MEP`.
3. So/lưu liên kết tầng khi muốn định vị trên DXF. Chạy kiểm tra 3D sau khi xác nhận hệ tọa độ. Với pilot mặc định: hard có 29 cặp gắn cờ (20 giao + 9 bề mặt cần xem lại); clearance có 35 cặp. Kết quả `partial`, không phải toàn bộ 60 ca đã được kết luận đúng.
4. Dùng bộ lọc và nút **Rà soát** để lưu trạng thái, tên người rà soát và nhận xét. Trong **Bộ ca gán nhãn**, xem cả ca âm tính và lưu nhãn người dùng riêng. **Xuất bộ nhãn JSON** giữ nguồn/hash/tham số/xuất xứ nhãn; nhãn không tự sửa IFC hoặc xác nhận chuyên gia.
5. Đóng/mở app, vào **Kiểm tra hồ sơ**: dự án và lượt gần nhất được khôi phục. Chọn lượt khác trong **Lịch sử kiểm tra** để xem đúng nguồn/nhận xét. Muốn chạy mới, xác nhận lại tọa độ.
6. Khi tệp nguồn thay đổi, chọn cùng dự án và nhập lại tệp với cùng tên nguồn logic. App tự cập nhật hồ sơ hiện tại; lịch sử vẫn mở đúng các nguồn cũ. Đồng bộ dự án lên R2 trước khi chuyển máy; app tự lấy lại tệp đã xác minh khi cache thiếu hoặc sai hash.

Không có MongoDB thì chọn **Phiên tạm**, hoặc **Mở phiên tạm** ở thông báo lỗi. Chế độ này xử lý local như trước; muốn lưu lịch sử và nhãn, chọn dự án rồi nhập/chạy lại hồ sơ.

Chạy riêng giao diện bằng `npm run dev:ui` khi chỉ sửa UI; lệnh này không mở bộ xử lý IFC/PDF.

### 3. Chạy app Windows từ source

```powershell
# Chuẩn bị resources một lần trước khi chạy desktop trên source mới:
npm.cmd run build:backend
npm.cmd run tauri -- dev
```

App tự mở cửa sổ Windows và bộ xử lý. Chế độ dev lưu báo cáo tại `data/inspections/`; bản app đã đóng gói vẫn lưu ở `%LOCALAPPDATA%\com.noodt.bim-insight\inspections` để giữ dữ liệu người dùng hiện có. `BIM_DATA_DIR` có thể chỉ định một thư mục khác.

### 3a. Kết nối Atlas đã có trên máy

Đóng app/dev server trước khi đổi kết nối. Tại thư mục gốc, chạy:

```powershell
.\.venv\Scripts\python.exe -m app --configure-database
```

Dán URI Atlas có tài khoản/mật khẩu vào lời nhắc **MongoDB URI (hidden)**; ký tự không hiển thị. Nhấn Enter ở **Database [bim_insight]** để dùng database riêng của app. Lệnh kiểm tra kết nối trước khi lưu; lỗi xác thực/mạng không ghi đè cấu hình đang có. Không đưa URI thật vào chat, Git hoặc lệnh có ghi lịch sử shell.

Sau khi thành công, cấu hình được Windows DPAPI mã hóa theo tài khoản hiện tại tại `data/inspections/database.dpapi` và `%LOCALAPPDATA%\com.noodt.bim-insight\inspections\database.dpapi`. Source và app Windows đọc cấu hình này khi khởi động. Nếu đã đặt `BIM_DATA_DIR`, cấu hình source được lưu tại thư mục đó. Tệp DPAPI cần được thiết lập lại khi đổi tài khoản/máy Windows; không đưa tệp này vào bộ cài.

Mở lại app và đăng nhập → **Kiểm tra hồ sơ → Dự án và lịch sử**. Với Admin, phần đầu panel hiện **MongoDB Atlas · bim_insight · host đang dùng** khi truy vấn thành công. Database xuất hiện trong Compass sau lần ghi đầu tiên, chẳng hạn tạo Admin. Kết nối đã lưu trong Compass chỉ được dùng lại khi bạn chủ động cung cấp URI hoặc cho phép xuất kết nối đó.

`BIM_MONGODB_URI` và `BIM_DATABASE` trong môi trường được ưu tiên hơn cấu hình đã lưu. Atlas mất kết nối sẽ báo lỗi; app không tự chuyển dữ liệu sang MongoDB local và không bỏ qua xác thực. **Mở phiên tạm** dùng khi không muốn gắn tệp vào dự án; MongoDB vẫn cần cho phiên đăng nhập. R2 sao lưu tệp sau khi bạn bấm đồng bộ; tệp chưa đồng bộ cần giữ trên thiết bị.

Tham khảo [kết nối ứng dụng với Atlas](https://www.mongodb.com/docs/atlas/driver-connection/) và [TLS trong PyMongo](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/security/tls/).

**Khi màn hình đăng nhập báo mất kết nối:** app tự kiểm tra lại trạng thái đọc, tối đa một lượt cùng lúc; không tự gửi lại mật khẩu, tạo tài khoản hoặc ghi dự án. Sau khi mạng/Atlas phục hồi, form đăng nhập tự xuất hiện. Thông báo phân biệt DNS, kết nối TLS bị từ chối, chứng chỉ, xác thực và quyền database. Lỗi cấu hình/xác thực cần người quản trị sửa rồi bấm **Kết nối lại**; khi đổi URI phải khởi động lại backend theo hướng dẫn phía trên.

Atlas chỉ cho phép những IP trong **Database & Network Access → IP Access List**; địa chỉ mạng gia đình/4G có thể thay đổi. Máy phát triển này đã được người dùng chấp thuận **Allow Access from Anywhere (`0.0.0.0/0`)**, không đặt thời hạn và xác nhận **Active** ngày 03/12/2026. Quy tắc này giảm lớp hạn chế mạng; vẫn bắt buộc tài khoản/mật khẩu MongoDB và TLS đã xác minh, không đưa URI/key vào frontend hoặc bộ cài. Đây là lựa chọn quản trị cho môi trường hiện tại, không phải điều kiện mặc định do app tự áp dụng. [Hướng dẫn IP Access List của MongoDB](https://www.mongodb.com/docs/atlas/security/ip-access-list/).

### 4. Chạy riêng backend để kiểm tra API

```powershell
.\.venv\Scripts\python.exe -m app
```

API ở **http://127.0.0.1:8765/api/health**; các route bảo vệ dùng token trong `data/runtime/backend-token`. Đây là chế độ debug API riêng; chạy giao diện đầy đủ bằng mục 2 hoặc 3. Không gửi token lên Git hoặc kèm báo cáo lỗi.

### 5. Build và mở bản Windows đóng gói

```powershell
npm.cmd run tauri -- build --bundles nsis
```

Lệnh tự build frontend, backend rồi tạo bộ cài tại:

```text
src-tauri/target/release/bundle/nsis/bim_insight_0.12.0_x64-setup.exe
```

Có thể mở trực tiếp `src-tauri/target/release/bim_insight.exe` tại máy build; giữ nguyên thư mục `backend/` bên cạnh EXE. Bản đóng gói không cần terminal, Node hay Python dev để kiểm tra IFC/PDF. Đăng nhập, dự án/lịch sử/nhãn cần MongoDB local hoặc Atlas được cấu hình và đang kết nối. Bộ cài chưa ký số.

### 6. Kiểm thử sau khi sửa source

```powershell
npm.cmd run build
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Các test API/tài khoản cần MongoDB local đang chạy. Đặt `BIM_TEST_MONGODB_URI=mongodb://127.0.0.1:27017` và `BIM_RUN_DESKTOP_TEST=1` trước lệnh pytest để bao gồm kiểm thử tích hợp/process. Với UI, chuẩn bị database test và tài khoản theo **mục 8** trước khi chạy các lệnh dưới đây:

```powershell
npm.cmd run test:ui
npm.cmd run test:inspection
npm.cmd run test:coordination
npm.cmd run test:clash
npm.cmd run test:projects
npm.cmd run test:project-offline
npm.cmd run test:ai-ui
```

Cần Chromium của Playwright; cài lần đầu bằng `npx playwright install chromium`, hoặc đặt `PLAYWRIGHT_CHROMIUM_EXECUTABLE` tới Chromium đã có. `test:projects` tạo dữ liệu qua API thật, vì vậy chỉ dùng server local tách biệt và `BIM_UI_TEST=1` theo mục 8. `test:ai-ui` chạy sau `test:projects`, dùng provider giả lập để thử hủy/lỗi/thử lại và phản hồi. Test backend tự dùng database riêng và dọn sau khi chạy; thiếu MongoDB thì chưa kiểm chứng được phân quyền. Các test native mặc định dùng local; mục 7 là luồng tùy chọn cho Qwen/R2 thật.

Sau khi build Windows, **tắt dev server** rồi chạy `npm.cmd run test:native` và `npm.cmd run test:projects-native` lần lượt. Test thứ hai cần MongoDB, mở app hai lần với profile/database/data riêng để kiểm tra khôi phục lịch sử và nhãn; có lưu lại namespace test trong kết quả, không dùng database làm việc. Hai test dùng WebView2 CDP local cho kiểm thử, không đưa cờ debug vào cấu hình phát hành. Test AI riêng: `.\.venv-ai\Scripts\python.exe -m pytest backend/research/tests -q`. Log và ảnh kiểm thử nằm trong `data/artifacts/`.

### 7. Kết nối R2 và Qwen để chạy đầy đủ trong app

**R2:** tạo bucket **Standard, private**, ví dụ `bim-insight`; trong R2 → **Manage API Tokens**, tạo S3 token **Object Read & Write** chỉ cho bucket đó. Giữ endpoint S3, Access Key ID và Secret Access Key để tự nhập trên máy. Secret chỉ hiện một lần khi tạo token. Xem [hướng dẫn Cloudflare](https://developers.cloudflare.com/r2/api/tokens/).

```powershell
# Chạy ở thư mục gốc; đóng app/dev server trước khi cấu hình:
.\.venv\Scripts\python.exe -m app --configure-r2
```

Nhập endpoint dạng `https://<account-id>.r2.cloudflarestorage.com`, tên bucket và hai key ở lời nhắc nhập ẩn. Lệnh kiểm tra quyền đọc bucket cùng MongoDB trước khi lưu `r2.dpapi` cho source và app Windows. Key không nằm trong frontend hoặc bộ cài. Mở lại app → chọn dự án → **Đồng bộ dự án lên R2**. Chỉ khi hiện đủ số tệp **đã xác minh** mới coi bộ tệp đã có bản sao. Lỗi mạng hoặc hủy có thể thử tiếp; các tệp hoàn tất không upload lại. Báo cáo, nguồn IFC/DXF/PDF/DWG, GLB/mapping/preview và liên kết tầng được đồng bộ; nhãn và đề xuất ở MongoDB.

App cảnh báo từ 7 GB, chặn thêm dung lượng từ 8 GB và giữ chỗ cho cả upload chưa rõ kết quả. Giới hạn mỗi tệp đồng bộ là 2 GiB, request mỗi tháng là 800.000 Class A/8.000.000 Class B. App đối soát các tệp khác trong bucket định kỳ; bộ đếm và giới hạn này không phải hard billing cap cho toàn tài khoản. [R2 Standard hiện có 10 GB-month, 1 triệu A/10 triệu B miễn phí mỗi tháng](https://developers.cloudflare.com/r2/pricing/); không tự upload bộ trọng số gốc khoảng 8 GB lên R2.

**Qwen local:** giữ `.venv-ai` theo `backend/research/requirements-ai.lock` và bộ model đã tải ở `data/models/qwen3-4b`. Cấu hình đường dẫn tuyệt đối được lệnh sau tự lưu bằng DPAPI:

```powershell
.\.venv\Scripts\python.exe -m app --configure-ai --ai-python .venv-ai/Scripts/python.exe --ai-model data/models/qwen3-4b
```

Mở lại app, chọn dự án rồi chạy kiểm tra va chạm → **Rà soát** một cặp → **Tạo đề xuất bằng Qwen**. Có thể chọn tối đa 3 PDF đang mở thuộc cùng dự án; chỉ trích đoạn chữ đã đọc được, chưa OCR. Model/worker chạy offline, kiểm tra hash trước mỗi lần nạp, chia sẻ một slot với xử lý IFC, có hủy và timeout 180 giây. Bản Windows cần môi trường AI/model ngoài bộ cài và GPU CUDA phù hợp; thiếu prerequisite sẽ báo lỗi, không tự tải hoặc gọi AI cloud.

Đề xuất dùng model gốc **Qwen3-4B NF4**, kèm bằng chứng, nguồn/phiên bản, phương án định tính và dữ liệu còn thiếu. Backend gắn GUID từ báo cáo, kiểm tra target/citation và từ chối số đo do model tự sinh. **Lưu phản hồi đề xuất** tách khỏi nhãn xung đột; chọn để xem xét chưa phải phê duyệt kỹ thuật hoặc xác nhận đã sửa xong. Model gốc còn có thể trả lời không đạt kiểm tra và cần rà soát; không tự sửa RVT/DWG.

Thư mục model gốc chỉ chứa các tệp runtime đã pin, `source-manifest.json` và metadata tải về trong `.cache`. Đặt adapter, trọng số thay thế hoặc chat template thêm ở thư mục riêng; app từ chối các tệp override để provenance luôn đúng với model đã xác minh.

**Chuyển máy:** cấu hình lại Atlas/R2 trên tài khoản Windows mới, dùng cùng database/bucket, rồi chọn dự án/lượt kiểm tra đã đồng bộ. App kiểm tra SHA-256 và tải tệp vào cache mới. Cài môi trường AI/model rồi cấu hình AI riêng trên máy đó; DPAPI của máy cũ không dùng như một file key mang sang máy mới.

**Test native tích hợp thật** sau khi build và tắt dev server (tạo namespace/prefix test riêng trên các dịch vụ đã cấu hình):

```powershell
$env:BIM_TEST_DATABASE_CONFIG="$PWD\data\inspections\database.dpapi"
$env:BIM_TEST_R2_CONFIG="$PWD\data\inspections\r2.dpapi"
$env:BIM_TEST_AI_CONFIG="$PWD\data\inspections\ai.dpapi"
$env:BIM_TEST_INTEGRATIONS='1'
npm.cmd run test:projects-native
```

Test này chạy Qwen thật, đồng bộ R2, đóng app rồi mở lại với cache trống để kiểm tra khôi phục. Dữ liệu test tách theo timestamp và được ghi trong `data/artifacts/projects/native-*/result.json`; không chạy với dữ liệu gốc Nha02. Các kiểm tra mã hóa DPAPI và WebView2 cần chạy dưới tài khoản Windows thật, ngoài sandbox hạn chế hồ sơ người dùng. Chỉ chạy luồng tích hợp này khi chủ động muốn tạo dữ liệu trên các dịch vụ đã cấu hình; kiểm thử phân quyền 0.8.0 dùng localhost, không cần Atlas/R2/Qwen thật.

### 8. Chạy bản phân quyền 0.8.0

Tại thư mục gốc, dùng cấu hình MongoDB đã lưu của bạn:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
npm.cmd run dev
```

Mở `http://127.0.0.1:1420`. Lần đầu, tự đặt tên đăng nhập và mật khẩu Admin (ít nhất 12 ký tự); không có tài khoản mặc định. Hồ sơ cũ chưa có chủ được nhận vào Admin này, giữ nguyên tệp nguồn. Nếu kết nối bị ngắt giữa bước tạo tài khoản/nhận hồ sơ, đăng nhập lại bằng tài khoản vừa tạo để tiếp tục. Các tài khoản đăng ký tiếp theo luôn là **Người dùng**; Admin vào **Tài khoản và phân quyền** để đổi vai trò hoặc khóa/mở khóa. Đổi mật khẩu trong **Tài khoản của tôi**. Đóng/tải lại app yêu cầu đăng nhập lại.

| Vai trò | Giao diện và quyền hiện có |
|---|---|
| Admin | Tổng quan hệ thống; tài khoản và phân quyền; cấp tài khoản/Excel; trạng thái dịch vụ/Gmail; nhật ký quản trị. Không tự đọc hồ sơ riêng hoặc công bố điểm. |
| Giảng viên | Tổng quan giảng dạy; lớp giảng dạy và danh sách sinh viên; bài/tiêu chí trong từng lớp; bài nộp cần chấm; bảng điểm và Excel. Dự án riêng, hồ sơ được chia sẻ và bài chưa gán lớp nằm trong **Không gian cá nhân**. |
| Sinh viên | Tổng quan thực hành; lớp của tôi và bài được giao trong lớp; tự kiểm tra BIM; các lần nộp; điểm và phản hồi đã công bố. Chỉ xem lớp tham gia và điểm của chính mình. |
| Người dùng | Dashboard dự án; tạo/nhập/kiểm tra hồ sơ riêng, chia sẻ và xem hồ sơ được cấp quyền. |

Nhận xét tự rà soát trong dự án vẫn là dữ liệu cộng tác, được tách khỏi điểm bài thực hành. Bài đã nộp lưu rubric và minh chứng theo từng lần; chỉ giảng viên phụ trách được lưu/công bố điểm. Lớp thực hành theo học kỳ quản lý thành viên và bài được giao; hướng dẫn chi tiết tại mục 14. Không có khóa học hoặc video.

Trong **Dự án và lịch sử → Chia sẻ và quyền truy cập**, nhập đúng tên đăng nhập và chọn **Chỉ xem hồ sơ** hoặc **Rà soát — Giảng viên / Admin**. Người được chia sẻ không được sửa nguồn, chạy lại kiểm tra, đồng bộ R2 hoặc chia sẻ tiếp. Quyền xem vẫn cho phép xem 2D/3D, báo cáo và nhận xét; quyền rà soát thêm lưu nhận xét/đề xuất. Có thể thu hồi bất kỳ lúc nào; backend kiểm tra quyền ở từng yêu cầu. Nhấn **Tải lại** để cập nhật quyền và dọn hồ sơ đang hiển thị sau khi bị thu hồi.

Mật khẩu lưu PBKDF2 có salt; token phiên lưu hash trong MongoDB, hết hạn sau 8 giờ. Đăng xuất, khóa tài khoản và đổi mật khẩu thu hồi phiên tương ứng. Bảo vệ Admin cuối cùng, chống ghi đè thay đổi vai trò đồng thời và không cho tự hạ quyền Admin. Các API tải artifact, R2 và AI kiểm tra quyền ở backend trước khi đọc/xử lý.

**Ranh giới triển khai:** phù hợp backend Windows do bạn quản lý. Người kiểm soát máy/backend và credential Atlas/R2 vẫn có thể truy cập trực tiếp database/storage. Muốn phát hành cho nhiều máy sinh viên không tin cậy cần API trung tâm giữ credential; mốc này chưa triển khai API trung tâm. Không đưa credential vào bộ cài hoặc gửi cho người dùng cuối.

**Kiểm thử giao diện trên database local tách biệt:** cần MongoDB tại `127.0.0.1:27017`. Không chạy bằng database làm việc hoặc URI Atlas. Terminal thứ nhất:

```powershell
$env:BIM_MONGODB_URI='mongodb://127.0.0.1:27017'
$env:BIM_DATABASE='bim_insight_test_ui_roles'
$env:BIM_DATA_DIR="$PWD\data\artifacts\rbac-080\manual-ui-data"
npm.cmd run dev
```

Terminal thứ hai, với database test mới/chưa có Admin, chạy lần lượt:

```powershell
$env:BIM_UI_TEST='1'
npm.cmd run test:accounts
npm.cmd run test:ui
npm.cmd run test:inspection
npm.cmd run test:coordination
npm.cmd run test:clash
npm.cmd run test:projects
npm.cmd run test:sharing
npm.cmd run test:account-session
npm.cmd run test:project-offline
npm.cmd run test:ai-ui
```

`test:accounts` tạo 4 tài khoản dùng riêng cho test; mật khẩu test không dùng ở database thật. `test:sharing`/`test:ai-ui` cần `test:projects` tạo pilot trước. Các test native mặc định dùng database local riêng và tự dọn; pytest tự dọn database của từng fixture. Sau bộ test trình duyệt thủ công, tắt dev server rồi dọn **đúng database test đã đặt ở trên**:

```powershell
@'
from pymongo import MongoClient
client = MongoClient("mongodb://127.0.0.1:27017")
client.drop_database("bim_insight_test_ui_roles")
client.close()
'@ | .venv\Scripts\python.exe -
```

Tắt terminal test hoặc xóa các biến `BIM_MONGODB_URI`, `BIM_DATABASE`, `BIM_DATA_DIR`, `BIM_UI_TEST` trước khi chạy lại app làm việc để dùng đúng cấu hình MongoDB đã mã hóa.

### 9. Giao diện nhà ở 3D và animation

Chạy như mục 8 bằng `npm.cmd run dev`; bản Windows nằm ở đường dẫn bộ cài mục 5. Đăng nhập dùng Fallingwater, đăng ký Villa Savoye, bước tạo Admin Farnsworth House. Form giữ đăng ký Người dùng mặc định. Animation chuyển form ngắn; mô hình tự xoay chậm và tạm dừng trong lúc nhập liệu. Chế độ giảm chuyển động của hệ điều hành sẽ dừng tự xoay/animation, vẫn cho phép xoay/zoom bằng cử chỉ hoặc bàn phím.

Kéo mô hình để xoay, cuộn chuột hoặc chụm hai ngón để zoom. Không còn thanh 5 nút nổi. Mô hình tự quay lại sau **5 giây kể từ thao tác cuối/thả chuột**, không quay khi đang giữ chuột. Khi canvas có focus, dùng **←/→, ↑/↓, +/−, Home**; **Space** để dừng/tiếp tục quay. Trạng thái dừng bằng Space được giữ đến khi bạn bật lại hoặc đổi cảnh. Trong cửa sổ mô hình đầy đủ có **Tách mái**, **Khung dây**, góc nhìn và danh sách cấu kiện. Nếu WebGL không khả dụng, app hiển thị poster của chính mô hình đó. Viewer IFC của dự án giữ các công cụ phục vụ kiểm tra kỹ thuật.

| Giao diện | Nhà ở minh họa · nguồn tham khảo |
|---|---|
| Đăng nhập | [Fallingwater](https://fallingwater.org/media-resources/fallingwater-facts/) |
| Đăng ký | [Villa Savoye](https://www.villa-savoye.fr/decouvrir/les-5-points-de-l-architecture-moderne-selon-le-corbusier) |
| Tạo Admin | [Farnsworth House](https://edithfarnsworthhouse.org/history-farnsworth-house/) |
| Dashboard Admin | [The Glass House](https://theglasshouse.org/explore/the-glass-house/) |
| Dashboard Giảng viên | [Villa Tugendhat](https://whc.unesco.org/en/list/1052/) |
| Dashboard Sinh viên | [Eames House](https://eamesfoundation.org/work/case-study-house-8/) |
| Dashboard Người dùng | [Stahl House](https://stahlhouse.com/) |
| Kiểm tra hồ sơ | [Robie House](https://flwright.org/explore/robie-house) |
| Hồ sơ được chia sẻ | [Rietveld Schröder House](https://www.rietveldschroderhuis.nl/en) |
| Thư viện bản vẽ | [Casa Malaparte](https://www.italia.it/it/campania/cosa-fare/vacanza-da-sogno-capri) |
| Bộ sưu tập mô hình | [Maison Louis Carré](https://www.alvaraalto.fi/en/architecture/maison-louis-carre/) |
| Sổ tay | [Casa Luis Barragán](https://casaluisbarragan.org/) |
| Quản lý tài khoản | [Casa Gilardi](https://casagilardi.mx/) |
| Tài khoản cá nhân | [Red House](https://www.nationaltrust.org.uk/visit/london/red-house) |

Đây là lựa chọn biên tập các nhà ở tiêu biểu, không phải bảng xếp hạng khách quan. Mô hình do app dựng lại theo hình khối đặc trưng, có giản lược/thay đổi tỷ lệ và cảnh quan; không phải bản sao BIM khảo sát. Bản vẽ 2D mẫu là ví dụ độc lập, không phải bản vẽ thật của các nhà này. Không dùng bộ nhà minh họa làm bằng chứng kiểm tra xung đột hay nhãn huấn luyện. Ảnh poster do renderer của app tạo, không lấy ảnh/mesh từ các website tham khảo.

Nguồn nằm ở `frontend/src/models.ts`, `residence-geometry.ts`, `residence-stage.ts`, `HouseModel.tsx`, `ResidencePreview.tsx`. Renderer giới hạn pixel ratio 1.5 và khoảng 30 lần vẽ/giây, dừng khi cảnh ra khỏi viewport/tab bị ẩn; dọn tài nguyên WebGL khi đổi cảnh hoặc đăng xuất. Thư viện dùng 14 poster WebP, tổng dung lượng dưới 0.5 MB; chỉ mở mô hình đang xem. Không thêm dependency hoặc gọi dịch vụ 3D bên ngoài.

Sau khi chuẩn bị database test và tài khoản theo mục 8:

```powershell
npm.cmd run test:residence-geometry
$env:BIM_UI_TEST='1'
npm.cmd run test:residences
```

Để tạo lại poster khi thay hình khối, chạy `node frontend/tests/render-residence-posters.mjs` khi dev server test đang mở. Kiểm thử trình duyệt cần Chromium như mục 6; log/ảnh của mốc này ở `data/artifacts/residences-090/`. Không dùng URI Atlas hoặc dữ liệu công trình thật cho bộ test giao diện.

### 10. Chỉnh sửa hồ sơ cá nhân · 0.10.0

Chọn **Tài khoản của tôi** ở cuối menu. Chỉnh sửa **Tên hiển thị, Email liên hệ, Số điện thoại, Đơn vị, Chức vụ, Giới thiệu** rồi bấm **Lưu hồ sơ**. Tên mới cập nhật trên header/menu và ô người rà soát; nhận xét đã lưu vẫn giữ danh tính lịch sử. **Hủy thay đổi** đưa form về lần lưu gần nhất. Username và vai trò hiển thị chỉ đọc; avatar dùng chữ viết tắt tên.

API GET/POST `/api/auth/profile` dùng phiên tài khoản và chỉ đọc/ghi chính hồ sơ đó. Thông tin liên hệ không nằm trong danh sách tài khoản/thành viên. Nếu hai phiên cùng sửa hoặc mật khẩu/quyền vừa đổi, phiên cũ có thể nhận thông báo xung đột; bản nháp được giữ lại để bạn đối chiếu trước khi chọn **Tải lại hồ sơ**. Thao tác tải lại thay bản nháp bằng dữ liệu đang lưu. Phần **Đổi mật khẩu** vẫn có xác nhận mật khẩu hiện tại và thu hồi các phiên cũ.

Sau khi chuẩn bị server và 4 tài khoản test ở mục 8, chạy `npm.cmd run test:profile-gestures`. Test dùng database local riêng, kiểm tra thao tác chuột/cảm ứng, thời gian 5 giây, lưu hồ sơ, xung đột và phản hồi đến muộn sau đăng xuất. Log/ảnh mốc này: `data/artifacts/profile-0100/`. Không chạy bộ test bằng URI Atlas làm việc.

### 11. Cấp tài khoản và khôi phục mật khẩu · 0.11.0

Sidebar giữ đủ mục chức năng ở cửa sổ laptop. Khi chiều cao thấp, phần trang trí được ẩn; dưới 590 px, các mục menu xếp hai cột. Điện thoại dùng nút mở menu; không cần cuộn riêng trong menu để tới **Tài khoản của tôi**.

**Admin → Cấp tài khoản:** chọn Giảng viên/Sinh viên, điền họ tên, mã và email rồi chọn **Cấp tài khoản và tải Excel**. Mã là tên đăng nhập; hệ thống nhận cả mã và email, không phân biệt chữ hoa/thường. Mã/email phải duy nhất trong hệ thống. Tài khoản tự đăng ký vẫn là Người dùng; không thể tự chọn quyền giảng viên/sinh viên/Admin qua form đăng ký.

Để cấp hàng loạt, chọn **Import Excel**, tải mẫu giảng viên hoặc sinh viên. Điền một sheet `.xlsx` có các cột sau:

| Họ và tên | Mã giảng viên | email |
|---|---|---|
| Nguyễn Văn A | 2351628 | giangvien@example.org |

Với sinh viên, đổi tên cột mã thành **Mã sinh viên** hoặc dùng mẫu sinh viên. Có thể dùng cả hai cột mã trong một file; mỗi dòng chỉ điền đúng một loại mã. Các cột bổ sung được giữ trong file xuất. Tối đa **200 tài khoản, 20 cột, 2 MiB**, một sheet; chuyển ô công thức thành giá trị trước khi tải. Định dạng cột mã là **Text/Văn bản** trước khi nhập để giữ số 0 đầu và mã dài. Mẫu tải từ app đặt sẵn định dạng Text; mã số nguyên có định dạng `000000` cũng được đọc theo phần số 0 hiển thị. App báo lỗi với mã số quá dài có thể đã bị Excel làm tròn; phải nhập lại mã gốc ở dạng Text.

App hiển thị bảng xem trước và lỗi theo dòng, kiểm tra trùng mã/email trước khi cấp. File kết quả giữ các cột gốc và thêm **Tên đăng nhập, Vai trò, Mật khẩu tạm, Kết quả**. Mỗi tài khoản có mật khẩu tạm riêng, bắt buộc đổi ngay sau đăng nhập bằng mã hoặc email; chỉ sau khi đổi xong mới mở được workspace/API nghiệp vụ. Mật khẩu tạm cũ hết hiệu lực sau khi đổi. Mật khẩu lưu trong tài khoản ở dạng hash; bản tải lại được mã hóa và tự hết hạn sau 24 giờ. Giữ file Excel an toàn và chỉ gửi riêng cho đúng người.

Nếu mất mạng khi cấp, không tạo lô khác ngay. Trong **Các lô cấp gần đây**, chọn **Tiếp tục cấp** cho lô chưa hoàn tất hoặc **Tải lại Excel** cho lô đã cấp. App tiếp tục đúng lô và giữ mật khẩu đã sinh; không tạo tài khoản trùng khi retry. Bản xuất được bảo vệ theo Windows, cần tải lại trên máy đã tạo lô.

**Thiết lập Gmail:** vào **Admin → Cấu hình dịch vụ**. Bật Xác minh 2 bước cho Gmail gửi thư, tạo [Mật khẩu ứng dụng Google](https://support.google.com/accounts/answer/185833?hl=en-ST), rồi nhập Gmail và mật khẩu ứng dụng 16 ký tự trong app. Chọn **Lưu và kiểm tra Gmail**. App dùng `smtp.gmail.com:465` với TLS được xác thực, lưu cấu hình DPAPI và không đọc lại password vào giao diện. Không nhập mật khẩu Google thông thường hoặc gửi key vào chat. Xem thêm [cấu hình SMTP chính thức](https://developers.google.com/workspace/gmail/imap/imap-smtp).

Cấu hình gửi thư thuộc backend/Windows user trên máy này, không đi theo bộ cài. Máy khác cần cấu hình gửi thư riêng; phiên bản này chưa có dịch vụ gửi mail tập trung. Kiểm tra kết nối thành công xác nhận đăng nhập SMTP; muốn kiểm chứng email đến hộp thư, tiếp tục luồng xác nhận email dưới đây với địa chỉ của bạn.

**Gắn email cho tài khoản hiện có:** vào **Tài khoản của tôi → Email đăng nhập và khôi phục**, nhập địa chỉ, gửi mã rồi xác nhận. Email liên hệ trong hồ sơ không tự trở thành định danh đăng nhập/khôi phục. Email trong danh sách do Admin cấp được gắn với tài khoản đó; Admin cần kiểm tra đúng người trước khi cấp. Tài khoản tự đăng ký có thể nhập email lúc đăng ký rồi xác nhận ở hồ sơ.

**Quên mật khẩu:** tại màn hình đăng nhập chọn **Quên mật khẩu?**, nhập mã/tên đăng nhập/email đã gắn với tài khoản, nhận mã 6 số, nhập mã và mật khẩu mới. Mã có hiệu lực 10 phút, tối đa 5 lần thử và chỉ dùng một lần; gửi lại sẽ hủy mã trước. Yêu cầu gửi có giới hạn, phản hồi không tiết lộ tài khoản có tồn tại. Đặt lại mật khẩu thu hồi phiên cũ; app yêu cầu đăng nhập lại. Khi chưa nhận được mã, kiểm tra Spam, Gmail gửi thư trên máy backend và địa chỉ tài khoản đã được gắn/xác nhận.

**Kiểm thử riêng cho cấp tài khoản/mail:** không dùng Atlas làm việc. Dùng database localhost riêng và SMTP giả lập để không gửi thư thật:

```powershell
$env:BIM_UI_TEST='1'
$env:BIM_MONGODB_URI='mongodb://127.0.0.1:27017'
$env:BIM_DATABASE='bim_insight_test_accounts011_' + [DateTimeOffset]::Now.ToUnixTimeMilliseconds()
$env:BIM_DATA_DIR='D:\dowload\BIM_Insight\data\artifacts\accounts-0110\ui-data'
node frontend/tests/accounts-server.mjs
```

Terminal khác đặt `BIM_UI_TEST=1`, đường dẫn Chromium như mục 6. Trên database mới, chạy `npm.cmd run test:accounts` để tạo bốn vai trò test, rồi `npm.cmd run test:account-provisioning`. Script kiểm tra form/Excel, đổi mật khẩu bắt buộc, đăng nhập mã/email và OTP; thư thử chỉ ghi vào `test-outbox.jsonl` trong thư mục artifact. Backend tests dùng `.venv\Scripts\python.exe -m pytest backend/tests/test_provisioning.py backend/tests/test_recovery.py -q`. Tắt server và dọn đúng database test đã tạo; không dùng cấu hình/địa chỉ gửi thư thật cho các script này. Log/ảnh mốc: `data/artifacts/accounts-0110/`.

### 12. DWG và dự án lưu lâu dài · 0.12.0

Cài **Windows x64 ODA File Converter** từ [Open Design Alliance](https://www.opendesign.com/guestfiles/oda_file_converter), giữ thư mục cài mặc định trong `%LOCALAPPDATA%\Programs\ODA` hoặc `C:\Program Files\ODA`. App tự nhận diện bản có chữ ký hợp lệ; không cần nhập đường dẫn hay mật khẩu. Bộ chuyển là phần mềm cài riêng, không được đóng gói lại trong bộ cài BIM Insight; sử dụng theo điều khoản ODA. Máy hiện tại đã cài ODA 27.10.0.

Vào **Kiểm tra hồ sơ → chọn hoặc tạo dự án → mở revision → chọn DWG/IFC/PDF → Bắt đầu kiểm tra**. Khung **DWG → DXF** báo trạng thái bộ chuyển. Chọn kết quả DWG để xem thống kê, mở layer ở khu vực phối hợp và **Tải DXF đã chuyển**. DWG giữ nguyên; DXF dẫn xuất lưu tại `assets/<report-id>/converted.dxf`. Đồng bộ R2 gồm cả DWG gốc, DXF dẫn xuất, preview, IFC/GLB, PDF và báo cáo. Bấm thẻ dự án ở Tổng quan sẽ mở đúng dự án đó; lần mở tiếp theo khôi phục lựa chọn đã lưu.

DWG chỉ có header từ phiên bản cũ cần nhập vào **revision mới** để xử lý nội dung; báo cáo cũ được giữ lại. Chọn tối đa 200 hồ sơ để mở cùng lúc; dự án vẫn lưu các hồ sơ đã nhập trước đó. CAD 2D dùng để định vị và đối chiếu, cần IFC có cấu kiện để kiểm tra va chạm 3D. Thiếu tuyến ống/ống gió hoặc có tham chiếu GUID chưa xác minh vẫn được báo thiếu phạm vi, không tự tạo mô hình thay thế. Xref, đối tượng CAD chưa hỗ trợ và phần PDF chưa đọc được tiếp tục được ghi rõ.

Kiểm thử tự động vẫn dùng fixture trong database **localhost riêng**; các script UI nhập fixture qua ô chọn tệp của dự án. `npm.cmd run test:project-open` kiểm tra mở đúng thẻ dự án và giữ lựa chọn khi chuyển qua hồ sơ được chia sẻ. Kiểm thử DWG thật có lệnh `npm.cmd run test:dwg-real`, yêu cầu chủ động đặt `BIM_REAL_TEST=1`, tài khoản qua `BIM_REAL_USERNAME/BIM_REAL_PASSWORD` và manifest trong `data/artifacts/dwg-0120/real-inputs.json`; lệnh này ghi hồ sơ Nha02 vào **Atlas/R2 thật**, không dùng cho test hồi quy thông thường. Không ghi mật khẩu/key vào script hoặc báo cáo.

**Sau khi dọn dữ liệu ngày 06/11/2026:** các dự án, tệp đã nhập, lượt kiểm tra, nhận xét/đề xuất test và bản sao R2 đã được xóa theo yêu cầu. Giữ nguyên tài khoản, cấu hình kết nối, hồ sơ nguồn trong `data/inputs/Nha02`, trọng số Qwen và adapter. App bắt đầu với danh sách dự án trống; đăng nhập bằng tài khoản cũ, tạo dự án mới rồi nhập lại hồ sơ cần dùng. Các thư mục cache/artifact/runtime chỉ được tạo lại khi có tác vụ tương ứng. Có bản sao tài khoản mã hóa trong `data/inspections/accounts-backup-20261106.dpapi`; không đưa file này lên Git hoặc gửi cho người khác.

Trước khi dọn, backend đạt 216 tests, một test desktop-server tùy chọn không bật; binary Windows 0.12.0 đã qua WebView2 với DWG thật và mở lại dự án sau khởi động lại. Hai DWG Nha02 đã khớp 10/10 trục với IFC; 23/23 tệp từng được xác minh trên R2. Artifact và manifest của các lượt test này đã dọn; cần chuẩn bị lại trước khi chạy các lệnh test thật. Bộ cài NSIS ở mục 5 vẫn giữ nguyên; chưa kiểm thử wizard cài trên máy khác. Hướng dẫn cài ODA áp dụng riêng trên mỗi máy; app chỉ tích hợp việc gọi bộ chuyển đã cài.

**Mở app để sử dụng với hồ sơ thật:** dừng phiên cũ bằng Ctrl+C, dùng terminal PowerShell mới, giữ cấu hình MongoDB làm việc đã lưu:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
npm.cmd start
```


Lệnh `npm start` build giao diện rồi chạy cùng backend local tại `http://127.0.0.1:1420`, giảm bộ nhớ dành cho môi trường phát triển khi đọc IFC. Mỗi lần chạy sẽ build lại để dùng mã mới. Dùng `npm run dev` khi sửa source và cần cập nhật giao diện trực tiếp. Chỉ chạy một phiên trên cổng 1420; đóng ứng dụng nặng để dành khoảng 4–5 GiB RAM trống khi thử bộ 35.

Giữ terminal mở khi sử dụng app. Dòng `Terminate batch job (Y/N)?` cho biết terminal đang nhận yêu cầu dừng; xác nhận dừng có thể đóng bộ xử lý và gây `ECONNRESET` ở proxy. Để dừng một lượt kiểm tra, dùng **Hủy kiểm tra va chạm** trong app. Sau khi sửa source, khởi động lại bằng lệnh trên để nạp cả backend và giao diện mới.

Đăng nhập bằng tài khoản hiện có và tạo/chọn dự án để nhập hồ sơ. Bản Windows 0.12.0 ở mục 5 chưa chứa các thay đổi đọc IFC mới này; cần build lại bộ cài để áp dụng trong app cài đặt. Tài khoản và cấu hình kết nối tiếp tục được giữ.

Sau bản sửa va chạm 08/11, khởi động lại **cả phiên terminal chạy app** bằng lệnh `npm.cmd start` ở trên để nạp backend mới; chỉ tải lại trình duyệt chưa nạp lại backend. Cache của 4 IFC Timber đã sẵn sàng trên máy này, có thể chọn lại cùng hồ sơ và chạy kiểm tra ngay. IFC mới hoặc cấu hình hình học thay đổi sẽ cần dựng cache tương ứng ở lượt đầu.

**Tạo lại bản xem Office sau bản sửa 08/11:** dừng phiên app cũ bằng Ctrl+C (trả lời Y nếu terminal hỏi), chạy `npm.cmd start`. Trong **Dự án và lịch sử**, điền revision mới như `R02`, bấm **Mở revision**, nhập lại bộ IFC Office rồi **Bắt đầu kiểm tra**. Cùng nguồn/cùng revision trả báo cáo đã lưu, nên chỉ tải lại trang hoặc nhập lại vào `R01` sẽ giữ bản xem cũ. Báo cáo/revision và checksum R2 cũ được giữ nguyên; bản xem mới hiện dung lượng đã tối ưu trong chi tiết IFC. Dành khoảng 5 GiB RAM trống cho lượt nhập HVAC Office đã đo; app tiếp tục dừng an toàn nếu ngân sách thực tế không đủ.

**Sau lần dọn 08/11:** đăng nhập bằng tài khoản cũ, tạo dự án mới và nhập bộ nguồn ở `R01`; các dự án test trước đó đã được xóa theo yêu cầu. Tệp gốc, Qwen/adapter và thông tin kết nối vẫn còn. Lượt nhập và va chạm đầu tiên sẽ dựng lại cache.

### 13. Giao bài, nộp minh chứng và công bố đánh giá · 10/11/2026

Admin dùng **Tài khoản và phân quyền** để tìm theo mã/tên/email, lọc vai trò hoặc trạng thái; **Cấp tài khoản** để cấp từng người hoặc Excel. **Cấu hình dịch vụ** hiển thị trạng thái MongoDB/R2/Qwen/Gmail của môi trường đang chạy và giữ form Gmail hiện có. Cấu hình R2/Qwen không đồng nghĩa dịch vụ đã qua thử nghiệm đầu cuối. **Nhật ký quản trị** chỉ hiện người thao tác, hành động, mã và thời gian; không hiện mật khẩu, khóa hay nội dung bài riêng.

Luồng thực hành:

1. Giảng viên vào **Lớp giảng dạy → mở lớp → Bài thực hành → Tạo bài thực hành**, nhập yêu cầu, hạn nộp tùy chọn và bảng tiêu chí; giao toàn bộ lớp hoặc chọn nhóm sinh viên rồi **Giao bài thực hành**. Ba tiêu chí 40/40/20 là giá trị khởi đầu để giảng viên chỉnh, chưa phải thang đánh giá chuyên ngành đã nghiệm thu. Tiêu chí và người nhận được chốt khi giao; muốn đổi yêu cầu thì tạo bài mới.
2. Sinh viên mở **Lớp của tôi → mở lớp → Bài thực hành**, đọc yêu cầu/tiêu chí. Vào **Tự kiểm tra BIM** để tạo dự án, nhập IFC/DWG/DXF/PDF và lưu kết quả. Hồ sơ 3D không bắt buộc có DXF. Nếu giảng viên mở bài trên máy khác, đồng bộ dự án lên R2 và xác minh đủ tệp trước khi nộp.
3. Chọn **Nộp bài**, chọn dự án của chính mình và lượt kiểm tra kèm bài; có thể nộp hồ sơ không kèm lượt va chạm. Mỗi lần nộp giữ đúng ID/hash tệp và bảng tiêu chí. Sửa dự án không thay bản đã nộp; bài sửa nộp thành lần tiếp theo. Nộp muộn được ghi nhận rõ, không tự trừ điểm.
4. Giảng viên mở **Bài nộp cần chấm → Mở đánh giá**, xem đúng IFC/bản vẽ đã nộp, cô lập cặp cấu kiện trong 3D hoặc tải tệp nguồn. Nhập điểm và nhận xét từng tiêu chí, lưu nháp hoặc công bố. Backend tính tổng và kiểm tra giới hạn tiêu chí, người phụ trách, phiên đăng nhập và phiên bản; hai phiên không ghi đè điểm lẫn nhau. Điểm đã công bố chỉ được cập nhật bằng một lần công bố mới, không chuyển lại thành nháp.
5. Sinh viên vào **Điểm và phản hồi** để xem kết quả đã công bố, nhận xét theo tiêu chí và tải JSON của lần nộp. Điểm nháp và phân tích riêng của người chấm không hiển thị cho sinh viên. Giảng viên xem các kết quả đã công bố trong **Bảng điểm**.

Qwen trong **Minh chứng bài nộp** tái sử dụng runtime local và bằng chứng hình học của lượt kiểm tra đã nộp. Có hủy, kiểm tra đầu ra và kiểm tra lại quyền trước khi lưu. Qwen chưa fine-tune chuyên ngành, không tự tính/công bố điểm, không thay người chấm kiểm chứng thao tác trong Revit hoặc tiêu chí chưa có dữ liệu. Số va chạm không được tự quy đổi thành điểm.

Dữ liệu mới lưu ở `practice_assignments` và `practice_submissions`, tách khỏi nhãn dự án. Giảng viên chỉ đọc đúng minh chứng của bài mình phụ trách, không tự mở toàn bộ dự án hoặc các bản nháp sinh viên tải lên sau đó. Dự án đang làm minh chứng cho bài đã nộp bị chặn xóa để giữ hồ sơ đối chiếu. Các dự án và công cụ cũ vẫn nằm ở **Không gian cá nhân**; Người dùng tiếp tục giao diện cũ.

Kiểm thử UI tự tạo database **localhost riêng**, dùng ba IFC hình học nhỏ đi qua bộ xử lý thật, không dùng Atlas/R2 làm việc; tự dọn database và cache của lần thử. Cần MongoDB local và Chromium theo mục kiểm thử hiện có:

```powershell
npm.cmd run test:roles
```

Ảnh, log và đối chiếu baseline Người dùng tại `.local/role-workspaces-20261110/` (được bỏ qua bởi Git). Có baseline thì kiểm tra cả ảnh, che riêng canvas đang quay; checkout mới chưa có baseline vẫn kiểm tra menu và luồng bốn vai trò. Đây là kiểm thử kỹ thuật bằng dữ liệu tổng hợp, chưa phải nghiệm thu chất lượng điểm chuyên ngành hoặc kiểm thử nhiều máy dùng chung Atlas/R2. Bộ cài Windows cũ chưa chứa thay đổi này.

Kiểm chứng mốc này: build và luồng UI bốn vai trò desktop/390 px đạt; 373 ca backend đạt/3 skip tùy chọn, sau chỉnh prompt có thêm lượt 29 ca hồi quy phần AI/bài thực hành đều đạt. Qwen NF4 local thật qua API bài nộp hoàn tất khoảng 43 giây trên ba IFC tổng hợp/hai cặp; trọng số được xác minh, phân tích lưu/mở lại đúng người chấm và không tự tạo điểm. Thử trạng thái tạo/hủy/khóa ô điểm ở UI dùng phản hồi kiểm soát, tách khỏi phép thử model thật. Các database thử chỉ ở localhost và được dọn.

### 14. Lớp thực hành và danh sách sinh viên · 10/11/2026

**Giảng viên:** vào **Lớp giảng dạy → Tạo lớp thực hành**, điền mã, tên, học kỳ và mô tả. Mã dùng chữ/số/gạch nối/gạch dưới; không trùng mã trong cùng học kỳ của chính giảng viên đó. Trang lớp luôn hiện mã, tên, học kỳ và người phụ trách, với các tab **Tổng quan lớp – Sinh viên – Bài thực hành – Bảng điểm**. Có thể sửa thông tin lớp; lớp hành chính là thông tin bổ sung của thành viên, không thay cho lớp thực hành.

Trong tab **Sinh viên**, chọn **Thêm sinh viên**, tìm tài khoản đã được Admin cấp theo MSSV/tên và chọn người cần thêm. Có thể điền lớp hành chính cho nhóm được chọn; để trống giữ thông tin đã có. **Nhập danh sách Excel** nhận .xlsx một sheet, tối đa 200 dòng/2 MiB, với cột **Mã sinh viên** và cột tùy chọn **Lớp hành chính**. Dùng mẫu trong app và định dạng mã là Text để giữ số 0 đầu. App hiển thị người khớp theo tài khoản, lỗi mã trùng/không tồn tại/công thức; sửa hết lỗi trước khi xác nhận. Nhập danh sách lớp không tạo tài khoản, đổi vai trò hoặc sinh mật khẩu; thiếu tài khoản cần Admin cấp trước.

**Sinh viên:** mục **Lớp của tôi** và phần Tổng quan hiển thị các lớp đang tham gia cùng giảng viên/học kỳ. Mở lớp để xem yêu cầu, bài được giao và **Kết quả của tôi**; không có quyền mở danh sách cá nhân hoặc điểm của sinh viên khác. Một sinh viên có thể tham gia nhiều lớp. Chưa có lớp thì liên hệ giảng viên bằng MSSV/tên đăng nhập; vẫn có thể tự kiểm tra hồ sơ BIM cá nhân.

Khi giao bài, chọn **Giao cho toàn bộ lớp** hoặc bỏ chọn để chọn nhóm. Danh sách người nhận được chốt tại lúc giao, tối đa 200 sinh viên mỗi bài. Sinh viên được thêm sau không tự nhận lại các bài cũ; cần bài mới với đúng người nhận. Phiên đang mở lớp cũ sẽ được yêu cầu tải lại nếu danh sách vừa thay đổi trước khi giao. Nộp/chấm/xem IFC và Qwen tiếp tục dùng luồng tại mục 13.

Tab **Bảng điểm** của giảng viên cho chọn từng bài, liệt kê cả người được giao nhưng chưa nộp và mở đúng lần cần chấm. Khi sinh viên nộp lại, điểm đã công bố của lần trước vẫn được giữ và hiển thị bên cạnh trạng thái lần mới. **Xuất bảng điểm Excel** xuất MSSV, lớp hành chính, trạng thái lần mới nhất, lần đã công bố, điểm và phản hồi; nội dung nhập vào được xuất thành ô văn bản để không thực thi công thức. Sinh viên xem kết quả riêng, không tải bảng điểm toàn lớp.

Nút **Thông báo** trên thanh đầu trang của giảng viên/sinh viên hiển thị việc thêm lớp, giao/nộp bài và công bố điểm; có đánh dấu đã đọc và hạn nộp trong 7 ngày tới. Thông báo chỉ trong app, không tự gửi mail hoặc thông báo ngoài. Liên kết bài cũ theo lớp hiện tại dù sự kiện đã được ghi trước khi gán lớp. Hạn của lớp đã lưu trữ và bài sinh viên đã nộp không tiếp tục nhắc nộp.

**Bài cũ:** vào **Không gian cá nhân → Bài thực hành chưa gán lớp → Gán vào lớp**. Lớp nhận phải có đủ sinh viên đã được giao bài đó. App không tự đoán theo tên nhóm và không sửa snapshot, điểm hoặc minh chứng của các lần nộp trước. Không tự chuyển một bài đã có lớp sang lớp khác.

**Lưu trữ:** giảng viên chọn **Lưu trữ lớp** và xác nhận. Lớp trở thành chỉ đọc; không nhận thành viên, giao/nộp/chấm bài hoặc tạo phân tích mới, nhưng vẫn xem hồ sơ/điểm đã có. Mở lại lớp bằng tab **Đã lưu trữ → Mở lại lớp**. Gỡ sinh viên chỉ ngừng việc nhận/nộp mới trong lớp; sinh viên vẫn đọc bài đã nộp và điểm riêng trong lịch sử cá nhân. Các thao tác ghi dùng revision/khóa chung; nếu có tác vụ đang ghi, app báo bận để thử lại, không ghi đè.

Kiểm thử UI bằng `npm.cmd run test:classes`: database localhost/thư mục riêng, ba IFC tổng hợp qua parser thật, nhập/xuất Excel, thông báo, chuyển lớp/bài và lưu trữ; không ghi Atlas/R2 làm việc. Ảnh/log/JUnit ở `.local/classes-20261110/`. UI Qwen dùng phản hồi kiểm soát; mốc lớp không thay trọng số hoặc fine-tune mô hình. Chưa build lại bộ cài Windows hoặc nghiệm thu dùng chung nhiều laptop.

Kiểm chứng cuối mốc lớp: **384 backend tests đạt, 3 skip tùy chọn**, build và hai parser stream đạt. Playwright desktop/390 px hoàn tất luồng lớp và giữ ảnh/menu Người dùng khớp baseline, không có lỗi JavaScript; đã thử request bảng điểm chậm và chuyển giữa hai lớp để tránh hiển thị nhầm kết quả. Có review độc lập; biên bản `.local/classes-20261110/verification.json`. Database/cache thử được dọn, giữ các tài khoản, cấu hình và hồ sơ làm việc.

Để áp dụng bản source mới, dừng terminal app cũ bằng **Ctrl+C** rồi chạy lại:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
npm.cmd start
```

### 15. Knowledge và thực nghiệm ARCH–STR · 13/11/2026

Trong app, nhập một IFC ARCH và một IFC STR của cùng công trình, kiểm tra đơn vị/tọa độ/phương án, chạy va chạm rồi chọn một cặp để tạo đề xuất Qwen. Cặp cửa–dầm, thang–sàn và tường–cột có hướng dẫn xây dựng tương ứng; cặp proxy không rõ loại giữ hướng dẫn trung tính. Thẻ nguồn cho biết căn cứ và trạng thái chờ chuyên gia. Tệp DXF/PDF chỉ bổ sung đối chiếu khi có. Chạm bề mặt, lỗ mở/tham chiếu chung hoặc giao có chủ ý cần kiểm chứng trước khi gọi là lỗi thiết kế.

Knowledge được lưu tại [arch_str_knowledge.json](../../backend/app/arch_str_knowledge.json), gồm 10 thẻ/13 nguồn buildingSMART, IfcOpenShell và Autodesk. Mỗi thẻ có phạm vi, giới hạn và ngày tổng hợp; trạng thái là `draft_for_expert_review`, chỉ dùng tư vấn. Không coi số đo khoảng cách bề mặt là kết quả kiểm tra tĩnh không hoặc quy chuẩn. Prompt và validator không yêu cầu trường tuyến ống cho cặp cấu kiện xây dựng; quyền/lịch sử và khả năng MEP cũ tiếp tục được giữ.

Đã chạy hai IFC Architectural/Structural trong `data/inputs/37/MODEL`: 7.645 cấu kiện, 0 thiếu hình học, 237 bề mặt chưa kín; 2.796 giao + 1.129 cặp cần rà soát, kết quả **partial**. Cùng gốc context chỉ là điều kiện nghiên cứu, chưa xác nhận điểm khống chế độc lập. Hai IFC nguồn giữ nguyên hash; phép thử không ghi Atlas/R2 làm việc. Thời gian hình học/va chạm 117,759 giây không bao gồm toàn bộ quá trình nhập. Model Qwen3-4B NF4 thật trả đề xuất/kết luận qua API trong 46,188/42,906 giây, lưu và đọc lại sau phiên mới; chưa đánh giá độ đúng chuyên ngành.

Bộ bàn giao tại [data/exports/arch_str_2026-11-13](../../data/exports/arch_str_2026-11-13/delivery.json):

- [100 ca ứng viên Snowdon](../../data/exports/arch_str_2026-11-13/snowdon/candidate-labels.json): AS01=3, AS02=4, AS03=93, có `pilot_case_ids` để bắt đầu 10 ca. Nhãn để trống, chưa được phép train; đây là registry nghiên cứu, không phải tệp nhập nhãn trực tiếp trong app.
- [Rubric đề xuất 100 điểm](../../data/exports/arch_str_2026-11-13/snowdon/rubric-proposal.json), [giao thức benchmark](../../data/exports/arch_str_2026-11-13/snowdon/benchmark-protocol.json) và [split manifest](../../data/exports/arch_str_2026-11-13/snowdon/split-manifest.json): chờ duyệt tiêu chí, xác minh nhãn/quyền dùng dữ liệu và bổ sung công trình độc lập; chưa chạy so sánh chất lượng hoặc fine-tune.
- 60 ca hộp tổng hợp có đáp án hình học dựng trước: [hard clash](../../data/exports/arch_str_2026-11-13/analytic/evaluation.json) và [clearance](../../data/exports/arch_str_2026-11-13/analytic/clearance-evaluation.json) đều precision/recall 1,0 trong bộ này. Không suy thành độ chính xác trên công trình thật hoặc ý đồ thiết kế.

Kiểm chứng mốc này: **408 backend tests đạt, 2 skip** (tệp lớn và khởi động desktop tùy chọn); build frontend đạt. UI 1536 px/390 px nhập hai IFC tổng hợp qua parser thật, chạy va chạm và chọn 3D; phần AI trong UI dùng fixture, phép thử Qwen thật tách riêng. Log/JUnit và kết quả model thật ở `.local/arch-str-20261113/`. Chạy lại UI cần MongoDB localhost và Chromium theo cấu hình kiểm thử hiện có; script tự tạo IFC và dọn database/thư mục thử riêng:

```powershell
npm.cmd run test:arch-str
```

Để chạy lại nghiên cứu ngoài app, dùng **thư mục đầu ra mới, chưa tồn tại**, nằm ngoài thư mục IFC nguồn. Lệnh giữ nguyên nguồn và không ghi MongoDB/R2. Lượt `pair` là thực nghiệm có điều kiện, không tự xác nhận tọa độ cho dự án trong app:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
$env:PYTHONPATH = 'backend;.'
.venv\Scripts\python.exe -m backend.research.arch_str analytic 'data/exports/my-analytic-run'
.venv\Scripts\python.exe -m backend.research.arch_str pair 'data/inputs/37/MODEL/Snowdon Towers Sample Architectural.ifc' 'data/inputs/37/MODEL/Snowdon Towers Sample Structural.ifc' 'data/exports/my-snowdon-run'
```

Để dùng thay đổi trong app, dừng terminal app cũ bằng **Ctrl+C**, rồi chạy một phiên:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
npm.cmd run dev
```

Source đã cập nhật; bộ cài Windows chưa được build lại. Các ca công trình thật cần giảng viên/kỹ sư duyệt trước khi dùng làm ground truth, benchmark chất lượng hoặc dữ liệu train.

**Pilot đã chạy trong app · 13/11/2026:** đăng nhập admin → **Không gian cá nhân → Kiểm tra hồ sơ**, chọn dự án **Snowdon_ARCH_STR_Pilot_20261113**, mở lượt `27bc9e22a6de4b708451103ed5f01412` trong lịch sử. Đã nhập hai IFC thật, chạy va chạm và cô lập/xoay/phóng 10 cặp trong 3D; lưu 10 nhận xét sơ bộ với nguồn `assistant`, trạng thái **Thiếu dữ liệu**, chưa được chuyên gia xác nhận. Qwen thật có 8/10 đề xuất từng cặp hợp lệ và một kết luận tổng thể; 2 phản hồi không hợp lệ bị chặn. Đã khởi động lại backend và đăng nhập browser mới để kiểm tra nguồn, tham số, nhãn và lịch sử còn nguyên. 13 test project/pilot, UI tổng hợp desktop/mobile và build đạt; chưa phải đánh giá độ chính xác chuyên ngành.

Lượt app có 2.796 giao hình học + 1.121 cặp bề mặt cần rà soát, vẫn `partial` do 237 hình học chưa kín. Nhóm bề mặt khác lượt offline; đã lưu đối chiếu riêng, chưa xác định nguyên nhân. Hai IFC nguồn giữ nguyên hash. Bộ kết quả: [biên bản](../../data/exports/arch_str_2026-11-13/pilot-app-20261113/summary.json), [JSON xuất lại sau restart](../../data/exports/arch_str_2026-11-13/pilot-app-20261113/dataset.json), [Excel 10 ca chờ duyệt](../../data/exports/arch_str_2026-11-13/pilot-app-20261113/10_CA_CHO_CHUYEN_GIA_DUYET.xlsx). Excel để trống phần xác nhận chuyên gia, không nhập trực tiếp vào app hoặc dùng train. R2 backup và bộ cài chưa được kiểm thử lại ở lượt này.

### 16. Bộ JP và dữ liệu tự gán nhãn để train pilot · 13/11/2026

Đăng nhập → **Không gian cá nhân → Kiểm tra hồ sơ** → chọn **JP_ARCH_STR_Training_20261113** → mở lượt `c954796a927c4bd3b51119ac39e39954`. Hai IFC được nhập đúng ARCH/STR, giữ nguyên vị trí gốc. Các tầng cùng tên chênh khoảng 100 mm; chưa tự coi là sai tọa độ hoặc tự dịch mô hình. MEP được giữ cho phạm vi sau. Dự án `test` và lịch sử Snowdon vẫn còn.

Đã kiểm tra 5.830 cấu kiện, không thiếu hình học, 83 hình học chưa kín; engine báo 2.478 giao + 170 bề mặt cần rà soát. Lọc trạng thái **Thiếu dữ liệu** để xem 160 ghi chú. Trong ghi chú, 120 cặp có xác nhận giao trên mesh bằng thuật toán bổ sung; 40 cặp còn bất định. Trạng thái quyết định thiết kế vẫn “Thiếu dữ liệu” vì giao khối không tự là lỗi. 80 ca không giao có AABB tách biệt được lưu trong bộ train riêng.

Bộ hiện hành ở [jp-labels-v2](../../data/exports/arch_str_2026-11-13/jp-labels-v2/delivery.json):

- [Excel 240 nhãn](../../data/exports/arch_str_2026-11-13/jp-labels-v2/NHAN_JP_240_CA.xlsx): 120 giao đã kiểm chứng trên mesh, 80 không giao trong cặp, 40 chưa đủ bằng chứng; có nguồn, phương pháp và GUID.
- [95 prompt train](../../data/exports/arch_str_2026-11-13/jp-labels-v2/train.jsonl), [54 prompt validation phát triển](../../data/exports/arch_str_2026-11-13/jp-labels-v2/development_validation.jsonl), [dataset card](../../data/exports/arch_str_2026-11-13/jp-labels-v2/DATASET_CARD.md), [giao thức gán nhãn có nguồn](../../data/exports/arch_str_2026-11-13/jp-labels-v2/label-protocol.json).
- [Kiểm chứng trước train](../../data/exports/arch_str_2026-11-13/jp-labels-v2/training-readiness.json): trọng số Qwen đúng hash; đủ tokenizer/context/mask, mẫu dài nhất 636 token, không cắt completion. Chưa chạy optimizer hoặc kích hoạt adapter.

Đây là nhãn do trợ lý + quy tắc kiểm chứng kỹ thuật tạo, **được dùng cho SFT pilot phản hồi phối hợp**. `expert_accepted=false`, không dùng để tự chứng minh độ chính xác thiết kế hoặc chấm điểm chính thức. JP là train; toàn bộ Snowdon chỉ development validation, đã được dùng trước đây; chưa có test cuối độc lập. V1 là bản kiểm tra ban đầu, dùng V2 cho bước tiếp theo. Bộ mẫu còn lệch về AS03 (175/240 ca), có AS01=48 và AS02=17. Các nhóm cần được mở rộng bằng công trình độc lập khi đánh giá tổng quát.

Để **train thử 20 bước QLoRA** trên GPU laptop, dừng app bằng `Ctrl+C` trước để tránh chia sẻ GPU với viewer/Qwen. Tại thư mục gốc chạy lệnh dưới bằng môi trường AI đã có; đầu ra/adapter phải chưa tồn tại:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
.venv-ai\Scripts\python.exe -m backend.research.pilot train --config 'data/exports/arch_str_2026-11-13/jp-labels-v2/training-config.json' --dataset 'data/exports/arch_str_2026-11-13/jp-labels-v2/train.jsonl' --output 'data/exports/arch_str_2026-11-13/jp-labels-v2/pilot-training.json' --adapter-dir 'data/adapters/jp-feedback-pilot-v1'
```

Trainer kiểm manifest/hash, chặn validation lọt vào train, lấy mẫu xen kẽ loại nhãn, chỉ tính loss trên completion và dừng nếu mẫu vượt context. Nó giữ nguyên trọng số gốc, lưu adapter riêng và kiểm nạp lại/hash; không tự thay model đang dùng trong app. 20 bước là kiểm chứng pilot, chưa phải huấn luyện hoàn chỉnh hoặc bằng chứng cải thiện chuyên ngành. VRAM train thực tế sẽ được đo khi chạy lệnh; chưa được suy từ kiểm tra tokenization.

Có thể kiểm tra lại dữ liệu mà chưa train bằng cùng lệnh, thêm `--validate-only` và dùng một đường dẫn `--output` mới. Mốc này có 88 test backend liên quan, build và UI tổng hợp/JP thật desktop-mobile đạt; không có lỗi JavaScript. Qwen base tạo kết luận tổng thể thành công, còn một đề xuất từng cặp bị chặn định dạng; phản hồi bị chặn không được dùng làm nhãn. Bộ cài Windows và R2 backup chưa được chạy lại trong mốc JP.

### 17. Qwen đã sửa và train pilot · 14/11/2026

Ca tường–cột từng bị chặn không phải JSON hỏng: Qwen chọn `coordinate_opening` với `target=pair` và thiếu điều kiện phê duyệt kết cấu. [Chẩn đoán model thật](../../data/exports/qwen_2026-11-14/diagnosis/summary.json) ghi đúng điều kiện bị vi phạm. Prompt mới chỉ đưa các lựa chọn phù hợp với cặp; [chạy lại cùng ca](../../data/exports/qwen_2026-11-14/prompt-fix/summary.json) hợp lệ trong khoảng 46,1 giây. Validator vẫn giữ nguyên các giới hạn thiết kế, nguồn và số liệu; lỗi có mã chẩn đoán hữu hạn trong `X-BIM-AI-Reason`. Nếu đầu ra chưa hợp lệ, app chỉ cho thử sửa một lần; không lưu phản hồi vẫn sai hoặc phiên/quyền đã bị thu hồi sau suy luận.

Bộ [JP V3](../../data/exports/qwen_2026-11-14/jp-labels-v3/dataset.json) giữ nguyên 240 nhãn hình học/proof V2, chỉ tạo lại prompt theo app hiện tại; bộ cũ không bị sửa. [Kiểm chứng trước train](../../data/exports/qwen_2026-11-14/jp-labels-v3/training-readiness.json) dùng tokenizer/trọng số thật. [Pilot đã chạy](../../data/exports/qwen_2026-11-14/jp-labels-v3/pilot-training.json): 20/20 cập nhật optimizer, không bước bị bỏ; khoảng 94,0 giây toàn lượt, trong đó train 59,9 giây. Adapter đổi thật và nạp lại khớp tensor; lưu ở `data/adapters/jp-feedback-pilot-v1`, không sửa trọng số base. Đây là 20 bước khả thi, không phải đã học hết 95 mẫu hoặc hoàn tất fine-tune chuyên ngành. PyTorch ghi GPU allocated đỉnh 3,63 GiB, allocator reserved 4,88 GiB; hai số đo này không phải hai số dung lượng VRAM vật lý. Chạy train riêng khi app đã dừng.

[Đối chiếu 12 mẫu validation phát triển](../../data/exports/qwen_2026-11-14/comparison-summary.json) dùng cùng prompt/giới hạn/validator: base 12/12 hợp lệ, adapter 12/12; trùng action-target của phản hồi mẫu trợ lý đều 7/12. Không dùng số này làm độ chính xác thiết kế, không kết luận adapter tốt hơn base. Snowdon đã tham gia phát triển nên chưa phải blind test; cần một công trình khác được khóa riêng để đánh giá độc lập.

Adapter chỉ áp dụng cho **đề xuất từng cặp cấu kiện xây dựng thuộc phạm vi ARCH–STR**; cặp có tuyến MEP hoặc proxy chưa phân loại, kết luận tổng thể và phân tích bài nộp tiếp tục dùng base vì chưa có tập train tương ứng. Cấu hình pin SHA-256 của cả JSON LoRA và safetensors, revision base và PEFT; worker kiểm đủ tensor LoRA, từ chối checkpoint thiếu tensor/đính kèm trọng số base. UI ghi riêng “Model gốc” hoặc “Adapter pilot” theo đúng phản hồi đã lưu. Đây là adapter thử nghiệm phản hồi kỹ thuật, chưa phải model chấm điểm được nghiệm thu.

Đã bật adapter trong app source và chạy lại **API thật trên ca JP từng lỗi**: hợp lệ ngay lần đầu khoảng 47,85 giây, lưu/đọc lại đúng adapter. UI thật 1536/390 px mở được lịch sử, không mock API/không lỗi JavaScript. [Biên bản đầy đủ](../../data/exports/qwen_2026-11-14/delivery.json), [phản hồi đã lưu](../../data/exports/qwen_2026-11-14/native-adapter-advice.json), [ảnh desktop](../../data/exports/qwen_2026-11-14/native-ui/desktop.png). Toàn bộ backend dưới tài khoản Windows thật **456 passed/3 skipped**, 27 test sửa lỗi/adapter sau phần tương thích CLI và giới hạn phạm vi đạt, 3 test LoRA CPU đạt; build và UI tổng hợp đạt. Test DPAPI cần tài khoản Windows thật; lượt restricted sandbox không được coi là kiểm chứng native. Bộ cài Windows chưa rebuild; chưa có test cuối độc lập/phê duyệt chuyên ngành.

**Dữ liệu cần đưa thêm:** pilot hiện tại đã chạy được, không cần bổ sung hồ sơ để lặp lại bước kỹ thuật. Để mở rộng train và đánh giá:

1. Mỗi công trình có **một IFC ARCH + một IFC STR** cùng phương án/giai đoạn; ghi rõ đơn vị, tọa độ và căn cứ cốt/tầng FFL/SSL. Đặt trong `data/inputs/<ma_cong_trinh>/ARCH.ifc` và `STR.ifc`. Giữ mọi phiên bản/tầng cùng công trình trong một tập dữ liệu.
2. Bổ sung ít nhất **một công trình chưa dùng trong phát triển** và khóa làm test trước khi chọn checkpoint; thêm các công trình khác cho train/validation khi có. Không chia tầng hoặc đổi tên một công trình để tạo test giả.
3. Mỗi ca gồm hai GUID/cặp bằng chứng, nhãn hình học, quyết định thiết kế khi có căn cứ, lý do, phản hồi mẫu và kiểm tra tiếp theo. Có cả giao, không giao, giao có chủ ý và thiếu dữ liệu. Ghi rõ nguồn nhãn; không tự đặt `expert_accepted=true`.
4. PDF/DXF/DWG và Rule dự án bổ sung nếu có; ghi Rule ID hoặc trang/căn cứ. **MEP không bắt buộc**. Muốn học chấm điểm cần thêm rubric/trọng số, bài làm và điểm/nhận xét giảng viên; số va chạm không tự là điểm.

[Excel trống để ghi hồ sơ và nhãn bổ sung](../../data/exports/qwen_2026-11-14/DU_LIEU_CAN_BO_SUNG.xlsx) không chứa dữ liệu giả hoặc xác nhận chuyên gia giả. Đây là bảng thu thập, không phải file được trainer đọc trực tiếp. Qwen học từ **bằng chứng trích xuất + Rule + phản hồi mẫu trong JSONL**, không đưa IFC/PDF thô trực tiếp vào optimizer. Bộ V3 gồm `train.jsonl`, `development_validation.jsonl`, `dataset.json`, `knowledge.json`, `label-protocol.json`; manifest/hash phải khớp.

Để train lại pilot với dữ liệu hiện tại, dừng app bằng `Ctrl+C`, dùng tên adapter/output **mới**:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
.venv-ai\Scripts\python.exe -m backend.research.pilot train --config 'data/exports/qwen_2026-11-14/jp-labels-v3/training-config.json' --dataset 'data/exports/qwen_2026-11-14/jp-labels-v3/train.jsonl' --output 'data/exports/qwen_2026-11-14/jp-labels-v3/next-pilot.json' --adapter-dir 'data/adapters/jp-feedback-pilot-v2'
```

Không đổi cấu hình app chỉ vì train loss giảm. So sánh trên validation với cùng đầu vào, kiểm JSON/nguồn/phạm vi, phản hồi thận trọng và nguồn model; đánh giá chuyên ngành cần bộ test và nhãn độc lập. CLI `pilot` vẫn chủ ý giới hạn 20–50 bước; trainer theo epoch được bổ sung riêng ở mục 18, không đổi giới hạn của pilot cũ.

Lệnh chọn adapter pilot đang có (dừng app trước, chạy ở gốc repo rồi mở lại app):

Khi chọn adapter, lệnh chỉ cấu hình thư mục dữ liệu hiện tại (`BIM_DATA_DIR`, mặc định `data/inspections`). Bản cài Windows chưa được build lại nên giữ cấu hình base riêng; không tự ghi adapter mới vào cấu hình của bản cài cũ.

```powershell
$env:PYTHONPATH = 'backend'
.venv\Scripts\python.exe -m app --configure-ai --ai-python '.venv-ai/Scripts/python.exe' --ai-model 'data/models/qwen3-4b' --ai-adapter 'data/adapters/jp-feedback-pilot-v1'
npm.cmd run dev
```

Quay về model gốc bằng cùng lệnh cấu hình, **bỏ `--ai-adapter`**:

```powershell
$env:PYTHONPATH = 'backend'
.venv\Scripts\python.exe -m app --configure-ai --ai-python '.venv-ai/Scripts/python.exe' --ai-model 'data/models/qwen3-4b'
npm.cmd run dev
```

### 18. Knowledge theo tình huống và train theo epoch · 17/11/2026

Bộ hiện hành: [dataset-v5](../../data/exports/feedback_2026-11-17/dataset-v5/DATASET_CARD.md), [97 mẫu train](../../data/exports/feedback_2026-11-17/dataset-v5/train.jsonl), [54 mẫu development validation](../../data/exports/feedback_2026-11-17/dataset-v5/development_validation.jsonl), [audit](../../data/exports/feedback_2026-11-17/dataset-v5/audit.json). JP có 242 ca hình học gốc, sau loại đầu vào lặp còn 97 prompt; Snowdon có 85 ca gốc/54 prompt. Train: 45 giao, 49 không giao trong cặp và 3 thiếu bằng chứng. Validation: 25/27/2. Không trùng hash IFC hoặc prompt giữa hai tập. Không cộng ca lặp thành dữ liệu độc lập.

Hai ca bề mặt bổ sung được tính lại bằng mesh nguồn; giữ nhãn thiếu bằng chứng, không biến thành lỗi thiết kế. Target do trợ lý soạn theo quy tắc, có 16 dạng phản hồi train, `expert_accepted=false`, `design_label=null`. Các checklist mới là **việc cần kiểm** về lỗ mở, thang, khai báo chịu lực và liên kết; chưa phải giá trị thuộc tính đã trích xuất hoặc quyết định thiết kế đã duyệt. AS04 tiếp tục dành cho tham chiếu chung; **AS05** là sàn–tường/kết cấu. V4 lưu nguyên để truy vết đợt train; V5 sửa mã nhóm/protocol. [Đối chiếu fingerprint](../../data/exports/feedback_2026-11-17/metadata-correction.json) chứng minh hai JSONL, Knowledge và cấu hình train V4/V5 giống hệt, không phải hai bộ mẫu train khác nhau.

Knowledge v3 có 13 thẻ/18 nguồn. Đợt này đọc thêm nguồn gốc về [LoadBearing](https://raw.githubusercontent.com/buildingSMART/IFC4.x-development/ifc4.3-main/reference_schemas/psd/Pset_WallCommon.xml), [IFC connections](https://raw.githubusercontent.com/buildingSMART/IFC4.x-development/ifc4.3-main/docs/schemas/core/IfcProductExtension/Entities/IfcRelConnectsElements.md), [IDS property facets](https://github.com/buildingSMART/IDS/blob/development/Documentation/UserManual/property-facet.md), [QLoRA](https://arxiv.org/abs/2305.14314), PEFT/Transformers và datasheets. [Protocol](../../data/exports/feedback_2026-11-17/dataset-v5/label-protocol.json) ghi đầy đủ 9 nguồn đọc trong đợt này, mục đích và giới hạn. Tài liệu IFC4.3 development được dùng làm hướng dẫn khái niệm cho IFC4, không là chứng nhận quy chuẩn, chứng cứ đã chạy IDS hoặc phê duyệt của chuyên gia.

[Train GPU thật](../../data/exports/feedback_2026-11-17/training/result.json) trên RTX 3050 Laptop: hai epoch, accumulation 2, rank 4 q/v, NF4, completion-only, 98 cập nhật thực/không AMP skip. Mỗi epoch dùng đủ 97 case duy nhất; dài nhất 682 token, không cắt completion. Toàn lượt 1.121,44 giây. Macro validation loss 2,12056 trước train → 0,70051 → 0,44617; chọn epoch 2 với ngưỡng cải thiện `min_delta=0,001`. Đây là loss khớp phản hồi mẫu trợ lý, không phải tỷ lệ chẩn đoán đúng thiết kế. Checkpoint lưu riêng từng epoch ở `data/exports/feedback_2026-11-17/training/result-checkpoints/`; adapter được chọn ở `data/adapters/arch-str-feedback-v2`, đã kiểm nạp lại/tensor/hash. Checkpoint chỉ chứa adapter, chưa hỗ trợ tiếp tục đúng trạng thái optimizer của lần chạy bị ngắt.

**Đánh giá/kích hoạt:** đã so base và candidate bằng Qwen thật trên toàn bộ 54 prompt validation cố định, cùng giới hạn 1024/384 token, greedy không thinking, không retry; toàn lượt 2.086,26 giây. Chấm bằng validator app, nguồn trích dẫn, checklist theo tình huống và dấu hiệu thiếu hình học trong trường máy đọc; không dùng so khớp câu chữ làm độ chính xác chuyên gia.

| Tiêu chí development validation | Base | Adapter mới |
| --- | ---: | ---: |
| Đầu ra qua validator cấu trúc/nguồn/phạm vi | 54/54 | 54/54 |
| Đủ checklist/citation/điều kiện theo tình huống | 2/54 | 51/54 |
| Hai ca thiếu bằng chứng có `complete_geometry` trong checks hoặc missing data | 2/2 | 0/2 |

**Chưa kích hoạt candidate.** Gate không đạt do giảm điều kiện xử lý thiếu bằng chứng. Hai phản hồi có lời nhắc xác minh hình học nhưng thiếu mã `complete_geometry`; không diễn giải chúng thành ca đã kết luận sai hình học hoặc cả hai phản hồi hoàn toàn không nhắc bất định. Một ca cửa–dầm còn thiếu `opening_relationship`. Giữ cấu hình `jp-feedback-pilot-v1`, trọng số base và candidate riêng. [So sánh đầy đủ](../../data/exports/feedback_2026-11-17/comparison.json), [ba ca chưa đạt checklist](../../data/exports/feedback_2026-11-17/failure-analysis.json), [biên bản](../../data/exports/feedback_2026-11-17/delivery.json). Không dùng tỷ lệ checklist để công bố độ chính xác thiết kế; không đổi nhãn validation hoặc đưa các ca validation này sang train. Chưa chạy API/app với candidate vì chưa qua gate, UI checklist đã kiểm bằng fixture.

**Đầu vào cần bổ sung tiếp:** đặt một cặp IFC của công trình mới, khác JP/Snowdon, vào `data/inputs/<ma_cong_trinh>/ARCH.ifc` và `STR.ifc`. Ghi cùng phương án/giai đoạn, đơn vị, tọa độ và căn cứ cốt/tầng khi có; PDF/DXF và Rule dự án là tài liệu bổ sung. Bộ mới sẽ khóa riêng làm test trước khi dùng chọn model hoặc thêm vào train. Snowdon đã dùng chọn checkpoint nên chỉ là development validation. Nhóm AS05 hiện chỉ có hai ca bề mặt train, chưa có validation riêng cho nhóm; không suy khả năng tổng quát từ số lượng ít này. Chưa có ground truth chuyên gia, benchmark chấm điểm hoặc bộ cài Windows mới từ đợt này.

Kiểm chứng source: **485 backend tests đạt/3 skip có điều kiện**, không warning; build đạt. UI desktop/mobile dùng parser/va chạm tổng hợp thật và fixture AI để kiểm nguồn, checklist mới, phân biệt base/adapter, không lỗi JavaScript; [kết quả và ảnh](../../data/exports/feedback_2026-11-17/ui/result.json). Phép thử UI không thay thế so sánh model GPU thật. Đã giữ checksum IFC JP/adapter pilot cũ; bản sao IFC dùng riêng cho task và hai thư mục pytest lớn đã dọn, giữ log và artifact. Không ghi đè dataset V3/V4 hoặc trọng số base.

Để tái lập, dừng app/tác vụ GPU khác, chọn **tên đầu ra và adapter mới chưa tồn tại**. Môi trường `.venv-ai` và model pinned hiện có được tái sử dụng; lệnh offline không tải/gửi IFC hoặc trọng số:

```powershell
Set-Location 'D:\dowload\BIM_Insight'
.venv-ai\Scripts\python.exe -m backend.research.feedback_train --config 'data/exports/feedback_2026-11-17/dataset-v5/training-config.json' --dataset 'data/exports/feedback_2026-11-17/dataset-v5/train.jsonl' --output 'data/exports/feedback_repeat/preflight.json' --adapter-dir 'data/adapters/arch-str-repeat' --validate-only
.venv-ai\Scripts\python.exe -m backend.research.feedback_train --config 'data/exports/feedback_2026-11-17/dataset-v5/training-config.json' --dataset 'data/exports/feedback_2026-11-17/dataset-v5/train.jsonl' --output 'data/exports/feedback_repeat/training.json' --adapter-dir 'data/adapters/arch-str-repeat'
.venv\Scripts\python.exe -m backend.research.feedback_evaluate compare --dataset 'data/exports/feedback_2026-11-17/dataset-v5/development_validation.jsonl' --adapter-dir 'data/adapters/arch-str-repeat' --ai-python '.venv-ai/Scripts/python.exe' --output 'data/exports/feedback_repeat/comparison.json'
```

Không dùng đồng thời hai tác vụ GPU trên laptop. Trainer chặn ghi đè, input rò rỉ và completion bị cắt; kết quả thất bại không được ghi thành train hoàn tất. Cấu hình app và hướng quay về base vẫn ở mục 17; không tự áp dụng adapter chỉ vì loss giảm.

### 19. Add-in BIM Insight mới cho Revit 2027 · 21/11/2026

Mã nguồn ở [revit-addin](../../revit-addin/README.md). Bộ **65 tiêu chí V1.0 đã chốt cho phạm vi nghiên cứu** theo yêu cầu người dùng: 31 bản vẽ/60 điểm, 34 mô hình/40 điểm; 52 tự động/76,5 điểm và 13 thủ công/23,5 điểm. [Excel chi tiết](../../data/exports/rubric65_v1_2026-11-21/BIM_Insight_65_TIEU_CHI_V1.xlsx), [bản đọc HTML](../../data/exports/rubric65_v1_2026-11-21/BIM_Insight_65_TIEU_CHI_V1.html) và [JSON nguồn](../../revit-addin/rubric/bim-insight-arch-65-v1.json) cùng chứa điều kiện, lý do, giới hạn và 25 nguồn. Trạng thái `project_baseline` ghi quyết định phạm vi, chưa là giảng viên phê duyệt hoặc kiểm định độ chính xác. Bản nháp cũ được giữ riêng.

Add-in đọc document RVT đang mở, đối chiếu phiên bản document với tệp đã lưu trước/sau trích xuất và lấy SHA-256. Bảng kết quả có lọc trạng thái, xem Element/View ID, nhập nhận xét local cho 13 mục và xuất JSON/HTML. Thiếu dữ liệu khác 0 điểm; không có tổng khi còn mục chưa chấm. Nhận xét local chưa được xác thực vai trò giảng viên, mọi kết quả `is_official=false`; đóng bảng có sửa đổi chưa xuất JSON sẽ yêu cầu người dùng quyết định lưu hoặc bỏ. File xuất đã tồn tại được giữ nguyên.

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Build.ps1
# Đóng Revit trước khi cài/cập nhật:
powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Install.ps1
```

Sau cài, mở **Revit 2027 → BIM Insight → Tự kiểm 65 tiêu chí**. Nếu Revit hỏi nạp DLL chưa ký, chỉ nạp khi đường dẫn đúng bản bạn vừa build; có thể chọn **Load Once** để thử trong phiên hiện tại. Installer dùng manifest `BIMInsight.addin` riêng và payload theo phiên bản; không thay `BIMGrader.addin` hoặc DLL cũ. `RemoteSigned` ở trên chỉ áp dụng cho tiến trình PowerShell con.

Giữ nguyên lõi IFC ARCH–STR, Qwen, tài khoản và cấu hình cloud hiện có. JSON có `schema_version=2.2.0`, `format=bim_insight_revit_review_v1`; luồng nhập/chấm trong app được bổ sung tại mục 21. Profile V1 yêu cầu bài nhà hai tầng với ít nhất ba Level, hai cờ Building Story; thêm tỷ lệ chi tiết 1:5/1:10. Mỗi mục thủ công chỉ nhận 0/50/100% theo mô tả riêng. Ngưỡng là yêu cầu bài học, không phải quy chuẩn hoặc xác nhận chất lượng thiết kế; cần 5 mô hình hiệu chỉnh, 20 test khóa và hai giảng viên chấm độc lập trước đánh giá chính thức.

**Kiểm chứng bản chốt:** 63 core checks và 9 pytest đạt; build 0 lỗi/0 cảnh báo. Core kiểm trạng thái baseline, các mốc 0/50/100%, giữ nguồn/giới hạn qua export và không chấm khi dữ kiện thiếu. Các kiểm tra này chưa là benchmark chuyên môn.

Đã cài gói V1 `1f18e19ba0c66da7` và chạy component smoke trong Revit 2027 thật: đọc đủ 52 metric, hiển thị 65 mục và mở đúng view minh chứng, document không bị sửa sau trích xuất. Mẫu Autodesk trả 42 đạt/10 chưa đạt/13 chờ giảng viên, chưa có tổng điểm; không dùng mẫu này để công bố độ chính xác. Đã giữ checksum bản nháp/Add-in cũ/RVT gốc và gỡ helper test. [Gói cài V1](../../data/exports/rubric65_v1_2026-11-21/BIMInsight_Revit2027_65_V1.zip), [biên bản V1](../../data/exports/rubric65_v1_2026-11-21/delivery.json). HTML đã kiểm desktop/mobile; Excel kiểm giá trị và liên kết, chưa kiểm render Excel desktop.

**Minh chứng bản nháp trước khi chốt:** Revit 2027 thật trên bản sao Autodesk sample đã đọc đủ 52 metric, hiển thị 65 mục và nút minh chứng mở đúng view; 42 mục đạt/10 chưa đạt/13 chờ rà soát theo ngưỡng nháp. Đây là component smoke, không phải độ chính xác hay điểm chuyên gia. Native test không click ribbon command. [ZIP nháp đã giữ](../../data/exports/revit_addin_2026-11-21/BIMInsight_Revit2027_DU_THAO.zip), [biên bản nháp](../../data/exports/revit_addin_2026-11-21/delivery.json).

### 20. Mô hình duplex và dữ liệu Revit 65 trên Supabase · 21/11/2026

Người dùng cung cấp `D:\duplex-two-story.rvt`. Tệp gốc là **Revit 2017**, SHA-256 `d938a69f1f7b82aee76f2a313ffd204c9e6be50a13e86192fa2b1850ca1241e2`, được giữ nguyên cùng bản raw ở `data/inputs/duplex_two_story/duplex-two-story.rvt`. [Bản làm việc đã nâng Revit 2027](../../data/inputs/duplex_two_story/revit2027/duplex-two-story.rvt) có SHA-256 `1c9a5dc835720f1d21281e5bcd795f672223d3f75f4bf30a8907eab950c17eda`; Add-in chạy trên bản sao riêng, không sửa nguồn. Không chỉnh ngưỡng V1 theo mô hình này.

**Kết quả thật:** 28 đạt, 20 chưa đạt, 4 chưa đánh giá được, 13 chờ giảng viên. Phần tự động đã chấm **33,5/68,5 điểm**, 48/52 mục; chưa có tổng /100. Mô hình có ba Level đều bật Building Story, 4 FloorPlan/3 CeilingPlan/4 Elevation/1 View3D; chưa có Section/Detail/Sheet/Schedule/Grid và các annotation được bộ đếm xét. Revit trả diện tích 0 cho 11/12 Room, một số phòng thiếu mã, 11 warning và 10 instance in-place. Đây là quan sát theo API/profile, không tự chứng nhận thiết kế đúng/sai. Chưa có Sheet/Tag để kiểm các mục phụ thuộc thì giữ `null`, không cộng hoặc trừ điểm thay.

[Báo cáo dễ đọc và hướng xử lý](../../data/exports/revit_duplex_2026-11-21/DANH_GIA_DUPLEX.html), [Excel 65 kết quả và 13 mục cần rà soát](../../data/exports/revit_duplex_2026-11-21/DUPLEX_KET_QUA_65.xlsx), [JSON từ Add-in](../../data/exports/revit_duplex_2026-11-21/native/report.json), [kiểm chứng Supabase](../../data/exports/revit_duplex_2026-11-21/cloud-verification.json).

**Phần đã triển khai:** [công cụ kiểm tra/chuẩn bị nhập](../../backend/research/revit65.py) kiểm fingerprint RVT đã đánh giá, schema 2.2.0, version/hash rubric, 65 mã/định nghĩa, số đo hữu hạn và tính lại 52 kết quả máy. 13 điểm thủ công trong bản nhập luôn chờ giảng viên; nhận xét local nếu có chỉ giữ dưới dạng chưa xác thực. Chỉ thao tác dữ liệu phát triển, `is_official=false`, `expert_accepted=false`; không coi đây là dữ liệu train có nhãn chuyên gia.

[Migration đã áp dụng](../../backend/migrations/20261121_bim_insight_revit65.sql) tạo bốn bảng trong schema **bim_insight** của project `BIM_Grader`: `rubric_profiles`, `model_sources`, `review_runs`, `criterion_results`. Chọn schema này trong Supabase Table Editor để xem. Hai lượt nghiên cứu nguồn và AI bổ sung hiện có 1 rubric, 1 nguồn và 130 kết quả; giữ riêng với ba bảng runtime pp_reviews, pp_grades, pp_feedback thêm ngày 22/11. Nhập lại cùng lượt không tạo trùng; khác nội dung/inventory bị từ chối, lỗi dòng con rollback cả lượt. Đã xác minh thật trên PostgreSQL, gồm gọi bằng role máy chủ. Schema/table/function không cấp quyền cho `anon` hoặc `authenticated`; RLS bật cả bốn bảng. Chưa có endpoint cho người học truy cập, không đóng gói secret vào Windows. Advisor báo INFO không policy vì các bảng private đang đóng; cảnh báo bảo vệ mật khẩu Supabase Auth không thuộc cơ chế đăng nhập MongoDB đang dùng.

**Cập nhật 22/11:** đã nối API/UI bằng tài khoản MongoDB, liên kết lớp/bài nộp/13 mục thủ công, lưu nháp/công bố điểm từng phần, đồng bộ RVT/PDF/JSON lên R2 và Qwen phản hồi. Kết quả bản nguồn ngày 21/11 ở mục này vẫn được giữ riêng. Chưa có đánh giá chuyên môn độc lập hoặc train Revit; Excel kiểm giá trị, chưa render bằng Excel desktop. Xem hướng dẫn hiện hành ở mục 21.

Tái lập bước chuẩn bị nhập với một thư mục đầu ra mới (không cần secret, không tự ghi cloud):

```powershell
.venv/Scripts/python.exe -m backend.research.revit65 --report 'data/exports/revit_duplex_2026-11-21/native/report.json' --original-model 'data/inputs/duplex_two_story/duplex-two-story.rvt' --evaluated-model 'data/inputs/duplex_two_story/revit2027/duplex-two-story.rvt' --inventory 'data/exports/revit_duplex_2026-11-21/native/inventory.json' --source-format 2017 --output 'data/exports/revit_duplex_repeat'
.venv/Scripts/python.exe -m pytest backend/tests/test_revit65.py -q -p no:cacheprovider
```

File `import.sql` được chuẩn bị cho importer quản trị ở máy chủ/Supabase SQL Editor. Không chạy lại migration DDL đã áp dụng; dùng migration mới khi đổi schema. Bộ kiểm không thay việc đối chiếu chuyên môn; mô hình đã xem này là development candidate, không được đổi nhãn thành test độc lập.

### 21. Chạy và kiểm thử Revit 65 trong app · 22/11/2026

Luồng hiện hành: **RVT → Add-in Revit 2027 → 52 phép kiểm máy/65 tiêu chí → JSON + RVT + PDF → app → bài nộp/nhận xét/Qwen**. Backend kiểm lại định nghĩa và điểm máy từ facts trong JSON, đối chiếu SHA-256 của RVT đính kèm. Hash khớp chứng minh tệp nguồn trùng với dấu kiểm trong báo cáo; không phải chữ ký bảo đảm mọi facts do client khai báo đều đúng. Luồng nghiên cứu nhập SQL ở mục 20 vẫn được giữ riêng.

Chạy từ thư mục gốc bằng PowerShell:

```powershell
cd D:\dowload\BIM_Insight
npm.cmd run dev
```

Mở địa chỉ chương trình in ra, thường là `http://127.0.0.1:1420/`, đăng nhập bằng tài khoản hiện có và chọn **Revit 65**. Sau khi cập nhật Python/backend, dừng phiên dev của bạn bằng `Ctrl+C` rồi chạy lại lệnh trên. Không mở hai phiên cùng cổng 1420. `npm.cmd` dùng được cả khi PowerShell chặn shim `npm.ps1`.

Supabase đã được nhập kín trên máy và kiểm kết nối thật. Nếu cần cấu hình lại trên máy phát triển:

```powershell
$env:PYTHONPATH = "$PWD\backend"
.venv\Scripts\python.exe -m app --configure-supabase
```

Chỉ nhập URL và Secret API key vào cửa sổ này; key được lưu DPAPI, không đưa vào chat/Git/frontend. Máy chủ tin cậy có thể dùng `BIM_SUPABASE_URL`/`BIM_SUPABASE_SECRET_KEY`. Backend đóng gói (`sys.frozen`) từ chối đọc key quản trị; **luồng phân phối Windows cho nhiều máy cần gateway tin cậy, chưa được triển khai/kiểm chứng trong đợt này**. Không chép key vào bộ cài để bỏ qua giới hạn đó.

Thử ngay bằng ba tệp cùng phiên bản:

1. **JSON:** `data/exports/revit_duplex_reference_2026-11-22/native-report-reopened.json`.
2. **RVT:** `data/inputs/duplex_two_story/reference2027/duplex-two-story-ai-development-reference.rvt`.
3. **PDF:** `data/exports/revit_duplex_reference_2026-11-22/DUPLEX_AI_DEVELOPMENT_REFERENCE_A2.pdf`.

Ở **Tự kiểm hồ sơ**, chọn ba tệp → **Nhập lượt tự kiểm**. Kiểm tra nhãn đã đối chiếu SHA-256, đủ 65 mục, điểm máy **75,5/76,5**, tổng vẫn “Chưa có tổng /100”. M27 chưa đạt vì giữ nguyên 10 in-place; 13 mục thủ công không được tự điền điểm. PDF là 11 trang A2 native, còn một số nhãn/chữ chồng nhau và chi tiết chưa đủ đặc tả; xem [biên bản PDF](../../data/exports/revit_duplex_reference_2026-11-22/pdf-verification.json).

- **Giảng viên:** quản lý lớp/thành viên bằng màn hình lớp hiện có; vào **Lớp và bài Revit**, chọn lớp và giao bài. Mở bài nộp, đối chiếu minh chứng, chọn các mức 0/50/100% cho từng mục đủ căn cứ, ghi nhận xét rồi lưu nháp hoặc công bố. Có thể công bố phản hồi từng phần; mục chưa có căn cứ giữ trống, không tự thành 0.
- **Sinh viên:** xem **Bài Revit của tôi**, chọn lượt tự kiểm có RVT khớp nguồn để nộp; chỉ thấy phản hồi đã công bố của mình. Không được đọc nháp hoặc chấm điểm.
- **Người dùng/admin:** tự kiểm hồ sơ của mình. Admin xem trạng thái dịch vụ; quyền quản trị tài khoản không tự cho phép đọc bài riêng/chấm lớp của người khác.

Chọn **Đồng bộ tệp lên R2**, kiểm trạng thái từng tệp và thử tải lại RVT/PDF. Kết quả/hồ sơ được lưu private trên Supabase/R2, không chỉ nằm trong tab. Nếu web yêu cầu đăng nhập lại sau reload thì đăng nhập rồi mở lịch sử; dữ liệu không bị xóa khi phiên đăng nhập kết thúc.

Để dùng Qwen, mở lượt tự kiểm hoặc bài nộp giảng viên → chọn 1–8 tiêu chí → **Phân tích bằng Qwen**. Luồng Revit dùng base **Qwen3-4B**, tối đa hai lần sinh, kiểm JSON/tiêu chí/ID minh chứng trước lưu. Qwen nhận facts và ID tham chiếu từ JSON; chưa trực tiếp đọc RVT, ảnh hoặc nội dung PDF để chấm thiết kế. Đề xuất không sửa điểm; lỗi kiểm định vẫn bị chặn. Giảng viên mở lại bài nộp để xem phản hồi Qwen của mình. Adapter ARCH–STR hiện có không được dùng trong luồng này.

Kiểm tra source:

```powershell
npm.cmd run build
npm.cmd run test:revit65
.venv\Scripts\python.exe -m pytest backend/tests/test_revit65.py backend/tests/test_revit_runtime.py backend/tests/test_revit_routes.py backend/tests/test_revit_feedback.py backend/tests/test_revit65_dataset.py backend/tests/test_revit65_benchmark.py revit-addin/tests/test_rubric.py -q -p no:cacheprovider
```

Build và các kiểm thử UI giả lập tách biệt với lần chạy Chromium/API/MongoDB/Supabase/R2/Revit/GPU thật. Kiểm cấu hình Windows cần môi trường cho phép DPAPI; không sửa logic mã hóa để làm test vượt sandbox. [Bàn giao và phạm vi kiểm chứng](../../data/exports/revit65_rollout_2026-11-22/BAN_GIAO.html) tổng hợp kết quả cuối.

Bộ [development Revit](../../data/datasets/revit65_development_2026-11-22/dataset/readiness.json) hiện có **130 bản ghi từ hai biến thể của một công trình**. Nhãn máy/AI được phân biệt; không đổi thành nhãn chuyên gia, không trộn với 97/54 mẫu ARCH–STR cũ. Cổng exporter tối thiểu yêu cầu các công trình khác nhau cho train/validation/test cùng căn cứ quyền sử dụng, nhãn được kiểm và hiệu chỉnh rubric. Cổng tách dữ liệu tối thiểu ba công trình không phải bằng chứng đủ mẫu; mục tiêu kiểm định của kế hoạch vẫn là **5 mô hình hiệu chỉnh, 20 mô hình test khóa và hai người chấm độc lập**. Hiện chưa train Revit và chưa công bố độ chính xác chuyên môn.

Tái lập xuất dữ liệu với thư mục đầu ra mới:

```powershell
.venv\Scripts\python.exe -m backend.research.revit65_dataset --manifest data/datasets/revit65_development_2026-11-22/manifest.json --output data/datasets/revit65_development_2026-11-22/dataset-repeat
```

## 22. Chạy bản sửa và nhập bộ 04 đã rà soát theo ủy quyền

1. Khởi động lại app bằng `npm.cmd run dev` để nạp backend mới. Add-in mới đã được cài trên máy này; đóng/mở lại Revit để nạp DLL mới.
2. Vào **Revit 65 → Tự kiểm Revit**. Chọn JSON `data/exports/revit04_2026-11-22/review-delegated.json`, RVT `data/inputs/04/revit2027/04-BIMInsight.rvt`, và PDF gốc `D:\1\04.pdf`.
3. Chọn **Nhập lượt tự kiểm**. Bộ này có 47/52 mục máy được chấm, điểm máy 43,5/70,5; 13 mục đã được AI rà soát theo ủy quyền, 11 mục có điểm, M30/M31 có lý do thiếu minh chứng. Phần đã chấm kết hợp là **50,75/90,5 trên 58/65 mục**. Tổng /100 giữ trống vì 5 mục máy và 2 mục rà soát chưa đủ dữ kiện. Đây là kết quả rà soát bộ 04, không phải độ chính xác của mô hình AI.
4. Với RVT khác: mở trong Revit 2027 → **BIM Insight → Tự kiểm 65 tiêu chí**. Add-in tự chuẩn bị nguồn, chấm và lưu JSON ngay trong lượt đó. Chọn **Mở thư mục kết quả** để lấy JSON; dùng đúng RVT có đường dẫn ghi trong bảng. Không dùng JSON cũ với một RVT đã lưu lại hoặc đổi nguồn sau khi trích xuất.

**Lỗi console `200.js / M_ID`:** đã xác định thuộc **Urban VPN Proxy 5.15.1**, extension ID `eppiocemhmnlbhjplcgkofciiegomcon`, tệp `executors/200.js` trong profile Chrome. Tắt tiện ích tại `chrome://extensions/` khi chạy app rồi tải lại. Không sửa hoặc che lỗi JavaScript toàn cục của app để ẩn lỗi tiện ích. Kiểm thử Chromium sạch với chính bộ 04 đã nhập thành công, không có page error.

Kiểm tra lỗi nguồn không cần truyền RVT/PDF: frontend gọi `/api/revit/reviews/validate` bằng JSON trước. API phân biệt nguồn chưa lưu, GUID lệch, phiên bản Revit, contract và cấu hình/kết nối Supabase. Yêu cầu đọc cloud lỗi mạng tạm thời được thử thêm một lần; yêu cầu ghi không tự lặp. Dữ liệu kiểm thử được tạo trong database/owner riêng và đã dọn khỏi MongoDB/Supabase/R2; tệp gốc, bản sao dùng thử và báo cáo bàn giao được giữ.

## 23. Tự kiểm và có JSON ngay trong một lần bấm

Đóng/mở lại Revit để nạp Add-in mới, rồi bấm **BIM Insight → Tự kiểm 65 tiêu chí**. Add-in thực hiện chuẩn bị nguồn → trích xuất → chấm → ghi JSON, sau đó mới mở bảng kết quả. JSON đã tồn tại khi bảng xuất hiện; không cần bấm kiểm tra lại hay chọn tên bản sao RVT.

- **Mô hình đã lưu và khớp:** dùng nguyên RVT hiện tại, không tạo thêm RVT.
- **Có thay đổi/khác phiên bản trên đĩa:** hỏi **Lưu vào tệp hiện tại và tiếp tục**. Chỉ lưu chính RVT đang mở khi bạn xác nhận, sau đó chấm và xuất JSON cho tệp đó. Hủy thì dừng; dự án chưa có đường dẫn RVT cần được bạn lưu trước. Không tự SaveAs sang nguồn khác.
- **Lấy kết quả:** bấm **Mở thư mục kết quả**. Thư mục mặc định `Documents\BIM Insight\Revit Reviews\<lượt kiểm tra>`. Dùng JSON trong đó và đúng RVT có đường dẫn ghi ở đầu bảng để nhập app. Nút **Xuất JSON** vẫn cho lưu thêm JSON sang nơi khác; **Xuất báo cáo HTML** giữ chức năng cũ.
- Thiếu dữ kiện/đối tượng vẫn là chưa đánh giá, không tự điền điểm đạt để tạo tổng /100. Thay đổi này tự động hóa thao tác chuẩn bị/chấm/xuất, không đổi tiêu chí hay tự biến 13 mục rà soát thành điểm máy.

**Lịch sử trước cập nhật RVT gốc ngày 14/12:** đã kiểm native trên 04.rvt ở các trạng thái phiên bản lệch, đã lưu, có sửa chưa lưu và dự án mới. Cả bốn lượt có JSON trước bảng, nguồn khớp SHA/GUID/save number và qua validator backend; nguồn gốc được giữ nguyên. 67 core check và 59 test Python liên quan đạt; build và kiểm UI bốn vai trò đạt.

## 24. Dữ liệu RVT hàng loạt và train thử Revit 65 · 23/11/2026

Luồng nghiên cứu: **RVT trong `D:\1` → bản sao Revit 2027 → 52 luật/65 tiêu chí + minh chứng native → gom nhóm công trình → khóa split → phản hồi AI theo ủy quyền → Qwen gốc/LoRA thử nhỏ → so sánh giữ riêng**. Rubric V1, điểm máy, tài khoản và adapter ARCH–STR không đổi. Bộ dữ liệu theo ngày mới; giữ nguyên các bộ development ngày trước.

**Bộ đã khóa cho pilot:** người dùng chọn dùng 18 RVT hợp lệ trước, từ tổng 31 RVT kiểm kê. [Readiness](../../data/datasets/revit65_corpus_2026-11-23/dataset/readiness.json) có 18 nhóm (10/4/4), 1.170 bản ghi trước loại trùng; còn **355 train/117 validation/127 test**. Có [ủy quyền](../../data/datasets/revit65_corpus_2026-11-23/authorization.json), [khóa split](../../data/datasets/revit65_corpus_2026-11-23/split-freeze.json), [nhóm nguồn](../../data/datasets/revit65_corpus_2026-11-23/grouping.json). [Kiểm nạp](../../data/artifacts/revit65-validate-20261123.json) đã đạt và chưa mở nội dung test.

Add-in bổ sung `manual_evidence` gồm 15 nhóm: tờ/viewports/views, annotation/kích thước/tag/chữ, bảng, tầng/phòng, cửa/thang, bao che/type và warning. Mỗi nhóm ghi dân số, số đã đọc/lấy mẫu, lỗi và phần bỏ qua. `*_mm` dùng mm, `*_m2` dùng m²; `dimensions.value_internal` giữ đơn vị Revit nội bộ (feet/radian). Bề rộng cửa nominal, hướng family, hộp bao, cặp viewport chồng nhau và quan hệ join **chưa xác minh** thông thủy/quỹ đạo cánh cửa/tiếp giáp khối thực hay chất lượng trình bày. Không tự cho 13 mục đạt từ các bộ đếm này.

Chạy lô khi không có phiên Revit đang mở; công cụ tự mở/đóng các phiên của nó. `-NoRenders` xuất JSON, minh chứng có cấu trúc và inventory private, không tạo ảnh hoặc thêm RVT đã thay chữ. Mặc định tối đa ba mô hình/phiên; tệp trên 250 MiB mở riêng. Watchdog giữ dự phòng 1 GiB RAM, giới hạn tiến trình 4 GiB và lưu lý do dừng. Không dừng ứng dụng của người dùng.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File revit-addin/research/BimInsight.Revit.Corpus/RunCorpus.ps1 -NoRenders -NoPdf -BatchSize 3 -MaxMinutesPerModel 6
```

Kết quả native ở `data/exports/revit65_corpus_2026-11-23/model-XX/<task>/`. `capture-result.json` ghi đường dẫn JSON/RVT nguồn đã đối chiếu; `manual-evidence.json` và `physical-identity.json` hỗ trợ rà soát. Inventory và các RVT/bản render private chưa được coi là đã ẩn hết thông tin cá nhân. Chỉ payload train có danh sách trường cho phép mới loại tên, email, đường dẫn và văn bản nguồn. Bản gốc `D:\1` không bị sửa.

Chuẩn bị dữ liệu bằng thư mục đầu ra mới, không ghi đè bộ đã khóa:

```powershell
.venv\Scripts\python.exe -m backend.research.revit65_corpus --native-root data/exports/revit65_corpus_2026-11-23 --output data/datasets/revit65_corpus_2026-11-23
```

Công cụ kiểm byte RVT/JSON và inventory, phát hiện bản sao theo hash/ID cấu kiện/dấu vị trí rồi chia theo nhóm công trình. Các bản sửa cùng nhóm ở cùng tập; nhóm không đủ minh chứng nhận dạng không vào train/test. Dấu hộp bao là cách gom nhóm bảo thủ, chưa chứng minh nguồn gốc độc lập của từng công trình. Prompt trùng qua các tập bị loại. `split-freeze.json`, `grouping.json`, `manifest.json` và `dataset/readiness.json` ghi căn cứ/hashes; test khóa trước train.

Nhãn AI v2 cần `authorization.json` cho phép nghiên cứu local và ràng buộc đúng hash nguồn/báo cáo. Mỗi tiêu chí giữ riêng nhãn `rule` và `ai`, căn cứ cùng trạng thái thiếu minh chứng. AI không sửa điểm luật, không được đặt `expert_accepted` hoặc `independent_test_eligible=true`. Phản hồi weak-label dùng mẫu có giới hạn phát biểu/ID; các mục rà soát chưa xác minh ngữ nghĩa vẫn giữ điểm `null`. Đây là dữ liệu dạy **phản hồi theo tiêu chí và thể hiện bất định**, chưa phải ground truth chấm thiết kế đủ 65 mục. Không chờ giảng viên để chạy thử theo ủy quyền hiện hành.

Sau khi native đã đóng hết và `training_ready=true`, kiểm dữ liệu trước, không nạp trọng số:

```powershell
.venv-ai\Scripts\python.exe -m backend.research.revit65_train --config backend/research/configs/revit65-smoke.json --dataset data/datasets/revit65_corpus_2026-11-23/dataset --output data/artifacts/revit65-validate-next.json --adapter-dir data/adapters/revit65-feedback-smoke-next --validate-only
```

Chạy pilot thật bằng cách bỏ `--validate-only`, dùng output mới `data/artifacts/revit65-train-smoke-next.json`; giữ đường dẫn adapter chưa tồn tại. Cấu hình thực hiện **4 cập nhật optimizer**, lấy tối đa 4 mẫu train/2 validation/2 test, batch 1, NF4, LoRA r4 ở q/v hai layer cuối. Đây là cấu hình thử khả năng chạy trên RTX 3050 4 GB, chưa phải train toàn bộ corpus. Cách giảm bộ nhớ dựa trên [PEFT/LoRA với mô hình lượng tử hóa](https://huggingface.co/docs/peft/developer_guides/quantization), cùng phép loss chỉ cho phần trả lời đã kiểm tính tương đương. Không cắt ngầm JSON; mẫu quá context được ghi rõ trong log. Thử lại trên cùng bộ test không tạo ra một đánh giá độc lập mới; không dùng test đã xem để chỉnh prompt hoặc chọn checkpoint.

Pilot giới hạn 30 phút, RSS 5 GiB, dự phòng RAM hệ thống 1 GiB và allocator CUDA 96%. Adapter được chọn bằng validation rồi lưu/hash/đọc lại; sau đó mới mở test để so sánh base với adapter trên cùng prompt. Báo cáo có loss, số cập nhật thật, RAM/VRAM, thời gian, kiểm cấu trúc/dẫn chứng/phát biểu và mức trùng nhãn AI. `domain_accuracy=null`: điểm đồng thuận với nhãn AI không phải độ chính xác chuyên môn. Adapter thử nghiệm luôn `activated=false`; app tiếp tục dùng Qwen gốc cho Revit cho đến bước tích hợp riêng.

**Kết quả đã chạy thật:** [tổng kết và audit](../../data/artifacts/revit65-rollout-20261123.json), [log đầy đủ lần thành công](../../data/artifacts/revit65-train-smoke-20261123-attempt2.json), [adapter đã lưu](../../data/adapters/revit65-feedback-smoke-20261123-attempt2/). Lần đầu dừng ở ngưỡng RAM dự phòng; lần hai hoàn tất 4 cập nhật/0 skip AMP, chọn bước 4 bằng validation và kiểm lưu/nạp lại đạt. 31/31 RVT gốc giữ nguyên hash; bộ dữ liệu và base weights không đổi. Các trường `training_started:false` trong snapshot chuẩn bị dữ liệu giữ nguyên để bảo toàn hash; xem artifact chạy để biết trạng thái train thực tế.

| Chỉ số trên 2 ca giữ riêng của pilot | Qwen gốc | Qwen + adapter |
| --- | ---: | ---: |
| Loss phần trả lời | 0,070262 | 0,068406 |
| Qua kiểm định định dạng/citation/phát biểu giới hạn | 2/2 | 2/2 |
| Khớp phản hồi weak-label đã khai báo | 2/2 | 2/2 |
| Thời gian sinh trung bình | 27,25 giây | 26,99 giây |

Toàn quy trình mất **193,54 giây**, train 4 cập nhật mất 7,90 giây; 81.920 tham số LoRA thay đổi. RSS đỉnh của cây tiến trình **4,61 GiB**, CUDA cấp phát **2,85 GiB**, CUDA reserved **3,04 GiB**. Cỡ mẫu hai ca và các mức loss này chưa chứng minh cải thiện năng lực chấm kiến trúc; chưa train toàn bộ 355 bản ghi và chưa bật adapter trong app. Kiểm thử: 142 test Python liên quan đạt/2 Torch skip ở backend; 17 test trainer có Torch trong AI runtime đạt, 73 core check và build Add-in đạt.

## 25. Train toàn bộ corpus và dùng adapter Revit trong app · 24/11/2026

**Đã chạy:** một epoch với đủ **355 train/117 validation** của 18 RVT, 355 cập nhật thật, không bỏ hoặc cắt mẫu dài. Context 3072, NF4, LoRA r4 ở hai layer cuối, 81.920 tham số; checkpoint được chọn bằng validation tại bước **355**. [Báo cáo đầy đủ](../../data/artifacts/revit65-corpus-train-20261124-attempt2.json), [adapter](../../data/adapters/revit65-feedback-corpus-20261124-attempt2/) và [biên bản triển khai](../../data/artifacts/revit65-rollout-20261124.json). Các dữ liệu và báo cáo ngày 23/11 được giữ nguyên.

| Kiểm tra trên cùng 12 ca hồi quy cố định | Qwen gốc | Qwen + adapter Revit |
| --- | ---: | ---: |
| JSON đúng định dạng | 12/12 | 12/12 |
| Dẫn đúng ID minh chứng | 11/12 | 12/12 |
| Qua toàn bộ validator phản hồi | 11/12 | 12/12 |
| Trùng phản hồi nhãn AI đã khai báo | 10/12 | 12/12 |
| Thời gian sinh trung bình trong lượt đo | 35,78 giây | 26,52 giây |

Validation loss giảm từ **0,057338 xuống 0,000149**. Toàn lượt chạy mất **2.097,97 giây**, khoảng 35 phút; RSS đỉnh cây tiến trình **4,62 GiB**, CUDA cấp phát **3,04 GiB**, reserved **3,30 GiB**. Thời gian sinh là số đo của lượt này, có độ dài câu trả lời khác nhau; chưa phải benchmark hiệu năng tổng thể. Mười hai ca thuộc ba nhóm giữ riêng, được chọn bằng thuật toán/seed cố định; đây là bộ test đã dùng ở giai đoạn pilot, nay dùng cho hồi quy. **Các chỉ số đo khả năng tuân thủ định dạng và dữ kiện/nhãn AI, không đo độ chính xác chấm thiết kế độc lập.** `domain_accuracy` và `expert_accuracy` vẫn `null`.

**Cách dùng ngay:** dừng phiên `npm run dev` cũ bằng `Ctrl+C`, sau đó chạy lại từ thư mục gốc dự án:

```powershell
npm run dev
```

Mở **Revit 65**, nhập hoặc mở một lượt tự kiểm, chọn **một tiêu chí** rồi bấm **Phân tích bằng Qwen**. Chế độ **Tự động theo tiêu chí đã chọn** dùng adapter Revit đã cấu hình; kết quả hiển thị **Adapter Revit đã huấn luyện** và lưu đúng model/hash trong lịch sử. Chọn **Qwen gốc (đối chiếu)** để so sánh; khi chọn 2–8 tiêu chí, app dùng Qwen gốc vì adapter được train theo từng tiêu chí. Qwen sinh phản hồi; điểm máy và các mục còn thiếu minh chứng không bị sửa.

Adapter Revit đã được bật trong cấu hình mã hóa **của workspace này**; giữ nguyên adapter va chạm đang cấu hình `jp-feedback-pilot-v1`. Báo cáo train vẫn ghi `activated=false` vì được khóa trước bước kích hoạt; trạng thái triển khai nằm trong biên bản ngày 24/11. Source tách hai slot và kiểm scope/hashes, tránh đưa trọng số Revit vào luồng ARCH–STR. `backend/app/revit65-release.json` ghim đúng corpus/config và 12 ca hồi quy; không tự nhận một tập dữ liệu hoặc adapter bất kỳ là bản đã kiểm chứng.

**Kiểm thử tích hợp:** ba lượt qua HTTP API với Qwen thật và báo cáo Revit native (D01 dùng adapter, D01 dùng base, D25 thiếu minh chứng dùng adapter), lưu/đọc lại đúng model, giữ nguyên cả 65 dòng điểm và 13 mục chưa đủ căn cứ. Tài khoản/database MongoDB localhost được tạo riêng rồi dọn; phần lưu lịch sử trong lượt API này dùng fixture trong bộ nhớ. Supabase thật được kiểm riêng bằng ghi/readback/rollback: nhận đúng scope Revit, từ chối scope sai, không còn hàng test và giữ quyền server. Giao diện bốn role đã kiểm desktop/mobile/landscape bằng Playwright với API fixture, tắt GPU trình duyệt; đây chưa phải kiểm thử bộ cài Windows mới. [Kết quả API](../../data/artifacts/revit65-native-api-20261124.json).

**Nếu cần train lại:** cấu hình mặc định hiện dành cho release 500 mẫu ngày 14/12. Dùng đúng dataset dưới đây và đường dẫn đầu ra mới; chỉ chạy khi đủ RAM/VRAM trống. Lượt 355 mẫu ngày 24/11 giữ cấu hình gốc trong artifact lịch sử:

```powershell
.venv-ai\Scripts\python.exe -m backend.research.revit65_train --config backend/research/configs/revit65-corpus.json --dataset data/datasets/revit65_train_release_2026-12-14 --output data/artifacts/revit65-corpus-next.json --adapter-dir data/adapters/revit65-feedback-corpus-next
```

Checkpoint lưu mỗi 25 cập nhật và cuối epoch, gồm LoRA/optimizer/scaler/RNG, gắn hash config/dataset; không chứa bản sao base 4B. `latest.json` được thay nguyên tử, phiên bản checkpoint bất biến có mã riêng để không vướng tệp dang dở. Vẫn đọc được checkpoint v1 của lượt đã chạy. Với lượt bị ngắt **trước khi lưu adapter/manifest cuối**, giữ checkpoint và chạy tiếp với báo cáo mới:

```powershell
.venv-ai\Scripts\python.exe -m backend.research.revit65_train --config backend/research/configs/revit65-corpus.json --dataset data/datasets/revit65_train_release_2026-12-14 --output data/artifacts/revit65-corpus-resumed-next.json --adapter-dir data/adapters/revit65-feedback-corpus-next --resume-from data/adapters/revit65-feedback-corpus-next-checkpoints/latest.json
```

Trainer báo riêng độ phủ của toàn lượt chạy và số mẫu checkpoint được chọn đã thấy; checkpoint sớm vẫn được chọn bằng validation khi phù hợp. Không gọi trọng số của checkpoint sớm là đã học toàn bộ corpus. Giới hạn lượt train: hai giờ, RSS 5 GiB, dự phòng RAM 1 GiB, CUDA allocator 96%; không offload hoặc hạ giới hạn để che lỗi. Lỗi CUDA đầu tiên được giữ trong artifact thất bại; đã sửa cách gọi attention trên Windows bằng SDPA tương đương, không cắt dữ liệu. [Probe bộ nhớ và sai số số học](../../data/artifacts/revit65-attention-memory-20261124.json), [PyTorch SDPA](https://docs.pytorch.org/docs/2.11/generated/torch.nn.functional.scaled_dot_product_attention.html), [Transformers AttentionInterface](https://huggingface.co/docs/transformers/attention_interface).

Nếu muốn tắt riêng adapter Revit và giữ luồng va chạm:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m app --configure-ai --clear-ai-revit-adapter
Set-Location ..
```

Khởi động lại backend sau khi đổi cấu hình. Bước nghiên cứu tiếp theo là bổ sung công trình RVT mới, khóa nhãn/test độc lập và đo chất lượng nhận xét ngoài bộ dữ liệu đã dùng; số lượng test phần mềm hoặc mức trùng nhãn AI không thay cho đánh giá đó.

## 26. Phân tích tổng thể toàn bộ Revit 65 · 24/11/2026

Chạy `npm run dev` (khởi động lại backend nếu đang mở từ trước), vào **Revit 65 → mở lượt tự kiểm/bài nộp → Phản hồi dựa trên minh chứng → Toàn bộ 65 tiêu chí → Phân tích tổng thể 65 tiêu chí**. Không cần chọn checkbox. Phân tích từng tiêu chí vẫn có ở tab bên cạnh.

Bản tổng thể gồm thống kê đạt/đạt một phần/chưa đạt/thiếu dữ kiện, hai nhóm **31 bản vẽ và 34 mô hình**, điểm đã lưu, các mục cần cải thiện và bổ sung minh chứng. Có thể mở đủ 65 trạng thái và tải toàn bộ phân tích ra JSON. Lịch sử được lưu riêng theo quyền của lượt tự kiểm hoặc bài nộp; phản hồi cá nhân không trở thành điểm lớp. Thay đổi đánh giá lớp trong khi Qwen đang suy luận sẽ làm lượt tổng hợp cũ bị từ chối lưu để người dùng chạy lại trên dữ liệu mới.

Backend tính thống kê bằng dữ kiện và mốc đánh giá đã lưu; Qwen gốc đọc bảng tóm tắt đủ 65 mục rồi giải thích tối đa **4 mục ưu tiên** có mã căn cứ. Mục rà soát đã có điểm 0/50% được ưu tiên như kết quả đã lưu, không bị bỏ qua. Mục thiếu dữ kiện giữ `null` và chưa có tổng /100 khi chưa đủ 65 điểm thành phần. Adapter Revit hiện tại vẫn phục vụ phản hồi một tiêu chí vì dữ liệu train chưa gồm tác vụ tổng thể. Phần thống kê là tổng hợp theo luật; lời giải thích Qwen được kiểm theo các nhận xét/hướng xử lý có căn cứ cho phép, chưa phải đánh giá chất lượng thiết kế độc lập.

Không phải upload lại RVT, train lại, nhập thêm key hay đổi bảng Supabase để dùng tính năng này; thông tin tổng hợp đi trong payload JSONB của lịch sử hiện có.

Kiểm chứng: build đạt; Playwright kiểm bốn role trên desktop/mobile/landscape, mở lại lịch sử sau hơn 20 phản hồi và hủy chờ. Bộ backend đạt 677 kiểm thử/10 skipped dưới tài khoản Windows; 33 kiểm thử phản hồi được kiểm lại sau guard định dạng cuối. [Lượt Qwen thật qua API](../../data/artifacts/revit65-overall-native-api-20261124.json) với báo cáo Revit native mất 87,23 giây (31,29 giây nạp/hash + 55,94 giây sinh), giữ nguyên điểm và dữ liệu nguồn. [Minh chứng tổng hợp](../../data/artifacts/revit65-overall-verification-20261124.json) ghi rõ phần API/cloud fixture và phần kiểm schema cloud trực tiếp; chưa phải kiểm thử ghi Supabase toàn luồng hoặc độ chính xác chuyên môn.

## 27. Hoàn thiện theo kế hoạch 15 tuần · 24/11/2026

**Gói bàn giao cập nhật 25/11:** [bộ cài Windows](../../data/exports/revit65_plan_completion_2026-11-24/windows/BIM_Insight_0.12.0_2026-11-25_x64-setup.exe), [gói Add-in Revit 2027](../../data/exports/revit65_plan_completion_2026-11-24/windows/BIM_Insight_Revit2027_3859439b5b504e79.zip), [Word](../../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.docx), [PDF 15 trang](../../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.pdf), [slide tương tác](../../data/exports/revit65_plan_completion_2026-11-24/slides.html), [PDF 10 slide](../../data/exports/revit65_plan_completion_2026-11-24/slides.pdf) và [video tiến độ 31 giây](../../data/exports/revit65_plan_completion_2026-11-24/demo-progress.webm). Video trình bày slide, không mô phỏng một lượt Revit/GPU thành công. [Biên bản tổng hợp](../../data/artifacts/revit65-plan-verification-20261125.json) tách phần đã kiểm và phần còn thiếu.

**Cập nhật 25/11/2026 — tuần 8 (23–29/11) của lộ trình chính thức.** Source hiện có lớp bài chuẩn, JSON trao đổi 2.1, nhập RVT trực tiếp, điều chỉnh điểm máy có căn cứ và RAG có nguồn. Các trạng thái triển khai phần mềm, thử bằng Revit/Qwen thật và nghiệm thu dữ liệu được theo dõi riêng trong [kế hoạch hiện hành](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). Giữ nguyên `BIM_INSIGHT_ARCH_RVT2027_65_V1` v1.0.0, 31 tiêu chí bản vẽ/60 điểm và 34 tiêu chí mô hình/40 điểm; rubric SHA-256 `81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c`.

### Chạy source và chuẩn bị bản bài chuẩn

Tại thư mục gốc `D:\dowload\BIM_Insight`, chạy `npm run dev`, đăng nhập bằng tài khoản hiện có rồi mở **Revit 65**. Khởi động lại backend để nhận source/cấu hình mới. MongoDB quản lý tài khoản/lớp, Supabase private lưu hồ sơ Revit và đánh giá; R2 và Qwen cần được cấu hình riêng trên máy xử lý. Trạng thái “sẵn sàng” chỉ xác nhận kết nối, chưa xác nhận một lượt xử lý dữ liệu thật.

Để cập nhật Add-in, đóng Revit và chạy hai lệnh sau; nếu Revit ở nơi khác, truyền `-RevitInstallDir` cho bước build:

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Build.ps1
powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin/scripts/Install.ps1
```

1. Mở một RVT phù hợp bằng Revit 2027. Trong ribbon **BIM Insight**, chọn **Chuẩn bị bản bài chuẩn**.
2. Chọn rõ **Tầng sử dụng thứ nhất**, **Tầng sử dụng thứ hai** theo cao độ và **Level mái**. Ba vai trò phải dùng ba ID Level khác nhau; mái nằm trên hai tầng đã chọn.
3. Chọn **Chọn nơi lưu bản sao và ghi template**, rồi lưu với tên RVT mới. Phiên Revit chuyển sang bản sao đó; mô hình gốc được giữ nguyên. Lệnh chỉ ghi marker vai trò Level, giữ cờ `Building Story`, hình học, view và điểm hiện có.
4. Chạy **Tự kiểm 65 tiêu chí** trên bản sao. Dùng **Xuất JSON** để lấy native 2.2.0 hoặc **Xuất JSON kế hoạch 2.1** để lấy định dạng trao đổi 2.1.0, kèm đúng RVT mà cửa sổ kết quả chỉ ra.

[Định nghĩa template](../../revit-addin/template/bim-insight-two-story-v1.json) có ID `BIM_INSIGHT_TWO_STORY_RVT2027_V1`, version `1.0.0`. Đây là quy ước bài thực hành và marker gắn SHA-256 nguồn; chưa phải tệp `.rte` được nhà trường cung cấp/phê duyệt. Chọn hai Level không chứng minh công trình có đúng hai tầng vật lý hoặc đạt 13 tiêu chí cần quan sát.

### Nhập hồ sơ, nộp bài và điều chỉnh điểm

Trong **Revit 65 → Tự kiểm Revit**, có hai cách nhập:

- **Nhập JSON Add-in:** chọn JSON BIM Insight 2.1.0 hoặc 2.2.0 và đúng RVT để đối chiếu SHA-256; PDF là tùy chọn. Backend vẫn kiểm toàn bộ contract/65 tiêu chí và tính lại điểm máy. JSON đơn lẻ xem được nhưng chưa đủ điều kiện nộp bài; không nhận mọi JSON 2.1 của Add-in khác chỉ vì trùng số phiên bản.
- **Đọc RVT trực tiếp:** chọn RVT tối đa **512 MiB** rồi bấm **Tự kiểm từ RVT**. Máy xử lý phải chạy Windows, có Revit 2027, .NET và helper trong source, không có phiên Revit đang mở và có ít nhất **4 GiB RAM khả dụng** trước khi nhận tác vụ. Capture giữ dự phòng hệ thống **2 GiB**, chạy trên bản sao và quản lý tiến trình riêng. Dùng **Hủy thao tác nhập** nếu cần dừng; hủy/timeout/giới hạn RAM chỉ dừng cây tiến trình của tác vụ đã được xác minh quyền sở hữu. Giữ bản RVT gốc cùng JSON đầu ra để đối chiếu.

Trong **Lớp và bài Revit**, bài mới của giảng viên mặc định bật **Yêu cầu template nhà hai tầng** (`require_template=true`). Sinh viên nộp lượt tự kiểm có RVT khớp nguồn, đúng rubric và marker hợp lệ khi bài yêu cầu. Sai tiêu chí chấm, thiếu view/tờ hoặc số tầng đo chưa đạt vẫn được nhận để chấm; trạng thái template và phạm vi nghiên cứu được hiển thị riêng với điểm. Các bài cũ không bị tự bật yêu cầu template.

Giảng viên mở bài nộp, chấm 13 mục thủ công theo mốc **0/50/100%** có nhận xét. Trong **Điều chỉnh điểm tự động**, có thể thêm điều chỉnh cho một mục máy theo mốc **0 hoặc toàn điểm**, ghi lý do **12–2.000 ký tự** và chọn **1–9 căn cứ** của đúng nguồn: `source:<SHA-256 RVT>` hoặc mã minh chứng thực có trong tiêu chí đó. App lưu riêng điểm máy ban đầu, số đo, minh chứng và phiên bản đánh giá; điều chỉnh không sửa báo cáo native hoặc trở thành nhãn máy để train. Lưu nháp/công bố vẫn kiểm quyền và revision hiện hành; chưa đủ 65 điểm thành phần thì tổng /100 để trống. Qwen chỉ đọc trạng thái đã lưu và không gửi điểm.

### Phản hồi Qwen và nguồn RAG

Chọn **Qwen gốc** để chạy phản hồi có RAG, hoặc chế độ tự động để dùng adapter Revit đã huấn luyện khi chỉ chọn một tiêu chí. Từ 14/12/2026, cả hai nhánh dùng ngữ cảnh phản hồi chi tiết `grounded_v2`: số đo thực, ngưỡng, trạng thái, yêu cầu, ID minh chứng và hướng xử lý riêng của tiêu chí. Nhánh adapter dùng dạng compact và **không chèn RAG**. Prompt SFT v1 và bộ train đã khóa vẫn giữ nguyên để tái lập thí nghiệm; adapter 500 mẫu **chưa được train lại** với định dạng phản hồi mới. Nhánh base, gồm phân tích nhiều tiêu chí và **Phân tích tổng thể 65 tiêu chí**, truy xuất tối đa **2 thẻ** từ [snapshot local](../../backend/app/revit_knowledge.json), gồm **30 thẻ/30 nguồn**, version `1.0.0`, SHA-256 `2476080d48a33bff96891394663a2c52578b53647dafdefab9176d3236e830d3`.

[Hướng dẫn 65 tiêu chí](../../backend/app/revit_guidance.json) v2.0.0 bổ sung các bước thao tác và kiểm lại theo từng mục; không sửa rubric, ngưỡng hoặc điểm. App tách **Đọc được / Yêu cầu bộ đếm / Còn thiếu**, phạm vi tham chiếu và các bước sửa khỏi phần diễn giải của Qwen. Ví dụ trên hồ sơ Project1 đã kiểm: D13 có **0/2** mặt cắt đặt lên Sheet, D14 **0/1** Detail view đặt lên Sheet, D15 **0/1** bảng thống kê cửa đi. Đây là điều kiện của bài thực hành, không phải số lượng do Autodesk hoặc quy chuẩn xây dựng yêu cầu.

Để dùng bản sửa trong source, khởi động lại `npm.cmd run dev`, mở **Revit 65**, chọn hồ sơ và chọn tiêu chí rồi bấm **Phân tích bằng Qwen**; kết quả mới được lưu tự động khi phân tích thành công. Đóng hồ sơ rồi mở lại trong lịch sử để xem tiếp. Nhận xét cũ vẫn giữ nguyên và được ghi định dạng cũ; phân tích lại để nhận số đo/hướng xử lý mới. Bộ kiểm định cho phép diễn đạt lại nhưng vẫn kiểm cấu trúc JSON, số liệu, trạng thái và ID; dữ kiện chưa biết không biến thành 0, Qwen không được cấp điểm. Kiểm này chưa chứng minh mọi câu diễn giải đều đúng chuyên môn.

Đã kiểm **3 lượt Qwen thật** (ba tiêu chí bằng base, một tiêu chí bằng adapter, tổng thể 65 bằng base), lưu Supabase, đăng nhập mới, mở lại và tải tổng thể JSON; xem [minh chứng](../../data/exports/revit65_grounded_feedback_2026-12-14/README.md). Các phép đo benchmark/validation cũ thuộc prompt SFT v1, không được dùng để công bố độ chính xác của ngữ cảnh mới. Bản cập nhật này chưa phát hành lại bộ cài Windows.

Kết quả hiển thị **Nguồn tri thức được truy xuất** và phiên bản/hash của đúng snapshot đã dùng. Nguồn hướng dẫn là ngữ cảnh tham khảo; minh chứng RVT vẫn có mã riêng. Tổng thể dùng bản tóm tắt đủ 65 trạng thái và tối đa 4 mục ưu tiên được giải thích chi tiết; thống kê/điểm do backend tổng hợp từ dữ kiện đã lưu. RAG và Qwen không bổ sung minh chứng mô hình, thay điểm hoặc xác nhận độ đúng thiết kế.

### Gateway cho bản Windows

Gateway local dành cho máy vận hành source đã có cấu hình private. Nó khởi chạy backend của workspace và kiểm sẵn sàng trước khi mở bản EXE hỗ trợ gateway. Tại thư mục gốc, kiểm cấu hình trước:

```powershell
npm run gateway -- --check
```

Sau khi có bản Windows được build từ source có hỗ trợ gateway, chỉ rõ **đường dẫn tuyệt đối đến EXE đã cài**; thay đường dẫn ví dụ bằng tệp trên máy:

```powershell
npm run gateway -- --app "C:\duong-dan-tuyet-doi\BIM_Insight.exe"
```

Launcher truyền URL loopback `http://127.0.0.1:<port>` và token tạm qua môi trường tiến trình, không ghi chúng vào file cấu hình hoặc log. Client kiểm chặt URL/token và không nhận khóa Supabase đặc quyền; backend đóng gói (`frozen`) tiếp tục từ chối cấu hình Supabase private. Khóa Supabase đặc quyền chỉ ở backend source/máy chủ tin cậy. Giữ terminal gateway mở trong lúc dùng app; `Ctrl+C` dừng backend do launcher tạo và giữ cửa sổ app đang mở. Bản EXE cũ chưa hỗ trợ handoff cần được build/cài lại trước khi dùng luồng này.

### Dữ liệu nghiệm thu và bước cần bổ sung

[Audit dữ liệu ngày 24/11](../../data/artifacts/revit65-acceptance-20261124.json) và [bộ xuất nghiệm thu](../../data/exports/revit65_acceptance_2026-11-24/acceptance-summary.json) đã đối chiếu byte của 18 RVT/báo cáo: 18 nhóm gốc được khai báo, split khóa **10 train/4 validation/4 test**, vẫn cần kiểm nguồn gốc và biến thể gần nhau trước khi coi độc lập về kiến trúc. Bộ phản hồi yếu đã dùng có **355/117/127 prompt**, không phải 599 công trình hoặc 500 cặp được giảng viên duyệt. **234 mục thủ công (18 × 13) vẫn chưa có điểm xác minh**; 1.170 nhãn AI theo ủy quyền giữ provenance riêng.

Audit ghi **0** mô hình hai tầng vật lý đã chứng nhận, **0** người chấm độc lập, **0/500** cặp phản hồi đã duyệt, **0/5 CAL** và **0/20 TEST** đủ điều kiện nghiệm thu chính thức. MAE/F1/ICC và độ chính xác kiến trúc chưa có căn cứ để công bố; các trường đó giữ `null`. Bộ train đã chạy và kết quả kiểm định dạng phản hồi không thay các điều kiện này. [Phiếu người chấm 1](../../data/exports/revit65_acceptance_2026-11-24/ratings-rater-1.csv) và [phiếu người chấm 2](../../data/exports/revit65_acceptance_2026-11-24/ratings-rater-2.csv) là mẫu trống gắn nguồn, không phải kết quả đã chấm.

Tái lập audit bằng namespace mới; lệnh chỉ đọc dữ liệu nguồn và tạo bộ xuất local, không train hoặc ghi cloud:

```powershell
$acceptanceRun = 'data/exports/revit65_acceptance_' + [guid]::NewGuid().ToString('N')
.venv\Scripts\python.exe -m backend.research.revit65_acceptance audit --manifest data/datasets/revit65_corpus_2026-11-23/manifest.json --output $acceptanceRun --input-root data/inputs
```

Khi đã có hai bộ chấm độc lập có căn cứ, dùng subcommand `evaluate` với `--predictions`, hai cờ `--ratings` và một `--output` chưa tồn tại. Giữ nguyên manifest, split, RVT gốc, rubric, model và adapter đã khóa; dữ liệu bổ sung tạo phiên bản mới.

Nguồn RVT để khảo sát tiếp: [RuralHouse G+1 của tác giả](https://github.com/Mrk445/RuralHouse-GPlus1-Revit) có RVT 2023 và PDF, được mô tả cho mục đích học tập/cá nhân; cần kiểm hình học, quyền sử dụng, nâng cấp trên bản sao và loại trùng công trình trước khi đưa vào CAL/TEST. [Autodesk Sample Project Files](https://www.autodesk.com/learn/ondemand/tutorial/sample-project-files) và [Revit 2027 Tutorial Files](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-GetStarted/files/GUID-9E9688A2-0645-4F8E-9D96-F1B76291A6C6.htm) là nguồn tham khảo bổ sung; tệp sample không tự trở thành nhà hai tầng đạt đề hoặc mô hình độc lập đã nghiệm thu.

### Minh chứng và trạng thái bàn giao ngày 25/11

Đã có kiểm thử phần mềm cho các luồng mới: bộ backend Revit bị ảnh hưởng đạt **297 passed/5 skipped**; test helper tiến trình native sau sửa cũng đạt. Lượt toàn backend trước các bản sửa cuối đạt **790 passed/10 skipped**, không phải kết quả chạy lại toàn bộ source cuối. UI fixture đạt **139 request, 4 role, 3 viewport**; build frontend, test Node lifecycle và **2 test Rust gateway** đạt. SQL thật đã kiểm **39 ca validator và 5 ca RPC trong transaction rollback**, giữ nguyên baseline **2 reviews/0 grades/1 feedback**, RLS/private và quyền invoker. [Biên bản cloud](../../data/artifacts/revit65-plan-cloud-20261124.json) ghi phạm vi kiểm trực tiếp; fixture UI không thay lượt native/Revit thật.

[Lượt HTTP/Supabase/R2 thật ngày 25/11](../../data/artifacts/revit65-plan-cloud-http-20261124.json) đạt trong **24,352 giây**, dùng RVT/JSON native đã có: nhập, lưu nháp/công bố/thử lại điều chỉnh, giữ điểm nguồn, upload R2, xóa cache rồi tải phục hồi khớp SHA-256. Hồ sơ cloud/R2 và MongoDB thử đã dọn theo đúng ID; baseline thật vẫn 2 reviews/0 grades/1 feedback. Lượt này xác nhận luồng cloud với báo cáo native trước đó, chưa xác nhận một lần capture RVT mới.

Capture RVT mới ngày 25/11 được chặn **503 trước khi mở Revit** vì RAM khả dụng chỉ khoảng **3,3 GiB**, dưới ngưỡng 4 GiB. Bản sửa cô lập DLL Core/manifest và kiểm tiến trình thoát đã qua test phần mềm; chưa có capture native thật sau sửa. Qwen thật với RAG cũng chưa chạy do giới hạn RAM. Kiểm tokenizer CPU trên 1.080 nhóm tám tiêu chí có RAG có đầu vào lớn nhất **3.445/4.096 token**, gồm lượt thử sửa; kiểm đó không nạp trọng số Torch/GPU và không đo chất lượng phản hồi. Các lượt Qwen thật ở mục 25–26 thuộc trước khi bổ sung RAG. Bộ cài Windows NSIS mới đã tạo (73,86 MiB); backend EXE đã khởi động, đọc đủ profile/template và giữ chặn service key. Add-in mới đã đăng ký trên máy, gateway nguồn thật kiểm readiness đạt. Chưa kiểm cài mới/nâng cấp và giao diện Windows trên máy sạch. N1/N4 còn native, N7 còn GPU/RAG; chưa đánh dấu toàn kế hoạch hoàn thành.

[Báo cáo Word hiện hành](../../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.docx), [bản HTML](../../data/exports/revit65_plan_completion_2026-11-24/BIM_Insight_Bao_cao_trien_khai_2026-11-24.html) và [kịch bản demo](../../data/exports/revit65_plan_completion_2026-11-24/demo-script.html) đã tạo theo phạm vi Revit 65, gồm 14 phần đối chiếu kế hoạch. Word đã mở/lưu và xuất PDF bằng Microsoft Word desktop: 15 trang, có kiểm hình hiển thị và biên trang. Bản luận văn ARCH–STR trước đây được giữ làm lịch sử; đợt này chưa xác nhận đã viết lại toàn bộ luận văn hoặc nghiệm thu chuyên môn.

### Chạy lại sau cập nhật

Nếu phiên phát triển cũ còn chạy, dừng đúng terminal đó bằng `Ctrl+C`, rồi chạy tại thư mục gốc:

```powershell
cd D:\dowload\BIM_Insight
npm run dev
```

Mở `http://127.0.0.1:1420/#revit65`. Luồng nhập JSON/RVT đã xuất, lớp, bài nộp, đánh giá, R2 và hai phân tích Qwen thật đã được kiểm lại ngày 16/12/2026. Đợt tạo mô hình bổ sung và đánh giá GPU đủ 65 × 20 mục vẫn chờ chạy theo lựa chọn của người dùng. Muốn dùng bản Windows với dữ liệu Revit private, cài bộ mới và khởi động qua gateway source theo hướng dẫn phía trên.

### Dọn dung lượng build trên Windows

Tại thư mục gốc, xem trước danh sách cache và dung lượng có thể thu hồi:

```powershell
npm run clean
```

Xóa các cache đã liệt kê:

```powershell
npm run clean:apply
```

Lệnh dọn đầu ra debug của Rust, cache biên dịch release, thư mục làm việc PyInstaller và cache Vite/pytest. Bộ cài, EXE và tài nguyên release được giữ. Các lần build tiếp theo sẽ tạo lại cache và có thể lâu hơn.

Giữ `node_modules`, hai môi trường Python, tài khoản/cấu hình, hồ sơ trong `data/inputs`, trọng số Qwen, adapter, tập dữ liệu và minh chứng nghiên cứu. `.local` đang chứa các RVT/JSON/PDF được bộ dữ liệu tham chiếu; cần đối chiếu từng tệp trước khi dọn. Lệnh không truy cập MongoDB, Supabase hoặc R2.

### Bộ chạy công việc 1–4 · 16/12/2026

[Báo cáo và trạng thái thực tế](../../data/exports/revit65_work1234_2026-12-16/KET_QUA.html), [bảng tiến độ](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). Bộ chạy và source đã chuẩn bị; người dùng chọn để Revit/đợt Qwen đầy đủ chạy sau. Không gọi `Native`/`Qwen` chỉ để xem trạng thái.

Tại thư mục gốc, kiểm mã nguồn, hash và điều kiện máy; lệnh này không mở Revit hoặc nạp Qwen:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Preflight
```

Khi sẵn sàng, đóng Revit đang mở bình thường. Chạy riêng từng phần:

```powershell
# 7 phương án công năng mới trên bản sao, kiểm mở lại trước khi sang tệp tiếp
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Native -Group Design

# 13 phiên bản bổ sung Room; thu lại 65 mục và kiểm mở lại từng tệp
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Native -Group Rooms

# Đánh giá phản hồi đủ 1.300 mục của 20 TEST: 664 prompt khác nhau, không train
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Qwen
```

Revit cần tối thiểu 4 GiB RAM vật lý và 5 GiB commit trống ở bước nhận việc; giữ ngưỡng dự phòng 2 GiB khi chạy. Đợt Qwen cần 4 GiB RAM vật lý/commit trống lúc bắt đầu, CUDA tối thiểu 3 GiB VRAM trống, và giữ dự phòng 1 GiB RAM. Kiểm nguồn/điều kiện không đạt thì bộ chạy dừng, giữ đầu ra cũ. Đợt Qwen có thể kéo dài vài giờ; không chạy song song với Revit. Khác biệt khi mở lại mô hình sẽ được ghi và chặn trước khi sang tệp tiếp.

Native lưu tiến độ trong `.local/revit65-work1234-20261216/native-batch-state.json`, minh chứng mở lại ở `native-reopen-index.json`. Qwen ghi `data/exports/revit65_work1234_2026-12-16/full65/private/run-01/progress.json` và kết quả từng ca; không ghi đè một lượt GPU đã tồn tại hoặc tự chọn câu trả lời tốt hơn. Giữ terminal trong suốt lượt chạy.

Bộ chạy có bản sao ZIP và manifest hash trong `data/exports/revit65_work1234_2026-12-16`; entrypoint sẽ khôi phục các công cụ bị thiếu và từ chối ghi đè tệp khác hash. ZIP không chứa tài khoản, mật khẩu/key, RVT gốc hoặc trọng số AI; vẫn cần giữ nguồn chuẩn, model và dataset trên máy.

Các bản bổ sung là phiên bản có dòng dõi riêng, không thay ý đồ tác giả hoặc điểm của CAL/TEST gốc, không chuyển vào train hay gọi là test độc lập chưa xem. 39 hàng có thể bổ sung mới là dự kiến cho bản chú thích; độ bao phủ gốc vẫn 951/1.040 = 91,44% cho đến khi có kết quả đúng nguồn được kiểm chứng. Nhận xét AI không tự trở thành tham chiếu chuyên gia độc lập.

### Thực thi tiếp công việc 1–3 · 16/12/2026

Xem [báo cáo thực thi](../../data/exports/revit65_work123_execution_2026-12-16/KET_QUA.html), [số liệu](../../data/exports/revit65_work123_execution_2026-12-16/summary.json) và [trạng thái worker Qwen](../../data/exports/revit65_work1234_2026-12-16/full65/execution-state.json). Lượt đánh giá đủ 1.300 mục/664 prompt đã được khởi động theo giao thức v3; không gọi lại `-Mode Qwen` để xem tiến độ vì kết quả đã có được bảo vệ khỏi ghi đè hoặc sinh lại để lựa chọn câu trả lời.

Bộ native đã sửa đường dẫn quá dài và cách tạo Room theo topology/phase. CAL-001 đã capture và mở lại, giữ nguyên đủ 65 trạng thái; helper tạo Room cuối chỉ mới biên dịch, chưa kiểm thực thi. Bộ duyệt quyền tự động hết hạn mức trước lượt mở Revit tiếp theo; người dùng đã chọn tự chạy Native sau khi được báo Qwen kết thúc. Chỉ khi không còn worker GPU, đóng Revit bình thường rồi chạy tại thư mục gốc:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Native -Group All
```

Lệnh tiếp tục các bản sao chưa hoàn tất, kiểm mở lại từng tệp và tính lại bộ có chú thích. ZIP mới cùng manifest nằm ở `data/exports/revit65_work123_execution_2026-12-16`; entrypoint ưu tiên bản này khi cần khôi phục công cụ. ZIP trước được giữ nguyên. Giữ thư mục `backend/research`, nguồn chuẩn, trọng số và dataset; ZIP chỉ chứa công cụ, không chứa RVT, trọng số hoặc credentials.

Lượt kiểm thử backend với khóa mã hóa tạm riêng đạt 1.023 kiểm thử, 10 bỏ qua; có 12 kiểm thử đường dẫn và nguồn Room. Đây không thay kiểm DPAPI Windows hoặc native thực tế. Khóa chỉ tồn tại trong môi trường tiến trình kiểm thử, không ghi vào cấu hình thật. Nhãn AI của phương án mới và độ bao phủ đo trên bản có chú thích được ghi riêng với CAL/TEST gốc; không dùng để thay ý đồ nguồn, đưa vào train hoặc công bố độ chính xác chuyên môn độc lập.

### Chạy tiếp sau phục hồi · 17/12/2026

Thông tin hiện hành ở [báo cáo phục hồi](../../data/exports/revit65_recovery_2026-12-17/KET_QUA.html) và [bảng kế hoạch trong source](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). V3 đã ngắt ở 396/664 prompt, được giữ nguyên; chưa có kiểm chứng cuối. `-Mode Qwen` hiện dùng giao thức checkpoint 4.1, lưu cả ca đạt hoặc bị từ chối cùng kiểm tham số sau mỗi ca, tiếp tục phần chưa có khi bị ngắt. Không dùng 396 đầu ra v3 để lấp lượt primary mới.

Tại `D:\dowload\BIM_Insight`, chạy lần lượt, chờ mỗi lệnh kết thúc:

```powershell
# Chỉ kiểm điều kiện và tính toàn vẹn; không mở Revit/GPU
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Preflight

# Sau khi đóng Revit bình thường; GPU phải dừng
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Native -Group All

# Chỉ sau khi Native đã dừng và đủ RAM; tiếp tục checkpoint chưa có
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Qwen

# Kiểm lại các chứng cứ đã lưu; không mở Revit/GPU
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-completion.ps1 -Mode Verify
```

Trạng thái GPU mới: `data/exports/revit65_recovery_2026-12-17/execution-state.json`; các ca ở `segments/*/output/cases/`. Giữ terminal, thư mục `.local/revit65-recovery-20261217`, toàn bộ nguồn chuẩn và model/adapter. Bộ chạy mới 35 tệp nằm trong cùng thư mục export, kèm manifest SHA-256; ZIP chỉ là công cụ của workspace hiện hành, không phải bộ cài chạy độc lập. Các ZIP cũ được giữ nguyên. Sửa phân vùng CAL-004 đã qua kiểm thử logic và biên dịch, còn phải kiểm lại trên Revit thật. Không sửa nguồn, nhãn gốc hoặc dữ liệu train để làm đẹp kết quả.

### Đã kiểm xong lỗi Room CAL-004 · 17/12/2026

Lượt `n1217133815-design-cal004` đã capture và mở lại bằng bộ đọc của app: **9 vùng có Room riêng, 65/65 tiêu chí giữ nguyên**. Bếp/khách có Room khác nhau; diện tích cộng lại giữ nguyên35,393m². Đã xuất và xem PDF native hai tầng. Nguồn gốc, nhãn, model/adapter không đổi. Chi tiết và tệp kết quả ở [báo cáo CAL-004](../../data/exports/revit65_cal004_fix_2026-12-17/KET_QUA.html).

Nếu cần kiểm lại riêng CAL-004, đóng Revit bình thường rồi chạy tại thư mục gốc:

```powershell
# Chỉ kiểm hash bộ chạy; không mở Revit
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-cal004.ps1 -CheckOnly

# Kiểm riêng CAL-004, tiếp tục/đối chiếu kết quả đã lưu
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-cal004.ps1
```

Bộ chạy đã dùng để nghiệm thu CAL-004 có36tệp, revision2 trong `data/exports/revit65_cal004_fix_2026-12-17`; bản trước giữ tại `versions/01`. Nhật ký `room-stage-diagnostics` ghi Room trước/sau commit. Các dòng `failed` cũ trong lịch sử được giữ để truy vết. Tiến độ mới hơn nằm ở phần bên dưới.

### Kết quả native và đánh giá Qwen · cập nhật 19/12/2026

Đã xuất và mở lại **7/7 phương án mới và13/13 bản bổ sung Room**, giữ65 trạng thái của mỗi lượt. Đã xem ảnh native đủ khung TEST-012 và ghi đủ10 nhận xét của các phương án mới. Bộ có chú thích chấm được990/1040 hàng máy=95,19% bao phủ; bộ TEST gốc vẫn951/1040. Mười ô nguồn thiếu ý đồ vẫnnull. Các nhãn phương án mới là tự rà soát AI, không thay dữ liệu gốc hoặc trở thành mẫu train/test độc lập.

Xem [báo cáo hiện hành](../../data/exports/revit65_finish_2026-12-17/KET_QUA.html), [Word chỉnh sửa được](../../data/exports/revit65_finish_2026-12-17/BAO_CAO_TIEN_DO_BIM_INSIGHT.docx) và [bảng kế hoạch](../../docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). Bộ chạy native hiện có39 tệp, revision6; bản revision5 đã nghiệm thu13 bản Room được giữ riêng. Không cần chạy lại Native All để có lại các kết quả đã đạt.

Nếu cần kiểm các ảnh đủ khung đã lưu, lệnh dưới kiểm dấu nguồn/ảnh và bỏ qua việc mở Revit khi kết quả đã được xác nhận:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts\revit65-full-view.ps1
```

Đánh giá Qwen theo giao thức4.1 đã hoàn tất **664/664 prompt khác nhau, tương ứng1.300 vị trí của20 TEST ×65 tiêu chí**. Có636 vị trí dùng chung đầu ra khi toàn bộ thông điệp giống nhau. Lượt đầu652/664 hợp lệ; sau bước sửa đã quy định sẵn660/664 hợp lệ, tương ứng1296/1300 vị trí qua validator. Bốn lỗi viện dẫn được giữ tại TEST-001/M31, TEST-008/M23, TEST-018/M31 và TEST-020/M30; không chạy lại để loại lỗi. Đây là kiểm chứng phản hồi theo dữ kiện, không phải độ chính xác chấm điểm chuyên môn. Kết quả này không được đưa lại vào train/tuning hoặc chọn checkpoint.

Xem [chỉ số primary đầy đủ](../../data/exports/revit65_finish_2026-12-17/Qwen-primary-final-metrics.json), [1.300 hàng kết quả CSV](../../data/exports/revit65_finish_2026-12-17/Qwen-primary-outcomes.csv) và [bốn lỗi với đầu ra gốc](../../data/exports/revit65_finish_2026-12-17/Qwen-primary-errors.json). Không cần chạy lại Native All hoặc Qwen để có lại các kết quả đã hoàn tất.

Khi đóng gói Windows, bộ trợ giúp RVT được đính kèm cùng manifest dấu kiểm và sao chép vào thư mục tác vụ riêng để build; không ghi vào thư mục cài ứng dụng. Chức năng đọc RVT trực tiếp cần **Revit2027 và.NET10SDK** trên máy. Có thể đặt đường dẫn cài riêng bằng biến môi trường `BIM_REVIT_INSTALL_DIR`; app cũng tìm thư mục Revit2027 chuẩn trong Program Files và đường dẫn hiện dùng trên máy phát triển. Cách nhập JSON do Add-in xuất vẫn được giữ. Các kiểm tra gói/biên dịch không thay nghiệm thu chạy thật trên Windows sạch.

Bản dựng ngày 18/12 đã bổ sung kiểm tra **SDK .NET 10 trở lên**; máy chỉ có runtime hoặc SDK 8/9 sẽ nhận thông báo cài SDK phù hợp. Nếu đường dẫn tác vụ quá dài, backend sử dụng thư mục TEMP ngắn do chính tác vụ tạo, kiểm dấu nguồn khi đưa kết quả trở lại và chỉ dọn thư mục xác nhận được quyền sở hữu. Không cần đổi tên tài khoản Windows hay di chuyển dự án để né lỗi đường dẫn.

Bộ cài hiện hành: [`bim_insight_0.12.0_x64-setup.exe`](../../src-tauri/target/release/bundle/nsis/bim_insight_0.12.0_x64-setup.exe), khoảng 72,06 MiB. Dấu kiểm và phạm vi kiểm chứng nằm trong [`Windows-package.json`](../../data/exports/revit65_finish_2026-12-17/Windows-package.json). Backend đóng gói đã được mở trong thư mục dữ liệu thử riêng: health/OpenAPI trả 200, các tuyến Revit được đăng ký và yêu cầu thiếu token trả 401. Lượt này không truy cập tài khoản thật hoặc mở Revit; chưa nghiệm thu cài đặt trên Windows sạch.

Gói [Add-in Revit2027 đã biên dịch](../../data/exports/revit65_finish_2026-12-17/BIMInsight_Revit2027_20261219.zip) đã cài thử và kiểm manifest/DLL trong thư mục cô lập; chưa thay hồ sơ Revit đang dùng. [Hướng dẫn bàn giao](../../data/exports/revit65_finish_2026-12-17/HUONG_DAN_BAN_GIAO.md) ghi cách cài và các lượt nghiệm thu còn mở. [PDF báo cáo cùng nội dung](../../data/exports/revit65_finish_2026-12-17/BAO_CAO_TIEN_DO_BIM_INSIGHT.pdf) được xuất bằng Chrome; đây không phải kiểm chứng hiển thị bằng Word desktop.

Kiểm chứng sau bản sửa: 40 kiểm thử native liên quan đạt; frontend TypeScript/Vite build thành công. Lượt backend toàn bộ trước hai bản sửa cuối có 1.051 đạt, 3 lỗi MongoDB 503 và 10 bỏ qua; chạy lại đúng ba ca kết nối lỗi đều đạt. Nhật ký ban đầu được giữ, không đổi kết quả lượt toàn bộ thành không lỗi. Xem [hồ sơ bàn giao hiện hành](../../data/artifacts/revit65-finish-2026-12-19.json); [hồ sơ ngày18/12](../../data/artifacts/revit65-finish-2026-12-18.json) được giữ làm lịch sử.
