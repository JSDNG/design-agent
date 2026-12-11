# Dataset Specification

## Nguồn
File gốc: `data/bảng màu bán chạy theo loại áo.csv`. Cột và giới hạn: [Nguồn dữ liệu](nguon-du-lieu.md).

## Layout đề xuất
- `data/raw/`: export nguồn bất biến, không commit dữ liệu thật.
- `data/processed/garment_colors.json`, `popular_colors.json`, `historical_samples.jsonl`.
- `data/designs/`: PNG đúng version, local path tương đối.
- `data/evaluation/trace_v1.jsonl`, `trace_v2.jsonl`.
- `manifest.json`: dataset_version, created_at, source/query hash, file hashes, counts, exclusions, split policy, approval.

## Nhãn lịch sử
Hợp: ≥3 đơn distinct đã bán; dưới 3 bỏ. Không hợp: seller/designer tắt, tone ngược, review in xấu hoặc in lại. Đây là nhãn proxy, không phải chân lý thẩm mỹ; lưu nguồn và xung đột, cách ly ca không đủ căn cứ. Đề xuất ≥50 ca mỗi nhóm theo docs; mức này không đủ nếu tách Trace khỏi tập tìm luật ([Q04](../decisions/README.md)). Lịch sử không sinh nhãn "Cân nhắc"; cần chốt cách chọn và đáp án của 20 ca lưng chừng ([Q05](../decisions/README.md)). Nguồn của từng loại nhãn và khóa nối đơn với design chưa xác định (Q01, Q02).

## Mockup
Ca đi qua Tool B và phiên chấm cần mockup thật đúng style/màu/mặt in. Lưu ở `data/mockups/`, ghi checksum trong manifest. Ca thiếu mockup được ghi rõ, không thay bằng preview phẳng.

## Trace
100 cặp cố định (50 Hợp/30 Không hợp/20 lưng chừng). Đề xuất tách theo design/version khỏi tập tìm luật; nếu thiếu dữ liệu báo Tan thay vì tái sử dụng âm thầm. V2 khoảng 50 ca khó. Mỗi thay đổi bộ test tạo version mới, giữ bản cũ để regression. Không đưa nhãn đáp án vào payload runtime.

## Kiểm tra
Schema theo [Data Contracts](../02-data-contracts.md); checksum PNG, HEX, mapping style, nhãn/evidence, duplicate, team scope, secret scan. Báo cáo accepted/quarantine và lý do. Không commit dữ liệu khách hàng hoặc ảnh thiết kế thật nếu chưa được phép.
