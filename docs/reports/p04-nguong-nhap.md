# P04 — Ngưỡng nháp từ chấm tay (chưa duyệt)

144 cặp chấm tay: Hợp 64, Cân nhắc 19, Không hợp 61. Phiên bản đo `m2`. Lệnh: `python -m training.backtracking.analyze_ratings`.

**Độ ổn định:** chấm lại 16 cặp, giống lần trước 8 (50%). Mẫu chấm lại gồm cả các cặp đã bị nghi là chấm lệch.

## Một số đo đơn lẻ tách Hợp / Không hợp được bao nhiêu

Bỏ ca Cân nhắc, còn 125 ca. Luôn đoán theo nhóm đông hơn đã đúng 51%.

| Số đo | Không hợp khi | Đúng trên dữ liệu | Đúng khi bỏ-một-ra |
|---|---|---|---|
| ΔE p10 | < 15.39 | 73% | 73% |
| Gần cùng độ sáng (% diện tích) | > 0.12 | 70% | 69% |
| Chìm ΔE < 20 | > 0.35 | 70% | 69% |
| Chìm ΔE < 10 | > 0.02 | 69% | 66% |
| ΔE p90 | < 34.81 | 65% | 65% |
| ΔE p50 | < 30.95 | 69% | 63% |
| Chìm ΔE < 5 | > 0.00 | 63% | 51% |

## Thử chia ba vùng

Rõ Không hợp: gần cùng độ sáng ≥ 70%. Rõ Hợp: vùng chìm ΔE < 20 ≤ 2%. Còn lại là ca khó (gửi GPT). Hai mốc chọn sau khi xem số liệu nên kết quả dưới đây lạc quan.

| Vùng | Số cặp | Hợp | Cân nhắc | Không hợp | Ca đã bán rơi vào vùng |
|---|---|---|---|---|---|
| rõ Hợp | 20 | 17 | 2 | 1 | 67/147 |
| ca khó | 106 | 46 | 15 | 45 | 80/147 |
| rõ Không hợp | 18 | 1 | 2 | 15 | 0/147 |
