# Nhúng agent phân loại design × màu áo vào InkMotion

> **Đề xuất, chờ Tan duyệt.** Lập 12/12/2026 sau khi đọc repo `inkmotion-platform` (nhánh `develop`, commit `6a3f7028`).
> Thuộc [P10 — System Integration](../phases/phase-10-system-integration.md) / Bước 7 của [yêu cầu gốc](../requirements/quy-trinh-agent-phan-loai-design.md).
> Duyệt xong thì chép phần quyết định thành một ADR trong `inkmotion-platform/docs/adr/` (InkMotion bắt buộc ADR cho thay đổi kiến trúc).

## 0. Đối chiếu với Bước 7 của yêu cầu gốc

| Bước 7 ghi | Đề xuất này | Khác? |
|---|---|---|
| 1. Thêm bảng `design_color_checks` và cột/bảng hex màu áo vào InkMotion, theo ADR-0003 | Như vậy (mục 5) | Không |
| 2. **Codex** chạy nền trên **máy không màn hình hoặc VPS** (CẦN CHỐT), nhận job qua API | **Không dùng Codex, không VPS.** Task Trigger.dev cloud (hạ tầng InkMotion đang dùng); GPT gọi thẳng OpenAI API | **Có**, cần Tan duyệt. Lý do: InkMotion không có server riêng (ADR-0001); Codex cần đăng nhập ChatGPT cá nhân, có giới hạn lượt, và tốn token hơn |
| 2. Nhận job khi design sang `ready`, khi seller mở form listing, và chạy lại cả kho theo lịch | Khi có file mới và design dùng được, cộng lịch chạy lại; form listing để giai đoạn sau | Một phần |
| 3. UI: chip xanh/vàng/đỏ; trên form listing màu Không hợp **tắt sẵn**; nút "Dùng gợi ý" | Để sau khi đạt nghiệm thu. Đề xuất **không tắt sẵn**, vì mâu thuẫn với quyền cấp 1 (P10-T04 ghi cần Tan chốt) | **Có**, cần Tan chốt |
| Nghiệm thu: có gợi ý trong thời gian chốt ở Bước 5 | Thời gian mục tiêu chưa chốt (câu hỏi mở ở mục 10 yêu cầu gốc). Đo trên Staging ở bước 7 của mục 8 | Chờ chốt |
| Nghiệm thu: form listing không chậm rõ rệt | Task chạy nền, form không gọi agent | Không |
| Nghiệm thu: **tài khoản agent chỉ ghi được bảng gợi ý**, thử ghi bảng khác phải bị chặn | Role Postgres riêng, không dùng service role; pgTAP thử ghi bảng khác (mục 7) | Không |
| (Thứ tự) Bước 7 làm sau khi Bước 5, 6 đạt | Bước 5 chưa đạt (V2.1: 8,4), Bước 6 chưa làm. Chỉ chuẩn bị và chạy nền ghi gợi ý, không hiện cho seller | **Làm trước mốc**, theo quyết định của người triển khai 12/12/2026, chờ Tan đồng ý |

## 1. Tóm tắt

- Agent chấm **mỗi màu áo** của một design: **Hợp / Cân nhắc / Không hợp**, điểm 0–10, tối đa 3 lý do tiếng Việt.
- Trong InkMotion, việc chấm là một **task Trigger.dev** chạy nền khi design sang `ready`. Kết quả ghi vào một **bảng gợi ý** `design_color_checks`. Không chặn form, không ghi vào bảng nào khác.
- **Phần đo màu và luật** (khoảng 450 dòng Python) **viết lại bằng TypeScript** trong `packages/media`. Phải có test đối chiếu chứng minh cho cùng quyết định với bản Python.
- **Phần GPT** đi qua adapter `ai-color-check` trong `packages/integrations`, gọi thẳng OpenAI Responses API bằng key InkMotion đang có. **Không dùng Codex.**
- **Giai đoạn đầu chỉ ghi gợi ý, chưa hiện cho seller.** Agent chưa đạt nghiệm thu (chấm mù V2.1: điểm trung bình 8,4, mốc là 9).

