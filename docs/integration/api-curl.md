# API agent phân loại design theo màu áo: lệnh curl cho InkMotion

> Bản API: `v1` (agent 0.5.0, luật v4.2, lời dặn AI p7 trên mockup trơn, model `gpt-6.2-sol`). Đi kèm [nhung-agent-vao-inkmotion.md](nhung-agent-vao-inkmotion.md), mục 4.
> Agent **chỉ gợi ý**, chưa đạt nghiệm thu: ghi vào bảng gợi ý, chưa hiện cho seller.

## 0. Chuẩn bị

```bash
export DESIGN_CLASSIFIER_URL="https://agent.inkmotion.asia"   # = AGENT_URL bên agent; chạy thử trên máy: http://127.0.0.1:8002
export DESIGN_CLASSIFIER_API_KEY="<khoá được cấp>"        # bên agent gửi riêng; không dán vào chat, ticket hay commit
```

**Khoá API**
- Bên agent tạo và gửi riêng qua kênh bí mật (trình quản lý mật khẩu), **mỗi môi trường một khoá** (staging, production). Khoá là chuỗi ngẫu nhiên 43 ký tự `A–Z a–z 0–9 - _`.
- Phía InkMotion đặt trong biến môi trường `DESIGN_CLASSIFIER_API_KEY` (dashboard Trigger.dev từng môi trường), không ghi vào code.
- Gửi trong header `Authorization: Bearer <khoá>` ở mọi đường dẫn `/v1/*`. Chỉ `/health` không cần khoá.
- Lộ khoá hay đổi khoá: bên agent tạo khoá mới, khởi động lại agent, gửi khoá mới; khoá cũ hết dùng ngay.

**Quy ước chung**
- Thân request và response là JSON UTF-8. Thời gian dạng ISO 8601 UTC, có `Z`.
- Mọi lỗi cùng một dạng `{"error": {"code", "message", "details"?}}`. **Phân loại lỗi bằng `error.code`**, không đọc `message` (câu tiếng Việt cho người đọc, có thể đổi).
- **Thời gian chờ phía gọi:** `POST /v1/design-classifications`, `POST /v1/title-suggestions` và `POST /v1/listing-drafts` tải design ngay khi nhận nên có thể mất tới ~60 giây với file lớn hay máy chủ ảnh chậm; đặt timeout **90 giây**. Các đường dẫn khác: 10 giây.

| Đường dẫn | Dùng khi |
|---|---|
| `GET /health` | Kiểm agent sống và đang chạy bản luật nào |
| `GET /v1/styles` | Lấy mã kiểu áo và tên màu agent kiểm được |
| `POST /v1/color-shortlists` | **Chọn sơ bộ màu khi tạo mockup**: màu bán chạy trừ màu design chìm rõ, trả ngay (mục 2b) |
| `POST /v1/design-classifications` | **Gửi một lượt phân loại** (tải design ngay, chấm nền, trả 202) |
| `GET /v1/design-classifications/{classification_id}` | **Hỏi lại kết quả** |
| `POST /v1/title-suggestions` | **Gửi một lượt gợi ý title** TikTok Shop US (trả 202, mục 9) |
| `GET /v1/title-suggestions/{suggestion_id}` | **Hỏi lại title** |
| `POST /v1/listing-drafts`, `GET /v1/listing-drafts/{draft_id}` | **Tạo bản nháp listing** (trả 202, mục 10) |
| `POST /v1/instant-classifications` | Chỉ để người thử bằng tay: tải PNG lên, đợi kết quả ngay. Hệ thống không dùng |

## 1. Kiểm agent sống

```bash
curl -s "$DESIGN_CLASSIFIER_URL/health"
```

```json
{"status": "ok", "version": "0.5.0", "rule_version": "v4.2", "prompt_version": "p7", "ai_model": "gpt-6.2-sol", "ai_provider": "openai", "metrics_version": "m2", "title_rule_version": "v1", "title_prompt_version": "p2"}
```

