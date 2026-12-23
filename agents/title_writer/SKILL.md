# TikTok Title Agent

Với mỗi áo POD, agent gợi ý 3 title cho TikTok Shop US: một ngắn (130–140 ký tự), một dài (190–210), một tự do. Có title gốc
thì viết lại; không có thì viết mới từ ảnh. Kết quả chỉ là gợi ý, seller chọn và tự đưa vào listing.

> **Chưa kiểm chất lượng:** luật v1 và lời dặn p2 chưa qua vòng chấm mù nào. Luật v1 còn vài điểm lệch với quy định của TikTok,
> xem [luat.md](references/luat.md#đối-chiếu-với-tiktok-shop-us).

## Cách làm

1. **AI xem file design** (gửi thẳng PNG đem in, nền trong suốt) và viết 3 title theo lời dặn trong `writer.py` (`PROMPT`, bản `PROMPT_VERSION`).
2. **Code kiểm** từng title (`checker.py`) theo [luật](references/luat.md).
3. Cả 3 title bị loại thì gửi lại AI một lần kèm mã lỗi. Vẫn bị loại thì `needs_review`.
4. **Xếp hạng:** qua luật trước, rồi không lỗi nặng, rồi ít cảnh báo hơn. Gợi ý không tính.

Đầu vào, đầu ra: [dau-vao-dau-ra.md](references/dau-vao-dau-ra.md). API: `POST /v1/title-suggestions`
([api-curl.md](../../docs/integration/api-curl.md)).

## Thử tay

```bash
.venv/bin/python -m tools.write_title --type tshirt --material "100% cotton" --title "..."   # chỉ kiểm, không gọi AI
.venv/bin/python -m tools.write_title --type tshirt --design ao.png --niche mom              # viết 3 title
```

## Phạm vi và an toàn

- Không sửa listing, giá hay dữ liệu shop.
- Lời dặn gửi AI chỉ có thông tin áo trong `PROMPT_FIELDS` và ảnh; không có link, mã listing hay mã shop.