## 2. Hiện trạng agent

| | |
|---|---|
| Bản đã đóng gói | v0.2.0 "chạy thử, chưa đạt nghiệm thu": luật v4.2, lời dặn GPT p6, `dist/design-color-agent-v0.2.0.zip` |
| Bản đang làm | v0.3 (nhánh `feat/agent-v0.3`): bỏ Codex, GPT gọi thẳng OpenAI API. **Chưa chạy lại bộ test qua API** |
| Phạm vi màu | Bảng màu chuẩn Gildan (FlashPOD): 9 kiểu áo, 276 cặp kiểu áo × màu, mỗi cặp một hex. **Bảng chưa được Tan duyệt** |
| Kết quả V2.1 (`trace-v0.4`, 107 ca) | Khớp đáp án 74/107. Còn 4 lỗi nặng thật: phần chính khác màu nhưng gần cùng độ sáng với áo sáng hoặc rực. Code tự quyết 50 ca, GPT chấm 57 ca |
| Tốc độ | Code đo khoảng 1 giây mỗi màu. Mỗi ca gửi GPT mất khoảng 5–12 giây |

Lỗi đã biết và giới hạn: [`agents/color_classifier/references/kiem-chung.md`](../../agents/color_classifier/references/kiem-chung.md).

## 3. Ràng buộc từ InkMotion

| Nguồn | Ràng buộc | Hệ quả cho agent |
|---|---|---|
| `CLAUDE.md` §2, ADR-0001 | Một app Next.js trên Vercel, việc nền chạy bằng **Trigger.dev cloud (Node 22)**. Không có server riêng (đã bỏ Fly.io/Hono) | Không dựng API Python riêng để InkMotion gọi sang |
| ADR-0003, `.claude/rules/jobs-integrations.md` | Mọi lời gọi AI đi qua adapter `ai-*` trong `packages/integrations`, có mock, chạy trong task. Kết quả ghi bảng gợi ý kèm `model`, `prompt_version`, `needs_review`. Prompt lưu trong repo (`prompts/*.md`) | GPT viết bằng TypeScript. Lời dặn p6 chép vào repo InkMotion |
| `CLAUDE.md` §3 | Gọi API ngoài chỉ qua `packages/integrations`. `packages/media` không biết gì về tiền | Phần đo nằm ở `packages/media` (hàm thuần, không gọi mạng) |
| `.claude/rules/database.md` | Bảng mới phải có migration **kèm RLS trong cùng migration**. Sinh lại `db:types`, `db:modules`, `db:schema`. Luật quyền có test TS ↔ pgTAP | Hai bảng mới theo đúng quy trình này |
| `trigger/README.md` | Task phải chịu được chạy lại: ghi DB bằng upsert hoặc khoá duy nhất. `idempotencyKey` chỉ chống tạo run trùng | Khoá duy nhất theo file, kiểu áo, màu, bản luật và bản lời dặn |
| `docs/modules/design/contract.md` | Module khác hỏi design dùng được qua `design_usable_ids`, **không đọc `designs.status`**. File design ở R2: `design_files (design_id, side, r2_key, sha256, …)`, mỗi mặt một dòng | Chấm theo từng `design_files`; phiên bản file lấy từ `sha256` |
| Hiện có | `color_tones` chỉ chia màu thành Sáng/Tối, **chưa có mã hex**. `standard_styles.code` dạng `TEE-G5000` | Cần bảng hex mới và cách nối mã kiểu áo |
| Mẫu sẵn có | Task `check-ai-design-text` (đọc lại chữ trên ảnh AI): một lần chạy, `concurrencyKey` theo ảnh, adapter OpenAI có Structured Outputs | Làm theo mẫu này |

## 4. Kiến trúc đề xuất

