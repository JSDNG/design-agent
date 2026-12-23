# Luật kiểm title (v1)

Tài liệu này mô tả đúng những gì code đang kiểm. Máy đọc `configs/title-rules-v1.json`, code ở
`agents/title_writer/checker.py`. `tests/test_title_rules_doc.py` báo lỗi khi mã, mức hoặc danh sách từ ở đây lệch với code.

**Nguồn của luật:** người dùng chốt ngày 22/12/2026 ("1–7 ok, 8B, 9B, 10C") trên 10 nguyên tắc rút từ 25 title bán chạy, cộng
các tiêu chuẩn v0 dựng ngày 16/12/2026. 25 title đó không kèm số đơn và chưa có nhóm bán kém để so, nên đây là đặc điểm
chung, **chưa chứng minh là nguyên nhân ra đơn**. Luật chưa đo trên title bị sàn reject.

## Mức

| Mức | Tác dụng |
|---|---|
| `error` | Title bị loại (`passed: false`). Cả 3 title bị loại thì gửi AI viết lại một lần |
| `warning` | Không loại, nhưng xếp sau title ít cảnh báo hơn |
| `hint` | Chỉ hiện cho seller, không loại và không đổi hạng |

**Nặng** (`severe: true`): vi phạm thương hiệu / IP hoặc ghi sai sự thật về áo.

## Các luật

| Mã | Mức | Nặng | Khi nào báo |
|---|---|---|---|
| `too_long` | error | | Trên 255 ký tự |
| `too_short` | error | | Dưới 25 ký tự |
| `length_off_target` | hint | | Ngoài 130–230 ký tự |
| `bad_chars` | error | | Có ký tự ngoài chữ không dấu, số, khoảng trắng và `, - ' & / ( ) . %` |
| `all_caps_word` | error | | Từ có 2 chữ trở lên viết hoa toàn bộ, trừ danh sách được phép |
| `not_title_case` | warning | | Từ viết thường chữ đầu, trừ từ nhỏ ở giữa câu |
| `promo_word` | error | | Có cụm quảng cáo bị cấm |
| `promo_word_review` | warning | | Có từ dễ là quảng cáo nhưng cũng có nghĩa khác |
| `discount_tag` | error | | Nhãn giảm giá dạng "50% off" hoặc "off 50%" |
| `ip_brand` | error | có | Có tên trong danh sách thương hiệu / IP |
| `blank_brand_not_in_input` | error | có | Ghi hãng phôi mà đầu vào `blank_brand` không ghi hãng đó |
| `shop_name` | error | | Có tên shop trong danh sách |
| `trailing_code` | error | | Từ cuối dài 2–5 ký tự, có cả chữ và số (Oct3, 1SN, MX1); trừ size, thứ tự, thập niên (2XL, 4th, 90s) |
| `trailing_number_review` | warning | | Kết thúc bằng đúng 3 chữ số (355), có thể là chữ thật như America 250 |
| `keyword_repeat` | error | | Một từ xuất hiện quá 4 lần; gộp số ít và số nhiều, không tính từ nhỏ |
| `main_keyword_missing` | error | | Đầu vào có `main_keyword` mà title không có nguyên cụm đó |
| `main_keyword_late` | warning | | `main_keyword` kết thúc sau ký tự thứ 60 |
| `original_keyword_dropped` | warning | | Title gốc có `main_keyword` mà title mới bỏ mất |
| `product_type_mismatch` | error | có | Ghi tên loại áo không thuộc loại áo thật (bảng bên dưới) |
| `product_type_missing` | warning | | Không có tên gọi nào của loại áo thật |
| `product_word_blocked` | error | | Có tên gọi bị cấm: `sweater` |
| `product_type_late` | hint | | Tên loại áo kết thúc sau ký tự thứ 60 |
| `product_names_count` | hint | | Không có 2–4 tên gọi loại áo |
| `material_not_in_input` | error | có | Ghi chất liệu không có trong đầu vào `material` |
| `custom_not_in_input` | error | có | Ghi Custom / Personalized khi khách **không** đặt chữ riêng được |
| `custom_unconfirmed` | warning | | Ghi Custom / Personalized khi chưa biết khách có đặt chữ riêng được không |
| `custom_late` | hint | | Khách đặt chữ riêng được mà 60 ký tự đầu chưa có Custom / Personalized |
| `garment_color` | error | | Ghi màu áo: tên màu phôi, màu đứng ngay trước tên áo (cho phép vài từ đệm ở giữa), hoặc "Shirt in Black" |
| `color_review` | hint | | Có từ chỉ màu ở chỗ khác; chỉ giữ nếu là màu của hình in |
| `recipient_names_few` | hint | | Đoạn trước dấu phẩy đầu tiên có tên gọi mẹ, bà, dì mà cả title có dưới 4 tên gọi |
| `gift_missing` | hint | | Không có từ Gift |
| `style_missing` | hint | | Không có từ phong cách hoặc hoạ tiết |

