# P04 — Bộ trace trace-v0.1 và ngưỡng thử (chưa duyệt)

100 cặp cố định ở `data/evaluation/trace_v0/` (không commit): hop 50, can_nhac 20, khong_hop 30. Hợp lấy từ đơn đã bán; Không hợp và Cân nhắc là **chấm tay**, trên ảnh phẳng.

Ngưỡng tìm trên 75 cặp chấm tay **không chung design** với bộ trace (Hợp/Không hợp: 75). Lệnh: `python -m training.backtracking.trace_set`.

## Một số đo, mốc tìm ngoài bộ trace

Luôn đoán theo nhóm đông hơn đã đúng 65% ngoài trace và 62% trên trace. Cột cuối là số ca Không hợp bắt được.

| Số đo | Mốc | Đúng ngoài trace | Đúng trên trace | Hợp (đã bán) đúng | Không hợp đúng |
|---|---|---|---|---|---|
| Gần cùng độ sáng (% diện tích) | > 0.67 | 79% | 68% | 49/50 | 5/30 |
| Chìm ΔE < 5 | > 0.39 | 77% | 62% | 50/50 | 0/30 |
| Chìm ΔE < 10 | > 0.62 | 80% | 68% | 50/50 | 4/30 |
| Chìm ΔE < 20 | > 0.92 | 71% | 70% | 50/50 | 6/30 |
| ΔE p10 | < 3.87 | 75% | 64% | 50/50 | 1/30 |
| ΔE p50 | < 8.46 | 80% | 62% | 50/50 | 0/30 |
| ΔE p90 | < 10.73 | 76% | 66% | 50/50 | 3/30 |

## Ba vùng

Mốc tìm ngoài trace, yêu cầu đúng ≥ 85%: rõ Không hợp khi gần cùng độ sáng ≥ 66%; rõ Hợp khi vùng chìm ΔE < 20 ≤ 34%.

| Vùng | Số cặp trace | Hợp | Cân nhắc | Không hợp |
|---|---|---|---|---|
| rõ Hợp | 59 | 43 | 10 | 6 |
| ca khó | 33 | 6 | 8 | 19 |
| rõ Không hợp | 8 | 1 | 2 | 5 |