```mermaid
flowchart TD
  A[design_files có file mới, design sang ready] --> B[web: tasks.trigger check-design-colors<br/>design_id, idempotencyKey = sha256 + bản luật]
  S[Lịch chạy lại khi đổi bản luật / bảng hex] --> B
  B --> C[Task Trigger.dev check-design-colors]
  C --> D[Tải PNG từ R2<br/>lấy các màu của kiểu áo kèm hex]
  D --> E[packages/media: đo màu + áp luật<br/>mỗi màu: Hợp / Không hợp / cần xem ảnh]
  E -->|rõ| G[upsert design_color_checks]
  E -->|cần xem ảnh| F[ghép ảnh xem trước bằng sharp<br/>adapter ai-color-check → OpenAI, lời dặn p6]
  F --> H[kiểm câu trả lời + chốt chặn]
  H --> G
  G -. sau khi đạt nghiệm thu .-> U[UI: chip xanh / vàng / đỏ, lý do]
```

### 4.1 Phần đo và luật: TypeScript, có test đối chiếu

- **Chỗ đặt:** `packages/media/src/design-color-check/`, gồm các hàm thuần:
  - `measure(rgba, hex)`: đổi RGB sang Lab, tính ΔE CIEDE2000, |ΔL\*|, gom vùng liền nhau, tính mảng lộ ra nền áo và mảng chạm nền áo, đo nền đặc;
  - `decide(metrics, rules)`: áp luật dòng 1a, 1b, 1c, 2a, 2b, 3;
  - `scoreOf(...)`, `validateAnswer(...)`, `guard(...)`.
- **Luật là dữ liệu:** `rules-v4.2.json` chép nguyên văn vào package. Đổi ngưỡng chỉ cần đổi file JSON; chỉ khi đổi cách đo mới phải sửa code.
- **Đối chiếu với bản Python:**
  - Repo `design-agent` xuất file đáp án: số đo và quyết định của mọi ca trong `trace-v0.4`, `trace-v0.5` và tập 311 ca dữ liệu luật. Ảnh lấy từ thư mục mẫu, không commit ảnh thật nếu không được phép.
  - Test `design-color-check-parity.test.ts`: **mọi ca phải cùng quyết định**, và số đo chỉ được lệch trong mức cho phép (ví dụ ±0,5 điểm phần trăm).
  - Ba chỗ dễ lệch: công thức đổi sRGB sang Lab (D65, gamma), cách tính CIEDE2000, và gom vùng theo 4 hay 8 hướng. Bản Python dùng `skimage.color.rgb2lab`, `deltaE_ciede2000` và `skimage.measure.label`.
- **Đọc ảnh:** dùng `sharp`, đã có trong `packages/media` và trong `build.external` của Trigger. Làm giống bản Python (`tools/image_analysis/load_design.py`): đổi sang sRGB, rồi thu về cạnh dài 1024 px bằng nội suy **nearest** (không sinh màu trộn) trước khi đo. Đổi cách thu nhỏ sẽ làm lệch số đo.

> Phương án dự phòng: chạy thẳng code Python trong task bằng `pythonExtension` của Trigger.dev (`python.runScript`). Không phải viết lại code, nhưng thêm Python vào container, bản build nặng hơn (numpy, scikit-image) và lệch nếp một ngôn ngữ của repo. Chỉ dùng nếu bản TypeScript không đạt test đối chiếu.

### 4.2 Phần GPT: adapter `ai-color-check`

- **Chỗ đặt:** `packages/integrations/src/ai-color-check/`, gồm:
  - `openai.ts`: gọi Responses API;
  - `mock.ts`: bản giả để test;
  - `prompts/p6.md`: chép nguyên văn từ `training/rules/loi-dan-gpt-p6.md` của design-agent;
  - `schema.ts`.
- **Tham số gọi:**
  - model `gpt-6.2-sol`, `reasoning.effort = "none"`: đúng model Codex mặc định đã dùng ở V2.1;
  - `text.format` kiểu `json_schema`, `strict: true`, `store: false`;
  - ảnh gửi dạng data URL PNG.
- **Kiểm câu trả lời** (như `vision.validate` của agent):
  - nhãn phải có trong danh sách, điểm là số nguyên nằm trong dải của nhãn;
  - mã lý do phải có trong danh sách chuẩn, tối đa 3;
  - ca Hợp phải để trống lý do.

  Câu trả lời sai thì ca ở trạng thái lỗi, **không gán nhãn**.
