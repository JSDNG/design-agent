# API tạo bản nháp listing

Trạng thái: **đã có code** từ agent 0.5.0 (25/12/2026), chưa triển khai lên máy chủ. Các điểm cần xác nhận nằm ở mục 9.

Gửi title gốc, link design và loại áo. Agent trả đủ một bản nháp listing: title mới, mô tả, danh mục, tối đa 9 màu, giá và tồn kho
theo size, ảnh bảng size, kích thước kiện hàng. Agent không tự đăng bán.

> **⛔ NHỚ CHẶN: Comfort Colors® Garment-Dyed Hoodie (C1567) đang ngừng bán.**
> Chọn `hoodie` mà title có "comfort color" thì API trả lỗi 400 `style_paused`. **Không** tự đổi sang hoodie Gildan.
> Cách chặn và cách mở lại: mục 6.

## 1. Hai API

| API | Việc |
|---|---|
| `POST /v1/listing-drafts` | Kiểm đầu vào, tải design, xếp hàng. Trả 202 kèm `id` |
| `GET /v1/listing-drafts/{id}` | Hỏi trạng thái và lấy kết quả |

Khoá API, `Idempotency-Key`, trạng thái (`queued`, `running`, `completed`, `failed`) và dạng lỗi giống các API hiện có.

## 2. Đầu vào

| Trường | Bắt buộc | Giá trị |
|---|---|---|
| `title` | có | Title gốc, tối đa 500 ký tự, không chứa link. Có thể kèm "comfort color" |
| `design_url` | có | Link https tới PNG đem in, chỉ mặt trước |
| `product_type` | có | `tshirt`, `sweatshirt` hoặc `hoodie` (trên màn hình: T-Shirt, Sweatshirt, Hoodie) |

```json
{
  "title": "Mama Bear Comfort Colors Shirt, Floral Mom Tee",
  "design_url": "https://example.com/design.png",
  "product_type": "tshirt"
}
```

## 3. Chọn mã áo

Tìm "comfort color" trong title, không phân biệt hoa thường; nhận cả "Comfort Colors", "Comfort Colors®" và "Comfort Colour".

| Loại áo | Title không có "comfort color" | Title có "comfort color" |
|---|---|---|
| `tshirt` | G5000 (25 màu) | C1717 (32 màu) |
| `sweatshirt` | G18000 (28 màu) | C1566 (9 màu) |
| `hoodie` | G18500 (23 màu) | **C1567: chặn** |

Title chép từ nơi khác có sẵn "comfort color" cũng bị tính là áo Comfort Colors, giá cao hơn 3–5 USD. Kết quả luôn trả `style_code` để
người dùng kiểm lại.

## 4. Các bước xử lý

1. **Lúc nhận:** chọn mã áo, chặn mã ngừng bán, kiểm AI sẵn sàng, tải design. Sai ở đâu báo lỗi ngay ở đó.
2. **Viết title:** gọi agent title ở chế độ viết lại, với `original_title` là title gốc. Áo Comfort Colors thì gửi thêm
   `blank_brand: "Comfort Colors"`, để title được phép ghi tên hãng. Trả cả 3 title, tốt nhất trước.
3. **Chấm màu:** chấm design trên **mọi màu** của mã áo, bằng agent phân loại màu hiện có. Code đo trước, ca khó mới gửi AI.
4. **Chọn 9 màu:**
   - Chỉ lấy màu **Hợp** (`hop`, 7–10 điểm). Bỏ màu Cân nhắc, Không hợp và màu chưa chấm được, dù chưa đủ 9.
   - Xếp theo điểm từ cao xuống thấp, lấy tối đa 9 (listing TikTok có tối đa 9 ảnh chính, mỗi màu một ảnh).
   - Bằng điểm thì ưu tiên màu bán chạy (`configs/colors/popular.json`), rồi tới thứ tự trong bảng màu. Việc này hay gặp vì nhiều màu cùng được 10 điểm.
5. **Ghép phần cố định theo mã áo:** mô tả, danh mục, giá, tồn kho, vận chuyển.

**Thời gian đo thật** (25/12/2026, một design, qua Codex): G5000 mất 189 giây, C1717 mất 281 giây, chưa tính chờ hàng đợi. Phần lớn là
AI chấm lần lượt từng màu khó. Mặc định agent xử lý một lượt mỗi lần (`AGENT_LISTING_WORKERS`), nên gửi nhiều lượt cùng lúc thì phải
chờ. Hỏi `GET` cách 5 giây; giới hạn chờ nên đặt 15 phút, nhiều người dùng cùng lúc thì dài hơn.

## 5. Kết quả

Ví dụ rút gọn, số liệu màu và title chỉ để minh hoạ:

