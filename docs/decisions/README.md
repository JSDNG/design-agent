# Quyết định

Danh sách câu hỏi đang chờ chốt. Mục chưa ghi "Đã trả lời" thì chưa được duyệt. Cột "Đề xuất" không phải quyết định. Khi Tan chốt, ghi người duyệt, ngày và cập nhật các file liên quan.

## Chặn P00/P02/P04

| ID | Câu hỏi | Đề xuất | Chặn | Trạng thái |
|---|---|---|---|---|
| Q01 | Nối đơn Supover với design (PNG, tone, kiểu in nằm ở bảng InkMotion) bằng khóa nào? | Kiểm chứng khóa nối trên mẫu nhỏ trước khi gom ca | P00-T03 | Chờ |
| Q02 | Nguồn dữ liệu cho "màu bị tắt", "tone ngược", "review in xấu", "in lại"? Hiện chưa đánh dấu được lượt fulfill lại | Chỉ dùng nguồn nhãn đã chỉ ra được bảng/cột | P00-T03 | Đã trả lời 07/12/2026: tạm dùng 61 ca chấm tay; chưa có xác nhận của Tan |
| Q03 | Phạm vi "team" khi thống kê màu bán chạy: toàn Supover hay chỉ shop của team? SQL hiện chưa lọc | — | P00-T01 | Chờ |
| Q04 | Số ca tối thiểu? Trace dùng 50 Hợp + 30 Không hợp; nếu tách khỏi tập tìm luật thì ≥50 mỗi nhóm không đủ | ≥100 Hợp, ≥60–80 Không hợp | P00, P04 | Chờ |
| Q05 | Đáp án của "Cân nhắc" và 20 ca lưng chừng lấy từ đâu, trục "Đúng" chấm chúng thế nào? | Designer gán nhãn trước khi cố định bộ trace | P04, P07 | Chờ |
| Q06 | Màu nhiều HEX xử lý thế nào? | Từ 11/12/2026 [bảng màu chuẩn](../data/nguon-du-lieu.md#bảng-màu-chuẩn) cho mỗi kiểu áo × màu một HEX. Chỉ loại `Youth` (gộp 3 kiểu áo) còn có thể nhiều HEX: khác kết luận thì chuyển lưng chừng | P03–P05 | Chờ |
| Q08 | `qty_ff` trong CSV đếm số đơn hay số áo? Yêu cầu là ≥ 3 đơn | Xác nhận với người xuất file | P00-T03 | Đã trả lời 07/12/2026: số đơn đã fulfill |
| Q10 | Nhãn Không hợp / Cân nhắc chấm tay có đúng tiêu chí "đọc và nhìn rõ" không, hay lẫn gu thẩm mỹ? Ví dụ ca `trace-v0-012` (chữ xanh đậm trên Light Pink) chấm Không hợp | Chấm mù lại, tốt nhất là Designer, trước khi chỉnh ngưỡng hoặc prompt | P04, P06, P07 | Chờ |
| Q09 | Kiểu in (DTG/DTF) và tone designer khai lấy từ đâu? | Lấy `designs.tone`, `design_sets.print_method` từ InkMotion | P00-T03 | Đã trả lời 07/12/2026 (người triển khai, chưa có xác nhận của Tan): in tay áo → DTF, còn lại DTG; tone là tone màu áo theo bảng hex; team mặc định `dragon` ([quy tắc](../data/nguon-du-lieu.md)) |

## Chặn P07

| ID | Câu hỏi | Đề xuất | Trạng thái |
|---|---|---|---|
| Q07 | Có đặt sàn riêng cho trục "Đúng" không? Đúng = 6 và năm trục còn lại 10 vẫn đạt trung bình 9,33 | Đặt sàn riêng như trục Bảo mật; Tan chọn con số | Chờ |

## Câu hỏi mở từ yêu cầu gốc (mục 10)

Nguồn dữ liệu 6 tháng; người nhập HEX và bảng màu nhà phôi; Designer và X%; local/VPS; ChatGPT/API; tốc độ mục tiêu; danh sách lý do chuẩn hóa; kênh báo cáo. Yêu cầu gốc yêu cầu chốt trước Bước 2, trong khi P00 đã bắt đầu.
