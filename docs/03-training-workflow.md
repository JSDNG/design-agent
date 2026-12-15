# Quy trình training (đề xuất, chưa duyệt)

Giai đoạn hiện tại: dạy và chấm thử agent, **chạy tay trên máy**. Không có trigger, bảng `design_color_checks`, giao diện hay đường ghi vào InkMotion (những phần đó thuộc [kiến trúc hệ thống](01-architecture.md), làm sau).

"Training" ở đây là **tìm luật, đo thử, sửa luật** theo Bước 3–6 của [yêu cầu gốc](requirements/quy-trinh-agent-phan-loai-design.md). Không fine-tune model.

## Luồng một lượt chạy

```mermaid
flowchart TD
  A[Nhập tay: file design, loại áo, màu áo] --> B[Kiểm tra đầu vào, tra mã hex]
  B --> C[Bước A, Python: palette, ΔE, vùng chìm, nền đặc]
  C -->|Ca rõ| D[Code quyết định]
  C -->|Ca khó| E[Bước B, GPT qua OpenAI API xem ảnh]
  D --> F[Kiểm tra kết quả, lưu ra file trên máy]
  E --> F
  F --> G[Chấm: người hoặc phiên chấm mù]
  G -->|Sai| H[Sửa luật hoặc ngưỡng]
  H --> C
```

Ngưỡng chia ca rõ và ca khó đang dùng bản nháp ([luật v0](../training/rules/luat-v0.md), chưa duyệt). Ca khó chưa có mockup thì để trạng thái chờ, không gán Không hợp. Chạy lại theo bộ trace tối đa 3 vòng.

### Quyền trong giai đoạn này
| Phạm vi | Quyền ghi |
|---|---|
| File kết quả trên máy | Cho phép |
| Database (kể cả `design_color_checks`), design, listing, tài chính | Không |

## Sơ đồ các chặng

```mermaid
flowchart TD
  A[T0: Ca lịch sử có nhãn] --> B[T1: Tách dữ liệu theo design]
  B -->|Tập tìm luật| C[T2: Đo từng ca bằng code]
  C --> D[T3: Truy ngược ra luật và ngưỡng]
  B -->|Bộ trace cố định| E[T4: Chạy luật, ca lưng chừng gửi GPT xem mockup]
  D --> E
  E --> F[T5: Phiên chấm mù cho điểm]
  F -->|Chưa đạt, tối đa 3 vòng| G[Gom lỗi theo nhóm, sửa luật hoặc code]
  G --> E
  F -->|Đạt| H[T6: Designer chấm khoảng 50 ca lưng chừng]
  H -->|Khác máy| G
  H -->|Đạt| I[T7: Đóng gói skill, Tan xem]
```

## Từng chặng

