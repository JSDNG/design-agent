# API agent phân loại design theo màu áo: lệnh curl cho InkMotion

> Bản API: `v1` (agent 0.3.0, luật v4.2, lời dặn AI p6). Đi kèm [nhung-agent-vao-inkmotion.md](nhung-agent-vao-inkmotion.md), mục 4.
> Agent **chỉ gợi ý**, chưa đạt nghiệm thu: ghi vào bảng gợi ý, chưa hiện cho seller.

## 0. Chuẩn bị

```bash
export AGENT_URL="https://<tên miền agent>"     # chạy thử trên máy: http://127.0.0.1:8000
export AGENT_API_KEY="<khoá được cấp>"           # gửi riêng, không dán vào chat hay commit
```

- Mọi đường dẫn `/v1/*` cần header `Authorization: Bearer $AGENT_API_KEY`. Chỉ `/health` không cần.
- Thân request và response là JSON UTF-8. Thời gian dạng ISO 8601 UTC, có `Z`.
- Mọi lỗi cùng một dạng `{"error": {"code", "message", "details"?}}`. **Phân loại lỗi bằng `error.code`**, không đọc `message` (câu tiếng Việt cho người đọc, có thể đổi).

| Đường dẫn | Dùng khi |
|---|---|
| `GET /health` | Kiểm agent sống và đang chạy bản luật nào |
| `GET /v1/styles` | Lấy mã kiểu áo và tên màu agent kiểm được |
| `POST /v1/design-classifications` | **Gửi một lượt phân loại** (chạy nền, trả 202 ngay) |
| `GET /v1/design-classifications/{classification_id}` | **Hỏi lại kết quả** |
| `POST /v1/instant-classifications` | Chỉ để người thử bằng tay: tải PNG lên, đợi kết quả ngay. Hệ thống không dùng |

## 1. Kiểm agent sống

```bash
curl -s "$AGENT_URL/health"
```

```json
{"status": "ok", "version": "0.3.0", "rule_version": "v4.2", "prompt_version": "p6", "ai_model": "gpt-6.2-sol", "metrics_version": "m2"}
```

Ghi `rule_version` và `prompt_version` cùng kết quả. Hai số này đổi nghĩa là agent đổi luật hoặc lời dặn AI, nên chấm lại. `ai_model` là model GPT agent dùng cho ca khó; mỗi màu AI đã xem cũng ghi model trong `ai_review.model`.

## 2. Kiểu áo và màu kiểm được

```bash
curl -s "$AGENT_URL/v1/styles" -H "Authorization: Bearer $AGENT_API_KEY"
```

```json
{
  "G18000": ["ANTIQUE CHERRY RED", "ASH GREY", "BLACK", "…"],
  "G5000": ["ANTIQUE CHERRY RED", "…", "BLACK", "…", "SAND", "…", "WHITE", "YELLOW HAZE"],
  "…": []
}
```

Hiện có 9 kiểu áo Gildan: `G5000`, `G5000B`, `G5000L`, `G2200`, `G2400`, `G18000`, `G18000B`, `G18500`, `G18500B`. Mã InkMotion `TEE-G5000` phải đổi thành `G5000` trước khi gửi (điểm cần chốt).

## 3. Gửi một lượt phân loại

Mỗi **mặt in** là một lượt phân loại. Gửi link R2 có hạn của file PNG, mã kiểu áo và danh sách màu.

