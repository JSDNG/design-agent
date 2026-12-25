# Design Color Agent: server

Agent kiểm tra một design in lên màu áo nào thì **Hợp / Cân nhắc / Không hợp** (điểm 0–10, tối đa 3 lý do tiếng Việt).
Code đo màu và áp luật cho ca rõ; ca khó gửi GPT xem ảnh. Chạy thành **server riêng phân loại design qua API** để InkMotion gọi.

> Nhánh `feat/agent-server` chỉ giữ phần cần để chạy. Training (tìm luật, thử lời dặn, bộ test, chấm mù), kế hoạch và báo cáo
> ở nhánh `feat/agent-v0.3`. Agent **chưa đạt nghiệm thu** (chấm mù V2.1: 8,4/10, mốc 9): chỉ dùng để ghi gợi ý, chưa hiện cho seller.

| | |
|---|---|
| Luật | v4.2 (`configs/rules-v4.2.json`) |
| Lời dặn GPT | p7, AI xem design trên mockup trơn (màu chưa có mockup thì ca khó không gửi AI), model `gpt-6.2-sol` qua OpenAI Responses API, hoặc qua Codex khi `AGENT_AI_PROVIDER=codex` |
| Bảng màu | 13 kiểu áo, 76 tên màu, 196 cặp kiểu áo × màu, hex theo bảng FlashPOD từng hãng: Gildan 8 kiểu áo / 140 cặp, Comfort Colors (`C1717`, `C1566`) 41, Bella Canvas (`B1010`) 10, Colortone (`CT1300`) 3, túi `OAD113` 2 (`configs/colors/`); chưa được Tan duyệt |

## Chạy

