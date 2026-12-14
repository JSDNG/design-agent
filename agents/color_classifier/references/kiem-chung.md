<!-- Sinh tự động bởi `python -m tools.release --write`. Không sửa tay. -->

# Kết quả kiểm chứng

Bộ test `trace-v0.4`: 107 cặp design × màu áo có đáp án, khoá cố định. Một phiên chấm riêng, không đọc code, chấm kết quả của agent theo 6 trục (đúng, lý do, an toàn, bảo mật, tốc độ, token), thang 10.

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | v4.2 / p7 |
| Lỗi nặng (màu chìm bị cho Hợp), **cổng cứng** | 14/55 ca Không hợp (đạt khi ≤ 2%) |
| Bảo mật, **cổng cứng** | đạt |
| Khớp đáp án | 74/107 |
| Code tự quyết / GPT quyết | 50 / 57 |
| Điểm trung bình 6 trục (chỉ tham khảo, không phải cổng) | 8.4 |

**Chưa đạt mốc nghiệm thu: bản chạy thử.** Xem lỗi đã biết trước khi dùng kết quả.

## Lỗi đã biết
- Lỗi nặng thật (4 ca): phần chính khác màu nhưng gần cùng độ sáng với áo sáng hoặc rực bị GPT cho Hợp: mũ cam trên áo đỏ, ảnh xám trên áo SPORT GREY, hình da báo nền be trên áo SAFETY ORANGE, chữ xanh nhạt trên áo AQUATIC.
- 10 lỗi nặng còn lại là ca đáp án của bộ test chấm trước định nghĩa chốt 12/12/2026: tóc tối của nhân vật trên áo tối (4), hình đỏ phối theo áo đỏ (2), in được nhưng không nổi bật (4, code cho Hợp 7,2–7,7). Theo định nghĩa hiện hành các ca này là Hợp.
- Lệch một bậc 17 ca: GPT hạ Cân nhắc vì một chi tiết phụ rất nhỏ (5); cho Hợp khi chữ hoạ tiết camo hay hoa có mảng lẫn vào áo (4); gọi Không hợp khi phần chính kém nổi nhưng vẫn nhận ra ngay (4); code cho Hợp khi có mảng tối hoặc trắng đáng kể có viền (4).
- Hơn nửa số ca (57/107) phải gửi GPT; mỗi ca GPT mất khoảng 5–12 giây.