Ghi `rule_version` và `prompt_version` cùng kết quả: hai số này đổi nghĩa là agent đổi luật hoặc lời dặn AI, nên chấm lại. `prompt_versions` cho biết bản nào dùng cho loại ảnh nào; mỗi màu AI đã xem ghi bản thật sự đã dùng ở `ai_review.prompt_version`. `ai_model` là model GPT agent dùng cho ca khó, `ai_provider` là đường gọi (`openai` hoặc `codex`); mỗi màu AI đã xem cũng ghi model trong `ai_review.model`.

## 2. Kiểu áo và màu kiểm được

```bash
curl -s "$DESIGN_CLASSIFIER_URL/v1/styles" -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY"
```

```json
{
  "G18000": ["ANTIQUE CHERRY RED", "ASH GREY", "BLACK", "…"],
  "G5000": ["ANTIQUE CHERRY RED", "…", "BLACK", "…", "SAND", "…", "WHITE", "YELLOW HAZE"],
  "…": []
}
```

Hiện có 13 mã: Gildan `G5000`, `G5000B`, `G2200`, `G2400`, `G18000`, `G18000B`, `G18500`, `G18500B`; Comfort Colors `C1717`, `C1566`; Bella Canvas `B1010`; Colortone `CT1300`; túi `OAD113`. Mã InkMotion `TEE-G5000` phải đổi thành `G5000` trước khi gửi (điểm cần chốt).

## 2b. Chọn sơ bộ màu khi tạo mockup

Gửi **một mặt design** (thường là mặt trước) và kiểu áo. Agent đo design trên các màu bán chạy của kiểu áo đó, **bỏ màu
code đo là design chìm rõ**, giữ tối đa `limit` màu theo thứ tự bán chạy. Chỉ dùng code, không gọi AI, **trả ngay**
(2–6 giây với file 4500 × 5400): đặt timeout 90 giây như lượt phân loại vì agent tải design lúc nhận.

```bash
curl -s --max-time 90 -X POST "$DESIGN_CLASSIFIER_URL/v1/color-shortlists" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"design_url": "https://<account>.r2.cloudflarestorage.com/<bucket>/designs/<id>/front.png?X-Amz-Signature=…",
       "style_code": "G18000", "limit": 10}'
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `design_url` | có | Như mục 3 |
| `style_code` | có | Kiểu áo có bảng màu bán chạy: `G5000`, `G5000B`, `G18000`, `G18000B`, `G18500`, `G18500B`, `C1717`. Kiểu khác trả 400 kèm danh sách |
| `limit` | không (mặc định 10) | 1–20 màu |

```json
{"run_id": "20261213T110204Z-api-0014ff0f64a041f8", "run_at": "2026-12-13T11:02:04Z", "design_id": "0014ff0f64a041f8",
 "style_code": "G18000", "limit": 10, "rule_version": "v4.2", "shortlist_version": "s1",
 "selected_colors": ["DARK CHOCOLATE", "BLACK", "INDIGO BLUE", "FOREST GREEN", "DARK HEATHER", "LIGHT PINK", "RED",
                     "MILITARY GREEN", "CHARCOAL", "MAROON"],
 "excluded_colors": [{"color": "SAND", "reason_codes": ["tuong_phan_thap_vung_lon"],
                      "reasons": ["53% phần in gần cùng độ sáng với áo SAND và lộ ra nền áo, dễ bị lẫn"]},
                     {"color": "SPORT GREY", "reason_codes": ["tuong_phan_thap_vung_lon"], "reasons": ["…"]}],
 "spare_colors": ["ASH GREY", "WHITE", "NAVY"],
 "colors": [{"color": "DARK CHOCOLATE", "status": "needs_vision", "…": "…"}]}
```

- `selected_colors`: đưa vào bước kiểm kỹ (mục 3, `colors`) rồi gen mockup.
- `excluded_colors`: màu bán chạy bị bỏ, kèm lý do để hiện cho người dùng nếu họ muốn thêm lại.
- `spare_colors`: màu bán chạy không bị bỏ nhưng vượt `limit`.
- Thứ tự là thứ tự bán chạy, **không phải** điểm Hợp: nhãn Hợp chưa đủ tin để xếp hạng (review 12/12).
- Màu người dùng tự thêm sau bước này thì gen mockup thẳng, không cần gọi lại agent.

## 3. Gửi một lượt phân loại

Mỗi **mặt in** là một lượt phân loại. Gửi link có hạn của file PNG (vd. link R2 ký sẵn), mã kiểu áo và danh sách màu.

```bash
curl -s --max-time 90 -X POST "$DESIGN_CLASSIFIER_URL/v1/design-classifications" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: <design_file_id>:<sha256>:G5000:BLACK,SAND,WHITE" \
  -d '{
    "design_url": "https://<account>.r2.cloudflarestorage.com/<bucket>/designs/<id>/front.png?X-Amz-Signature=…",
    "style_code": "G5000",
    "colors": ["WHITE", "SAND", "BLACK"]
  }'
