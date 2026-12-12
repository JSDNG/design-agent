# Design Color Agent: server

Agent kiểm tra một design in lên màu áo nào thì **Hợp / Cân nhắc / Không hợp** (điểm 0–10, tối đa 3 lý do tiếng Việt).
Code đo màu và áp luật cho ca rõ; ca khó gửi GPT xem ảnh. Chạy thành **server riêng nhận job qua API** để InkMotion gọi.

> Nhánh `feat/agent-server` chỉ giữ phần cần để chạy. Training (tìm luật, thử lời dặn, bộ test, chấm mù), kế hoạch và báo cáo
> ở nhánh `feat/agent-v0.3`. Agent **chưa đạt nghiệm thu** (chấm mù V2.1: 8,4/10, mốc 9): chỉ dùng để ghi gợi ý, chưa hiện cho seller.

| | |
|---|---|
| Luật | v4.2 (`configs/rules-v4.2.json`) |
| Lời dặn GPT | p6, model `gpt-6.2-sol` qua OpenAI Responses API |
| Bảng màu | Gildan (FlashPOD), 9 kiểu áo, 276 màu (`configs/colors/`), chưa được Tan duyệt |

## Chạy

Cần Python 3.12+ và [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen --no-dev
cp .env.example .env   # điền AGENT_API_KEY, OPENAI_API_KEY; rồi: set -a; . ./.env; set +a
.venv/bin/python -m app.api.main                  # AGENT_DOCS=true thì có trang thử http://127.0.0.1:8000/docs
.venv/bin/python -m app.api.main --no-auth        # thử nhanh trên máy, không khoá, chỉ 127.0.0.1
```

Thử một design bằng lệnh nhập tay:

```bash
.venv/bin/python -m tools.measure_design --design a.png --style G5000 --color BLACK --color WHITE [--send]
```

Gửi job:

```bash
curl -X POST http://127.0.0.1:8000/v1/jobs -H "Authorization: Bearer $AGENT_API_KEY" -H "Idempotency-Key: thu-1" \
  -H "Content-Type: application/json" \
  -d '{"design_url": "https://…/a.png", "product_style": "G5000", "colors": ["BLACK", "WHITE"], "use_gpt": true}'
curl http://127.0.0.1:8000/v1/jobs/<job_id> -H "Authorization: Bearer $AGENT_API_KEY"
```

Chạy bằng Docker (máy chủ dùng chung với dự án khác):

```bash
cp .env.example .env && chmod 600 .env   # điền khoá
docker compose up -d --build             # nghe 127.0.0.1:${AGENT_PORT:-8000}, dữ liệu ở volume agent-data
```

Job chạy bằng `AGENT_WORKERS` luồng nền trong cùng tiến trình server, hàng đợi lưu SQLite; không cần Redis hay worker riêng.

API, cấu hình, chạy bằng Docker hoặc systemd trên Debian (`deploy/debian/`) và cách InkMotion gọi: [docs/integration/nhung-agent-vao-inkmotion.md](docs/integration/nhung-agent-vao-inkmotion.md).
Luật, nhãn và lời dặn GPT: [agents/color_classifier/SKILL.md](agents/color_classifier/SKILL.md).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `agents/color_classifier/` | Lõi agent: hợp đồng kết quả, áp luật, GPT (lời dặn, kiểm câu trả lời), ảnh ghép; `SKILL.md` và `references/` |
| `tools/{image,contrast,color}_analysis/` | Đọc ảnh, đo ΔE / độ sáng / mảng lộ ra nền áo, hex màu áo |
| `providers/openai_api.py` | Gọi OpenAI Responses API |
| `app/` | Server: API, hàng đợi job (SQLite), khoá API, gọi lại, bảng màu, tải design |
| `configs/` | Luật đang chạy và bảng màu chuẩn |
| `tools/measure_design.py` | Lệnh nhập tay |
| `Dockerfile`, `docker-compose.yml` | Đóng gói chạy riêng bằng Docker |
| `deploy/debian/` | systemd, Caddy (khi không dùng Docker) |
| `tests/` | `.venv/bin/python -m unittest discover -s tests` (dùng `uv sync` có nhóm dev) |

Server chỉ ghi trong `data/` (không commit): hàng đợi job, file design theo sha256, nhật ký và ảnh ghép của từng lượt.
