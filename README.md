# BIM Insight

**Tự kiểm mô hình, quản lý bài thực hành và phản hồi theo 65 tiêu chí Revit.**

Luồng chính: **RVT → Add-in Revit 2027 → JSON và minh chứng → BIM Insight → nộp bài, đánh giá và phản hồi**. App có thêm không gian dự án IFC/DWG/DXF/PDF để xem mô hình và kiểm tra va chạm.

Phiên bản ứng dụng: **0.12.0**. Tài liệu được đối chiếu source ngày **27/12/2026**. Trạng thái cấu hình và kết quả kiểm thử đã lưu cần được phân biệt với việc nghiệm thu trên máy đang sử dụng.

## Mục lục

- [Phạm vi và vai trò](#phạm-vi-và-vai-trò)
- [Luồng dữ liệu](#luồng-dữ-liệu)
- [Yêu cầu môi trường](#yêu-cầu-môi-trường)
- [Chạy từ source](#chạy-từ-source)
- [Cấu hình dịch vụ](#cấu-hình-dịch-vụ)
- [Tự kiểm và nộp bài Revit](#tự-kiểm-và-nộp-bài-revit)
- [Qwen và dữ liệu huấn luyện](#qwen-và-dữ-liệu-huấn-luyện)
- [App Windows và gateway](#app-windows-và-gateway)
- [Bản demo web trên Render](#bản-demo-web-trên-render)
- [Không gian IFC và CAD](#không-gian-ifc-và-cad)
- [Kiểm thử và phạm vi kết luận](#kiểm-thử-và-phạm-vi-kết-luận)
- [Thư mục, sao lưu và dọn dung lượng](#thư-mục-sao-lưu-và-dọn-dung-lượng)
- [Xử lý lỗi thường gặp](#xử-lý-lỗi-thường-gặp)
- [Tài liệu liên quan](#tài-liệu-liên-quan)

## Phạm vi và vai trò

> **Phạm vi đề tài (thống nhất với giảng viên hướng dẫn ngày 27/12/2026)**
> - **Chấm điểm:** 52 mục tự động do bộ luật 65 tiêu chí tính từ dữ kiện Revit. 13 mục rà soát do giảng viên chấm.
> - **Qwen3-4B:** chỉ hỗ trợ diễn giải. Qwen giải thích kết quả, gợi ý cách sửa và dẫn ID minh chứng; không tạo hay đổi điểm.
> - **Train LoRA:** báo cáo ở mức thử nghiệm. Adapter chưa vượt nhận xét theo luật, và nhãn train do AI sinh từ luật, không phải nhãn giảng viên. App mặc định dùng Qwen gốc.
> - **Chưa làm được:** đánh giá chuyên môn độc lập, vì không bố trí được người chấm. Chưa có số liệu về độ chính xác chuyên môn của phản hồi.

Trọng tâm của đồ án là bài thực hành kiến trúc nhà hai tầng trên Revit 2027. Bộ tiêu chí có **31 mục bản vẽ / 60 điểm** và **34 mục mô hình / 40 điểm**. Trong đó, **52 mục tự động / 76,5 điểm** được tính từ dữ kiện và **13 mục rà soát / 23,5 điểm** cần căn cứ riêng.

Nguồn chuẩn là [rubric Revit 65](revit-addin/rubric/bim-insight-arch-65-v1.json), mã `BIM_INSIGHT_ARCH_RVT2027_65_V1`, phiên bản `1.0.0`. Ngưỡng và trọng số là thiết kế của bài thực hành; chúng không thay thế quy chuẩn xây dựng hay kết luận chuyên môn về toàn bộ thiết kế.

| Vai trò | Công việc chính |
|---|---|
| Quản trị viên | Cấp tài khoản riêng lẻ/Excel, phân quyền, kiểm tra dịch vụ và nhật ký |
| Giảng viên | Quản lý lớp, thêm sinh viên, giao bài Revit, xem minh chứng và công bố phản hồi |
| Sinh viên | Xem lớp/bài được giao, kiểm tra mô hình, nộp kết quả và theo dõi phản hồi |
| Người dùng | Tự kiểm cá nhân và làm việc với các dự án được phép truy cập |

Quyền quản trị tài khoản không tự cấp quyền đọc hồ sơ riêng hoặc chấm bài của lớp. Điểm tự kiểm cá nhân được lưu riêng với đánh giá công bố của lớp.

## Luồng dữ liệu

```mermaid
flowchart LR
    RVT["RVT trong Revit 2027"] --> ADDIN["Add-in: đọc dữ kiện và kiểm 65 mục"]
    ADDIN --> JSON["JSON: kết quả và minh chứng"]
    RVT --> UI["App: nhập hồ sơ và nộp bài"]
    JSON --> UI
    UI --> API["Backend: xác thực, đối chiếu nguồn, tính lại điểm máy"]
    API --> MONGO[("MongoDB: tài khoản, lớp, giao/nộp bài")]
    API --> SUPA[("Supabase: lượt kiểm, điểm và phản hồi Revit")]
    API --> FILES[("Tệp local / Cloudflare R2")]
    API --> QWEN["Qwen + RAG: giải thích và đề xuất"]
```

JSON là báo cáo có cấu trúc, gồm thông tin RVT và SHA-256, phiên bản bộ tiêu chí, dữ kiện, 65 kết quả, tham chiếu Element/View và minh chứng bổ sung. JSON không chứa toàn bộ mô hình như RVT. **Xuất JSON chưa phải nộp bài**; cần nhập vào app và xác nhận nộp về đúng bài tập.

App cũng có chế độ **Đọc RVT trực tiếp**: backend gọi Revit 2027 trên máy xử lý, làm việc trên bản sao và tạo kết quả để nhập app. Máy xử lý phải có Revit, helper native và đủ tài nguyên.

## Yêu cầu môi trường

| Thành phần | Yêu cầu |
|---|---|
| Frontend | Node.js và npm; phiên bản đã đối chiếu trên máy phát triển: Node `24.11.1`, npm `11.19.0` |
| Backend | Python **3.12 x64**; `pyproject.toml` giới hạn `>=3.12,<3.13` |
| Tài khoản và lớp | MongoDB local hoặc Atlas kết nối được |
| Lưu lượt kiểm Revit | Supabase có đủ migration và cấu hình private tại backend |
| Add-in / đọc RVT trực tiếp | Windows, Revit **2027**, .NET SDK **10** và Revit API tương ứng |
| Build desktop | Rust, MSVC Build Tools, Windows SDK và môi trường Tauri 2; máy chạy cần WebView2 |
| Qwen | Môi trường `.venv-ai`, model đã ghim phiên bản/hash và tài nguyên chạy inference |
| DWG | ODA File Converter được cài và được bộ xử lý xác minh |

Frontend dùng React, TypeScript, Vite và Three.js; backend dùng FastAPI. Không cần cấu hình Qwen để bắt đầu đọc kết quả kiểm tra theo luật. Revit và Qwen cần RAM trống theo bộ kiểm tra tài nguyên; dung lượng tệp được nhận không bảo đảm mọi mô hình đều xử lý được trên laptop.

## Chạy từ source

Tất cả lệnh dưới đây chạy trong **PowerShell tại thư mục gốc dự án**, nơi có `package.json`. Dùng `npm.cmd` để tránh trường hợp PowerShell chặn `npm.ps1`.

### Chuẩn bị trên máy mới

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\backend
npm.cmd ci
```

Nếu máy đã có `.venv` và dependency phù hợp, chuyển sang bước cấu hình/chạy; không cần tạo lại môi trường sau mỗi lần mở app.

### Khởi động

```powershell
npm.cmd run dev
```

Mở **http://127.0.0.1:1420/**. Lệnh khởi chạy backend local và Vite; proxy giữ token kỹ thuật của backend ở phía server. Giữ terminal mở, dùng `Ctrl+C` để dừng. Sau khi sửa backend hoặc cấu hình dịch vụ, khởi động lại lệnh này để nạp thay đổi.

| Lệnh | Mục đích |
|---|---|
| `npm.cmd run dev` | Giao diện và backend để phát triển |
| `npm.cmd start` | Build giao diện rồi chạy cùng backend ở chế độ preview |
| `npm.cmd run dev:ui` | Chỉ chạy giao diện; cần backend được kết nối riêng để xử lý hồ sơ |
| `npm.cmd run build` | Kiểm tra TypeScript và build frontend |
| `npm.cmd run tauri dev` | Chạy cửa sổ desktop từ source |
| `npm.cmd run tauri build` | Build backend, frontend và bộ cài desktop theo cấu hình Tauri |

Khi database chưa có tài khoản, giao diện cung cấp bước khởi tạo quản trị viên. Tài khoản giảng viên/sinh viên do quản trị viên cấp; tài khoản được cấp có thể phải đổi mật khẩu ở lần đăng nhập đầu.

## Cấu hình dịch vụ

Thực hiện cấu hình trên máy chạy backend, dưới đúng tài khoản Windows sẽ vận hành app. Dừng phiên dev đang chạy trước khi thay cấu hình và khởi động lại sau khi lưu. Các lệnh tương tác nhận thông tin trên máy; không đưa mật khẩu/key vào README, Git hoặc nội dung chat.

| Dịch vụ | Dữ liệu phụ trách | Cách cấu hình |
|---|---|---|
| MongoDB | Tài khoản, phiên đăng nhập, lớp, thành viên, bài tập và metadata dự án | `--configure-database` |
| Supabase | Hồ sơ kiểm tra, điểm và phản hồi Revit | Migration SQL + `--configure-supabase` |
| Cloudflare R2 | Bản sao tệp để đồng bộ/phục hồi | `--configure-r2` |
| Qwen | Sinh nhận xét từ dữ kiện và tri thức truy xuất | `--configure-ai` |
| Gmail | Mã xác nhận/khôi phục tài khoản | Quản trị viên → Cấu hình dịch vụ → Gmail |

### MongoDB

```powershell
.\.venv\Scripts\python.exe -m app --configure-database
```

Nhập URI và tên database trong terminal. Nếu chưa cấu hình riêng, backend dùng MongoDB local tại `127.0.0.1:27017`. Với Atlas, cần kiểm tra cả thông tin đăng nhập database và chính sách Network Access của project. Giữ TLS và xác thực theo cấu hình kết nối.

### Supabase cho Revit 65

Trên project được phép sử dụng, áp dụng các migration theo thứ tự tên tệp:

1. [Tạo schema Revit 65](backend/migrations/20261121_bim_insight_revit65.sql).
2. [Lưu trữ runtime](backend/migrations/20261122_revit65_runtime.sql).
3. [Metadata phản hồi/adapter](backend/migrations/20261123211420_revit65_feedback_adapter.sql).
4. [Điều chỉnh điểm có căn cứ](backend/migrations/20261124133333_revit65_automatic_overrides.sql).
5. [Dạng dữ liệu mục rà soát chưa có điểm](backend/migrations/20261124134645_revit65_pending_manual_shape.sql).

Sau đó mở cửa sổ cấu hình:

```powershell
.\.venv\Scripts\python.exe -m app --configure-supabase
```

Nhập Project URL và Secret API key trong cửa sổ trên máy. Cấu hình phát triển được lưu bằng Windows DPAPI. Backend cũng hỗ trợ `BIM_SUPABASE_URL` và `BIM_SUPABASE_SECRET_KEY` qua môi trường tiến trình; các biến này chỉ dành cho backend tin cậy.

**Đăng nhập thành công qua MongoDB chưa xác nhận Supabase Revit đã sẵn sàng.** Xem trạng thái dịch vụ trong Revit 65 và thử nhập/lưu/mở lại hồ sơ sau khi cấu hình. Với bản EXE đóng gói, sử dụng [gateway](#app-windows-và-gateway) để giữ khóa đặc quyền ở backend.

### R2, Qwen và Gmail

```powershell
.\.venv\Scripts\python.exe -m app --configure-r2
.\.venv\Scripts\python.exe -m app --configure-ai
```

R2 dùng bucket private và thông tin truy cập do người vận hành nhập trên máy. Trạng thái “đã cấu hình” cần được kiểm thêm bằng một lần đồng bộ/phục hồi tệp.

Lệnh cấu hình AI hỏi đường dẫn Python của môi trường AI và thư mục Qwen3-4B. Dependency AI nằm trong [requirements AI](backend/research/requirements-ai.lock); danh tính model gốc nằm trong [qwen-model.json](backend/app/qwen-model.json). Cấu hình nhận adapter Revit qua hai tham số đi cùng nhau: `--ai-revit-adapter` và `--ai-revit-training-report`. Model, adapter và biên bản train phải khớp kiểm tra provenance của backend.

Gmail cá nhân dùng Mật khẩu ứng dụng nhập trong giao diện cấu hình dành cho quản trị viên. Người dùng cần có địa chỉ email phù hợp trong tài khoản để dùng luồng khôi phục. Cấu hình private phải được thiết lập lại đúng cách khi chuyển máy; không sao chép tệp DPAPI như một key dùng chung.

## Tự kiểm và nộp bài Revit

### Cài Add-in

Đóng Revit trước khi build/cài. Thay đường dẫn Revit trong ví dụ bằng đường dẫn cài đặt trên máy:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin\scripts\Build.ps1 -RevitInstallDir 'D:\dowload\revit\Revit 2027'
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin\scripts\Install.ps1
```

Manifest được cài tại `%APPDATA%\Autodesk\Revit\Addins\2027\BIMInsight.addin`. Hướng dẫn về bộ tiêu chí, minh chứng và gói cài nằm trong [README Add-in](revit-addin/README.md).

### Chuẩn bị và nộp kết quả

1. Giảng viên tạo lớp, thêm tài khoản sinh viên và giao bài Revit kèm yêu cầu/hạn nộp. Chỉ bật **Yêu cầu template nhà hai tầng** khi lớp dùng mẫu đó.
2. Sinh viên vào **Lớp của tôi → Bài thực hành → Kiểm tra mô hình**. App mở Revit 65 và giữ thông tin lớp, bài tập, hạn nộp.
3. Mở RVT trong Revit 2027, chọn **BIM Insight → Tự kiểm 65 tiêu chí**. Nếu có thay đổi chưa lưu, xác nhận **Lưu vào tệp hiện tại và tiếp tục** khi muốn lưu. JSON gắn với chính RVT đang mở; lệnh tự kiểm không bắt buộc chuyển sang bản sao.
4. Trong app, chọn **Nhập JSON Add-in**, đính kèm JSON vừa xuất và đúng RVT đó; có thể thêm PDF. Nếu RVT thay đổi sau khi xuất JSON, tự kiểm/xuất lại để nguồn khớp.
5. Xem điểm, trạng thái và minh chứng. Chọn **Dùng kết quả này để nộp bài**, rồi **Xác nhận nộp Revit**. Lượt có JSON nhưng chưa đối chiếu RVT chưa đủ điều kiện nộp.
6. Xem lịch sử tại **Bài nộp của tôi**; xem phản hồi được công bố tại **Điểm và phản hồi**. Giảng viên mở bài đã nộp để đánh giá và công bố cho sinh viên.

Nếu dùng **Đọc RVT trực tiếp**, chọn RVT tại app để máy xử lý gọi Revit và tạo kết quả. Cần đóng phiên Revit đang mở trên máy xử lý trước khi chạy chế độ này. Luồng JSON Add-in dùng được khi bạn đang thao tác trong Revit.

Giới hạn upload Revit hiện tại: RVT tối đa **512 MiB**, tối đa **12 PDF**, mỗi PDF **100 MiB**; JSON Add-in tối đa **16 MiB**. Trạng thái thiếu căn cứ và lỗi tiêu chí vẫn cần được xem, không được đổi thành điểm đạt để nộp.

Bài tập lớp cũ đã được nối vào danh sách Revit theo đúng ID và quyền người nhận. Hồ sơ/điểm IFC trước đây được giữ ở mục lịch sử riêng. Nộp Revit dùng lượt tự kiểm RVT, không yêu cầu tạo một dự án IFC hoặc có DXF.

### Hiểu điểm và minh chứng

- Mục tự động: backend tính lại điểm từ dữ kiện theo đúng rubric.
- Mục rà soát: nhận xét/điểm theo ủy quyền cần có căn cứ và giữ rõ nguồn nhãn. Nhận xét AI không được tính như một người chấm chuyên môn độc lập.
- Thiếu dữ kiện: giữ `null`, kèm lý do; không tự chuyển thành 0 hoặc toàn bộ điểm.
- Tổng `/100`: chỉ xuất hiện khi cả 65 mục có điểm thành phần hợp lệ. Điểm trên phần đã đánh giá không tự quy đổi thành điểm toàn bài.
- SHA-256 giúp đối chiếu tệp nguồn. Nó không tự xác nhận thiết kế đúng chuyên môn.

## Qwen và dữ liệu huấn luyện

Qwen giải thích kết quả, nêu điểm cần sửa và đề xuất bước kiểm tra từ minh chứng được cung cấp. RAG bổ sung hướng dẫn tham khảo; dữ liệu mô hình vẫn phải có căn cứ riêng. Qwen không tự sửa RVT hoặc thay số đo/điểm máy của lượt kiểm.

Khi chọn 1–8 tiêu chí trong bảng, app hiện ngay **nhận xét theo luật**: số đo, ngưỡng, cách sửa và ID minh chứng lấy từ bộ hướng dẫn đã ký. Phần này không dùng AI, không cần GPU, không lưu vào Supabase và không đổi điểm. API: `POST /api/revit/reviews/{id}/rule-feedback` và `POST /api/revit/submissions/{id}/rule-feedback` với `{"criterion_ids": [...]}`. Nút **Phân tích bằng Qwen** vẫn dùng khi cần diễn đạt bằng AI.

| Phạm vi phản hồi Revit | Cách chọn model |
|---|---|
| Nhận xét theo luật (hiện ngay khi chọn tiêu chí) | Không dùng model; chỉ dùng luật và bộ hướng dẫn |
| 1 đến 8 tiêu chí (mặc định) | Qwen gốc + ngữ cảnh truy xuất |
| Chọn "Adapter thử nghiệm" với đúng 1 tiêu chí | Adapter Revit đã cấu hình và qua kiểm tra provenance. Nếu chưa cấu hình adapter hoặc chọn nhiều tiêu chí, API trả `revit_adapter_unavailable`; giao diện tự gửi Qwen gốc khi chọn nhiều tiêu chí |
| Phân tích tổng thể 65 mục | Qwen gốc; thống kê tổng thể do backend tổng hợp từ kết quả đã lưu |

### Đợt train thử và đối chứng với luật

Đợt train thử dùng **500 mẫu train và 117 mẫu validation**. Mỗi mẫu là nhận xét cho một tiêu chí; các mẫu đến từ **18 công trình** (10 công trình ở tập train) ([biên bản train](data/artifacts/revit65-train500-20261214.json)). Đây là LoRA rank 4 trên hai lớp cuối của Qwen3-4B NF4, tổng cộng 81.920 tham số. **Nhãn do AI sinh theo ủy quyền dựa trên luật, không phải điểm của giảng viên.**

[Đối chứng với luật](data/artifacts/revit65-rule-baseline-20261225.json) cho thấy:

| Trên 12 mẫu test của đợt train | Khớp nhãn | Thời gian/mẫu |
|---|---|---|
| Qwen gốc | 10/12 | ~26 giây |
| Adapter 500 mẫu | 12/12 | ~23 giây |
| Luật "chọn gợi ý đầu" | 12/12 | gần như tức thì |

- Luật cũng khớp **117/117** mẫu validation và **126/126** mẫu test.
- Nhãn trong tập train **không nhất quán**. Với tiêu chí "chưa đạt", mẫu công trình gốc chọn gợi ý thứ nhất, còn mẫu lỗi cài sẵn (`controlled_fault`) chọn gợi ý thứ hai. Validation/test không có trường hợp thứ hai, nên kết quả 12/12 chưa chứng minh adapter học đúng.
- Vì vậy app hiện nhận xét theo luật trước. Muốn adapter có giá trị thật thì cần nhãn của giảng viên (xem phiếu chấm bên dưới).

Tỷ lệ JSON hợp lệ, mức khớp luật và độ chính xác chuyên môn là các phép đo khác nhau. Chưa có đánh giá chuyên môn độc lập nào để công bố độ chính xác chấm thiết kế. Phạm vi nhãn, cách chia tập và đối chứng giữ theo [kế hoạch và hồ sơ nghiên cứu](docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md). Adapter, dataset và biên bản là dữ liệu private; bản clone source không có sẵn.

### Train lại adapter và chạy đối chứng

Cần môi trường `.venv-ai` ([requirements AI](backend/research/requirements-ai.txt), cài torch cu128 trước), GPU CUDA còn trống ít nhất 3 GiB và model Qwen3-4B đúng hash. Chạy từ thư mục gốc, đặt đường dẫn output mới (script không ghi đè):

```powershell
# Train: kiểm dataset, train LoRA, chọn checkpoint theo validation, sau đó mới mở test.
.\.venv-ai\Scripts\python.exe -m backend.research.revit65_train `
  --config backend\research\configs\revit65-corpus.json `
  --dataset data\datasets\revit65_train_release_2026-12-14 `
  --output data\artifacts\revit65-train-<ngay>.json `
  --adapter-dir data\adapters\revit65-feedback-<ngay>
# Thêm --validate-only để chỉ kiểm dataset; --resume-from <checkpoints>\latest.json để chạy tiếp.

# Đối chứng với luật (không cần GPU):
.\.venv\Scripts\python.exe -m backend.research.revit65_rule_baseline `
  --dataset data\datasets\revit65_train_release_2026-12-14 `
  --training-report data\artifacts\revit65-train-<ngay>.json `
  --output data\artifacts\revit65-rule-baseline-<ngay>.json
```

Adapter mới chỉ được app nhận sau khi cấu hình bằng `--ai-revit-adapter` và `--ai-revit-training-report`, và phải khớp chính sách phát hành ở [revit65-release.json](backend/app/revit65-release.json). Kể cả khi đã cấu hình, adapter chỉ chạy khi người dùng chọn "Adapter thử nghiệm"; giá trị `auto` từ client cũ được xử lý như Qwen gốc. Chỉ nên train lại khi đã có nhãn mới, nhất quán, và adapter thắng được luật.

### Phiếu chấm cho giảng viên

Bộ chấm hiện hành nằm trong [revit65_domain_adapter_audit_2026-12-23](data/exports/revit65_domain_adapter_audit_2026-12-23/expert-kit/HUONG_DAN.md). Cần **hai người chấm khác nhau**, mỗi người làm hai bài:

| Bài | Số dòng | Cách chấm |
|---|---|---|
| Chấm điểm | 20 công trình TEST × 65 tiêu chí = 1.300 | Mở RVT, chọn điểm theo mức rubric (mục tự động 0 hoặc tối đa; mục rà soát 0/50%/100%), hoặc đánh dấu "Không đủ căn cứ" |
| Chấm phản hồi A/B | 29 cặp = 58 phản hồi | Đọc `DOC_PHAN_HOI.html`, chấm 5 tiêu chí 0/1/2: đúng dữ kiện, đúng căn cứ, hướng dẫn cụ thể, giữ đúng chỗ chưa chắc, tiếng Việt rõ |

Phiếu Excel cho [người chấm 1](data/exports/revit65_rating_sheets_2026-12-26/Phieu_cham_nguoi_1.xlsx) và [người chấm 2](data/exports/revit65_rating_sheets_2026-12-26/Phieu_cham_nguoi_2.xlsx) gộp cả hai bài, không hiện điểm máy, và chỉ có ô màu vàng là cần điền. Gửi cho mỗi người: phiếu Excel của họ, thư mục `rater-1` hoặc `rater-2` tương ứng (có `DOC_PHAN_HOI.html`), và 20 RVT trong `HO_SO_NGUON.json` (khoảng 737 MiB, cần Revit 2027). **Không gửi thư mục `admin`**, vì trong đó có khóa A/B và điểm máy.

Sau khi nhận phiếu đã điền, chuyển về CSV rồi chạy đánh giá:

```powershell
$kit = 'data\exports\revit65_domain_adapter_audit_2026-12-23\expert-kit\rater-1'
.\.venv\Scripts\python.exe scripts\revit65-rating-sheet.py import `
  --sheet Phieu_cham_nguoi_1_da_dien.xlsx --template "$kit\grades.csv" --output grades-rater-1.csv `
  --feedback-template "$kit\feedback.csv" --feedback-output feedback-rater-1.csv `
  --verification-record "$kit\verification-record.json"
# Lặp lại cho rater-2. Sao chép thư mục bộ chấm vào trong workspace, thay expert-kit\rater-N\grades.csv,
# feedback.csv bằng hai CSV vừa tạo, đặt verification-record.json vào cùng thư mục, rồi chạy:
.\.venv\Scripts\python.exe scripts\revit65-evaluate-independent.py --bundle <bản sao bộ chấm> --output data\exports\revit65_independent_results_01
```

Lệnh `import` dừng lại nếu có điểm ngoài mức rubric, cho điểm mà không ghi căn cứ, hoặc một phản hồi chấm thiếu ô. `verification-record.json` được lập từ mẫu `verification-record.TEMPLATE.json`. Người xác minh thật ký (ví dụ giảng viên hướng dẫn hoặc trưởng bộ môn) điền `rater_id`, `verified_by`, `source_bundle_hash` trong `THONG_TIN_XAC_MINH.json`, đặt `status` là `actual_external_review_verified`, và chỉ bật các cờ độc lập khi đúng thực tế. Một người không được tính là hai người chấm.

### Kiểm tra luật bằng lỗi cài sẵn

Phép thử này không cần người chấm. Mỗi công trình trong 10 công trình train có hai trạng thái RVT thật: bài luyện bản vẽ, và bản sửa từ bài luyện có thêm lỗi cố ý. Các lỗi cố ý gồm:
- xóa bớt view;
- đổi tỷ lệ view thành 1:75;
- bỏ khung tên của một tờ, đặt trùng tên hai tờ;
- thêm 2 Room chưa đặt có cùng số hiệu;
- thêm 1 Level trùng cao độ;
- xóa 1 trục.

Đáp án được suy ra từ danh sách thao tác trong code tạo lỗi (`TrainingAugmentation.cs`), không dựa vào kết quả của luật. Script so sánh kết quả của luật với đáp án đó. Script cũng kiểm 34 tiêu chí không bị đụng tới: các tiêu chí này phải giữ nguyên trạng thái và số đo.

```powershell
.\.venv\Scripts\python.exe -m backend.research.revit65_fault_oracle --output data\artifacts\revit65-fault-oracle-<ngay>.json
```

[Kết quả ngày 26/12/2026](data/artifacts/revit65-fault-oracle-20261226.json):

| Phép kiểm | Kết quả |
|---|---|
| Lỗi cố ý được luật báo "chưa đạt" | **139/139**; riêng các lỗi mới phát sinh (trước đó còn đạt) là 132/132 |
| Số đo khớp giá trị mong đợi | 160/160 lần kiểm trên 16 tiêu chí |
| Tiêu chí không bị đụng tới vẫn giữ nguyên | 340/340; **0 báo động giả** |

Đáp án được sửa hai lần sau lượt chạy đầu. Cả hai lần đều dựa trên code tạo lỗi hoặc bảng dữ liệu thô, không dựa vào kết quả của luật:
- **M18:** khi thêm Room, một bài trước đó chưa có Room nào sẽ chuyển từ "chưa đủ dữ kiện" sang đánh giá được.
- **M28 ở TRAIN-07:** Level mới thực tế lệch Level gần nhất khoảng 50 mm, vì code tạo lỗi dùng `Level.Elevation` chứ không dùng cao độ dự án. Lỗi trùng cao độ không hình thành, nên luật báo "đạt" là đúng. Trường hợp này được ghi riêng và không tính vào 139 lỗi.

Giới hạn của phép thử:
- chỉ có 10 công trình, cùng một bộ lỗi tổng hợp;
- chỉ kiểm 16/52 tiêu chí tự động có thay đổi mong đợi, không kiểm 13 tiêu chí rà soát thủ công;
- đây không phải độ chính xác trên bài nộp thật của sinh viên.

### Nhãn phản hồi do người viết

[revit65_human_labels.py](backend/research/revit65_human_labels.py) xuất một lô mẫu dạng CSV để điền trong Excel. Người viết điền 3 cột in hoa: `TOM_TAT`, `NHAN_XET`, `GOI_Y`. Các cột khác là dữ kiện máy: số đo, ngưỡng, yêu cầu, minh chứng native.

```powershell
$ds = 'data\datasets\revit65_train_release_2026-12-14'
.\.venv\Scripts\python.exe -m backend.research.revit65_human_labels export --dataset $ds --batch-index 0 --output data\datasets\revit65_human_labels\train-000.json
# Điền train-000.csv rồi ghép nhãn (ghi rõ người viết) và kiểm tra:
.\.venv\Scripts\python.exe -m backend.research.revit65_human_labels assemble --batch data\datasets\revit65_human_labels\train-000.json `
  --sheet data\datasets\revit65_human_labels\train-000.csv --output data\datasets\revit65_human_labels\labels.jsonl --author-id GV-01 --role lecturer
.\.venv\Scripts\python.exe -m backend.research.revit65_human_labels check --dataset $ds --batch data\datasets\revit65_human_labels\train-000.json --labels data\datasets\revit65_human_labels\labels.jsonl
```

Mỗi nhãn ghi người viết và vai trò (`lecturer`, `bim_reviewer` hoặc `student_author`). Cờ `expert_accepted` luôn là `false`. Lệnh `check` loại nhãn có:
- số không có trong dữ kiện;
- mục tự động thiếu số đo hoặc ngưỡng;
- câu tự cho điểm hoặc khẳng định đạt quy chuẩn;
- ID minh chứng hoặc câu giới hạn sai.

Script train hiện mới đọc định dạng prompt cũ (chỉ chép câu có sẵn). Muốn train bằng nhãn này thì còn phải nối định dạng mới vào script train.

## App Windows và gateway

```powershell
npm.cmd run tauri build
```

Tauri gọi `build:desktop` để build frontend và backend trước khi tạo bundle. Đầu ra Windows nằm trong `src-tauri/target/release/bundle/`; backend đóng gói ở `src-tauri/binaries/bim_backend/`. Cần build/cài lại để bản EXE nhận thay đổi source; chạy `npm run build` chỉ cập nhật frontend.

Backend **đóng gói** chủ động không nạp Secret key Supabase cục bộ. Với Revit 65, máy vận hành source đã cấu hình private có thể dùng gateway để mở EXE hỗ trợ handoff:

```powershell
npm.cmd run gateway -- --check
npm.cmd run gateway -- --app 'D:\dowload\BIM_Insight\src-tauri\target\release\bim_insight.exe'
```

Thay đường dẫn ở lệnh thứ hai bằng đường dẫn tuyệt đối đến EXE thực tế. Gateway khởi chạy backend source, truyền kết nối loopback/token tạm cho client và giữ khóa Supabase ở backend. Giữ terminal gateway mở trong lúc sử dụng. `--check` kiểm tra mức sẵn sàng của gateway, không thay kiểm thử lưu Revit/Supabase, đọc RVT hoặc chạy Qwen thật.

Gateway này phục vụ máy vận hành có source và môi trường Python; chưa phải một hệ thống xử lý Revit hosted hoàn chỉnh cho mọi máy người dùng. Bộ cài trên Windows sạch và luồng cloud thực tế vẫn cần nghiệm thu riêng.

## Bản demo web trên Render

Nhánh `deploy/render-demo` có cấu hình chạy bản web trên Render Free:

| Tệp | Dịch vụ |
|---|---|
| [render.yaml](render.yaml) + [Dockerfile](Dockerfile) | API FastAPI kèm frontend đã build (`python -m app.web`), health check `/api/health` |
| [render-static.yaml](render-static.yaml) | Chỉ frontend tĩnh, gọi API qua `VITE_API_BASE_URL` |

Biến môi trường bắt buộc cho API là `BIM_MONGODB_URI` (MongoDB Atlas), `BIM_ADMIN_USERNAME` và `BIM_ADMIN_PASSWORD` (ít nhất 12 ký tự). `BIM_SETTINGS_KEY` được Render tự sinh. Nếu frontend tĩnh nằm ở domain khác, đặt thêm `BIM_FRONTEND_ORIGIN` bằng URL HTTPS của frontend. Kiểm tra `VITE_API_BASE_URL` trong `render-static.yaml` trỏ đúng URL thật của dịch vụ API.

Giới hạn của bản demo:
- Không có Revit native, Qwen/GPU hay ODA.
- Revit 65 cần cấu hình thêm `BIM_SUPABASE_URL` và `BIM_SUPABASE_SECRET_KEY`.
- Upload giới hạn 20 MB (`BIM_UPLOAD_LIMIT_MB`). Tệp nằm ở `/tmp` và mất khi dịch vụ khởi động lại.
- Gói Free tự ngủ khi không dùng, lần mở đầu có thể mất khoảng một phút.

Bản demo dùng để xem giao diện, tài khoản/lớp và kết quả theo luật; không thay cho bản desktop hay máy xử lý.

## Không gian IFC và CAD

Mở **Không gian cá nhân → Kiểm tra hồ sơ** để làm việc theo dự án. Mô-đun hỗ trợ nhập IFC, DWG/DXF, PDF, xem mô hình 3D, căn khớp bản vẽ và kiểm tra giao/khoảng hở giữa các IFC được chọn.

- DWG cần ODA File Converter; backend chuyển trên bản sao sang DXF và giữ nguồn.
- Va chạm dùng hình học từ IFC; DXF phục vụ đối chiếu/định vị khi có liên kết phù hợp.
- Kết quả ghi phạm vi, nguồn, thông số và phần thiếu hình học. Trạng thái `partial` không phải kết luận đã kiểm tra đầy đủ.
- Chạy 3D cần xác nhận các nguồn cùng công trình/hệ tọa độ. Bộ mẫu tổng hợp và kết quả test chỉ có ý nghĩa trong phạm vi kiểm thử được ghi nhận.

IFC/CAD là mô-đun bổ sung; chấm Revit 65 và nộp bài RVT theo luồng riêng ở trên.

## Kiểm thử và phạm vi kết luận

### Kiểm thử giao diện

Các lệnh sau cài/chọn Chromium cho hai bộ kiểm thử Revit và chạy trên server test riêng:

```powershell
npx.cmd playwright install chromium
$env:PLAYWRIGHT_CHROMIUM_EXECUTABLE = (node -e "process.stdout.write(require('playwright').chromium.executablePath())")
npm.cmd run test:revit-classroom
npm.cmd run test:revit65
```

Hai bộ này dùng API fixture để kiểm tra thao tác, trạng thái lỗi và phân quyền hiển thị; không chạy Revit, GPU hoặc ghi Supabase production. Đường dẫn Chromium được chỉ rõ vì một số script có đường dẫn fallback gắn với môi trường phát triển.

### Kiểm thử backend và Add-in

```powershell
# Cần MongoDB test tại 127.0.0.1:27017.
Push-Location backend
try {
    ..\.venv\Scripts\python.exe -m pytest tests/test_revit_classroom_bridge.py tests/test_revit_routes.py tests/test_classes.py tests/test_practice.py -q
    # Nhận xét theo luật, đối chứng luật, phiếu chấm Excel, kiểm luật bằng lỗi cài sẵn, nhãn do người viết:
    ..\.venv\Scripts\python.exe -m pytest tests/test_revit_guidance.py tests/test_revit65_rule_baseline.py tests/test_revit65_rating_sheet.py tests/test_revit65_fault_oracle.py tests/test_revit65_human_labels.py -q
} finally {
    Pop-Location
}

dotnet run --project revit-addin/BimInsight.Revit.Core.Tests -c Release
dotnet run --project revit-addin/BimInsight.Revit.Source.Tests -c Release
```

Nhóm backend nêu trên tạo database test riêng và dùng cloud fixture cho Supabase. Core/source tests của Add-in kiểm tra logic và biên API; cần RVT thật để đánh giá native và chuyên môn.

| Minh chứng đã lưu | Kết quả và giới hạn |
|---|---|
| [Luồng nộp Revit, 24/12/2026](.local/revit-class-flow-20261224/verification.json) | 49 kiểm thử backend, 7 nhóm UI luồng lớp/nộp bài và 14 nhóm hồi quy Revit đạt; chưa xác nhận Supabase production hoặc RVT native trong lượt này |
| [Dọn workspace, 25/12/2026](.local/source-cleanup-20261225/verification.json) | Dọn build/cache/test tạm; bản đối chiếu trước–sau của lượt dọn được lưu riêng |
| [Đối chứng adapter với luật, 25/12/2026](data/artifacts/revit65-rule-baseline-20261225.json) | Luật khớp nhãn bằng adapter (12/12) và khớp toàn bộ val/test; nhãn train mâu thuẫn ở tiêu chí "chưa đạt". Chưa có đánh giá chuyên môn độc lập |
| [Kiểm luật bằng lỗi cài sẵn, 26/12/2026](data/artifacts/revit65-fault-oracle-20261226.json) | 139/139 lỗi cố ý được báo, 160/160 số đo khớp, 0 báo động giả trên 340 lần kiểm; 10 công trình train, lỗi tổng hợp, không phải bài nộp thật |

Các liên kết `.local/` và `data/exports/`, `data/artifacts/` trỏ tới hồ sơ trên workspace nghiên cứu. Chúng có thể không có trong một bản clone sạch và không phải điều kiện để đọc mã nguồn. Không dùng số kiểm thử đã đạt để suy ra toàn bộ app hoặc mọi mô hình đã được nghiệm thu.

## Thư mục, sao lưu và dọn dung lượng

```text
backend/app/       API, tài khoản/lớp, Revit, IFC/CAD và AI
backend/migrations/  SQL Supabase cho Revit 65
backend/research/  Chuẩn bị dữ liệu, train và đánh giá
backend/tests/     Kiểm thử backend
frontend/src/      Giao diện và điều hướng theo vai trò
frontend/tests/    Kiểm thử giao diện
revit-addin/       Add-in Revit 2027, rubric và template
src-tauri/         App Windows và bundle backend
scripts/           Dev, build, gateway và các bộ chạy
docs/              Kế hoạch, đặc tả và tài liệu lưu trữ
data/inputs/       Hồ sơ nguồn
data/inspections/  Cấu hình và tệp làm việc của backend source
data/models/       Trọng số/adapter local
data/datasets/     Dữ liệu nghiên cứu và chia tập
data/artifacts/    Biên bản, checksum và kết quả kiểm chứng
data/exports/      Báo cáo, minh chứng và tài liệu xuất
.local/            Công cụ theo đợt, bản làm việc và chứng cứ cục bộ
```

Vị trí dữ liệu của bản desktop mặc định là `%LOCALAPPDATA%\com.noodt.bim-insight\inspections`; backend source mặc định dùng `data/inspections`. Có thể đổi thư mục bằng `BIM_DATA_DIR`. Tài khoản/lớp và điểm Revit nằm ở các database tương ứng, nên sao lưu tệp local đơn lẻ chưa đủ để khôi phục toàn bộ hệ thống.

`.local/` có thể chứa RVT và minh chứng còn được hồ sơ nghiên cứu tham chiếu. Chỉ dọn các mục đã xác định là cache/tệp tái tạo được. Xem trước rồi áp dụng danh sách dọn build an toàn:

```powershell
npm.cmd run clean
npm.cmd run clean:apply
```

Script giữ bản cài/runtime, môi trường dependency, hồ sơ gốc, model/adapter, dataset và báo cáo. Cache bị xóa sẽ được tạo lại khi cần. Không đưa `.venv`, `.venv-ai`, `node_modules`, trọng số, dữ liệu private hoặc cấu hình bí mật vào Git; xem [.gitignore](.gitignore).

## Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra và xử lý |
|---|---|
| `Port 1420 is already in use` | Mở phiên app đang chạy hoặc dừng đúng terminal dev cũ bằng `Ctrl+C` trước khi chạy lại |
| PowerShell chặn `npm.ps1` | Dùng `npm.cmd` như các lệnh trong tài liệu |
| `No module named app` | Kiểm tra đã cài editable `-e .\backend` vào đúng `.venv` và đang chạy từ root |
| Đăng nhập báo MongoDB/503 | Kiểm tra dịch vụ local hoặc Atlas, URI/quyền, mạng và cấu hình của đúng tài khoản Windows |
| “Chưa cấu hình dịch vụ Revit” | Kiểm tra Supabase của backend đang được gọi; với EXE, kiểm tra gateway. Nút tải lại không tự tạo cấu hình |
| RVT không khớp SHA-256 | Chọn đúng RVT đã xuất JSON; nếu đã sửa/lưu lại RVT, tự kiểm và xuất JSON mới |
| Nộp bài chưa chọn được kết quả | Kiểm tra RVT đã khớp, đúng rubric và yêu cầu template của bài; dùng nút Kiểm tra mô hình ngay trong bài tập |
| Đọc RVT trực tiếp báo bận/thiếu RAM | Xem trạng thái native, đóng phiên Revit trên máy xử lý hoặc bổ sung tài nguyên; có thể nhập JSON từ Add-in |
| Chưa có tổng `/100` | Mở các mục thiếu căn cứ; không quy đổi điểm phần đã chấm thành điểm toàn bài |
| Qwen chưa sẵn sàng hoặc trả lỗi định dạng | Kiểm tra runtime, model/adapter/provenance và bộ nhớ; phản hồi lỗi chưa được coi là kết quả hợp lệ |

## Tài liệu liên quan

- [Kế hoạch, tiến độ và đặc tả nghiên cứu](docs/KE_HOACH_TRIEN_KHAI_12_TUAN.md).
- [Dàn ý báo cáo luận văn theo phạm vi 27/12/2026](docs/DAN_Y_BAO_CAO_LUAN_VAN.md).
- [Hướng dẫn Add-in Revit 2027](revit-addin/README.md).
- [Bộ 65 tiêu chí chuẩn](revit-addin/rubric/bim-insight-arch-65-v1.json) và [template nhà hai tầng](revit-addin/template/bim-insight-two-story-v1.json).
- [Báo cáo đồ án Word](data/exports/bao_cao_do_an_2026-12-24/BIM_Insight_Bao_cao_do_an_tong_hop.docx) · [PDF](data/exports/bao_cao_do_an_2026-12-24/BIM_Insight_Bao_cao_do_an_tong_hop.pdf) — hồ sơ local đã xuất.
- [README lịch sử trước lần biên tập 25/12/2026](docs/archive/README_before_2026-12-25.md) — tra cứu các mốc cũ, không dùng thay hướng dẫn hiện hành.