```

Body chỉ có 3 trường dưới; ca khó **luôn** gửi AI xem design trên mockup trơn (không còn trường `ai_review`, đổi 15/12); **trường khác bị từ chối (422)** để gõ sai tên không bị bỏ qua lặng lẽ.

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `design_url` | có | Link PNG đem in, `https` bất kỳ (không nhận địa chỉ mạng nội bộ). Agent **tải ngay lúc nhận** nên link có hạn vài phút là đủ; agent **không lưu link** |
| `style_code` | có | Mã kiểu áo trong `GET /v1/styles` |
| `colors` | có | 1–20 tên màu trong `GET /v1/styles` của kiểu áo đó; không phân biệt hoa thường |

| Header | |
|---|---|
| `Idempotency-Key` | Nên gửi; tối đa 200 ký tự. Đề xuất `<design_file_id>:<sha256>:<style_code>:<màu đã sắp xếp>`. Gửi lại cùng khoá với **cùng file, kiểu áo, màu** thì nhận lại lượt cũ (**200**), không chấm lại, không tốn lượt AI, **kể cả khi link đã ký lại khác**. Cùng khoá mà khác file, kiểu áo hay màu thì **409** |

Agent kiểm kiểu áo, màu, AI sẵn sàng rồi **tải design ngay**. Sai hoặc không tải được thì trả lỗi luôn (mục 6), không xếp hàng; tải được thì trả **202** (lượt mới) hoặc **200** (đã có, cùng `Idempotency-Key`):

```json
{"id": "10f39e0528704abeb38fdcfdfd268811", "status": "queued",
 "created_at": "2026-12-12T03:00:22.934Z", "started_at": null, "finished_at": null, "result": null, "error": null}
