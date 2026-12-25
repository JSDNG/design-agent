# Nhúng agent phân loại design × màu áo vào InkMotion

> **Đề xuất, chờ Tan duyệt.** Lập 12/12/2026 sau khi đọc repo `inkmotion-platform` (nhánh `develop`, commit `6a3f7028`).
> Sửa cùng ngày: theo Bước 7 của yêu cầu gốc (`docs/requirements/quy-trinh-agent-phan-loai-design.md` ở nhánh training `feat/agent-v0.3`), **agent chạy thành
> server riêng, nhận lượt phân loại design qua API**. Tạm thời máy của người triển khai là server; sau chuyển lên một máy Debian.
> Thuộc P10 — System Integration. Nhánh này (`feat/agent-server`) chỉ giữ server agent và phần cần để chạy; training, bộ test chấm, kế hoạch và báo cáo ở nhánh `feat/agent-v0.3`. Duyệt xong thì phần thay đổi phía InkMotion
> ghi thành một ADR trong `inkmotion-platform/docs/adr/`.

## 0. Đối chiếu với Bước 7 của yêu cầu gốc

| Bước 7 ghi | Đề xuất này | Khác? |
|---|---|---|
| 1. Thêm bảng `design_classifications` và cột/bảng hex màu áo vào InkMotion, theo ADR-0003 | `design_classifications` ở InkMotion. Bảng hex nằm ở agent (bảng chuẩn Gildan), InkMotion chưa cần bảng hex riêng | Một phần: hex ở agent |
| 2. Agent chạy nền trên **máy không màn hình hoặc VPS**, nhận job qua API | Như vậy: server riêng ([mục 4](#4-server-agent)). Tạm thời là máy người triển khai, sau đó là máy Debian | Không |
| 2. Chạy bằng **Codex** | Mặc định GPT gọi thẳng OpenAI API; Codex chọn được bằng `AGENT_AI_PROVIDER=codex` ([so sánh](#10-codex-hay-openai-api)) | **Có**, cần Tan duyệt |
| 2. Nhận job khi design sang `ready`, khi seller mở form listing, và chạy lại cả kho theo lịch | InkMotion gửi lượt phân loại khi có file mới và design dùng được, cộng chạy lại theo lịch; form listing để giai đoạn sau | Một phần |
| 3. UI: chip xanh/vàng/đỏ; trên form listing màu Không hợp **tắt sẵn**; nút "Dùng gợi ý" | Để sau khi đạt nghiệm thu. Đề xuất **không tắt sẵn**, vì mâu thuẫn với quyền cấp 1 (P10-T04 ghi cần Tan chốt) | **Có**, cần Tan chốt |
| Nghiệm thu: có gợi ý trong thời gian chốt ở Bước 5 | Thời gian mục tiêu chưa chốt. Đo khi chạy thử | Chờ chốt |
| Nghiệm thu: form listing không chậm rõ rệt | Task chạy nền, form không gọi agent | Không |
| Nghiệm thu: **tài khoản agent chỉ ghi được bảng gợi ý**, thử ghi bảng khác phải bị chặn | Agent **không có quyền nào vào database InkMotion**: chỉ trả kết quả qua API. Task InkMotion ghi bảng gợi ý bằng quyền chỉ ghi được bảng đó ([mục 7](#7-bảo-mật)) | Không |
| (Thứ tự) Bước 7 làm sau khi Bước 5, 6 đạt | Bước 5 chưa đạt (V2.1: 8,4), Bước 6 chưa làm. Chỉ dựng khung và chạy nền ghi gợi ý, không hiện cho seller | **Làm trước mốc**, theo quyết định của người triển khai 12/12/2026, chờ Tan đồng ý |

## 1. Tóm tắt

- **Agent là một server riêng** (Python, repo `design-agent`), nhận lượt phân loại design qua HTTP:
  - `POST /v1/design-classifications` gửi một lượt phân loại: link PNG có hạn, mã kiểu áo, các màu;
  - `GET /v1/design-classifications/{classification_id}` hỏi lại kết quả: mỗi màu một nhãn **Hợp / Cân nhắc / Không hợp**, điểm 0–10, tối đa 3 lý do tiếng Việt.
- **InkMotion giữ hàng đợi phía mình bằng Trigger.dev:** task `classify-design` gửi lượt phân loại, đợi kết quả, rồi ghi bảng gợi ý `design_classifications`.
- **Agent không có quyền vào database InkMotion,** không lưu link design, không ghi gì ngoài thư mục `data/` của nó.
- **GPT** chấm ca khó qua OpenAI API (model `gpt-6.2-sol`). Key OpenAI nằm trên server agent.
- Code đo màu và luật giữ **một bản Python**: sửa luật xong cài lại server là InkMotion dùng ngay, không phải viết lại bằng TypeScript.
- **Giai đoạn đầu chỉ ghi gợi ý, chưa hiện cho seller.** Agent chưa đạt nghiệm thu.

## 2. Hiện trạng agent

| | |
|---|---|
| Bản đã đóng gói | v0.2.0 "chạy thử, chưa đạt nghiệm thu": luật v4.2, lời dặn GPT p6. Nhánh hiện tại: p7, chỉ ảnh mockup trơn (bỏ ảnh phẳng 15/12/2026) |
| Bản đang làm | 0.3.0: bỏ Codex, GPT gọi thẳng OpenAI API; **server phân loại design qua API** (mục 4). Server chạy từ nhánh `feat/agent-server`; training ở nhánh `feat/agent-v0.3`. **Chưa chạy lại bộ test qua API** |
| Phạm vi màu | 13 kiểu áo, 76 tên màu, 196 cặp kiểu áo × màu, hex theo bảng FlashPOD từng hãng: Gildan 8 kiểu áo / 140 cặp, Comfort Colors (`C1717`, `C1566`) 41, Bella Canvas (`B1010`) 10, Colortone (`CT1300`) 3, túi `OAD113` 2. **Bảng chưa được Tan duyệt** |
| Kết quả V2.1 (`trace-v0.4`, 107 ca) | Khớp đáp án 74/107. Còn 4 lỗi nặng thật: phần chính gần cùng độ sáng với áo sáng hoặc rực. Code tự quyết 50 ca, GPT chấm 57 ca |
| Tốc độ | Một lượt phân loại 3 màu không gửi GPT xong trong khoảng 3 giây (gồm tải file). Mỗi ca gửi GPT mất khoảng 5–12 giây |

Lỗi đã biết và giới hạn: [`agents/color_classifier/references/kiem-chung.md`](../../agents/color_classifier/references/kiem-chung.md).

## 3. Ràng buộc từ InkMotion

| Nguồn | Ràng buộc | Cách đáp ứng |
|---|---|---|
| ADR-0001 | Việc nền của InkMotion là task Trigger.dev, không dựng worker riêng | Hàng đợi phía InkMotion là task Trigger.dev. Agent là **dịch vụ bên ngoài**, như API của xưởng hay TikTok |
| `CLAUDE.md` §3 | Mọi lời gọi API ngoài đi qua `packages/integrations`, có mock | Adapter `packages/integrations/src/ai-design-classifier/` gọi HTTP tới agent, có `*.mock.ts` |
| ADR-0003 | AI chỉ đề xuất; kết quả ghi bảng gợi ý kèm `model`, `prompt_version`, `needs_review` | Kết quả agent có `rule_version`, `prompt_version`, `decision_source`; InkMotion ghi vào `design_classifications` |
| ADR-0003 | Prompt lưu trong repo, có version | Lời dặn nằm trong repo `design-agent` (`agents/color_classifier/vision.py`, `agents/color_classifier/references/loi-dan-gpt-p7.md` cho ảnh mockup, `loi-dan-gpt-p6.md` cho ảnh phẳng), có số bản trả kèm kết quả. **Khác:** không nằm trong repo InkMotion |
| `.claude/rules/database.md` | Bảng mới: migration kèm RLS, pgTAP, sinh lại `db:types` / `db:modules` / `db:schema` | Một bảng `design_classifications` |
| `trigger/README.md` | Task phải chịu được chạy lại | Agent chống trùng theo `Idempotency-Key`; InkMotion ghi bằng upsert |
| `docs/modules/design/contract.md` | File design ở R2: `design_files (design_id, side, r2_key, sha256, …)`. Design dùng được hỏi qua `design_usable_ids` | Mỗi mặt in là một lượt phân loại; khoá chống trùng dựa trên `sha256` |

## 4. Server agent

### 4.1 Luồng

```mermaid
flowchart TD
  A[InkMotion: design_files có file mới, design dùng được] --> B[task Trigger.dev classify-design]
  S[InkMotion: lịch chạy lại khi agent đổi bản luật] --> B
  B --> C[ký link R2 có hạn 15 phút]
  C --> D[POST /v1/design-classifications  Idempotency-Key<br/>design_url, style_code, colors]
  D --> E[(Server agent: hàng đợi SQLite)]
  E --> F[luồng xử lý: tải PNG → đo + luật<br/>ca khó → GPT qua OpenAI API]
  F --> G[lượt phân loại completed / failed]
  B -. hỏi lại GET /v1/design-classifications/id .-> G
  B --> H[ghi design_classifications]
```

### 4.2 API

Mọi đường dẫn `/v1/*` cần header `Authorization: Bearer <AGENT_API_KEY>`. Sai hoặc thiếu khoá trả **401**. `GET /health` không cần khoá. Bộ lệnh curl mẫu: [api-curl.md](api-curl.md).

| Đường dẫn | Việc |
|---|---|
| `POST /v1/design-classifications` | Nhận một lượt phân loại, xử lý nền. Trả **202** kèm bản ghi trạng thái có `id`. Có header `Idempotency-Key` mà đã gặp với cùng request thì trả **200** và lượt phân loại cũ; cùng khoá mà khác request thì **409** |
| `GET /v1/design-classifications/{classification_id}` | Trạng thái `queued` / `running` / `completed` / `failed`, kèm `result` hoặc `error`. Không có thì **404** |
| `GET /v1/styles` | Mã kiểu áo → tên màu agent kiểm được (theo bảng chuẩn) |
| `POST /v1/color-shortlists` | Chọn sơ bộ màu khi tạo mockup: đo một mặt design trên màu bán chạy của kiểu áo, bỏ màu code đo là chìm rõ, giữ tối đa `limit` (mặc định 10) theo thứ tự bán chạy. Trả **200** ngay, không xếp hàng, không gọi AI. Xem mục 4.5 |
| `POST /v1/title-suggestions`, `GET /v1/title-suggestions/{suggestion_id}` | Gợi ý 3 title TikTok Shop US từ design, xử lý nền, hàng đợi riêng (`title-queue.sqlite`). Chưa kiểm chất lượng, chưa mở cho seller. Xem [api-curl.md](api-curl.md) mục 9 |
| `POST /v1/listing-drafts`, `GET /v1/listing-drafts/{draft_id}` | Tạo bản nháp listing: 3 title, mô tả, tối đa 10 màu Hợp, giá, ảnh bảng size, kiện hàng. Hàng đợi riêng (`listing-queue.sqlite`). Xem [api-tao-listing.md](api-tao-listing.md) |
| `GET /health` | `version` của server, `rule_version`, `prompt_version` (bản cho ảnh mockup), `prompt_versions` (loại ảnh → bản), `ai_model`, `ai_provider`, `metrics_version` đang chạy |
| `POST /v1/instant-classifications` | **Chỉ để người thử:** tải file PNG lên (multipart), đợi kết quả ngay trong response. Hệ thống gọi dùng `/v1/design-classifications` |

Request của `POST /v1/design-classifications`:

```json
{
  "design_url": "https://<account>.r2.cloudflarestorage.com/…/front.png?X-Amz-Signature=…",
  "style_code": "G5000",
  "colors": ["BLACK", "WHITE", "SPORT GREY"]
}
```

Lượt phân loại xong (`GET /v1/design-classifications/{classification_id}`):

```json
{
  "id": "70bfb46f…", "status": "completed",
  "created_at": "…", "started_at": "…", "finished_at": "…",
  "result": {
    "run_id": "…", "design_id": "<sha256 của file>", "style_code": "G5000", "rule_version": "v4.2",
    "colors": [
      {"color": "WHITE", "status": "completed", "label": "hop", "score": 9.9, "reason_codes": [], "reasons": [],
       "decision_source": "code", "metrics": {"delta_e": …, "submerged_area_percent": 0.0, "exposed_percent": 0.0,
       "has_opaque_background": false}, "ai_review": null},
      {"color": "BLACK", "status": "completed", "label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"],
       "reasons": ["…"], "decision_source": "ai_review", "ai_review": {"prompt_version": "p7", "model": "gpt-6.2-sol", "latency_ms": 8000}}
    ]
  },
  "error": null
}
```

- `decision_source`: `code` (luật tự quyết) hoặc `ai_review` (AI xem design trên mockup trơn quyết).
- **Lượt phân loại hỏng sau khi đã nhận** (hiếm, design đã tải lúc nhận): `status: "failed"`, `error.code` là `internal_error`, hoặc `download_failed` khi file đã tải bị mất trên máy agent. Câu lỗi không chứa link hay chi tiết nội bộ.
- **Lỗi của một màu** (AI lỗi, câu trả lời sai): màu đó có `status: "error"` và **không có nhãn**; các màu khác vẫn có kết quả.
- Ca khó luôn gửi AI (không còn trường `ai_review` trong request, đổi 15/12); màu chưa có mockup trơn thì giữ `status: "needs_vision"`, không nhãn; màu không có trong bảng màu chuẩn thì `status: "unknown_color"`, cũng không nhãn.

**Lỗi trả ngay bằng mã HTTP**, mọi lỗi cùng một dạng; bên gọi phân loại bằng `error.code`, không đọc `message`:

```json
{"error": {"code": "invalid_input", "message": "NAVYY, PINKK không có trong bảng màu chuẩn của G5000. Chọn: …"}}
{"error": {"code": "invalid_input", "message": "Request sai định dạng", "details": [{"code": "invalid_input", "target": "colors", "message": "…"}]}}
```

| HTTP | `error.code` | Khi nào |
|---|---|---|
| 400 | `invalid_input` | Link không phải https hoặc trỏ vào mạng nội bộ, file không phải PNG, kiểu áo không có trong bảng chuẩn, hoặc không màu nào có trong bảng chuẩn |
| 502 | `download_failed` | Không tải được design (link hết hạn 403/404, máy chủ lỗi, hết giờ, file cụt) |
| 401 | `unauthorized` | Sai hoặc thiếu khoá |
| 404 | `not_found` | Không có lượt phân loại này hoặc sai đường dẫn |
| 409 | `idempotency_conflict` | `Idempotency-Key` đã dùng cho request khác |
| 422 | `invalid_input` | Thiếu trường, sai kiểu; `details[].target` là trường sai, không nhắc lại giá trị gửi lên |
| 503 | `ai_unavailable` | Máy agent chưa sẵn sàng cho AI: chưa đặt `OPENAI_API_KEY` (openai) hoặc không có lệnh `codex` (codex) |
| 500 | `internal_error` | Lỗi nội bộ, không lộ chi tiết |

**Kiểm ngay lúc nhận, chưa xếp hàng:**
- link `https` bất kỳ, trừ địa chỉ mạng nội bộ (localhost, 10.x, 192.168.x, 169.254.169.254…), kể cả khi bị chuyển hướng vào đó: chặn để không ai dùng agent đọc dịch vụ nội bộ của máy chủ (SSRF);
- **agent tải design ngay** và kiểm là PNG đủ; không tải được thì **502**, không xếp hàng. Hàng đợi chỉ giữ sha256 của file, không giữ link;
- kiểu áo phải có trong bảng chuẩn (`GET /v1/styles`); tên màu không phân biệt hoa thường. Màu không có trong bảng thì agent **bỏ qua và chấm các màu còn lại**: màu đó trả `status: "unknown_color"`, không nhãn, `seller_view: "khong_hien"`, InkMotion vẫn gen như màu chưa có nhãn. Chỉ khi không màu nào có trong bảng mới trả 400 (đổi 16/12);
- AI xem ca khó cần server có `OPENAI_API_KEY` (hoặc Codex khi `AGENT_AI_PROVIDER=codex`), không có thì **503**;
- 1–20 màu.

### 4.3 Hàng đợi, chống trùng, nhận kết quả

- Lượt phân loại lưu trong SQLite (`AGENT_DATA_DIR/queue.sqlite`): server tắt hay khởi động lại **không mất lượt phân loại**, và lượt đang chạy dở được xếp lại hàng.
- **Worker chạy trong cùng tiến trình server:** `AGENT_WORKERS` luồng nền (mặc định 2) lấy lượt `queued` từ SQLite, mỗi lượt chỉ một luồng lấy. Không cần Redis hay tiến trình worker riêng; một container chứa cả API và worker. Giới hạn: chỉ chạy **một** bản server trên một hàng đợi. Cần nhiều bản thì đổi `JobStore` sang Redis hoặc Postgres, API giữ nguyên.
- **Khoá chống trùng (đề xuất):** `Idempotency-Key = <design_file_id>:<sha256>:<danh sách màu>`. Gửi lại cùng khoá (task Trigger thử lại) thì nhận lại lượt phân loại cũ, không chấm lại, không tốn lượt AI. Chống trùng so theo **file** (sha256), kiểu áo, màu, không theo link: thử lại bằng link ký mới vẫn nhận lượt cũ.
- **Nhận kết quả bằng cách hỏi lại:** task Trigger gọi `GET /v1/design-classifications/{classification_id}` cách nhau vài giây, dùng `wait.for` của Trigger.dev. Agent không gọi ngược vào InkMotion.
- Agent lưu file design theo sha256 trong `data/designs/` để đo, **không ghi link** (link R2 có chữ ký và có hạn).

### 4.4 Cấu hình

Đặt bằng biến môi trường, mẫu ở [`.env.example`](../../.env.example):

| Biến | Ý nghĩa |
|---|---|
| `AGENT_URL` | Địa chỉ bên ngoài gọi vào agent. Máy thử `http://127.0.0.1:8002`; deploy đổi thành `https://agent.inkmotion.asia` (không phải https thì agent không chạy). InkMotion đặt cùng giá trị cho `DESIGN_CLASSIFIER_URL` |
| `AGENT_API_KEY` | Khoá InkMotion gửi. Ít nhất 32 ký tự. Không đặt thì server chỉ chạy được `--no-auth` trên 127.0.0.1 |
| `AGENT_AI_PROVIDER` | GPT xem ca khó gọi qua đâu: `openai` (mặc định, OpenAI API) hoặc `codex` (Codex CLI đăng nhập tài khoản ChatGPT trên máy, mục 5.5). Giá trị khác thì agent không chạy |
| `OPENAI_API_KEY` | Để GPT chấm ca khó khi `AGENT_AI_PROVIDER=openai` |
| `OPENAI_MODEL` | Model GPT (cả openai và codex), bỏ trống là `gpt-6.2-sol`. Lời dặn p6, p7 kiểm với model này: đổi model thì chấm lại bộ test trước khi tin kết quả |
| `AGENT_WORKERS` | Số lượt phân loại xử lý cùng lúc (mặc định 2) |
| `AGENT_TITLE_WORKERS` | Số lượt gợi ý title xử lý cùng lúc (mặc định 1), tính riêng với `AGENT_WORKERS` |
| `AGENT_LISTING_WORKERS` | Số lượt tạo bản nháp listing xử lý cùng lúc (mặc định 1), tính riêng |
| `AGENT_DATA_DIR` | Thư mục duy nhất server ghi: `queue.sqlite` (hàng đợi), `designs/` (file design theo sha256), `runs/` (nhật ký, ảnh ghép), `logs/` (nhật ký theo id lượt phân loại). Mặc định `data/` của repo; image Docker đặt `/app/data`. Không tự xoá: đĩa đầy thì xoá file cũ trong `designs/` và `runs/images/` |
| `AGENT_PORT` | Chỉ cho Docker: cổng trên máy chủ, mở ở 127.0.0.1 (mặc định 8002) |
| `AGENT_DOCS` | `true` thì bật trang thử `/docs` (nút **Authorize**, dán khoá) và `/openapi.json`. Mặc định tắt; máy chủ thật để tắt |

### 4.5 Luồng tạo mockup (chốt 13/12)

```mermaid
flowchart TD
  A[Tạo listing tới bước tạo mockup] --> B[POST /v1/color-shortlists<br/>một mặt design, style_code, limit 10]
  B --> C[màu bán chạy trừ màu chìm rõ<br/>chỉ code, 2–6 giây]
  C --> D[POST /v1/design-classifications<br/>colors = selected_colors]
  D --> E[loại màu không hợp → trả về InkMotion]
  E --> F[gen mockup cho màu còn lại]
  F --> G[người dùng bỏ hoặc thêm màu → gen thẳng, không kiểm lại]
```

- Bảng màu bán chạy: [`configs/colors/popular.json`](../../configs/colors/popular.json), lấy từ bảng của nhánh training (đơn 10 ngày, màu cộng dồn 90% đơn). Thay bằng đơn 6 tháng khi bên training xong (review 12/12).
- **Giai đoạn đầu chỉ loại màu do code quyết** (`decision_source = code`, `label = khong_hop`): code bắt ca chìm rõ đúng 17/17. Nhãn Không hợp của AI chỉ ghi lại để so (chạy song song), chưa dùng để loại màu cho tới khi agent qua bộ test mới.
- **Seller thấy gì (chạy ngầm, người duyệt 13/12/2026):** mỗi màu API trả `seller_view`. Chỉ `canh_bao` được hiện (cảnh báo kèm lý do); `khong_hien` thì không hiện nhãn, chip hay điểm, **kể cả Hợp** (V2.1 để lọt 14/55 ca Không hợp thành Hợp). Nhãn vẫn lưu vào bảng gợi ý để đối chiếu với màu seller giữ lại. Hiện thêm nhãn chỉ khi có bản agent mới đạt: điểm TB ≥ 9 **và** lỗi nặng ≤ 2% số ca, trên bộ test hai người chấm mù.
- Agent lỗi hoặc quá giờ ở bước kiểm kỹ: dùng `selected_colors` của bước chọn sơ bộ, hiện "chưa kiểm kỹ", không chặn người dùng.
- **Kiểm kỹ trên mockup chuẩn:** AI chỉ xem design đặt trên mockup trơn của màu áo. Kiểu áo không có ảnh của màu đó
  thì dùng chung mockup của kiểu áo khác có màu vải lệch ≤ 1 ΔE (vd. Hoodie ROYAL dùng G5000 ROYAL BLUE); không có
  mockup đủ gần thì ca khó không gửi AI, màu đó trả `status = needs_vision` và `note` "Chưa có mockup trơn…" (mọi màu
  bán chạy đều có mockup). Từ 23/12/2026 cả 13 mã áo có ảnh mặt trước riêng
  (đủ 196/196 cặp). Vùng in lấy từ `placements.json` của bộ bổ sung 17/12; riêng G18500, G18500B, G2200 chỉnh tay theo ảnh 23/12, chưa có số của xưởng. Bảng [`configs/mockups.csv`](../../configs/mockups.csv): mỗi ảnh một dòng, vùng in riêng, nhóm vùng in (`print_area_group`); sửa tay được từng dòng (đừng chạy lại `tools/mockup_table.py` cho cả bảng: lệnh đó ghi đè bằng quy tắc cũ);
  chưa có người duyệt.
  Ảnh nằm trong git ở thư mục `mockups/` (từ 15/12/2026): `git pull` là có; Docker gắn `./mockups` chỉ đọc; chạy thẳng hay systemd cũng mặc định đọc `mockups/` của repo. Không cần đặt `AGENT_MOCKUPS_HOST_DIR` hay `AGENT_MOCKUPS_DIR`.
- Lời dặn GPT **p7** (duyệt 14/12/2026); mỗi màu AI đã xem ghi bản đã dùng ở `ai_review.prompt_version`. Đo trên bộ test trace-v0.5 (15/12/2026): **chưa qua cổng** (lỗi nặng 4/34 ca Không hợp, hạ nhầm Hợp 26/82), nên agent vẫn chạy ngầm; bản sau đo trên bộ test kế tiếp.

## 5. Chạy server

### 5.1 Tạm thời: máy của người triển khai

```bash
cd design-agent
uv sync --frozen --no-dev
export AGENT_API_KEY=… OPENAI_API_KEY=…
.venv/bin/python -m app.api.main --port 8002          # chỉ máy này gọi được: http://127.0.0.1:8002/docs
```

- InkMotion chạy trên cùng máy (`pnpm dev` + `pnpm dev:trigger`) gọi `http://127.0.0.1:8002`.
- **Trigger.dev cloud (Staging) không gọi được vào máy cá nhân.** Muốn thử từ Staging thì phải mở đường hầm HTTPS (vd. Cloudflare Tunnel) có tên miền, và chỉ để tạm. Máy cá nhân tắt hay ngủ thì lượt phân loại đợi; task Trigger thử lại sau.

### 5.2 Máy chủ dùng chung: Docker (đề xuất)

Máy chủ đang dùng: `taskdragon`, dự án ở `/webapps/design-agent`, tên miền `agent.inkmotion.asia`.

Máy chủ chạy nhiều dự án thì đóng gói agent thành container riêng: Python và thư viện nằm trong image, không đụng Python của máy hay dự án khác.

- [`Dockerfile`](../../Dockerfile): hai tầng. Tầng dựng cài thư viện bằng `uv sync --locked` theo `uv.lock`; tầng chạy là `python:3.13-slim`, chỉ có `.venv` và mã chạy (không có test, docs, uv). Chạy bằng người dùng không phải root (uid 999), có kiểm `/health`.
- [`docker-compose.yml`](../../docker-compose.yml): cổng chỉ mở ở `127.0.0.1:${AGENT_PORT:-8002}`; volume `agent-data` gắn vào `/app/data` (hàng đợi, file design, nhật ký); phần còn lại chỉ đọc; bỏ hết quyền hệ thống; giới hạn 2 GB RAM, 2 CPU; log xoay vòng 3 × 10 MB; tự chạy lại trừ khi bị dừng tay.

Cần: Docker Engine có Compose v2, nginx trên máy chủ (mục 5.4). Dùng Codex thay OpenAI API: mục 5.5.

```bash
git clone -b feat/agent-server <repo> /webapps/design-agent && cd /webapps/design-agent
cp .env.example .env && chmod 600 .env        # điền AGENT_URL=https://agent.inkmotion.asia, AGENT_API_KEY, OPENAI_API_KEY; AGENT_PORT nếu 8002 đã bị dùng
docker compose up -d --build
docker compose ps                             # STATUS phải là healthy
curl -s http://127.0.0.1:8002/health
```

Nginx chuyển tên miền của agent vào `127.0.0.1:<AGENT_PORT>`: làm theo mục 5.4.

- **Cài bản mới:** `git pull && docker compose up -d --build`. Lượt đang dở nằm trên volume, được xếp lại hàng khi container mới chạy.
- **Quay lui:** `git checkout <commit cũ> && docker compose up -d --build`.
- **Xem log chung:** `docker compose logs -f agent` (gồm các request bị từ chối lúc gửi, chưa có id). **Sao lưu hàng đợi:** volume `design-color-agent_agent-data`.
- **Xem log một lượt phân loại** (khi lượt lỗi hay màu có `status: "error"`): `docker exec design-color-agent cat /app/data/logs/<id>.jsonl`. Mỗi dòng một sự kiện: `received`, `started`, `completed` (kết quả đầy đủ) hoặc `failed` (mã, câu lỗi), và `log` (câu lỗi đầy đủ của OpenAI, traceback lỗi nội bộ). Không có link design.
- **Không** chạy `docker compose down -v`: lệnh này xoá volume, mất hàng đợi.

### 5.3 Máy Debian không dùng Docker

Cần: Debian 12+, quyền sudo, mở cổng 80.

```bash
sudo apt install -y git curl nginx
sudo adduser --system --group --home /var/lib/design-agent design-agent
sudo install -d -o design-agent -g design-agent /webapps/design-agent
sudo -u design-agent git clone -b feat/agent-server <repo> /webapps/design-agent
sudo -u design-agent sh -c 'curl -LsSf https://astral.sh/uv/install.sh | sh'      # uv vào /var/lib/design-agent/.local/bin
sudo -u design-agent sh -c 'cd /webapps/design-agent && ~/.local/bin/uv sync --frozen --no-dev'
sudo -u design-agent mkdir -p /webapps/design-agent/data                              # systemd chỉ cho ghi thư mục này
sudo install -d -m 700 /etc/design-agent
sudo install -m 600 /webapps/design-agent/.env.example /etc/design-agent/agent.env     # rồi điền AGENT_URL=https://agent.inkmotion.asia, khoá
sudo cp /webapps/design-agent/deploy/debian/design-color-agent.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now design-color-agent
```

- File systemd: [`deploy/debian/design-color-agent.service`](../../deploy/debian/design-color-agent.service). Server chỉ nghe 127.0.0.1:8002, tự chạy lại khi lỗi, chỉ ghi được `/webapps/design-agent/data`.
- Nginx nhận HTTP cổng 80 từ lớp HTTPS đứng trước: mục 5.4.
- Tường lửa mở 22, và 80 chỉ cho lớp HTTPS đứng trước.
- **Cài bản mới:** `git pull`, `uv sync --frozen --no-dev`, `sudo systemctl restart design-color-agent`. Lượt đang dở được xếp lại hàng.
- **Quay lui:** `git checkout <commit cũ>`, `uv sync`, restart.

### 5.4 Nginx (Debian, cả khi chạy Docker hay systemd)

Đã chốt 12/12/2026: **vẫn dùng HTTPS, nhưng nginx không giữ SSL**. HTTPS do lớp đứng trước lo (vd. Cloudflare, load balancer của nhà cung cấp); lớp đó chuyển vào nginx bằng HTTP cổng 80, nginx chuyển vào agent ở `127.0.0.1:8002`.

```
InkMotion ──HTTPS──► lớp đứng trước (giữ chứng chỉ) ──HTTP :80──► nginx ──► agent 127.0.0.1:8002
```

File mẫu: [`deploy/debian/nginx-design-agent.conf`](../../deploy/debian/nginx-design-agent.conf): ẩn bản nginx, giới hạn thân 45 MB, chờ agent tối đa 300 giây (POST tải design lúc nhận, `/v1/instant-classifications` có AI chạy trong request).

Chạy bằng root, nginx đã có sẵn trên máy (chi tiết từng bước, sửa, gỡ: ngay trong đầu file mẫu):

```bash
# file mẫu đã đặt server_name agent.inkmotion.asia (agent không ở cổng 8002 thì sửa dòng proxy_pass)
cp /webapps/design-agent/deploy/debian/nginx-design-agent.conf /etc/nginx/sites-available/design-agent
ln -s /etc/nginx/sites-available/design-agent /etc/nginx/sites-enabled/design-agent
nginx -t && systemctl reload nginx          # reload không làm gián đoạn các site khác
curl -s https://agent.inkmotion.asia/health   # đi qua lớp HTTPS đứng trước
```

- `AGENT_URL` của agent đặt `https://agent.inkmotion.asia` (địa chỉ bên ngoài); InkMotion đặt cùng giá trị cho `DESIGN_CLASSIFIER_URL`. Đặt `http://` tới tên miền thì agent từ chối chạy.
- **Cổng 80 chỉ mở cho lớp HTTPS đứng trước** (tường lửa, vd. chỉ dải IP của Cloudflare). Mở cho mọi nơi thì ai cũng gọi thẳng HTTP được, khoá API đi qua mạng không mã hoá.
- Máy chủ đã có nginx cho dự án khác: chỉ thêm file site này, không đụng site khác.
- Log nginx của agent: `/var/log/nginx/design-agent.{access,error}.log`.

## 6. Phía InkMotion

| Việc | Chỗ |
|---|---|
| Adapter gọi agent: `submitClassification`, `getClassification`; `*.mock.ts` | `packages/integrations/src/ai-design-classifier/` |
| Biến môi trường `DESIGN_CLASSIFIER_URL`, `DESIGN_CLASSIFIER_API_KEY` (= `AGENT_API_KEY` của agent môi trường đó; thêm vào `trigger/.env.example`, đặt trên dashboard từng môi trường) | `trigger/` |
| Task `classify-design`: đọc `design_files`, ký link R2 15 phút, chọn màu, gửi lượt phân loại, đợi, ghi kết quả | `trigger/src/trigger/` |
| Gọi task khi một mặt in có file mới và design dùng được | cùng chỗ đang gọi `render-design-thumbnail` |
| Bảng `design_classifications` + RLS + pgTAP | `infra/supabase/migrations/` |
| Nối mã kiểu áo: InkMotion `TEE-G5000` ↔ agent `G5000` | cần chốt (mục 9) |

**Bảng `design_classifications`** (module m05):

| Cột | Ghi chú |
|---|---|
| `design_file_id` → `design_files`, `file_sha256` | mỗi mặt in chấm riêng; file đổi thì kết quả cũ thành cũ |
| `style_code`, `color` | |
| `status`, `label`, `score`, `reason_codes`, `reasons`, `metrics` (jsonb, vài trăm byte) | theo kết quả agent |
| `decision_source`, `rule_version`, `metrics_version`, `prompt_version` (= `ai_review.prompt_version` của màu đó, hiện là p7), `model` (= `ai_review.model`), `agent_classification_id` (= `id` của agent) | |
| `needs_review` | true cho mọi ca giai đoạn đầu |

- Khoá duy nhất `(design_file_id, file_sha256, style_code, color, rule_version, prompt_version)`; ghi bằng upsert.
- Chỉ ghi khi `file_sha256` vẫn là sha256 hiện tại của `design_files`, để kết quả cũ không đè kết quả mới.
- **Kết quả theo cả design:** mỗi màu lấy mức xấu nhất trong các mặt in, tính bằng view.

**Màu gửi chấm:** các màu của kiểu áo thuộc `design_sets.product_type` mà agent có trong `GET /v1/styles`. Cần chốt (mục 9): mọi màu, hay chỉ màu đang có SKU.

## 7. Bảo mật

- **Agent:** không có khoá hay quyền nào vào Supabase hoặc R2 của InkMotion. Chỉ tải đúng link có hạn InkMotion gửi (https, máy chủ trong danh sách, kiểm lại sau chuyển hướng). Không lưu hay log link.
- **Khoá API của agent:**
  - Mọi `/v1/*` cần `Authorization: Bearer <AGENT_API_KEY>`; khai báo trong OpenAPI (`AgentApiKey`) nên `/docs` có nút **Authorize**. Chỉ `/health` không cần khoá (không trả dữ liệu).
  - So khớp thời gian hằng (`hmac.compare_digest`); thiếu khoá, sai kiểu hay sai khoá đều trả cùng một 401.
  - Khoá ngắn hơn 32 ký tự thì server không chạy. Đặt khoá thì không được dùng `--no-auth`; không khoá thì chỉ chạy `--no-auth` trên 127.0.0.1.
- **Bề mặt lộ ra:** `/docs` và `/openapi.json` tắt mặc định (`AGENT_DOCS`), ReDoc luôn tắt. Response có `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`; không gửi header `Server`. Lỗi nội bộ chỉ trả "Lỗi nội bộ của agent", không lộ chi tiết.
- **Mạng:** server chỉ nghe 127.0.0.1 (Docker: cổng publish ở 127.0.0.1); HTTPS do lớp đứng trước nginx (mục 5.4), cổng 80 chỉ mở cho lớp đó; nginx giới hạn thân request 45 MB, agent tự giới hạn file tải lên 40 MB.
- **Container:** người dùng không phải root, hệ thống file chỉ đọc trừ volume dữ liệu, bỏ mọi quyền hệ thống, `no-new-privileges`, giới hạn RAM/CPU.
- **Chưa có:** giới hạn số request theo IP (khoá 32 ký tự ngẫu nhiên nên dò khoá không khả thi; cần thì thêm ở reverse proxy).
- **Gửi cho OpenAI:** chỉ ảnh ghép (design trên nền màu áo) và lời dặn; không link, không tên shop, không id nội bộ. `store: false`.
- **InkMotion ghi bảng gợi ý:** nghiệm thu Bước 7 và P10-T03 yêu cầu quyền chỉ ghi được bảng gợi ý, không dùng service role rộng quyền. Đề xuất (cần PoC): một role Postgres riêng chỉ đọc các cột cần và chỉ ghi `design_classifications` qua một hàm. pgTAP thử ghi `designs`, `listings`, bảng tiền phải bị chặn. Nếu InkMotion giữ service role như các task design hiện có thì phải ghi rõ là **chưa đạt** tiêu chí này.
- **Người dùng:** ai đọc được design thì đọc được gợi ý; không vai nào ghi, sửa hay xoá được.
- **Khoá:** `AGENT_API_KEY` và `OPENAI_API_KEY` nằm trong `/etc/design-agent/agent.env` (chmod 600). Đổi khoá thì đổi cả hai bên.

## 8. Các bước triển khai

| # | Việc | Repo | Xong khi | Trạng thái |
|---|---|---|---|---|
| 1 | Server phân loại qua API: hàng đợi, chống trùng, khoá API, chạy trên máy, file systemd và nginx | design-agent | Test qua; chạy thật trên máy với design thật | **Xong 12/12/2026** (388 test; một lượt phân loại 3 màu xong khoảng 3 giây) |
| 2 | Chạy lại `trace-v0.4` qua OpenAI API (57 ca GPT), so với V2.1 | design-agent | Biết nhãn có lệch không và người duyệt chấp nhận | Chờ OpenAI key |
| 3 | Tan duyệt tài liệu này | — | Duyệt các điểm ở mục 0 và mục 9 | Chờ |
| 4 | Adapter `ai-design-classifier` + mock | inkmotion | Test trên mock: gửi, hỏi lại, lỗi | |
| 5 | `design_classifications` + RLS + pgTAP + quyền ghi riêng | inkmotion | Thử ghi bảng khác bị chặn | |
| 6 | Task `classify-design` + gọi khi có file mới | inkmotion | Chạy với agent trên máy (`pnpm dev:trigger`); chạy lại không trùng dòng; file đổi giữa chừng không ghi kết quả cũ | |
| 7 | Máy Debian + nginx, HTTPS ở lớp đứng trước; Staging gọi được | hạ tầng | `GET /health` qua HTTPS; lượt phân loại từ Staging xong | Chờ chốt máy |
| 8 | Chạy nền trên Staging một thời gian, chỉ ghi bảng | inkmotion | Đo thời gian, tỷ lệ gửi GPT, tỷ lệ lỗi, chi phí; người xem mẫu kết quả | |
| 9 | UI chip (task riêng) | inkmotion | Chỉ làm sau khi agent đạt nghiệm thu và Tan chốt cách hiển thị | |

## 9. Điểm cần chốt

| # | Câu hỏi | Đề xuất |
|---|---|---|
| 1 | Máy chạy server: VPS nào, ai đứng tên (InkMotion để hạ tầng đứng tên công ty HK), ai theo dõi khi sập | Một máy Debian nhỏ đứng tên công ty; tạm thời máy người triển khai |
| 2 | Bỏ Codex, dùng OpenAI API key; key của ai, giới hạn chi phí | Key riêng cho agent, đặt giới hạn chi tiêu trên OpenAI |
| 3 | Phạm vi màu: cả bảng chuẩn hay chỉ màu bán chạy (tài liệu gốc) | Cả bảng chuẩn; chưa có hex thì không chấm |
| 4 | Bảng hex Gildan (FlashPOD) làm chuẩn; hex SPORT GREY, SAND, ORANGE | Tan duyệt |
| 5 | Nối mã kiểu áo `TEE-G5000` ↔ `G5000` | Adapter bỏ phần trước dấu `-`, kèm bảng ánh xạ cho ngoại lệ |
| 6 | GPT xem ảnh phẳng hay mockup | Chốt 15/12/2026: chỉ mockup trơn; màu chưa có mockup thì ca khó không gửi AI |
| 7 | Mặt in, kiểu in DTG/DTF, tone designer khai | Không dùng trong luật; mỗi mặt chấm riêng, gộp theo mức xấu nhất |
| 8 | Khi nào hiện cho seller; có tắt sẵn màu Không hợp không | Chưa hiện cho tới khi đạt nghiệm thu; khi hiện thì chỉ gợi ý, không tự tắt |
| 9 | Thời gian mục tiêu mỗi design (Bước 5 của yêu cầu gốc) | Đo ở bước 8 rồi chốt |
| 10 | Hỏi lại hay gọi lại | **Đã chốt 12/12/2026: chỉ hỏi lại.** Agent không gọi ngược vào InkMotion |

### 5.5 Dùng Codex thay OpenAI API (tuỳ chọn)

Đặt `AGENT_AI_PROVIDER=codex` thì ca khó gửi qua `codex exec` bằng tài khoản ChatGPT đã đăng nhập, không cần `OPENAI_API_KEY`. Lời dặn và model như cũ. Cân nhắc trước ở mục 10.

**Trước khi đăng nhập: bật đăng nhập bằng mã thiết bị** (làm một lần cho tài khoản ChatGPT). Máy chủ không có trình duyệt nên đăng nhập bằng `codex login --device-auth`. Chưa bật thì trang nhập mã báo *"Bật tính năng đăng nhập bằng mã thiết bị cho Codex…"* và nút **Tiếp tục** bị khoá.

1. Mở chatgpt.com bằng tài khoản sẽ dùng cho agent → ảnh đại diện → **Cài đặt** → **Bảo mật và đăng nhập**.
2. Cuộn xuống cuối trang, phần **Bảo mật ứng dụng**, bật **"Bật đăng nhập bằng mã thiết bị cho Codex, Excel, PowerPoint và Word"**. Không phải mục "Ứng dụng xác thực" (đó là MFA).
3. Chạy lại lệnh đăng nhập để lấy mã mới; mã của lần bị từ chối không dùng lại được.

Đăng nhập xong có thể tắt lại; lần sau cần đăng nhập lại (đăng nhập hỏng, máy chủ mới) thì bật lại. Không gửi mã thiết bị cho ai: ai có mã là đăng nhập được vào tài khoản.

**Docker:** build đọc `AGENT_AI_PROVIDER` trong `.env`; là `codex` thì image cài thêm Node và Codex CLI (bản ghim ở `CODEX_VERSION` trong `Dockerfile`). Đăng nhập lưu ở volume `codex-home` (`CODEX_HOME=/app/codex-home`), build lại không mất.

```bash
# .env: AGENT_AI_PROVIDER=codex
docker compose up -d --build
docker compose exec agent codex login --device-auth           # mở link trên máy khác, nhập mã
docker compose exec agent codex login status                  # phải báo đã đăng nhập
curl -s http://127.0.0.1:8002/health                           # ai_provider phải là codex
```

Đăng nhập riêng cho container, không chép `auth.json` từ máy khác: hai nơi cùng làm mới một đăng nhập có thể làm nơi kia bị đăng xuất. Không chạy `docker compose down -v` (xoá cả đăng nhập lẫn hàng đợi).

**systemd:**

```bash
sudo apt install -y nodejs npm bubblewrap                     # Codex chạy sandbox chỉ đọc bằng bubblewrap
sudo npm install -g @openai/codex
sudo -u design-agent -H codex login --device-auth             # mở link trên máy khác, nhập mã; lưu ở /var/lib/design-agent/.codex
sudo -u design-agent -H codex exec --skip-git-repo-check --sandbox read-only "ok"   # phải trả lời được
# /etc/design-agent/agent.env: AGENT_AI_PROVIDER=codex
sudo systemctl restart design-color-agent
curl -s http://127.0.0.1:8002/health                          # ai_provider phải là codex
```

- File systemd cho ghi `/var/lib/design-agent/.codex` để Codex tự làm mới đăng nhập. Đăng nhập hỏng (hết hạn, đổi mật khẩu) thì ca khó trả `status: "error"`, không gán nhãn, tới khi chạy lại `codex login --device-auth`.
- Không có lệnh `codex` trong PATH thì request phân loại nhận **503**, và log lúc khởi động báo trước.
- Lệnh thử báo lỗi user namespace thì kernel chưa cho tạo namespace; bật lại rồi thử lại.

## 10. Codex hay OpenAI API

Mặc định dùng OpenAI API. Codex vẫn chọn được (mục 5.5) nhưng có các hạn chế:


- Codex với đăng nhập ChatGPT là tài khoản cá nhân, có giới hạn lượt: ngày 11–12/12/2026 gói đã hết lượt sau khoảng 400 ảnh và chặn mấy tiếng.
- Codex là agent lập trình: một câu trả lời "ok" tốn 16.860 token vì lời dặn hệ thống của nó. Gọi thẳng API không có phần này.
- Cùng model (`gpt-6.2-sol`) gọi qua API. API không nhận suy luận `none` nên agent dùng `low` (mức thấp nhất API nhận); bước 2 ở mục 8 kiểm cách chấm qua API vẫn khớp.

## 11. Rủi ro

- **Agent chưa đạt nghiệm thu.** Còn lỗi nặng nhóm "gần cùng độ sáng". Ghi gợi ý trước, chưa hiện cho seller.
- **Một server, một máy:** máy sập thì không có gợi ý mới. Task phía InkMotion thử lại và không ảnh hưởng form. Máy cá nhân chỉ dùng tạm.
- **Đổi sang OpenAI API** có thể làm nhãn GPT khác Codex dù cùng model (bước 2).
- **Chạy bằng Codex** thì phụ thuộc một tài khoản ChatGPT cá nhân: hết lượt hay đăng nhập hỏng là mọi ca khó lỗi tới khi có người xử lý.
- **Nền đặc:** code đo được nhưng luật v4.2 không dùng. Khoảng 2% design (14/708) có nền đặc; ca nền đặc không có điểm nào gần màu áo thì code có thể cho Hợp mà không gửi GPT. Đã ghi nhận, chưa sửa (người quyết 12/12/2026).
- **Bảng hex sai** thì mọi số đo sai theo. Bảng phải được duyệt và có phiên bản.

### Phương án phụ: nhúng code vào InkMotion

Viết lại phần đo và luật (khoảng 450 dòng) bằng TypeScript trong `packages/media`, có test đối chiếu với bản Python; GPT qua adapter OpenAI của InkMotion. Không phải nuôi server, nhưng phải giữ hai bản code khớp nhau mỗi lần đổi luật. Chỉ cân nhắc khi luật đã ổn định và không muốn nuôi server riêng.