```bash
curl -s -X POST "$AGENT_URL/v1/design-classifications" \
  -H "Authorization: Bearer $AGENT_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: <design_file_id>:<sha256>:G5000:BLACK,SAND,WHITE" \
  -d '{
    "design_url": "https://<account>.r2.cloudflarestorage.com/<bucket>/designs/<id>/front.png?X-Amz-Signature=…",
    "style_code": "G5000",
    "colors": ["WHITE", "SAND", "BLACK"],
    "ai_review": true
  }'
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `design_url` | có | Link PNG đem in, `https` bất kỳ (không nhận địa chỉ mạng nội bộ). Agent **tải ngay lúc nhận** nên link có hạn vài phút là đủ; agent **không lưu link** |
| `style_code` | có | Mã kiểu áo trong `GET /v1/styles` |
| `colors` | có | 1–20 tên màu trong `GET /v1/styles` của kiểu áo đó; không phân biệt hoa thường |
| `ai_review` | không (mặc định `false`) | `true`: ca code chưa quyết được thì gửi ảnh ghép cho AI xem. `false`: ca khó trả `needs_vision`, không nhãn |

| Header | |
|---|---|
| `Idempotency-Key` | Nên gửi; tối đa 200 ký tự. Gửi lại cùng khoá và cùng request thì nhận lại lượt phân loại cũ (**200**), không chấm lại, không tốn lượt AI; cùng khoá mà khác request thì **409**. Đề xuất `<design_file_id>:<sha256>:<style_code>:<màu đã sắp xếp>` |

Trả **202** (lượt mới) hoặc **200** (đã có, cùng `Idempotency-Key`):

```json
{"id": "6d94a4f28ec4404fb566c26a59e5913f", "status": "queued",
 "created_at": "2026-12-12T02:11:17.940Z", "started_at": null, "finished_at": null, "result": null, "error": null}
```

Agent kiểm kiểu áo, màu, `ai_review` rồi **tải design ngay lúc nhận** (POST mất thêm vài giây). Sai hoặc không tải được thì trả lỗi luôn (mục 6), không xếp hàng; tải được mới trả 202. Trường lạ (vd. gõ sai tên) bị từ chối (**422**).

## 4. Hỏi lại kết quả

```bash
curl -s "$AGENT_URL/v1/design-classifications/6d94a4f28ec4404fb566c26a59e5913f" -H "Authorization: Bearer $AGENT_API_KEY"
```

`status`: `queued` → `running` → `completed` hoặc `failed`. Hỏi lại cách nhau khoảng 5 giây (trong task Trigger.dev dùng `wait.for`). Lượt phân loại không gửi AI thường xong trong 3–10 giây; mỗi màu gửi AI thêm khoảng 5–12 giây, các màu chạy lần lượt.

Ví dụ đã xong (kết quả thật, `ai_review: false`):

```json
{
  "id": "6d94a4f28ec4404fb566c26a59e5913f",
  "status": "completed",
  "created_at": "2026-12-12T02:11:17.940Z",
  "started_at": "2026-12-12T02:11:17.942Z",
  "finished_at": "2026-12-12T02:11:27.205Z",
  "result": {
    "run_id": "…",
    "run_at": "…",
    "design_id": "<sha256 của file>",
    "style_code": "G5000",
    "rule_version": "v4.2",
    "colors": [
      {"color": "WHITE", "status": "completed", "label": "hop", "score": 7.3, "reason_codes": [], "reasons": [],
       "decision_source": "code", "note": null,
       "metrics": {"delta_e": 0.0, "submerged_area_percent": 0.0, "exposed_percent": 0.0, "has_opaque_background": false},
       "ai_review": null},
      {"color": "SAND", "status": "completed", "label": "hop", "score": 7.3, "…": "…"},
      {"color": "BLACK", "status": "needs_vision", "label": null, "score": null, "decision_source": null,
       "note": "…", "…": "…"}
    ]
  },
  "error": null
}
```

Một màu do AI quyết (`ai_review: true`):

```json
{"color": "BLACK", "status": "completed", "label": "can_nhac", "score": 5, "reason_codes": ["chim_vien_manh"],
 "reasons": ["…"], "decision_source": "ai_review", "ai_review": {"prompt_version": "p6", "model": "gpt-6.2-sol", "latency_ms": 8000}, "…": "…"}
```

**Đọc kết quả từng màu:**

| Trường | Giá trị |
|---|---|
| `status` | `completed`: có nhãn. `needs_vision`: ca khó, chưa gửi AI (`ai_review: false`). `error`: AI lỗi hoặc trả lời sai, **không có nhãn**, các màu khác vẫn có kết quả |
| `label` | `hop` (Hợp), `can_nhac` (Cân nhắc), `khong_hop` (Không hợp); `null` khi chưa có nhãn |
| `score` | 0–10: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10 |
| `reasons`, `reason_codes` | Tối đa 3 lý do tiếng Việt và mã lý do |
| `decision_source` | `code` (luật tự quyết) hoặc `ai_review` (AI xem ảnh ghép quyết) |
| `metrics` | Số đo để tra lại; lưu jsonb, không cần hiện |

**Lượt phân loại hỏng sau khi đã nhận** (`status: "failed"`, hiếm vì design đã tải lúc nhận):

```json
{"id": "…", "status": "failed", "result": null,
 "error": {"code": "internal_error", "message": "Lỗi nội bộ của agent"}, "…": "…"}