So khớp theo ranh giới từ và không phân biệt hoa thường: "hot" không bắt trong "Photography".

## Độ dài ba title

| Title | Ký tự |
|---|---|
| Ngắn (`short`) | 130–140 |
| Dài (`long`) | 190–210 |
| Tự do (`free`) | 130–230 |

AI viết lệch độ dài thì kết quả có ghi chú, không gửi lại.

## Danh sách từ

**Loại áo.** Title phải có ít nhất một tên đúng loại, khi đó mới được dùng thêm tên ở cột cuối.

| Loại | Tên đúng loại | Được dùng thêm |
|---|---|---|
| `tshirt` | `t-shirt`, `tshirt`, `tee`, `shirt` | `top`, `apparel` |
| `sweatshirt` | `sweatshirt`, `crewneck`, `pullover` | `jumper`, `shirt`, `top`, `apparel` |
| `hoodie` | `hoodie`, `hooded` | `sweatshirt`, `pullover`, `top`, `apparel` |
| `tank` | `tank`, `tank top` | `top`, `shirt`, `apparel` |
| `longsleeve` | `long sleeve`, `longsleeve` | `shirt`, `t-shirt`, `tee`, `top`, `apparel` |

- **Cụm quảng cáo bị cấm** (`promo_word`): `best seller`, `bestseller`, `best selling`, `hot sale`, `#1`, `no 1`, `no. 1`, `number one`, `free shipping`, `free ship`, `cheap`, `cheapest`, `on sale`, `discount`, `limited time`, `clearance`, `promo`, `buy now`, `top rated`, `must have`, `100% satisfaction`, `guaranteed`, `lowest price`, `new arrival`, `2 for 1`, `bogo`, `sale off`
- **Từ quảng cáo cần xem lại** (`promo_word_review`): `hot`, `sale`, `deal`, `deals`, `limited`, `trending`, `viral`
- **Thương hiệu / IP** (`ip_brand`), 53 tên: `disney`, `mickey`, `minnie`, `marvel`, `avengers`, `spiderman`, `spider-man`, `star wars`, `pixar`, `frozen`, `harry potter`, `hogwarts`, `pokemon`, `pikachu`, `nintendo`, `mario`, `barbie`, `hello kitty`, `sanrio`, `snoopy`, `peanuts`, `looney tunes`, `grinch`, `stitch`, `bluey`, `sesame street`, `care bears`, `nfl`, `nba`, `mlb`, `nhl`, `ncaa`, `super bowl`, `olympic`, `olympics`, `nike`, `adidas`, `gucci`, `louis vuitton`, `chanel`, `supreme`, `yeti`, `stanley`, `coca cola`, `starbucks`, `taylor swift`, `swiftie`, `eras tour`, `beyonce`, `trump`, `biden`, `elvis`, `friends tv`
- **Hãng phôi**: `comfort colors`, `gildan`, `bella canvas`
- **Tên shop**: `trendwear usa`, `lily comfort studio`, `darkflex`, `dpclick`, `df`
- **Chất liệu**: `cotton`, `polyester`, `fleece`, `linen`, `silk`, `wool`, `bamboo`, `organic`, `heavyweight`, `lightweight`
- **Từ đặt chữ riêng**: `custom`, `customize`, `customized`, `personalized`
- **Từ chỉ màu**: `black`, `white`, `red`, `pink`, `blue`, `green`, `purple`, `yellow`, `orange`, `brown`, `gold`, `silver`, `grey`, `gray`, `beige`, `navy`, `maroon`, `burgundy`, `teal`, `turquoise`, `lavender`, `ivory`, `charcoal`, `multicolor`, `multicolored`, `colorful`, `colourful`, `colored`
- **Tên màu phôi**: `dark heather`, `dark chocolate`, `ash grey`, `ash gray`, `sport grey`, `sport gray`, `heliconia`
- **Từ đệm giữa màu và tên áo**: `custom`, `personalized`, `graphic`, `cute`, `cozy`, `soft`, `cotton`, `oversized`, `unisex`, `women's`, `womens`, `men's`, `mens`, `vintage`, `retro`
- **Cụm có từ chỉ màu nhưng không phải màu**: `black history`, `black girl`, `black woman`, `black women`, `black queen`, `black king`, `black father`, `black dad`, `black mom`, `black mother`, `black lives matter`, `navy veteran`, `navy mom`, `navy dad`
- **Tên gọi người nhận**: `mama`, `grandma`, `nana`, `gigi`, `mimi`, `lolli`, `lolly`, `auntie`, `aunt`, `granny`, `grammy`, `gammy`, `nanny`, `meme`, `titi`, `lola`, `yaya`, `mom`
- **Từ phong cách**: `vintage`, `retro`, `minimalist`, `trendy`, `cute`, `funny`, `floral`, `leopard`, `gingham`, `patchwork`, `coquette`, `varsity`, `botanical`, `camo`, `casual`, `cozy`, `playful`, `elegant`, `graphic`
- **Được viết hoa toàn bộ**: `USA`, `US`, `DTG`, `XL`, `XXL`, `2XL`, `3XL`, `4XL`, `5XL`, `S`, `M`, `L`, `XS`, `DIY`, `LGBTQ`, `LGBT`, `NYC`, `LA`, `ICU`, `RN`, `CNA`, `EMT`, `PE`, `AF`, `BFF`, `OG`, `EST`
- **Từ nhỏ được viết thường**: `a`, `an`, `and`, `as`, `at`, `but`, `by`, `for`, `from`, `in`, `into`, `of`, `on`, `or`, `the`, `to`, `with`, `vs`