```json
{
  "id": "4f0c…",
  "status": "completed",
  "created_at": "2026-12-25T08:00:00.000Z",
  "started_at": "2026-12-25T08:00:01.000Z",
  "finished_at": "2026-12-25T08:01:10.000Z",
  "result": {
    "design_id": "sha256 của file design",
    "style_code": "C1717",
    "category": "T-Shirt",
    "original_title": "Mama Bear Comfort Colors Shirt, Floral Mom Tee",
    "title_options": [
      {
        "rank": 1, "title": "Mama Bear Comfort Colors Shirt, …", "char_count": 136, "length_group": "short",
        "main_keyword": "Mama Bear Comfort Colors Shirt", "passed": true, "severe": false,
        "violations": [
          {"code": "gift_missing", "level": "hint", "message": "Câu tiếng Việt giải thích cho seller"}
        ]
      }
    ],
    "title_note": "Chưa có title dùng được dài 190–210 ký tự.",
    "description": "Enjoy a soft, lived-in feel …\n\n✦ PRODUCT DETAILS\n\n- Relaxed unisex fit\n- …",
    "colors": [
      {"color": "IVORY", "hex": "#e7ceb5", "score": 9.8, "decision_source": "code"}
    ],
    "sizes": [
      {"size": "S", "price": "24.99", "stock": 999},
      {"size": "M", "price": "24.99", "stock": 999},
      {"size": "L", "price": "24.99", "stock": 999},
      {"size": "XL", "price": "24.99", "stock": 999},
      {"size": "2XL", "price": "26.99", "stock": 999},
      {"size": "3XL", "price": "28.99", "stock": 999},
      {"size": "4XL", "price": "29.99", "stock": 999}
    ],
    "size_chart_url": "https://lh3.googleusercontent.com/d/1EMF6vX5pHIxkyYKRzBeVFVluZ2lptZec=s0",
    "currency": "USD",
    "package": {"weight_g": 272, "length_cm": 30, "width_cm": 23, "height_cm": 3},
    "rule_version": "v4.2",
    "title_rule_version": "v1"
  },
  "error": null
}
```

- `colors` có thể **ít hơn 9** khi design không Hợp trên nhiều màu.
- `colors` rỗng nghĩa là không màu nào Hợp. Lượt vẫn `completed`, người dùng cần đổi design.
- Mọi màu trong `colors` đều là Hợp, nên không trả nhãn và lý do. `decision_source`: `code` hoặc `ai_review`, để biết ai chấm.
- Màu không được chọn **không trả ra**. Điểm và lý do của mọi màu vẫn ghi trong nhật ký trên máy agent (`runs.jsonl`).
- `original_title` là title gốc đúng như lúc gửi, không sửa.
- `title_options` là 3 title AI viết, cùng dạng `/v1/title-suggestions`: ngắn (`short`, 130–140 ký tự), dài (`long`, 190–210), tự do
  (`free`, 130–230). AI có thể viết lệch độ dài; `length_group` ghi theo độ dài thật, nên có lúc không đủ cả 3 loại.
- Mỗi title trả **đủ mọi trường** của agent title, không lược bớt. `violations` gồm mọi lỗi và gợi ý, mỗi cái có `code`, `level`
  (`error`: title bị loại, `warning`: nên xem lại, `hint`: chỉ gợi ý) và `message` tiếng Việt. Không có gì thì là `[]`.
- `title_note` là ghi chú chung cho cả 3 title, vd. thiếu loại độ dài nào; không có thì `null`.
- Muốn điền sẵn thì lấy title đầu tiên có `passed: true` trong `title_options` (đã xếp tốt nhất trước). Cả 3 title đều
  `passed: false` thì người dùng phải tự sửa; `title_note` có ghi rõ.
- `sizes` trả mọi size của mã áo, mỗi size có giá và tồn kho: S, M, L, XL, 2XL, 3XL, 4XL, 5XL. Riêng C1717 **không có 5XL**, chỉ 7 size.
- `size_chart_url` là link public ảnh bảng size (PNG 2500 × 1500) của mã áo, `null` khi chưa có ảnh. Link không có đuôi `.png`. Ảnh đang nằm
  trên Google Drive, có thể bị giới hạn hoặc ngừng chạy: InkMotion nên tải về lưu lại, đừng gắn thẳng link vào listing.
- `price` là chuỗi để không sai số thập phân. Mọi màu cùng giá; `stock` tính cho từng cặp màu × size.

### Giá theo mã áo (USD, in mặt trước)

| Mã | S–XL | 2XL | 3XL | 4XL | 5XL |
|---|---|---|---|---|---|
| G5000 | 19.99 | 21.99 | 23.99 | 24.99 | 24.99 |
| G18000 | 27.99 | 29.99 | 31.99 | 32.99 | 33.99 |
| G18500 | 29.99 | 31.99 | 33.99 | 34.99 | 34.99 |
| C1717 | 24.99 | 26.99 | 28.99 | 29.99 | không có |
| C1566 | 30.99 | 32.99 | 34.99 | 35.99 | 36.99 |
| C1567 (ngừng bán) | 32.99 | 34.99 | 36.99 | 37.99 | 37.99 |

Tồn kho 999 mỗi size. Kiện hàng mọi mã: 272 g, 30 × 23 × 3 cm.

**Mô tả** lấy nguyên văn từ đoạn giới thiệu đến lời cảm ơn của từng mã. Bỏ tiêu đề mẫu và mọi khối "Nội bộ (không đăng)".

