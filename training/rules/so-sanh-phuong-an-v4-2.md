# So sánh phương án sửa luật v4.1 sau ca trace-v0-024 (hex chuẩn)

> Lập 11/12/2026 (Opus, bước B3 của [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md)). **Chỉ là số liệu, chưa chọn phương án**: Fable quyết. Mốc trong các phương án là điểm thử, chưa dò, chưa duyệt.

## Ca 024
Hoodie (G18500) MILITARY GREEN `#5e7461`, đáp án **Không hợp**. Design: logo vằn rằn ri nâu-kem, chữ nét mảnh. Phần in và màu áo có độ sáng gần nhau.

| Số đo trên hex chuẩn | ΔE < 10 | ΔE < 20 | ΔE < 30 | Mảng lộ ΔE < 20 | Mảng lộ ΔE < 30 |
|---|---|---|---|---|---|
| Phần in | 2,7% | 28,2% | **85,2%** | 0,35% | 1,42% |

v4.1 cho rõ Hợp qua **dòng 2b** (mảng gần màu áo đều có viền): mảng lộ dưới mốc 1% / 5%, ΔE < 10 dưới 15%, ΔE < 20 dưới 40%. Lúc màu còn nhiều hex, một hex phụ giữ ca này lại cho GPT; hex chuẩn thì không.

## Phương án
- **v4.1**: giữ nguyên.
- **A1**: dòng 2b thêm mốc phần in ΔE < 30 (thử 0,8 và 0,6).
- **A2**: dòng 2b hạ mốc phần in ΔE < 20 từ 0,4 xuống 0,25.
- **B**: biên quanh hex chuẩn: đo thêm hai hex lệch độ sáng L* ±3 hoặc ±5 (hex phụ cũ cách hex chuẩn trung vị ΔE 5,1, chủ yếu lệch độ sáng); một dòng phải đúng với mọi hex.

## Kết quả
Lệnh: `python -m training.backtracking.rule_v4_2_options trace` (số đo lưu ở `data/evaluation/rule_v4_2/`).

**Dữ liệu tìm luật** (danh sách ca của v3, đã loại design của bộ trace, đổi sang hex chuẩn; bỏ ca Comfort Colors và màu ngoài bảng chuẩn; 2 design không tải được): 307 ca.

| Phương án | Hợp: rõ Hợp / GPT / rõ KH | Cân nhắc: rõ Hợp / GPT / rõ KH | Không hợp: rõ Hợp / GPT / rõ KH | Code tự quyết | Lỗi nặng |
|---|---|---|---|---|---|
| v4.1 | 168 / 83 / 0 | 2 / 21 / 2 | 0 / 11 / 20 | 192 | 0 |
| A1 s30 ≤ 0,8 | 167 / 84 / 0 | 2 / 21 / 2 | 0 / 11 / 20 | 191 | 0 |
| A1 s30 ≤ 0,6 | 165 / 86 / 0 | 2 / 21 / 2 | 0 / 11 / 20 | 189 | 0 |
| A2 s20 ≤ 0,25 | 140 / 111 / 0 | 2 / 21 / 2 | 0 / 11 / 20 | 164 | 0 |
| B L* ±3 | 154 / 97 / 0 | 1 / 22 / 2 | 0 / 12 / 19 | 176 | 0 |
| B L* ±5 | 149 / 102 / 0 | 0 / 23 / 2 | 0 / 14 / 17 | 168 | 0 |

**trace-v0.3** (84 ca; bộ test):

| Phương án | Hợp: rõ Hợp / GPT / rõ KH | Cân nhắc: rõ Hợp / GPT / rõ KH | Không hợp: rõ Hợp / GPT / rõ KH | Code tự quyết | Lỗi nặng |
|---|---|---|---|---|---|
| v4.1 | 47 / 21 / 0 | 1 / 3 / 0 | 1 / 5 / 6 | 55 | **1** (024) |
| A1 s30 ≤ 0,8 | 46 / 22 / 0 | 1 / 3 / 0 | 0 / 6 / 6 | 53 | 0 |
| A1 s30 ≤ 0,6 | 43 / 25 / 0 | 0 / 4 / 0 | 0 / 6 / 6 | 49 | 0 |
| A2 s20 ≤ 0,25 | 39 / 29 / 0 | 1 / 3 / 0 | 0 / 6 / 6 | 46 | 0 |
| B L* ±3 | 42 / 26 / 0 | 1 / 3 / 0 | 1 / 5 / 6 | 50 | **1** (024) |
| B L* ±5 | 41 / 27 / 0 | 1 / 3 / 0 | 1 / 7 / 4 | 47 | **1** (024) |

## Nhận xét
- **Hướng B không chặn được ca 024** (kể cả ±5), lại mất 16–24 ca Hợp tự quyết trên dữ liệu tìm luật và đẩy thêm ca Không hợp từ rõ Không hợp sang GPT. Hex lệch độ sáng không mô phỏng được hex phụ đã giữ ca 024.
- **A1 s30 ≤ 0,8** chặn ca 024 với chi phí nhỏ nhất (1 ca Hợp chuyển sang GPT ở mỗi bộ). Nhưng lề mỏng: ca 024 vượt mốc chỉ **1,07 lần** (85,2% so với 80%), dưới lề 2 lần các dòng khác dùng. A1 ≤ 0,6 có lề 1,42 lần, mất 3 ca Hợp tự quyết ở dữ liệu tìm luật, 4 ở bộ test.
- **A2** chặn được nhưng mất 28 ca Hợp tự quyết ở dữ liệu tìm luật.
- **Dữ liệu tìm luật không phân biệt được các phương án về lỗi nặng**: mọi phương án đều 0 ca Không hợp vào rõ Hợp. Bằng chứng duy nhất là ca 024 của bộ test. Chọn mốc theo ca này thì trace-v0.3 không còn là bộ kiểm độc lập cho dòng 2b (như giới hạn đã ghi ở [luật v4.1](luat-v4-1.md)). Hướng đã đề xuất ở đó: đưa ca 024 (và ca cùng design) vào dữ liệu tìm luật, thay bằng ca mới trong bộ test; các ca Không hợp của bộ kiểm chứng B2b có thể làm ca mới.
- Hex chuẩn làm code tự quyết nhiều hơn trên dữ liệu tìm luật (v4.1: 192/307 = 63%, lúc dò trên hex cũ 60%).

## Cần Fable quyết
1. Chọn phương án (hoặc phương án khác), và mốc: cần dò mốc s30 bằng kiểm chéo như các mốc khác, sau khi đưa ca 024 vào dữ liệu tìm luật.
2. Có thay ca 024 trong trace-v0.3 bằng ca mới không, trước khi khoá bộ trace cho chấm mù.