## Đối chiếu với TikTok Shop US

Đọc ngày 23/12/2026 từ trang chính thức:
[A] [Product Listing Policy](https://seller-us.tiktok.com/university/essay?knowledge_id=3196690250417921) (cập nhật 13/12/2026),
[B] [Product Listing: What You Need to Know](https://seller-us.tiktok.com/university/essay?knowledge_id=7073362639816491) (09/10/2026),
[C] [Optimizing Product Titles](https://seller-us.tiktok.com/university/essay?knowledge_id=1664446336747310) (11/12/2026).

**Khớp**

| Sàn ghi | Luật |
|---|---|
| Viết hoa chữ đầu mỗi từ, trừ giới từ, liên từ, mạo từ [A, B, C] | `not_title_case` |
| Không viết hoa toàn bộ [A, B] | `all_caps_word` |
| Tránh ký hiệu và ký tự đặc biệt [B] | `bad_chars` |
| Không "Best Seller", "x% off" [A, C] | `promo_word`, `discount_tag` |
| Không ghi tên người bán [A, B] | `shop_name` (chỉ bắt shop có trong danh sách) |
| Thương hiệu phải được phép [A] | `ip_brand`, `blank_brand_not_in_input` |
| Không ghi sai chất liệu [A] | `material_not_in_input` |
| Phải có loại sản phẩm [A] | `product_type_missing` (mới là cảnh báo) |
| Màu và size ghi ở biến thể, không ghi ở title chính [A] | `garment_color` (chỉ bắt màu áo) |

**Lệch hoặc chưa bắt được, cần người duyệt quyết**

| Sàn ghi | Luật v1 đang làm |
|---|---|
| Title 25–200 ký tự [B]; 40–150 ký tự [C] | Cho tới 255, còn chủ động viết title dài 190–210 và tự do tới 230 |
| Không ghi "Trending Item" [A] | `trending` chỉ là cảnh báo |
| Không dùng "best", "great value for money" [C] | Chưa bắt |
| Size không ghi ở title chính [A] | Chưa bắt |
| Không nhắc "TikTok" hay sàn khác, không có link [A, B] | Chưa bắt |
| Ngắn gọn, bỏ thông tin không cần thiết [A]; bớt từ và cụm lặp lại [C] | Cho một từ lặp tới 4 lần và gợi ý nhiều tên gọi |

## Giới hạn

- Danh sách thương hiệu / IP mới là bản khởi đầu. Không bắt được IP viết lách; title qua luật **không** có nghĩa là an toàn về IP.
- Hãng phôi ngoài danh sách không bị bắt.
- Code không biết title có đúng nội dung design hay không; phần này dựa vào AI xem ảnh.
- AI được dặn tránh thêm vài từ mà code không chặn (vd. Perfect).
