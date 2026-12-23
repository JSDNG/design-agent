# Nguồn dữ liệu

> **Chưa nghiệm thu.**

## File gốc
`data/bảng màu bán chạy theo loại áo.csv` (không commit). Đơn đã fulfill theo loại áo × màu × design.

- 24.056 dòng, tổng `qty_ff` 49.206.
- SHA-256: `0c9b01bb7ff09a1365d1a306747a4a3d827499eac553d4f18a91f59716ed9fe8`.

| Cột | Nội dung |
|---|---|
| shirt_type | Loại áo (7 giá trị) |
| color_norm | Tên màu fulfill, còn nhiều cách viết |
| design_front, design_back | URL file in; `NULL` nếu không có |
| qty_ff | Số đơn đã fulfill (xác nhận 07/12/2026) |
| supplier_color_names | Tên màu phía xưởng |
| sample_mockup | URL một ảnh mockup/listing; `NULL` nếu không có |

## Bảng màu chuẩn
Nguồn mã hex duy nhất: **các file FlashPOD của từng hãng**, mỗi hãng một bảng chuẩn. Hiện có Gildan: file **`FlashPOD_Variant ID - Variant ID - Gildan`**, nhận ngày 11/12/2026. Người triển khai chọn, **chờ Tan duyệt**.

**Thêm hoặc cập nhật bảng chuẩn của một hãng:**
1. Thả file FlashPOD (CSV) vào `data/bang-mau-chuan/` (không commit). Tên hãng lấy theo phần sau dấu " - " cuối của tên file.
2. Quét: `python -m training.datasets.scan_standard_colors`. Lệnh sinh bản rút gọn `docs/data/bang-mau-chuan/<hãng>.csv` (kiểu áo, mã màu, tên màu, hex; bỏ Variant ID, không thêm gì ngoài file gốc), ghi sổ [trang-thai.json](bang-mau-chuan/trang-thai.json) và in việc cần làm tiếp của từng hãng.
3. Theo trạng thái trong sổ:

| Trạng thái | Nghĩa | Việc tiếp |
|---|---|---|
| `loi` | Có dòng đọc không được: mã màu lạ, hex sai, một kiểu áo × màu hai hex | Mã viết tắt thì thêm vào `aliases` của hãng trong sổ; tên màu mới thì thêm vào `color_names.py`; quét lại |
| `moi` | File mới, hoặc file gốc đổi (mã băm khác) | Dựng ca và chấm kiểm chứng theo [kế hoạch training](../phases/training-lai-theo-bang-mau-chuan.md), rồi `--set <hãng> dang_training` |
| `dang_training` | Đang dựng ca, chấm kiểm chứng | Đạt thì `--set <hãng> da_training --note "<bản agent>, <bộ trace>"` |
| `da_training` | Kiểm chứng đạt | Không cần làm gì |

- Không phải sửa code: agent, training và tài liệu agent đọc mọi hãng trong sổ (trừ `loi`). Một mã kiểu áo chỉ được thuộc một hãng; trùng thì lệnh quét dừng, không ghi gì. Tên màu trùng giữa các hãng không sao vì luôn tra kèm mã kiểu áo.
- `python -m tools.release --export` từ chối xuất agent khi còn hãng chưa `da_training`.
- Máy không có file gốc vẫn tra được (đọc bản rút gọn); lệnh quét giữ nguyên hãng không có file gốc trên máy.
- **Bảng đang dùng (người dùng chốt 23/12/2026): 13 kiểu áo, 76 tên màu, 196 cặp**, ghi ở [dang-dung.csv](bang-mau-chuan/dang-dung.csv). Agent và `bang-mau-hex.md` chỉ nhận các cặp này. Bảng của từng hãng vẫn giữ màu đã ngừng dùng (vd. cả G5000L) để tra hex cho ca đã chấm và bộ test đã khoá; đừng xoá. Đổi phạm vi bán thì sửa `dang-dung.csv`.
- **Comfort Colors:** C1717 và C1566. 41 cặp đang dùng lấy hex từ bảng FlashPOD Comfort Color (23/12/2026); 24 màu C1717 đã ngừng dùng giữ hex đo từ mockup (13/12/2026). 18 màu C1717 đổi hex, mỗi kênh lệch 1 đơn vị; chạy lại luật v4.2 trên 403 ca tìm luật: 47 ca đổi hex, 0 ca đổi vùng. **Chưa được Tan duyệt.**
- **Bella Canvas (B1010), Colortone (CT1300), OAD (túi OAD113), thêm 23/12/2026, trạng thái `moi`:** chưa có ca chấm nào. OAD113 còn BLUE, HOT PINK, RED, WHITE chưa có hex nên chưa nhận.
- Gildan: SHA-256 file gốc `ce8f79b377cbbabf349c5565d2fefc94f1e288dc78680f271ef9bd97c037520d`; 9 kiểu áo, 276 dòng, 76 màu; mỗi kiểu áo × màu **một hex**. Mã viết tắt (trong `aliases`): `S ORANGE` = SAFETY ORANGE, `T ORANGE` = TEXAS ORANGE. Trạng thái: `moi` (B2–B5 chưa làm).
- **Agent nhận mọi cặp trong `dang-dung.csv`**: kiểu áo ghi bằng mã (`G5000`, `G18500`, `C1717`, ...), màu là tên trong bảng của kiểu áo đó. Kiểu áo hoặc màu ngoài danh sách thì báo lỗi, không đo.
- Tra cứu: `hex_table.hexes(kiểu áo, màu)`, nhận mã kiểu áo hoặc tên loại áo của dữ liệu huấn luyện (bảng dưới).
- Bảng đầy đủ để đọc: [bang-mau-hex.md của agent](../../agents/color_classifier/references/bang-mau-hex.md). [Bảng bán chạy](mau-ban-chay-theo-loai-ao.md) chỉ để tham khảo khi học, dò hex theo bảng này.

