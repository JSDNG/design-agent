<!-- Bản chép từ nhánh training `feat/agent-v0.3` (sinh bằng `python -m tools.release --write` ở đó). Đổi luật thì sinh lại ở nhánh đó rồi chép sang. -->

# Kết quả kiểm chứng

## Bản đang chạy: luật v4.2, lời dặn p7, mockup trơn (đo 15/12/2026)

Bộ test `trace-v0.5`: 139 cặp design chưa dùng × màu bán chạy, ảnh mockup trơn, khoá cố định, agent chạy một lần trước khi có nhãn. Nhãn: hai người chấm mù độc lập (một người là designer), người thứ ba phân xử 54 cặp lệch.

| Chỉ số | Kết quả |
|---|---|
| Lỗi nặng (màu chìm bị cho Hợp), **cổng cứng** | 4/34 ca Không hợp (11,8%; đạt khi ≤ 2%) |
| Bắt được màu chìm | 30/34 |
| Hạ nhầm màu Hợp | 26/82 (21 thành Không hợp, 5 Cân nhắc) |
| Khớp cả ba nhãn | 88/139 |
| Kappa hai người chấm | 0,32 (mốc 0,6: định nghĩa nhãn còn chưa đủ chắc ở vùng ranh giới) |

**Chưa qua cổng: agent chạy ngầm** (seller chỉ thấy cảnh báo ở màu code tự quyết Không hợp). Bản sau đo trên bộ test kế tiếp.

## Bản trước: lời dặn p6, ảnh ghép phẳng (đã bỏ)

Bộ test `trace-v0.4`: 107 cặp design × màu áo có đáp án, khoá cố định. Một phiên chấm riêng, không đọc code, chấm kết quả của agent theo 6 trục (đúng, lý do, an toàn, bảo mật, tốc độ, token), thang 10.

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | v4.2 / p6 |
| Điểm trung bình | 8.4 (đạt khi ≥ 9) |
| Khớp đáp án | 74/107 |
| Code tự quyết / GPT quyết | 50 / 57 |
| Lỗi nặng (màu chìm bị cho Hợp) | 14 |

**Chưa đạt mốc nghiệm thu: bản chạy thử.** Xem lỗi đã biết trước khi dùng kết quả.

## Lỗi đã biết
- Lỗi nặng thật (4 ca): phần chính khác màu nhưng gần cùng độ sáng với áo sáng hoặc rực bị GPT cho Hợp: mũ cam trên áo đỏ, ảnh xám trên áo SPORT GREY, hình da báo nền be trên áo SAFETY ORANGE, chữ xanh nhạt trên áo AQUATIC.
- 10 lỗi nặng còn lại là ca đáp án của bộ test chấm trước định nghĩa chốt 12/12/2026: tóc tối của nhân vật trên áo tối (4), hình đỏ phối theo áo đỏ (2), in được nhưng không nổi bật (4, code cho Hợp 7,2–7,7). Theo định nghĩa hiện hành các ca này là Hợp.
- Lệch một bậc 17 ca: GPT hạ Cân nhắc vì một chi tiết phụ rất nhỏ (5); cho Hợp khi chữ hoạ tiết camo hay hoa có mảng lẫn vào áo (4); gọi Không hợp khi phần chính kém nổi nhưng vẫn nhận ra ngay (4); code cho Hợp khi có mảng tối hoặc trắng đáng kể có viền (4).
- Hơn nửa số ca (57/107) phải gửi GPT; mỗi ca GPT mất khoảng 5–12 giây.