Cần Python 3.12+ và [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen --no-dev
cp .env.example .env   # điền AGENT_API_KEY, OPENAI_API_KEY; rồi: set -a; . ./.env; set +a
.venv/bin/python -m app.api.main                  # AGENT_DOCS=true thì có trang thử http://127.0.0.1:8002/docs
.venv/bin/python -m app.api.main --no-auth        # thử nhanh trên máy, không khoá, chỉ 127.0.0.1
```

Thử một design bằng lệnh nhập tay:

```bash
.venv/bin/python -m tools.measure_design --design a.png --style-code G5000 --color BLACK --color WHITE [--ai-review]
```

Gửi một lượt phân loại design (đủ bộ lệnh: [docs/integration/api-curl.md](docs/integration/api-curl.md)):

```bash
curl -X POST http://127.0.0.1:8002/v1/design-classifications -H "Authorization: Bearer $AGENT_API_KEY" -H "Idempotency-Key: thu-1" \
  -H "Content-Type: application/json" \
  -d '{"design_url": "https://…/a.png", "style_code": "G5000", "colors": ["BLACK", "WHITE"]}'
curl http://127.0.0.1:8002/v1/design-classifications/<id> -H "Authorization: Bearer $AGENT_API_KEY"
```

Chạy bằng Docker (máy chủ dùng chung với dự án khác):

```bash
cp .env.example .env && chmod 600 .env   # điền khoá
docker compose up -d --build             # nghe 127.0.0.1:${AGENT_PORT:-8002}, dữ liệu ở volume agent-data
```

Máy chủ cần bộ ảnh mockup (`AGENT_MOCKUPS_HOST_DIR`); cập nhật bản mới, chép mockup, kiểm và quay lại: [docs/cap-nhat-may-chu.md](docs/cap-nhat-may-chu.md).

Lượt phân loại chạy bằng `AGENT_WORKERS` luồng nền trong cùng tiến trình server, hàng đợi lưu SQLite; không cần Redis hay worker riêng.

API, cấu hình, chạy bằng Docker hoặc systemd trên Debian (`deploy/debian/`) và cách InkMotion gọi: [docs/integration/nhung-agent-vao-inkmotion.md](docs/integration/nhung-agent-vao-inkmotion.md).
Luật, nhãn và lời dặn GPT: [agents/color_classifier/SKILL.md](agents/color_classifier/SKILL.md).

## Quy ước API

Kiểm tự động trong `tests/test_conventions.py`.

| Quy ước | Theo |
|---|---|
| Đường dẫn kebab-case, danh từ số nhiều, có `/v1`; trường JSON snake_case; mảng tên số nhiều | Zalando RESTful API Guidelines |
| Thời gian RFC 3339 UTC (`2026-12-12T02:11:17.940Z`); boolean không bao giờ `null` | Zalando |
| Chạy nền: `POST` trả **202** kèm bản ghi trạng thái `{id, status, result, error}`, rồi `GET …/{id}` hỏi lại | Microsoft REST API Guidelines (long-running operation) |
| Lỗi: `{"error": {"code", "message", "details"?}}`, phân loại bằng `code` | Microsoft |
| Chống trùng bằng header `Idempotency-Key` | IETF draft Idempotency-Key |
| Giá trị enum viết thường snake_case (`hop`, `can_nhac`, `queued`) | Riêng dự án: nhãn theo hợp đồng kết quả đã duyệt (Zalando chỉ *nên* viết hoa) |
| Không tên nhà cung cấp AI trong API: `ai_review`, không `gpt` | Riêng dự án |

**Thuật ngữ:** *lượt phân loại* (design classification) là một lần phân loại một design trên các màu áo của một kiểu áo; mỗi màu nhận nhãn Hợp / Cân nhắc / Không hợp. Trong code, phần hàng đợi bên dưới gọi là *job* (`app/core/jobs.py`). *AI xem ca khó* (`ai_review`) hiện do GPT làm, lời dặn p7, xem design trên mockup trơn.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `agents/color_classifier/` | Lõi agent: hợp đồng kết quả, áp luật, GPT (lời dặn, kiểm câu trả lời), ảnh ghép; `SKILL.md` và `references/` |
| `agents/title_writer/` | Agent gợi ý title TikTok Shop US (`/v1/title-suggestions`), **chưa kiểm chất lượng**; `SKILL.md`, luật ở `references/luat.md` |
| `tools/{image,contrast,color}_analysis/` | Đọc ảnh, đo ΔE / độ sáng / mảng lộ ra nền áo, hex màu áo |
| `providers/` | Gọi AI xem ca khó: `openai_api.py` (OpenAI Responses API, mặc định), `codex.py` (Codex CLI), chọn bằng `AGENT_AI_PROVIDER` (`ai.py`) |
| `app/` | Server: API, hàng đợi (SQLite), khoá API, bảng màu, tải design |
| `configs/` | Luật đang chạy, bảng màu chuẩn, mô tả và giá listing (`listing-products.json`, cập nhật bằng `tools/listing_products.py`) |
| `tools/measure_design.py`, `tools/write_title.py` | Lệnh nhập tay: màu, title |
| `Dockerfile`, `docker-compose.yml` | Đóng gói chạy riêng bằng Docker |
| `deploy/debian/` | nginx (HTTP trước agent; HTTPS ở lớp đứng trước), systemd (khi không dùng Docker) |
| `tests/` | `.venv/bin/python -m unittest discover -s tests` (dùng `uv sync` có nhóm dev) |

Server chỉ ghi trong `AGENT_DATA_DIR` (mặc định `data/`, không commit): `queue.sqlite`, `title-queue.sqlite`, `listing-queue.sqlite`, `designs/` (file design theo sha256), `runs/` (nhật ký, ảnh ghép), `logs/<id>.jsonl` (nhật ký từng lượt phân loại theo id: nhận, bắt đầu, kết quả đầy đủ hay lỗi, câu lỗi OpenAI, traceback). Không tự xoá: đĩa đầy thì xoá file cũ trong `designs/`, `runs/images/` và `logs/`.