| Loại áo trong dữ liệu huấn luyện | Kiểu áo Gildan |
|---|---|
| T-Shirt | G5000 |
| Sweatshirt | G18000 |
| Hoodie | G18500 |
| Youth | G5000B, G18000B, G18500B (file bán chạy gộp mọi áo trẻ em) |
| Long Sleeve | G2400 |
| Tank Top | G2200 |
| Comfort Colors Tee | C1717 |

**Tone màu áo** không có trong file gốc. Code tính từ độ sáng L* của hex chuẩn: từ 70 là `light`, tới 50 là `dark`, ở giữa là `all`; SPORT GREY chọn tay là `light`. Quy tắc do AI chọn, chưa được người duyệt; tone chỉ để mô tả, không dùng để quyết nhãn.

**Cần bổ sung, cần kiểm:** chưa có hex cho 14 màu Comfort Colors Tee và ASH của Sweatshirt (G18000 không có ASH). Hex nghi nhập nhầm: CARDINAL RED G5000 `#C41E3A` (kiểu khác `#8A1538`); HEATHER NAVY G5000 `#2C3E50` (G5000B, G5000L `#333F48`); HEATHER SCARLET RED `#d66a72` (dòng duy nhất ghi chữ thường).

## Quy tắc lọc thành `data/processed/ca_hop.csv` (07/12/2026, người triển khai đặt, chưa có xác nhận của Tan)
Lệnh: `python -m training.datasets.build_case_list`. Gộp các dòng raw cùng design × loại áo × màu (file raw có khi ghi một màu hai kiểu. ví dụ `forest` và `forest green`). cặp có tổng `qty_ff >= 3` thành một dòng: **3.137 dòng**. 2.285 design (09/12/2026; trước khi gộp là 3.124 dòng. có 3 cặp bị tách đôi).