```

Lưu `id` lại: dùng để hỏi kết quả, và để bên agent tra nhật ký khi có lỗi (mục 7).

## 4. Hỏi lại kết quả

```bash
curl -s "$DESIGN_CLASSIFIER_URL/v1/design-classifications/10f39e0528704abeb38fdcfdfd268811" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY"
```

`status`: `queued` → `running` → `completed` hoặc `failed`. Hỏi lại cách nhau khoảng 5 giây (trong task Trigger.dev dùng `wait.for`), tối đa khoảng 10 phút. Đo thật: phần code chấm xong trong 1–3 giây; mỗi màu gửi AI thêm khoảng 3–12 giây, các màu chạy lần lượt.

Ví dụ đã xong (kết quả thật; WHITE code tự quyết, BLACK là ca khó AI quyết):

```json
{
  "id": "10f39e0528704abeb38fdcfdfd268811",
  "status": "completed",
  "created_at": "2026-12-12T03:00:22.934Z",
  "started_at": "2026-12-12T03:00:22.941Z",
  "finished_at": "2026-12-12T03:00:28.539Z",
  "result": {
    "run_id": "20261212T030028Z-api-887d5bfd6f32027c",
    "run_at": "2026-12-12T03:00:28Z",
    "design_id": "887d5bfd6f32027c",
    "style_code": "G5000",
    "rule_version": "v4.2",
    "colors": [
      {
        "color": "BLACK", "status": "completed", "label": "khong_hop", "score": 2,
        "reason_codes": ["chim_net_chinh"],
        "reasons": ["Hai dòng chữ chính “Mom” và “Class of 2027” có nét xám tối chìm vào nền áo đen, phải nhìn kỹ mới đọc được."],
        "decision_source": "ai_review", "seller_view": "khong_hien", "note": null,
        "metrics": {"delta_e": 54.59, "submerged_area_percent": 20.32, "exposed_percent": 0.26, "has_opaque_background": false},
        "ai_review": {"prompt_version": "p7", "model": "gpt-6.2-sol", "latency_ms": 3102}
      },
      {
        "color": "WHITE", "status": "completed", "label": "hop", "score": 7.1,
        "reason_codes": [], "reasons": [],
        "decision_source": "code", "seller_view": "khong_hien", "note": null,
        "metrics": {"delta_e": 32.24, "submerged_area_percent": 8, "exposed_percent": 0.12, "has_opaque_background": false},
        "ai_review": null
      }
    ]
  },
  "error": null
}
```

**Đọc kết quả từng màu:**

| Trường | Giá trị |
|---|---|
| `status` | `completed`: có nhãn. `needs_vision`: ca khó chưa gửi AI vì màu đó chưa có mockup trơn (`note` nói rõ). `error`: AI lỗi hoặc trả lời sai, **không có nhãn**, các màu khác vẫn có kết quả; `note` nói lý do. `unknown_color`: màu không có trong bảng màu chuẩn của kiểu áo, agent bỏ qua, không nhãn, `metrics` null (từ 16/12; trước đó cả request bị 400) |
| `label` | `hop` (Hợp), `can_nhac` (Cân nhắc), `khong_hop` (Không hợp); `null` khi chưa có nhãn |
| `score` | 0–10: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10 |
| `reasons`, `reason_codes` | Tối đa 3 lý do tiếng Việt và mã lý do; màu Hợp thường để trống |
| `decision_source` | `code` (luật tự quyết) hoặc `ai_review` (AI xem design trên mockup trơn quyết) |
| `seller_view` | **Hiện gì cho seller.** Agent đang chạy ngầm (chưa qua nghiệm thu): chỉ `canh_bao` (code đo chìm rõ: `decision_source = code`, `label = khong_hop`) được hiện, kèm `reasons`. `khong_hien`: không hiện nhãn, chip hay điểm của màu đó, **kể cả Hợp**; vẫn lưu để đối chiếu |
| `note` | Ghi chú khi chưa có nhãn, vd. `Chưa chấm được: RateLimitError 429 …` |
| `metrics` | Số đo để tra lại; lưu jsonb, không cần hiện |
| `ai_review` | Chỉ có khi màu đó đã gửi AI: bản lời dặn, model, thời gian chờ AI |

`design_id` là 16 ký tự đầu sha256 của file design: cùng file thì cùng `design_id`.

**Lượt phân loại hỏng sau khi đã nhận** (`status: "failed"`, hiếm vì design đã tải lúc nhận):

```json
{"id": "…", "status": "failed", "result": null,
 "error": {"code": "internal_error", "message": "Lỗi nội bộ của agent"}, "…": "…"}
