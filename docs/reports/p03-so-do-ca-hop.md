# P03 — Số đo trên ca Hợp (chưa nghiệm thu)

147 ca, phiên bản đo `m2`. Lệnh: `python -m training.backtracking.measure_samples`. Số đo từng ca: `data/processed/metrics_hop.jsonl` (không commit).

**Vùng chìm** = % diện tích in có ΔE2000 so với màu áo dưới một mốc. Các mốc chỉ để khảo sát, **chưa phải ngưỡng**. Không có ca Không hợp nên chưa kết luận được ngưỡng.

## Phân bố vùng chìm (% diện tích in)

Màu có nhiều hex: tính cả hex thuận lợi nhất và bất lợi nhất.

| Mốc ΔE | Hex | 25% số ca ≤ | 50% ≤ | 75% ≤ | 90% ≤ |
|---|---|---|---|---|---|
| < 5 | thuận lợi nhất | 0 | 0 | 0 | 1 |
| < 5 | bất lợi nhất | 0 | 0 | 1 | 5 |
| < 10 | thuận lợi nhất | 0 | 0 | 2 | 9 |
| < 10 | bất lợi nhất | 0 | 0 | 5 | 22 |
| < 20 | thuận lợi nhất | 0 | 3 | 24 | 45 |
| < 20 | bất lợi nhất | 0 | 8 | 28 | 50 |

## Theo loại áo (ΔE < 10, hex thuận lợi nhất)

| Loại áo | Số ca | 25% ≤ | 50% ≤ | 75% ≤ | 90% ≤ |
|---|---|---|---|---|---|
| Comfort Colors Tee | 30 | 0 | 0 | 1 | 7 |
| Hoodie | 30 | 0 | 0 | 1 | 4 |
| Sweatshirt | 30 | 0 | 1 | 5 | 15 |
| T-Shirt | 27 | 0 | 0 | 6 | 20 |
| Youth | 30 | 0 | 0 | 1 | 2 |

## Đáng chú ý

- Ca đã bán nhưng hơn nửa diện tích chìm (ΔE < 10, mọi hex): 0.
- Ca mà chọn hex khác làm vùng chìm lệch từ 20 điểm phần trăm: 6.
- Ca có phần đục phủ từ 95% khung bao design (dấu hiệu nền đặc, chưa chắc là lỗi): 4.

## 10 ca chìm nhiều nhất, nên xem bằng mắt

| Ca | Loại áo | Màu | Vùng chìm ΔE < 10 (%) |
|---|---|---|---|
| hop-v3-0004 | T-Shirt | BLACK | 36–52 |
| hop-v3-0008 | Sweatshirt | BLACK | 35–61 |
| hop-v3-0082 | Sweatshirt | BLACK | 29–39 |
| hop-v3-0033 | T-Shirt | SPORT GREY | 23–31 |
| hop-v3-0023 | T-Shirt | SAND | 22–22 |
| hop-v3-0146 | T-Shirt | WHITE | 19–22 |
| hop-v3-0109 | Comfort Colors Tee | BLACK | 18–54 |
| hop-v3-0003 | Sweatshirt | DARK CHOCOLATE | 16–27 |
| hop-v3-0119 | Comfort Colors Tee | WHITE | 16–17 |
| hop-v3-0106 | Sweatshirt | MILITARY GREEN | 15–17 |
