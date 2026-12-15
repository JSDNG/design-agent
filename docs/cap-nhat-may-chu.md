# Cập nhật agent trên máy chủ (bản 15/12/2026: chỉ mockup trơn, lời dặn p7)

Bản này bỏ ảnh ghép phẳng. **Máy chủ phải có bộ ảnh mockup**: thiếu ảnh thì mọi ca khó không gửi AI (vẫn chạy, nhưng
các màu đó trả `needs_vision`). Agent vẫn **chạy ngầm**: p7 chưa qua cổng trên bộ test (lỗi nặng 4/34), seller chỉ thấy
cảnh báo ở màu code tự quyết Không hợp.

Thay `<máy chủ>` và `<thư mục agent>` (chỗ có `docker-compose.yml`) bằng giá trị thật. Lệnh chạy bằng Docker; chạy bằng
systemd thì đổi bước 3 theo `deploy/debian/`.

## 1. Chép bộ mockup lên máy chủ (một lần, đổi ảnh thì chép lại)

Gói `mockups-front.tar.gz`: 119 ảnh mặt trước đúng cột `file` của `configs/mockups.csv` (`gildan-5000/` 63 ảnh,
`comfort-colors-1717/` 56 ảnh), 88 MB. Trên máy có bộ mockup (nhánh `feat/agent-v0.3`, thư mục `data/mockups/`), gói
lại bằng:

```bash
cd data/mockups
awk -F, 'NR>1 && $4=="front"{print $3}' <repo server>/configs/mockups.csv > /tmp/mockup-files.txt
COPYFILE_DISABLE=1 tar -czf mockups-front.tar.gz -T /tmp/mockup-files.txt
```

Chép và giải nén:

```bash
scp mockups-front.tar.gz <máy chủ>:/tmp/
ssh <máy chủ>
mkdir -p <thư mục agent>/mockups
tar -xzf /tmp/mockups-front.tar.gz -C <thư mục agent>/mockups
ls <thư mục agent>/mockups/gildan-5000 | wc -l          # 63
ls <thư mục agent>/mockups/comfort-colors-1717 | wc -l  # 56
```

`<thư mục agent>/mockups` là chỗ mặc định (`./mockups` cạnh `docker-compose.yml`). Để chỗ khác thì đặt
`AGENT_MOCKUPS_HOST_DIR=/đường/dẫn` trong `.env`.

## 2. Ghi lại bản đang chạy (để quay lại)

```bash
cd <thư mục agent>
git rev-parse --short HEAD      # ghi lại, vd. 61d34af
```

## 3. Lấy bản mới và chạy lại

```bash
git fetch origin
git checkout feat/agent-server
git pull --ff-only origin feat/agent-server
git log --oneline -1            # 563ba42 hoặc mới hơn
docker compose up -d --build
```

Không chạy `docker compose down -v`: `-v` xoá volume dữ liệu (hàng đợi, nhật ký, design đã tải, đăng nhập Codex).

## 4. Kiểm

```bash
curl -s http://127.0.0.1:${AGENT_PORT:-8001}/health
```

Phải có `"prompt_version": "p7"`, không còn `prompt_versions`.

```bash
docker compose logs --tail=100 | grep -i mockup
```

- Không được có dòng "chưa có ảnh trong /app/mockups": có là thư mục mockup sai chỗ hoặc thiếu ảnh (quay lại bước 1).
- Có các dòng "màu chưa có mockup trơn (ca khó không gửi AI)" cho G5000B, G18000, G18500, G5000L, G2400: đúng, đây là
  màu ít bán chưa có mockup (mọi màu bán chạy đều có).

Gửi thử một design có ca khó (bộ lệnh đủ ở [api-curl.md](integration/api-curl.md)):

```bash
curl -s -X POST http://127.0.0.1:${AGENT_PORT:-8001}/v1/design-classifications \
  -H "Authorization: Bearer $AGENT_API_KEY" -H "Idempotency-Key: thu-p7-1" -H "Content-Type: application/json" \
  -d '{"design_url": "https://…/a.png", "style_code": "G18000", "colors": ["BLACK", "SAND", "ROYAL"]}'
curl -s http://127.0.0.1:${AGENT_PORT:-8001}/v1/design-classifications/<id> -H "Authorization: Bearer $AGENT_API_KEY"
```

Màu nào là ca khó thì có `ai_review.prompt_version = "p7"`. Không màu bán chạy nào được có `note` "Chưa có mockup trơn".

## 5. Báo InkMotion

**Request bỏ trường `ai_review`** (cả `/v1/design-classifications` và `/v1/instant-classifications`): ca khó luôn gửi AI xem.
Còn gửi trường này tới `/v1/design-classifications` thì nhận **422**, nên phía gọi bỏ trường cùng lúc cập nhật agent.
Khối `ai_review` trong kết quả từng màu vẫn giữ. Máy agent chưa có khoá AI thì mọi lượt phân loại nhận 503.
`Idempotency-Key` đã dùng với `ai_review: true` vẫn trả lượt cũ; đã dùng với `false` thì 409, cần khoá mới.

Response bỏ hai trường: `ai_review.image` (trước là `mockup` hoặc `flat`) và `prompt_versions` ở `/health`. Phía InkMotion
đang đọc hai trường này thì bỏ đi; các trường còn lại không đổi.

## Quay lại bản cũ

```bash
cd <thư mục agent>
git checkout <bản đã ghi ở bước 2>
docker compose up -d --build
```

Bản cũ không cần thư mục mockup (thiếu ảnh thì xem ảnh phẳng), nên để nguyên thư mục cũng được.
