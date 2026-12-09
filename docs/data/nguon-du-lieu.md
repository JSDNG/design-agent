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

## Quy tắc lọc thành `data/processed/ca_hop.csv` (07/12/2026, người triển khai đặt, chưa có xác nhận của Tan)
Lệnh: `python -m training.datasets.build_case_list`. Gộp các dòng raw cùng design × loại áo × màu (file raw có khi ghi một màu hai kiểu. ví dụ `forest` và `forest green`). cặp có tổng `qty_ff >= 3` thành một dòng: **3.137 dòng**. 2.285 design (09/12/2026; trước khi gộp là 3.124 dòng. có 3 cặp bị tách đôi).

| Cột | Quy tắc |
|---|---|
| case_id | `r` + số dòng raw đầu tiên của cặp |
| team | Mặc định `dragon` (file raw không có cột team) |
| product_style, color_name_raw, supplier_color_names | Lấy nguyên từ raw |
| color_name, color_hex | Lấy theo `supplier_color_names` (tách dấu phẩy, ví dụ `Moss,MOSS(comfort)`), tra [bảng hex](yeu-cau-bang-mau-hex.md); tên đó không có hex thì theo `color_norm`. Nhiều mã cách nhau bằng `;` |
| order_count | Tổng `qty_ff` các dòng raw của cặp |
| in_best_seller | `yes` nếu màu thuộc bảng bán chạy của loại áo (2.922 dòng). `no` thì ngoài phạm vi (215) |
| label, label_source | `hop`, `fulfilled_orders_ge_3` |
| design_front, design_back, sample_mockup | Link gốc; trống nếu không có |
| color_tone | Cột **Tone** của [bảng hex](yeu-cau-bang-mau-hex.md): tone của **màu áo** (light / dark / all) |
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
| [Ca "Hợp"](../reports/p00-t03-ca-hop.md) | `training/datasets/build_hop_samples.py` |
| [Hex đo từ mockup, đối chiếu hex xưởng](hex-tu-mockup.md) | đã gỡ, xem [báo cáo](../reports/p00-t02-hex-tu-mockup.md) |

## Giới hạn
- Khoảng thời gian: **đơn fulfill trong 10 ngày** (người triển khai xác nhận 09/12/2026), ngắn hơn 6 tháng của yêu cầu gốc. File không có cột ngày và chưa ghi câu truy vấn xuất file.
- Chưa lọc theo team và đơn test.
- `sample_mockup` thường là ảnh đại diện của listing, nhiều ảnh không đúng màu của dòng đơn.
- Hex xưởng dùng để đối chiếu nằm ở [yeu-cau-bang-mau-hex.md](yeu-cau-bang-mau-hex.md), không lấy từ file này. Bảng đó đang dùng tạm, không phân hex theo kiểu áo.

## Ca Không hợp và Cân nhắc từ trang chấm (09/12/2026)
Lệnh: `python -m training.datasets.build_reject_list`, chạy sau mỗi đợt chấm. Ghi hai file cùng cột với `ca_hop.csv` (bỏ cột mockup):

| File | Điều kiện | Cột lý do |
|---|---|---|
| `data/processed/ca_khong_hop.csv` | Người và Fable cùng chấm Không hợp | `reject_reason` (ghi chú của Fable) |
| `data/processed/ca_can_nhac.csv` | Người và Fable cùng chấm Cân nhắc | `consider_reason` (ghi chú của Fable) |

Mỗi design × màu một dòng. Cặp chấm nhiều lần thì mọi lần của cả hai bên phải cùng nhãn, nên không cặp nào nằm ở cả hai file. Cặp đã bán từ 3 đơn không đưa vào.
