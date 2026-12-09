# P04 — Luật v1 thử: tách Hợp / Không hợp bằng ΔE trung vị (chưa duyệt, chưa qua Fable)

**Không hợp khi ΔE trung vị giữa phần in và màu áo < 22.0**, còn lại là Hợp. Mốc tìm trên phần không chung design với bộ `trace-v0`. Lệnh: `python -m training.backtracking.split_rule`.

| Tập | Số cặp | Đúng | Luôn đoán Hợp thì đúng | Không hợp bắt được | Hợp giữ đúng |
|---|---|---|---|---|---|
| Phần tìm mốc | 172 | 136 (79%) | 85% | 22/26 | 114/146 |
| — trong đó chấm tay | 75 | 47 (63%) | 65% | 22/26 | 25/49 |
| Bộ trace | 80 | 63 (79%) | 62% | 19/30 | 44/50 |

20 ca Cân nhắc của bộ trace: đoán Không hợp 5, đoán Hợp 15. Luật này không có nhãn Cân nhắc.

## Giới hạn
- Trong bộ trace, Hợp là đơn đã bán còn Không hợp là chấm tay, hai nguồn khác nhau.
- Trên riêng phần chấm tay, luật **không hơn** việc luôn đoán Hợp về số ca đúng; phần này lấy mẫu lệch về ca khó.
- Một người chấm tay trên ảnh phẳng, độ ổn định thấp ([ngưỡng nháp](p04-nguong-nhap.md)).
- Số đo mới (viền, nét, nhìn từ xa) đã thử và không hơn ΔE trung vị khi kiểm chéo.
- Tool A vẫn đang chạy [luật v0](../../training/rules/luat-v0.md).
