# P00-T03 — Gom ca "Hợp" (chưa nghiệm thu)

Bộ `hop-v3`: `data/processed/historical_samples.jsonl`, `manifest.json`, file in ở `data/designs/` (không commit). Nguồn: [Nguồn dữ liệu](../data/nguon-du-lieu.md). Hex: bảng hex lúc đo, nay đã thay bằng [bảng màu chuẩn](../data/nguon-du-lieu.md#bảng-màu-chuẩn).

Lệnh: `python training/datasets/build_hop_samples.py`

## Cách chọn
Design chỉ in mặt trước, `qty_ff` (số đơn đã fulfill) ≥ 3 cho cùng design × loại áo × màu, màu nằm trong bảng bán chạy. Chọn tối đa 150 ca, chia đều theo loại áo, mỗi design một ca (trong 2.607 cặp đủ điều kiện).

## Kết quả
- 147 ca: Comfort Colors Tee 30, Hoodie 30, Sweatshirt 30, T-Shirt 27, Youth 30; đủ 31 màu.
- Loại 3 ca do file tải về không phải PNG đầy đủ.
- Kiểm: checksum đúng, không trùng ca/design, mọi ca có hex, không có URL trong dữ liệu. Xem bằng mắt 147 file: đều là file in có nền trong suốt.

## Còn thiếu so với Bước 2
- Chưa có ca "Không hợp".
- `design_tone` do AI ước lượng từ file in (`design_tone_source = ai_estimate`), chưa phải designer khai. `print_method` để trống.
- Chưa lọc shop ngoài team và đơn test.
- Hex không phân theo kiểu áo.