`description` là **chữ thường**, xuống dòng bằng `\n`; giữ icon ✦ và gạch đầu dòng `- `, bỏ dấu `**`, đổi `--` thành `–`. Giao diện cần giữ
xuống dòng khi hiện (CSS `white-space: pre-line`). Chốt 25/12/2026: dùng dạng này để test trước, sau đó mới xét đổi sang HTML. Khi test nhớ
xem mô tả trên TikTok Shop có còn xuống dòng không, vì InkMotion gửi nguyên `description` lên sàn.

## 6. Chặn C1567

- Mỗi mã áo có cờ `active` trong file cấu hình. C1567 đặt `active: false`, kèm ghi chú `TẠM NGƯNG BÁN` trong code và cấu hình.
- Kiểm cờ **trước** khi tải design và gọi AI. Có test riêng giữ chỗ chặn này.
- Giao diện nên báo ngay khi người dùng chọn Hoodie mà title có "comfort color".

**Mở bán lại cần đủ 4 việc**, chỉ bật cờ là chưa chạy được:

1. Thêm màu và mã hex của C1567 vào `configs/colors/comfort-colors.csv` (hiện chưa có màu nào).
2. Thêm mockup và vùng in vào `mockups/`, `configs/mockups.csv`.
3. Duyệt thông số trong mô tả, đang là bản nháp.
4. Đổi `active: true` và sửa test chặn.

## 7. Lỗi

| Mã | `code` | Khi nào |
|---|---|---|
| 400 | `style_paused` (mới) | Mã áo đang ngừng bán (C1567) |
| 400 | `invalid_input` | Link không hợp lệ, file không phải PNG |
| 401 | `unauthorized` | Sai hoặc thiếu khoá |
| 404 | `not_found` | Không có `id` này |
| 409 | `idempotency_conflict` | Khoá chống trùng đã dùng cho nội dung khác |
| 422 | `invalid_input` | Thiếu trường, sai loại áo, trường lạ |
| 502 | `download_failed` | Không tải được design |
| 503 | `ai_unavailable` | AI chưa sẵn sàng |

AI lỗi ở **vài màu** thì bỏ các màu đó. Không chọn được màu nào mà có màu bị AI lỗi thì cả lượt `failed` (`ai_unavailable`), không trả `colors` rỗng. AI lỗi khi **viết title** thì cả lượt `failed`; gửi lại với `Idempotency-Key` mới.

## 8. Code

| File | Việc |
|---|---|
| `configs/listing-products.json` | Mã áo, danh mục, mô tả, giá, tồn kho, kiện hàng, cờ `active`, link ảnh bảng size `size_chart_url` |
| `app/core/listings.py` | Chọn mã áo, chọn 9 màu, ghép kết quả |
| `app/schemas/listings.py` | Định dạng request và kết quả |
| `app/api/main.py` | Hai API, hàng đợi riêng |
| `app/core/config.py`, `.env.example` | `AGENT_LISTING_WORKERS` (mặc định 1) |
| `tests/test_listings.py`, `tests/test_listing_api.py` | Chọn mã áo, chặn C1567, xếp hạng, ghép kết quả, lỗi |

**Thêm hoặc đổi ảnh bảng size:** mở quyền file Drive "Anyone with the link", lấy ID trong link `drive.google.com/file/d/<ID>/view`, ghi
`https://lh3.googleusercontent.com/d/<ID>=s0` vào `size_chart_url` của mã áo, rồi khởi động lại agent. Link `/view` là trang web, không phải
file ảnh. C1566 và C1567 chưa có ảnh.

**Đổi mô tả, giá, tồn kho:** sửa file mẫu `.md`, chạy `.venv/bin/python -m tools.listing_products`, chạy test rồi khởi động lại agent.

Server đọc file cấu hình, không đọc file `.md`. Có test so cấu hình với
[pod-product-description-templates.md](../../agents/color_classifier/references/pod-product-description-templates.md), lệch là báo lỗi.
Màu và hex lấy từ `configs/colors/`, nguồn của [bang-mau-hex.md](../../agents/color_classifier/references/bang-mau-hex.md).

## 9. Đang làm theo mặc định, cần xác nhận

| # | Điểm | Đang làm | Muốn đổi thì sửa |
|---|---|---|---|
| 1 | C1566 chưa duyệt thông số | Chặn như C1567 | `active: true`, `paused_reason: null` trong `configs/listing-products.json`, và test chặn |
| 2 | Hoodie, sweatshirt nặng 272 g như áo thun, có vẻ thấp, dễ sai phí ship | Theo file mẫu | Cân nặng riêng từng mã: phải sửa code, hiện dùng chung một kiện |
| 3 | C1566 có đủ 4XL, 5XL không (C1717 đã chốt: tới 4XL) | Trả đủ S–5XL | File mẫu, rồi chạy lệnh ở mục 8 |
| 4 | Danh mục | Trả tên, chưa có mã danh mục TikTok | `category` trong file cấu hình |

**Lưu ý khi dùng:** nhãn màu do AI chấm và title đều chưa qua nghiệm thu, và hiện quy định là không hiện nhãn AI cho seller. API này dùng điểm đó
để chọn màu, nên cần người xem lại bản nháp trước khi đăng.