- **Chốt chặn:** số đo đã ở mức Không hợp mà GPT vẫn cho Hợp thì hạ xuống Cân nhắc.
- **Lỗi của OpenAI** (hết giờ, 429, 5xx) là lỗi kỹ thuật, ghi `status = error`, không phải nhãn Không hợp.
- **Đếm lượt dùng:** theo luật `media_units`, chỉ đếm khi sinh ra ảnh, video hay listing. Chấm màu không sinh nội dung nên **không đếm** (cần chốt, mục 9).

### 4.3 Ảnh gửi GPT

Ảnh gửi GPT là ảnh phẳng: design đặt giữa nền màu hex, cạnh 640 px, lề 40 px, như `agents/color_classifier/preview.py`. Dựng bằng `sharp`, không lưu lên R2.

Tài liệu gốc muốn GPT xem **mockup thật**. InkMotion đã có task `render-mockups`, nhưng mockup chỉ có cho màu đã dựng. Giai đoạn đầu dùng ảnh phẳng như lúc chấm bộ test. Đổi sang mockup là đổi đầu vào của GPT, nên phải chấm lại bộ test.

## 5. Dữ liệu

### 5.1 Bảng `garment_color_hexes` (mới, module m04 hoặc m05)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | |
| `style_id` | uuid → `standard_styles` | kiểu áo |
| `color` | text | màu đã chuẩn hoá bằng `app.catalog_normalize_color`, khớp màu của SKU |
| `hex` | text | `^#[0-9a-f]{6}$` |
| `source` | text | vd. `flashpod-gildan`, kèm sha256 của file gốc |
| `table_version` | text | vd. `gildan-2026-12-11` |
| `approved_by`, `approved_at` | | ai duyệt bảng |

- Khoá duy nhất `(style_id, color)`.
- RLS: mọi vai đã đăng nhập được đọc; chỉ `hk_admin` được ghi. Bật audit.
- Nạp lần đầu từ `docs/data/bang-mau-chuan/gildan.csv` của design-agent: 276 dòng.
- **Cần chốt cách nối mã kiểu áo:** agent dùng `G5000`, InkMotion dùng `TEE-G5000`.

### 5.2 Bảng `design_color_checks` (mới, module m05)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | |
| `design_file_id` | uuid → `design_files` | mỗi mặt in chấm riêng |
| `file_sha256` | text | phiên bản file đã chấm; file đổi thì kết quả cũ thành cũ |
| `style_id`, `color` | | |
| `hex_used` | text[] | các hex đã đo |
| `status` | text | `completed` / `needs_vision` / `error` |
| `label` | text null | `hop` / `can_nhac` / `khong_hop`; null khi chưa chấm được |
| `score` | numeric(3,1) null | 0–10 |
| `reason_codes` | text[] | tối đa 3, trong danh sách chuẩn |
| `reasons` | text[] | câu tiếng Việt cho từng mã |
| `metrics` | jsonb | số đo, vài trăm byte (không phải ảnh hay payload thô) |
| `decision_source` | text | `code` / `gpt_vision` |
| `rule_version`, `metrics_version`, `prompt_version`, `model` | text | |
| `needs_review` | boolean | true cho mọi ca giai đoạn đầu |
| `error_note` | text null | lỗi kỹ thuật, không chứa link hay key |
| `created_at` | timestamptz | |

- Khoá duy nhất `(design_file_id, file_sha256, style_id, color, rule_version, prompt_version)`. Task ghi bằng upsert, nên chạy lại không sinh dòng trùng.
- **Kết quả cũ không đè kết quả mới:** chỉ ghi khi `file_sha256` vẫn là sha256 hiện tại của `design_files`, kiểm trong cùng câu lệnh.
- **RLS:** ai đọc được design thì đọc được gợi ý (dùng lại luật đọc của `designs`). Không vai người dùng nào được ghi. Chỉ task ghi, bằng role riêng chỉ ghi được bảng này (mục 7).
- **Kết quả theo cả design:** mỗi màu lấy mức xấu nhất trong các mặt in. Tính bằng view hoặc hàm đọc, không lưu thêm.