| Chặng | Đầu vào | Việc | Đầu ra | Ai |
|---|---|---|---|---|
| T0 | CSV đơn, [bảng màu chuẩn](data/nguon-du-lieu.md#bảng-màu-chuẩn) theo kiểu áo | Gom ca Hợp và Không hợp | `data/processed/historical_samples.jsonl` | Quỳnh |
| T1 | Ca lịch sử | Chia theo design, một design chỉ nằm ở một tập | Tập tìm luật; bộ trace 100 cặp (50 Hợp, 30 Không hợp, 20 lưng chừng) ở `data/evaluation/` | Quỳnh |
| T2 | Tập tìm luật | Đo ΔE, % diện tích chìm, nền đặc | Bảng số đo ở `training/backtracking/` | Opus viết tool |
| T3 | Số đo và nhãn | Tìm ngưỡng tách hai nhóm | Luật tiếng Việt có phiên bản ở `training/rules/`, kèm tỷ lệ khớp | Fable |
| T4 | Bộ trace, luật | Chạy tool; payload không chứa nhãn đáp án | Kết quả từng ca ở `evaluation/trace_v1/` | GPT qua OpenAI API |
| T5 | File in, mockup, kết quả, nhãn | Chấm 6 trục; phiên riêng, không đọc code và hội thoại build | Một dòng trace mỗi vòng và danh sách ca sai | Fable (phiên khác) |
| T6 | Ca lưng chừng | Designer chấm; sửa theo nhóm lỗi rồi chạy lại T4–T5 | `evaluation/trace_v2/`, phân tích ở `training/error_analysis/` | Designer |
| T7 | Luật, ngưỡng, ca khó | Đóng gói | File skill | Quỳnh, Tan xem |

## Điều kiện đạt
- T3: luật tách được Hợp và Không hợp trên dữ liệu lịch sử.
- T5: điểm trung bình ≥ 9/10 và bảo mật ≥ 8/10, tối đa 3 vòng.
- T6: Designer đồng ý ≥ X% (đề xuất 85%, chưa chốt); chạy lại bộ trace v1 vẫn đạt.

## Nhập tay để thử
Một lượt thử là một design với một kiểu áo và một hoặc nhiều màu. Agent nhận mọi kiểu áo × màu trong [bảng màu chuẩn](data/nguon-du-lieu.md#bảng-màu-chuẩn); kiểu áo ghi bằng mã (vd. `G18500`). Chạy từ gốc repo:

```bash
.venv/bin/python -m tools.measure_design --case r00012   # một dòng của ca_hop.csv, tải ảnh lúc này
.venv/bin/python -m tools.measure_design --design ao.png --style G18500 --color BLACK --color SAND
.venv/bin/python -m tools.measure_design --url "https://..." --style G18500 --color BLACK --color SAND
```

`--url`: chỉ nhận link `https` từ máy chủ ảnh design của team; file tải về `data/designs/<sha256>.png`, nguồn ghi vào `data/processed/design_sources.csv` (chỉ trên máy). Link không in ra màn hình và không ghi vào kết quả.

### Luồng một lượt thử

```
Nhập: --url hoặc --design, --style, --color (1 hoặc nhiều)
        │
        ▼
[1] Kiểm tra đầu vào
    · link: chỉ https, máy chủ ảnh của team → tải về data/designs/<sha256>.png
    · mã kiểu áo và màu có trong bảng màu chuẩn
    · tra mã hex chuẩn của loại áo × màu; màu chưa có hex → báo lỗi
        │  sai → báo lỗi, dừng
        ▼
[2] CODE đo màu (mỗi màu)
    · % phần in gần màu áo theo mốc ΔE 10 / 20 / 30
    · % mảng gần màu áo "lộ ra" nền áo (không có viền bao)
    · design to hay nhỏ (% phần in trên khung file)
        │
        ▼
[3] Áp luật v4.1, xét từ trên xuống
    1a mảng chìm lộ ra áo ≥ 50%               → Không hợp (code)
    1b design nhỏ và gần như toàn bộ chìm     → Không hợp (code)
    2a gần như không có phần nào gần màu áo   → Hợp (code)
    2b phần gần màu áo đều có viền bao quanh  → Hợp (code)
    còn lại                                   → Ca khó
        │
        ├── có --send ──► [4] GPT xem ảnh ghép (lời dặn p6)
        │                    · trả Hợp / Cân nhắc / Không hợp + lý do
        │                    · chốt chặn: GPT nói Hợp mà số đo ở mức Không hợp → hạ xuống Cân nhắc
        │                    · lỗi hoặc quá thời gian chờ → "Lỗi", không gán Không hợp
        │
        └── không --send → để "Ca khó, chưa gửi GPT"
        ▼
[5] Đầu ra
    · màn hình: nhãn, ai quyết, điểm, lý do, số đo, đường dẫn ảnh ghép
    · data/evaluation/manual/images/<mã>-<màu>.png
    · data/evaluation/manual/runs.jsonl: ghi nối mọi lượt (kèm --verdict, --note, bản lời dặn GPT)
```

Chi tiết luật ở [luật v4.1](../training/rules/luat-v4-1.md), lời dặn GPT ở `agents/color_classifier/vision.py`. Điểm 0–10 là cách tính tạm. Seller chỉ thấy nhãn, điểm, câu lý do; mã lý do và số đo là nội bộ.

Màn hình in nhãn, lý do, số đo và đường dẫn ảnh xem trước. Ca khó để trống; thêm `--send` thì gửi ảnh design trên mockup trơn của màu áo tới OpenAI cho GPT chấm (màu chưa có mockup thì không gửi; danh sách: `python -m tools.missing_mockups`). Thêm được `--side`, `--print-method`, `--tone`, `--verdict`, `--note`. Mỗi lượt thử **ghi nối** vào `data/evaluation/manual/runs.jsonl` (có `run_id`, `run_at`; màu đã gửi GPT có thêm bản lời dặn và thời gian chờ); file `<mã design>-<loại áo>.json` chỉ giữ lượt gần nhất.

### Người nhập
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| File design | Có | PNG nền trong suốt, đúng file đem in: file trên máy (`--design`) hoặc link (`--url`) |
| Kiểu áo | Có | Mã kiểu áo trong bảng màu chuẩn: G5000, G5000B, G5000L, G18000, G18000B, G18500, G18500B, G2200, G2400 |
| Màu áo | Có | Một hoặc nhiều tên màu có trong bảng của kiểu áo đó |
| Mặt in | Không | front (mặc định) / back |
| Kiểu in | Không | DTG / DTF |
| Tone designer khai | Không | light / dark / all |
| Mockup | Không | Ảnh đúng loại áo, màu, mặt in; chỉ cần cho ca lưng chừng |
| Đánh giá của người thử | Không | Hợp / Cân nhắc / Không hợp và lý do ngắn; chỉ để đối chiếu, không đưa vào agent |

### Tool tự điền
Mã hex (từ [bảng màu chuẩn](data/nguon-du-lieu.md#bảng-màu-chuẩn)), mã design và mã lượt thử, checksum file.

## API chạy thử trên máy (09/12/2026)
Cùng luồng với lệnh nhập tay (`agents/color_classifier/workflow.py`), nhận request qua HTTP. Chỉ nghe `127.0.0.1`, xử lý đồng bộ, không đăng nhập, không ghi database: để test, chưa phải tích hợp hệ thống (P10).

```bash
.venv/bin/python -m app.api.main            # mở http://127.0.0.1:8000/docs để thử trên trình duyệt
curl -X POST http://127.0.0.1:8000/v1/checks/upload -F "file=@design.png;type=image/png" \
     -F "product_style=G18500" -F colors=BLACK -F colors=WHITE      # thêm -F use_gpt=true để gửi ca khó tới GPT
```

| Đường dẫn | Nhận | Trả |
|---|---|---|
| `GET /health` | — | bản luật, bản lời dặn GPT, bản số đo |
| `GET /v1/styles` | — | mã kiểu áo và các màu kiểm tra được (toàn bộ bảng màu chuẩn) |
| `POST /v1/checks` | JSON `design_url` (https, máy chủ ảnh của team), `product_style` (mã kiểu áo), `colors` (1–20), `use_gpt` (mặc định false) | mỗi màu: `status`, `label`, `score`, `reason_codes`, `reasons`, `decision_source`, `metrics` (ΔE, % chìm, % lộ ra áo, nền đặc), `gpt` (bản lời dặn, thời gian chờ) |
| `POST /v1/checks/upload` | form: `file` (PNG ≤ 40 MB), `product_style`, `colors` (lặp lại), `use_gpt` | như trên |

Lỗi: 400 request sai (link lạ, kiểu áo / màu không có trong bảng chuẩn, file không phải PNG), 422 thiếu trường, 502 tải design lỗi, 503 muốn gọi GPT mà máy chưa đặt `OPENAI_API_KEY`. Kết quả và câu lỗi không chứa link design. Mỗi request ghi nối vào `data/evaluation/manual/runs.jsonl` với mã lượt `<thời điểm>-api-<design>`.

**Nguồn của thiết kế API.** Trường kết quả theo `ClassificationResult` ([hợp đồng dữ liệu](02-data-contracts.md)) và mục 2 [yêu cầu gốc](requirements/quy-trinh-agent-phan-loai-design.md); dùng FastAPI theo [kiến trúc](01-architecture.md). Phần còn lại người triển khai tự đặt để test, **chưa ai duyệt**:
- Tên đường dẫn (`/health`, `/v1/styles`, `/v1/checks`, `/v1/checks/upload`), trường request (`design_url`, `product_style`, `colors`, `use_gpt`), cách tải file lên và mã lỗi.
- Thêm `exposed_percent` (% mảng gần màu áo lộ ra nền áo) vào `metrics` vì luật v4.1 dùng; hợp đồng dữ liệu chưa có trường này.
- Request bỏ `design_tone` và `print_method` của `DesignInput` vì hiện không tham gia quyết định nhãn.

⚠️ **CẦN CHỐT** (Tan / người làm InkMotion, trước P10-T01, T02):
- Hệ thống gửi gì cho agent: mã design và phiên bản file của InkMotion thay cho link / file tải lên?
- Gọi khi nào và theo cách nào: [P10](phases/phase-10-system-integration.md) ghi job chạy nền khi design "ready", khi mở form listing và theo lịch, không chặn form; API chạy thử đang gọi rồi chờ kết quả.
- Nhận kết quả thế nào: trả thẳng trong response hay agent ghi vào `design_color_checks` để hệ thống đọc.
- Có giữ tên đường dẫn và trường request ở trên không, có cần đăng nhập / khoá API không.

## Chạy trên bộ trace (một vòng)
```bash
.venv/bin/python -m evaluation.evaluators.run_tool_a                    # code áp luật v4.1 (thêm --rules configs/rules-v3.json để chạy bản cũ)
.venv/bin/python -m evaluation.evaluators.run_trace_mockup run          # bộ test trace-v0.5: agent (code + GPT trên mockup trơn)
.venv/bin/python -m evaluation.evaluators.run_trace_mockup report       # sau khi có nhãn hai người chấm mù; chỉ một lần
```
- 15/12/2026: bỏ ảnh ghép phẳng. `run_tool_b` và `judge_pack` (tool B và gói chấm mù trên ảnh phẳng của trace-v0.3, v0.4) đã xoá; kết quả cũ vẫn nằm trong `data/evaluation/`.
- Tool B gọi thẳng OpenAI Responses API: cần biến môi trường `OPENAI_API_KEY` (từ 12/12/2026 bỏ Codex; model `gpt-6.2-sol`, suy luận `none`, như Codex mặc định đã chấm V2.1).
- Lời dặn GPT có số phiên bản (`PROMPT_VERSION` trong `agents/color_classifier/vision.py`). Đổi lời dặn thì tăng số; kết quả mỗi bản ở `tool_b/results-<bản>.jsonl`, gói chấm ở `judge/<bộ test>-<luật>-<bản>/`, không ghi đè bản cũ.
- Mỗi lần chạy tool A, tool B ghi nối vào `data/evaluation/trace_v0/runs.jsonl` kèm run_id.
- Chấm mù: chép gói ra thư mục ngoài repo (ví dụ `~/cham-mu/vong-2`), mở Claude Code ở đó, chọn Fable, bảo làm theo `HUONG-DAN.md`. Phiên chấm ghi `ket-qua.md`, `ca-sai.csv`; chép về gói trong repo và ghi dòng trace vào [nhật ký vòng](reports/p07-cham-mu.md).

## Tone, kiểu in và ảnh
Theo [quy tắc lọc file đơn](data/nguon-du-lieu.md). Danh sách đủ ca Hợp: `data/processed/ca_hop.csv`. Ảnh không tải sẵn, gọi tới ca nào mới tải. Bộ 147 + 61 ca đã đo thì chạy `python -m training.datasets.derive_attributes` sau `build_hop_samples.py` hoặc `export_hand_labels.py`.

## Chấm tay để có nhãn nháp "Không hợp"
`python -m training.backtracking.rating_pairs` tạo 80 cặp design × màu chưa phải màu của ca gốc: 40 cặp chìm nhiều, 24 lưng chừng, 16 rõ nổi (lấy mẫu theo vùng chìm ΔE < 20, không phải ngưỡng). Mở `data/evaluation/rating/index.html`, chấm, bấm **Xuất CSV**. Trang không hiện số đo; số đo ở `pairs.jsonl`.

**Tiêu chí từ đợt 2** (07/12/2026): chỉ xét đọc và nhìn rõ không; không xét đẹp xấu hay có bán được không. Đợt 2 (`--batch 2`) gồm 64 cặp mới và 16 cặp đợt 1 trộn lại để đo độ ổn định; trang ở `data/evaluation/rating/batch-2/index.html`. Đợt 1 chấm theo hướng dẫn cũ ("có bật màu này không").

Nhãn này **chỉ là nháp**: khác nguồn nhãn của yêu cầu gốc, cần Tan đồng ý trước khi dùng chính thức. 80 cặp lấy mẫu lệch về phía khó nên không dùng để tính tỷ lệ Không hợp ngoài thực tế.

## Hiện đang ở đâu (09/12/2026)

| Chặng | Trạng thái |
|---|---|
| T0 | Tạm đủ: 3.137 cặp Hợp từ đơn bán (`ca_hop.csv`), 56 Không hợp và 39 Cân nhắc người và Fable cùng chấm (`ca_khong_hop.csv`, `ca_can_nhac.csv`) |
| T1 | Bộ test `trace-v0.2` đã khoá: 80 Hợp, 15 Không hợp, 5 Cân nhắc (thiếu so với 50/30/20) |
| T2 | Có tool đo, thêm số đo "mảng chìm lộ ra áo" và vùng chìm theo nhiều mốc ΔE |
| T3 | [Luật v4.1](../training/rules/luat-v4-1.md) do Fable tìm, chưa duyệt; không có lỗi nặng trên dữ liệu tìm luật |
| T4 | Tool A (v4.1) quyết 56/100, đúng 55, không lỗi nặng; tool B (GPT, lời dặn p4) quyết 44 ca, đúng định dạng |
| T5 | **Đạt ở vòng 3/3: TB 9,2** (V1.1 và V1.2: 8,6), bảo mật 10. Chờ Tan duyệt. [Nhật ký vòng](reports/p07-cham-mu.md) |
| T6–T7 | Chưa làm, chờ Tan duyệt T5 và chọn Designer |

## Đang chặn
- Chờ Tan duyệt kết quả vòng 3 và 7 việc ở [báo cáo](reports/bao-cao-luong-xu-ly.md) mục 7.
- GPT vẫn yếu ở vùng ranh giới Cân nhắc (vòng 3: 18/44 ca GPT quyết lệch đáp án, 1 lỗi nặng). Ranh giới này mờ cả với người chấm (chấm lại giống lần đầu 5/10).
- Bộ test không còn độc lập hoàn toàn với luật v4.1; nên kiểm lại trên bộ ca mới.
- Bước B gọi OpenAI API; GPT xem design trên mockup trơn (Gildan 5000 mặt trước, lời dặn p7), không còn ảnh ghép phẳng.
- Nhãn Không hợp và Cân nhắc là người và Fable chấm trên ảnh, chưa có dữ liệu thật (màu bị tắt, review in xấu); cần Tan xác nhận.
- Chưa chốt Designer và X%.