| Cột | Quy tắc |
|---|---|
| case_id | `r` + số dòng raw đầu tiên của cặp |
| team | Mặc định `dragon` (file raw không có cột team) |
| product_style, color_name_raw, supplier_color_names | Lấy nguyên từ raw |
| color_name, color_hex | Lấy theo `supplier_color_names` (tách dấu phẩy, ví dụ `Moss,MOSS(comfort)`), tra [bảng màu chuẩn](#bảng-màu-chuẩn); tên đó không có hex thì theo `color_norm`. Nhiều mã cách nhau bằng `;`. Màu chưa có trong bảng chuẩn thì để trống. Dựng lại file ở bước B2 của [kế hoạch training lại](../phases/training-lai-theo-bang-mau-chuan.md) |
| order_count | Tổng `qty_ff` các dòng raw của cặp |
| in_best_seller | `yes` nếu màu thuộc bảng bán chạy của loại áo (2.922 dòng). `no` thì ngoài phạm vi (215) |
| label, label_source | `hop`, `fulfilled_orders_ge_3` |
| design_front, design_back, sample_mockup | Link gốc; trống nếu không có |
| color_tone | Tone của **màu áo** (light / dark / all), tính từ độ sáng của hex chuẩn ([bảng màu chuẩn](#bảng-màu-chuẩn)) |
| print_method | Mockup có in trên tay áo → `DTF`; còn lại → `DTG` (hệ thống chỉ đẩy DTG cho mặt trước và sau) |
| mockup_check | `sleeve` / `no_sleeve_seen` / `not_reviewed` |

File này có link nên chỉ ở trên máy, không commit, không đưa vào prompt hay log.

**Ảnh không tải sẵn.** Gọi tới dòng nào mới tải dòng đó:
```bash
.venv/bin/python -m tools.measure_design --case r00012       # tải file design của dòng rồi đo
.venv/bin/python -m training.datasets.build_case_list fetch r00012   # chỉ tải
```
Bộ 100 cặp và 147 ca đã đo cũng tự tải lại khi chạy, theo `data/processed/design_sources.csv` (kiểm đúng nội dung bằng sha256). Link nguồn chết thì không tải lại được.

### Đánh giá các quy tắc
- **Lọc `qty_ff >= 3` theo dòng:** dễ kiểm tay, đúng số 3.124. Nhưng yêu cầu gốc tính theo cặp design × màu; cộng các dòng khác loại áo hoặc khác cách viết tên màu thì có thêm một số cặp đạt 3 đơn (2.985 cặp trong màu bán chạy).
- **Tone lấy từ bảng hex:** là tone màu áo, **không phải tone designer khai**; không dùng để kết luận "tone ngược". Cột Tone do AI chọn theo độ sáng của hex, chưa được người duyệt.
- **Team mặc định:** chưa kiểm được file có đơn của team khác hay không.
- **Kiểu in:** `DTG` là giá trị mặc định, không phải dữ liệu từ hệ thống; đơn chỉ in trước/sau vẫn có thể in DTF. Cột `mockup_check` cho biết đã xem mockup chưa: `not_reviewed` là chưa xem, có thể còn ca in tay áo.

### Tiến độ xem mockup
14 design in tay áo (22 dòng) → `DTF`; 560 design xem không thấy; **1.700 design chưa xem** (gồm cả design không có ảnh), đang mặc định `DTG`. Đã xem hết nhóm hoodie có ảnh.
Xem tiếp: `python -m training.datasets.fetch_mockups` **tải hàng loạt** mockup chưa xem rồi ghép tấm, nên chỉ chạy khi cần xem và xoá `data/mockups` sau đó. Kết quả ghi thẳng vào cột `mockup_check` của `ca_hop.csv`; dựng lại file thì cột này được giữ. Xoá mất `ca_hop.csv` là mất kết quả đã xem.

## Dùng ở đâu
| Kết quả | Script |
|---|---|
| [Màu bán chạy theo loại áo](mau-ban-chay-theo-loai-ao.md) | `training/datasets/build_popular_colors.py` |
| [Bảng màu chuẩn rút gọn từng hãng](bang-mau-chuan/), [sổ trạng thái](bang-mau-chuan/trang-thai.json) | `training/datasets/scan_standard_colors.py` |
| [Ca "Hợp"](../reports/p00-t03-ca-hop.md) | `training/datasets/build_hop_samples.py` |

## Giới hạn
- Khoảng thời gian: **đơn fulfill trong 10 ngày** (người triển khai xác nhận 09/12/2026), ngắn hơn 6 tháng của yêu cầu gốc. File không có cột ngày và chưa ghi câu truy vấn xuất file.
- Chưa lọc theo team và đơn test.
- `sample_mockup` thường là ảnh đại diện của listing, nhiều ảnh không đúng màu của dòng đơn.
- Hex không lấy từ file này mà từ [bảng màu chuẩn](#bảng-màu-chuẩn). Comfort Colors Tee chưa có trong bảng chuẩn.

## Ca Không hợp và Cân nhắc từ trang chấm (09/12/2026)
Lệnh: `python -m training.datasets.build_reject_list`, chạy sau mỗi đợt chấm. Ghi hai file cùng cột với `ca_hop.csv` (bỏ cột mockup):

| File | Điều kiện | Cột lý do |
|---|---|---|
| `data/processed/ca_khong_hop.csv` | Người và Fable cùng chấm Không hợp | `reject_reason` (ghi chú của Fable) |
| `data/processed/ca_can_nhac.csv` | Người và Fable cùng chấm Cân nhắc | `consider_reason` (ghi chú của Fable) |

Mỗi design × màu một dòng. Cặp chấm nhiều lần thì mọi lần của cả hai bên phải cùng nhãn, nên không cặp nào nằm ở cả hai file. Cặp đã bán từ 3 đơn không đưa vào.
