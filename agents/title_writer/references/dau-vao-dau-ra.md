# Đầu vào và đầu ra

Đây là hợp đồng của `writer.write`. API đổi tên vài trường, xem [api-curl.md](../../../docs/integration/api-curl.md).

## Đầu vào

| Trường | Bắt buộc | Giá trị |
|---|---|---|
| Ảnh design | Có | PNG trên máy. Link không gửi cho GPT |
| `product_type` | Có | `tshirt`, `sweatshirt`, `hoodie`, `tank`, `longsleeve` |
| `product_style` | Không | Mã kiểu áo, vd. `G5000` |
| `audience` | Không | men, women, unisex, kids... |
| `material` | Không | vd. `100% cotton`. Title chỉ được ghi chất liệu có ở đây |
| `blank_brand` | Không | Hãng phôi thật, vd. `Comfort Colors`. Title chỉ được ghi hãng có ở đây |
| `personalized` | Không | `true` / `false`: khách đặt chữ riêng được không. Để trống là chưa rõ |
| `occasion` | Không | vd. Mother's Day, Christmas |
| `niche`, `design_name` | Không | Chủ đề design |
| `main_keyword` | Không | Keyword chính muốn đặt đầu title |
| `keywords` | Không | Keyword phụ gợi ý |
| `original_title` | Không | Có thì agent viết lại (chế độ `rewrite`); không có thì viết mới (`new`) |

## Đầu ra

| Trường | Ý nghĩa |
|---|---|
| `status` | `completed` (có title qua luật), `needs_review` (không title nào qua, seller sửa tay), `error` (GPT lỗi) |
| `mode` | `new` hoặc `rewrite` |
| `options` | Tối đa 3 title, xếp hạng 1–3: `title`, `chars`, `length_group` (`short` 130–140, `long` 190–210, `free`), `main_keyword`, `passed`, `severe`, `violations` |
| `violations` | Mỗi lỗi có `code`, `level` (`error` loại title, `warning` cần xem lại, `hint` chỉ là gợi ý) và câu tiếng Việt cho seller |
| `attempts` | Số lần gửi GPT (1 hoặc 2) |
| `prompt_version`, `rules_version` | Bản lời dặn và bản luật |
| `note` | Ghi chú khi `needs_review`, `error` hoặc thiếu title ngắn / dài |

Seller cần title, hạng và câu lỗi; các trường còn lại dùng để truy vết.

## Ví dụ

```json
{
  "status": "completed",
  "mode": "new",
  "options": [
    {"rank": 1, "title": "Custom Mama Grandma Lolli Gigi Sweatshirt, Personalized Leopard Print Family Name Crewneck, Custom Nana Mimi Auntie Pullover, Mother's Day Gift for Mom Grandma",
     "chars": 159, "length_group": "free", "main_keyword": "Custom Mama Grandma Lolli Gigi Sweatshirt", "passed": true, "severe": false, "violations": []}
  ],
  "decision_source": "gpt",
  "attempts": 1,
  "prompt_version": "p2",
  "rules_version": "v1",
  "note": "Chưa có title dùng được dài 130–140 và 190–210 ký tự."
}
```