## 6. Luồng job

| | |
|---|---|
| Kích hoạt | (1) Sau khi một `design_files` có file mới (cùng chỗ đang gọi `render-design-thumbnail`) và design dùng được (`design_usable_ids`). (2) Lịch chạy lại khi đổi bản luật, lời dặn hoặc bảng hex: chỉ chạy các cặp chưa có kết quả ở bản mới. (3) Giai đoạn sau, khi seller mở form listing mà còn màu chưa có kết quả |
| Payload | `{ design_file_id }`. Task tự đọc phần còn lại, không nhận link hay khoá R2 từ ngoài |
| Chống chạy trùng | `idempotencyKey = design_file_id + sha256 + rule_version + prompt_version`; `concurrencyKey = design_file_id` |
| Thử lại | Lỗi đo hoặc file hỏng: dừng hẳn (`AbortTaskRunError`). Lỗi OpenAI: để SDK thử lại, rồi ghi `status = error` cho màu đó; các màu khác vẫn ghi |
| Màu cần chấm | Các màu có hex của các kiểu áo thuộc `design_sets.product_type`. **Cần chốt:** mọi màu của kiểu áo, hay chỉ màu đang có SKU hoặc listing |
| Thời gian | Khoảng 30 màu mỗi kiểu áo × khoảng 1 giây đo, cộng các ca GPT chạy song song có giới hạn. `maxDuration` cần đo khi làm PoC |
| Không làm | Không chặn form, không tự tắt màu, không ghi `designs` hay bảng listing |

## 7. Bảo mật

- Chỉ gửi cho OpenAI **ảnh ghép và lời dặn**: không link R2, không tên shop, không id nội bộ. `store: false`.
- Key OpenAI nằm trong biến môi trường của Trigger.dev, như adapter AI hiện có. Không đặt trên Vercel.
- **Task không dùng service role.** Nghiệm thu Bước 7 yêu cầu "tài khoản/quyền của agent chỉ ghi được bảng gợi ý", và P10-T03 ghi "không dùng service role rộng quyền". Các task design hiện có dùng service role, nên task này phải làm khác nếp đó. Đề xuất (cần PoC trên Staging):
  - Một role Postgres riêng, vd. `design_color_agent`. Role này chỉ được đọc các cột cần dùng của `design_files`, `designs`, `design_sets`, `standard_styles`, `garment_color_hexes`, và chỉ được ghi `design_color_checks`, qua một hàm `record_design_color_check(...)` kiểm `file_sha256` còn hiện hành. Không có quyền xoá.
  - Task kết nối bằng mật khẩu của role này, đặt trong biến môi trường Trigger.dev, không dùng `SUPABASE_SERVICE_ROLE_KEY`.
  - Đọc R2 bằng khoá chỉ đọc. Nếu R2 không giới hạn được theo thư mục design thì ghi rõ là giới hạn còn lại.
  - pgTAP kiểm role này: ghi `designs`, `listings`, bảng tiền… đều **phải bị chặn**; không xoá được `design_color_checks`.
- Bảng gợi ý không có policy ghi cho người dùng. pgTAP kiểm: seller, leader và designer không ghi, sửa hay xoá được `design_color_checks`, và chỉ đọc được gợi ý của design mình thấy.
- Log không chứa ảnh, link hay key.

## 8. Các bước triển khai

Mỗi bước một PR vào `develop`, theo quy trình của InkMotion: `pnpm lint && pnpm typecheck && pnpm test` xanh, migration kèm RLS và pgTAP, cập nhật `docs/modules/`.