```

`error.code`: `internal_error`, hoặc `download_failed` khi file đã tải bị mất trên máy agent (gửi lại với **khoá chống trùng mới**).

## 5. Gửi rồi đợi kết quả trong một lệnh (để thử)

Cần `jq` (`brew install jq` / `apt install jq`). Hỏi lại tối đa 60 lần, cách 5 giây (5 phút).

```bash
ID=$(curl -s -X POST "$AGENT_URL/v1/design-classifications" \
  -H "Authorization: Bearer $AGENT_API_KEY" -H "Content-Type: application/json" \
  -d '{"design_url": "<link PNG>", "style_code": "G5000", "colors": ["BLACK", "WHITE"]}' | jq -r .id)

for i in $(seq 60); do
  STATUS=$(curl -s "$AGENT_URL/v1/design-classifications/$ID" -H "Authorization: Bearer $AGENT_API_KEY" | jq -r .status)
  [ "$STATUS" = completed ] || [ "$STATUS" = failed ] && break
  sleep 5
done

curl -s "$AGENT_URL/v1/design-classifications/$ID" -H "Authorization: Bearer $AGENT_API_KEY" \
  | jq '{status, error, colors: [.result.colors[]? | {color, status, label, score, decision_source, reasons}]}'
```

## 6. Lỗi

```json
{"error": {"code": "invalid_input", "message": "NAVYY không có trong bảng màu chuẩn của G5000. Chọn: …"}}
{"error": {"code": "invalid_input", "message": "Request sai định dạng",
           "details": [{"code": "invalid_input", "target": "style_code", "message": "Field required"},
                       {"code": "invalid_input", "target": "colors",
                        "message": "List should have at least 1 item after validation, not 0"}]}}
```

| HTTP | `error.code` | Khi nào | Bên gọi làm gì |
|---|---|---|---|
| 400 | `invalid_input` | Link không phải `https`, trỏ vào mạng nội bộ, tên miền không có, hoặc không phải file PNG; kiểu áo hay màu không có trong bảng chuẩn | Sửa request; không thử lại |
| 401 | `unauthorized` | Thiếu hoặc sai khoá | Kiểm `COLOR_AGENT_KEY`; không thử lại |
| 404 | `not_found` | Không có lượt phân loại này, hoặc sai đường dẫn | Không thử lại |
| 409 | `idempotency_conflict` | `Idempotency-Key` đã dùng cho request khác | Dùng khoá khác cho request khác |
| 422 | `invalid_input` | Thiếu trường, sai kiểu, có trường lạ; `details[].target` là trường sai (không nhắc lại giá trị gửi lên) | Sửa request |
| 502 | `download_failed` | Không tải được design: máy chủ ảnh trả 403/404 (link hết hạn), lỗi, hết giờ, file cụt. `message` nói lý do, không chứa link | 403/404: ký link mới rồi gửi lại, **cùng `Idempotency-Key`**; lỗi mạng: thử lại có giãn cách |
| 503 | `ai_unavailable` | `ai_review: true` mà agent chưa có khoá AI | Thử lại sau, hoặc gửi `ai_review: false` |
| 500 | `internal_error` | Lỗi nội bộ của agent | Thử lại có giãn cách |
| 502/503/504 từ reverse proxy, lỗi mạng | (không có thân JSON) | Agent tắt hoặc đang khởi động lại | Thử lại có giãn cách, **cùng `Idempotency-Key`** |

## 7. Thử bằng tay với file trên máy (không dùng cho hệ thống)

```bash
curl -s -X POST "$AGENT_URL/v1/instant-classifications" -H "Authorization: Bearer $AGENT_API_KEY" \
  -F "file=@front.png;type=image/png" -F "style_code=G5000" -F "colors=BLACK" -F "colors=WHITE" -F "ai_review=false"
```

Trả thẳng phần `result` (cùng dạng mục 4), không qua hàng đợi. Trang thử API `/docs` chỉ bật trên máy chạy thử (`AGENT_DOCS=true`), máy chủ thật tắt.