```

`error.code`: `internal_error`, hoặc `download_failed` khi file đã tải bị mất trên máy agent (gửi lại với **khoá chống trùng mới**). Gửi `id` cho bên agent để tra (mục 7).

## 5. Gửi rồi đợi kết quả trong một lệnh (để thử)

Cần `jq` (`brew install jq` / `apt install jq`). Hỏi lại tối đa 60 lần, cách 5 giây (5 phút).

```bash
ID=$(curl -s --max-time 90 -X POST "$DESIGN_CLASSIFIER_URL/v1/design-classifications" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" -H "Content-Type: application/json" \
  -d '{"design_url": "<link PNG>", "style_code": "G5000", "colors": ["BLACK", "WHITE"]}' | jq -r .id)

for i in $(seq 60); do
  STATUS=$(curl -s "$DESIGN_CLASSIFIER_URL/v1/design-classifications/$ID" \
    -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" | jq -r .status)
  [ "$STATUS" = completed ] || [ "$STATUS" = failed ] && break
  sleep 5
done

curl -s "$DESIGN_CLASSIFIER_URL/v1/design-classifications/$ID" -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  | jq '{id, status, error, colors: [.result.colors[]? | {color, status, label, score, decision_source, seller_view, reasons, note}]}'
```

`ID` rỗng hoặc `null` nghĩa là POST bị từ chối: chạy lại lệnh POST bỏ `| jq -r .id` để xem lỗi.

## 6. Lỗi

```json
{"error": {"code": "invalid_input", "message": "NAVYY, PINKK không có trong bảng màu chuẩn của G5000. Chọn: …"}}
{"error": {"code": "download_failed", "message": "Tải design lỗi: máy chủ trả 403"}}
{"error": {"code": "invalid_input", "message": "Request sai định dạng",
           "details": [{"code": "invalid_input", "target": "style_code", "message": "Field required"},
                       {"code": "invalid_input", "target": "callback_url", "message": "Extra inputs are not permitted"}]}}
```

| HTTP | `error.code` | Khi nào | Bên gọi làm gì |
|---|---|---|---|
| 400 | `invalid_input` | Link không phải `https`, trỏ vào mạng nội bộ, tên miền không có, hoặc không phải file PNG; kiểu áo không có trong bảng chuẩn, hoặc **không màu nào** có trong bảng chuẩn (màu lạ lẫn trong màu đúng thì chỉ bị bỏ qua: `status: unknown_color`) | Sửa request; không thử lại |
| 400 | `style_paused` | Chỉ `/v1/listing-drafts`: mã áo đang bị chặn (C1567 ngừng bán, C1566 chưa duyệt) | Báo người dùng chọn áo khác; không thử lại |
| 401 | `unauthorized` | Thiếu hoặc sai khoá | Kiểm `DESIGN_CLASSIFIER_API_KEY` của môi trường đó; không thử lại |
| 404 | `not_found` | Không có lượt phân loại này, hoặc sai đường dẫn | Không thử lại |
| 409 | `idempotency_conflict` | `Idempotency-Key` đã dùng cho file, kiểu áo hay màu khác | Dùng khoá khác cho request khác |
| 422 | `invalid_input` | Thiếu trường, sai kiểu, có trường lạ; `details[].target` là trường sai (không nhắc lại giá trị gửi lên) | Sửa request |
| 502 | `download_failed` | Không tải được design: máy chủ ảnh trả 403/404 (link hết hạn), lỗi, hết giờ, file cụt. `message` nói lý do, không chứa link | 403/404: ký link mới rồi gửi lại, **cùng `Idempotency-Key`**; lỗi mạng: thử lại có giãn cách |
| 503 | `ai_unavailable` | Agent chưa có khoá AI (hoặc chưa có lệnh `codex`) | Thử lại sau; báo bên agent |
| 500 | `internal_error` | Lỗi nội bộ của agent | Thử lại có giãn cách; quá 3 lần thì báo bên agent |
| 502/503/504 từ reverse proxy, lỗi mạng, hết timeout | (không có thân JSON) | Agent tắt, đang khởi động lại, hoặc tải design quá lâu | Thử lại có giãn cách, **cùng `Idempotency-Key`** |

## 7. Báo lỗi cho bên agent

Agent ghi nhật ký riêng cho từng lượt phân loại theo `id`: lúc nhận, lúc bắt đầu, kết quả đầy đủ hoặc lỗi, câu lỗi đầy đủ của AI. Khi lượt `failed`, màu có `status: "error"`, hay kết quả lạ, gửi bên agent:

- `id` lượt phân loại (vd. `10f39e0528704abeb38fdcfdfd268811`);
- thời điểm gửi, `style_code`, màu bị lỗi;
- **không** gửi khoá API hay link design có chữ ký.

Request bị từ chối ngay lúc gửi (400, 422, 502) chưa có `id`: gửi thời điểm và `error.code`, `message`.

## 8. Thử bằng tay với file trên máy (không dùng cho hệ thống)

```bash
curl -s --max-time 120 -X POST "$DESIGN_CLASSIFIER_URL/v1/instant-classifications" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  -F "file=@front.png;type=image/png" -F "style_code=G5000" -F "colors=BLACK" -F "colors=WHITE"
```

Trả thẳng phần `result` (cùng dạng mục 4), không qua hàng đợi. Trang thử API `/docs` chỉ bật trên máy chạy thử (`AGENT_DOCS=true`), máy chủ thật tắt.

## 9. Gợi ý title TikTok Shop US

> **Chưa kiểm chất lượng** (chưa chấm mù vòng nào): chỉ thử nội bộ, chưa mở cho seller. Luật và các điểm còn lệch với quy định
> của TikTok: [luat.md](../../agents/title_writer/references/luat.md).

Hướng dẫn nối vào InkMotion: [nhung-title-vao-inkmotion.md](nhung-title-vao-inkmotion.md).

AI xem design, viết 3 title; code kiểm từng title theo luật. Gửi rồi hỏi lại như lượt phân loại, hàng đợi riêng.

```bash
curl -s --max-time 90 -X POST "$DESIGN_CLASSIFIER_URL/v1/title-suggestions" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: <design_file_id>:<sha256>:title:1" \
  -d '{"design_url": "<link PNG>", "product_type": "tshirt", "material": "100% cotton",
       "occasion": "Christmas", "niche": "dog mom", "personalization": "no"}'

curl -s "$DESIGN_CLASSIFIER_URL/v1/title-suggestions/<id>" -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY"
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `design_url` | có | Như mục 3 |
| `product_type` | có | `tshirt`, `sweatshirt`, `hoodie`, `tank`, `longsleeve` |
| `material` | | Vd. `100% cotton`. Không gửi thì title không được ghi chất liệu |
| `blank_brand` | | Hãng phôi thật. Không gửi thì title không được ghi hãng |
| `personalization` | | `yes`, `no`, `unknown` (mặc định): khách đặt chữ riêng được không |
| `main_keyword` | | Keyword chính nên dùng. Title nào thiếu nguyên cụm này thì **bị loại** |
| `keywords` | | Tối đa 20 keyword phụ |
| `original_title` | | Có thì viết lại title này (tối đa 500 ký tự), không có thì viết mới |
| `style_code`, `audience`, `occasion`, `niche`, `design_name` | | Thông tin thêm cho AI |

Các trường chữ khác tối đa 120 ký tự và không được chứa link. Trường lạ bị từ chối (422).

**Kết quả** (rút gọn từ một lượt chạy thật 23/12/2026):

```json
{"id": "…", "status": "completed", "error": null,
 "result": {
   "design_id": "<sha256>", "mode": "rewrite", "needs_review": false, "note": null, "attempt_count": 1,
   "rule_version": "v1", "prompt_version": "p2", "ai_model": "gpt-6.2-sol", "latency_ms": 18761.3,
   "titles": [
     {"rank": 1, "title": "Funny Dog Christmas Hoodie, The Dog Is My Favorite Graphic Pullover, Snowman and Gingerbread Cookie Print, Holiday Gift for Dog Lovers",
      "char_count": 134, "length_group": "short", "main_keyword": "…", "passed": true, "severe": false, "violations": []}
   ]}}
```

- `titles`: 3 title, tốt nhất trước. **Chỉ đưa seller chọn title có `passed: true`**; title `passed: false` vẫn trả để đối chiếu.
- `needs_review: true`: không title nào qua luật, seller tự viết.
- `violations[].level`: `error` (bị loại), `warning` (nên xem lại), `hint` (gợi ý). `message` là câu tiếng Việt cho seller.
- `status: "failed"` với `ai_unavailable`: AI lỗi giữa chừng, gửi lại với **khoá chống trùng mới**.
- Muốn seller bấm "gợi ý lại" thì đổi số cuối của `Idempotency-Key`; cùng khoá sẽ nhận lại kết quả cũ.
- Đo thật 3 lượt qua Codex: 17–19 giây mỗi lượt. Title bị loại hết phải viết lại thì lâu hơn. Hỏi lại cách 5 giây, tối đa 10 phút.
- Lỗi HTTP như mục 6.

## 10. Tạo bản nháp listing

```bash
curl -s --max-time 90 -X POST "$DESIGN_CLASSIFIER_URL/v1/listing-drafts" \
  -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: <design_file_id>:<sha256>:listing:1" \
  -d '{"title": "Mama Bear Comfort Colors Shirt", "design_url": "<link PNG>", "product_type": "tshirt"}'

curl -s "$DESIGN_CLASSIFIER_URL/v1/listing-drafts/<id>" -H "Authorization: Bearer $DESIGN_CLASSIFIER_API_KEY"
```

`product_type`: `tshirt`, `sweatshirt`, `hoodie`. Một lượt mất khoảng 3–5 phút. Từng trường, cách chọn mã áo và màu, danh sách mã bị chặn:
[api-tao-listing.md](api-tao-listing.md).