| # | Việc | Repo | Xong khi |
|---|---|---|---|
| 0 | Chạy lại `trace-v0.4` qua OpenAI API (57 ca GPT), so với V2.1 | design-agent | Nhãn giữ như V2.1, hoặc biết lệch bao nhiêu và người duyệt chấp nhận |
| 1 | Xuất file đáp án đối chiếu | design-agent | File JSON có số đo và quyết định của mọi ca |
| 2 | ADR + spec module (bản duyệt của tài liệu này) | inkmotion | Tan duyệt |
| 3 | `garment_color_hexes` + nạp bảng Gildan | inkmotion | Migration, RLS, pgTAP, 276 dòng |
| 4 | `packages/media/design-color-check`: đo + luật + test đối chiếu | inkmotion | Mọi ca cùng quyết định với bản Python |
| 5 | Adapter `ai-color-check` + mock + `prompts/p6.md` | inkmotion | Test trên mock, kiểm câu trả lời, chốt chặn |
| 6 | `design_color_checks` + role `design_color_agent` + task `check-design-colors` + gọi task khi có file mới | inkmotion | Chạy trên Staging, chạy lại không trùng dòng, file đổi giữa chừng không ghi kết quả cũ, role thử ghi bảng khác bị chặn |
| 7 | Chạy nền trên Staging với design thật một thời gian, chỉ ghi bảng | inkmotion | Đo thời gian, tỷ lệ gửi GPT, tỷ lệ lỗi; người xem mẫu kết quả |
| 8 | UI chip (task riêng) | inkmotion | Chỉ làm sau khi agent đạt nghiệm thu và Tan chốt cách hiển thị |

Bước 0, 1 làm được ngay. Bước 3–6 chờ bước 2.

## 9. Điểm cần chốt

| # | Câu hỏi | Đề xuất |
|---|---|---|
| 1 | Phạm vi màu: cả bảng chuẩn hay chỉ màu bán chạy (tài liệu gốc) | Cả bảng chuẩn của các kiểu áo thuộc loại sản phẩm của design; chưa có hex thì không chấm |
| 2 | Bảng hex Gildan (FlashPOD) có dùng làm chuẩn không; ai duyệt; hex của SPORT GREY, SAND, ORANGE | Tan duyệt bảng trước bước 3 |
| 3 | Nối mã kiểu áo `G5000` ↔ `TEE-G5000` | Thêm cột mã hãng vào `garment_color_hexes`, hoặc ánh xạ theo phần sau dấu `-` |
| 4 | GPT xem ảnh phẳng hay mockup | Ảnh phẳng giai đoạn đầu (bộ test chấm bằng ảnh phẳng) |
| 5 | Mặt in, kiểu in DTG/DTF, tone designer khai | Không dùng trong luật (hiện không tham gia quyết định); mỗi mặt chấm riêng, gộp theo mức xấu nhất |
| 6 | Khi nào hiện cho seller; có tắt sẵn màu Không hợp không (mâu thuẫn với quyền cấp 1 trong tài liệu) | Chưa hiện cho tới khi đạt nghiệm thu; khi hiện thì chỉ gợi ý, không tự tắt |
| 7 | Chi phí OpenAI: khoảng nửa số cặp design × màu cần một lượt gọi có ảnh | Đo ở bước 7 trên Staging trước khi bật Production |
| 8 | Có đếm lượt chấm vào `media_units` không | Không (không sinh nội dung) |
| 9 | Chấm lúc nào: chỉ khi có file mới, hay cả khi mở form listing | Khi có file mới, cộng chạy lại theo lịch khi đổi bản luật |

## 10. Rủi ro

- **Agent chưa đạt nghiệm thu.** Còn lỗi nặng nhóm "gần cùng độ sáng". Ghi gợi ý trước, chưa hiện cho seller.
- **Đổi sang OpenAI API** có thể làm nhãn GPT khác Codex dù cùng model. Bước 0 đo việc này.
- **Hai bản code (Python để training, TypeScript để chạy thật) có thể lệch nhau.** File luật dùng chung; mỗi lần đổi luật chạy lại test đối chiếu trên cả hai bản.
- **Nền đặc:** code đo được nhưng luật v4.2 không dùng. Khoảng 2% design (14/708) có nền đặc; nếu ca đó không có điểm nào gần màu áo thì code có thể cho Hợp mà không gửi GPT. Đã ghi nhận, chưa sửa (người quyết 12/12/2026).
- **Bảng hex sai** thì mọi số đo sai theo. Bảng phải được duyệt và có phiên bản.
