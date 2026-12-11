<!-- Sinh tự động bởi `python -m tools.release --write`. Không sửa tay. -->

# Kết quả kiểm chứng

Bộ test `trace-v0.2`: 100 cặp design × màu áo có đáp án, khoá cố định. Một phiên chấm riêng, không đọc code, chấm kết quả của agent theo 6 trục (đúng, lý do, an toàn, bảo mật, tốc độ, token), thang 10.

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | v4.1 / p4 |
| Điểm trung bình | 9.2 (đạt khi ≥ 9) |
| Khớp đáp án | 81/100 |
| Code tự quyết / GPT quyết | 56 / 44 |
| Lỗi nặng (màu chìm bị cho Hợp) | 1 |

## Lỗi đã biết
- Lỗi nặng (1 ca): vỏ mũ và số trắng có viền trên áo WHITE; luật chuyển GPT, GPT cho Hợp thay vì Không hợp.
- Code quyết 56 ca, sai 1 (Cân nhắc bị cho Hợp). GPT quyết 44 ca, sai 18; ngoài lỗi nặng, các ca sai đều lệch một bậc quanh Cân nhắc.
- Nhóm ca sai (19 ca): màu in gần trùng màu áo bị cho Cân nhắc thay vì Không hợp (7); chữ tối trên áo tối bị hạ xuống Cân nhắc (5); chữ camo hoặc tông nhạt bị nâng lên Hợp (3); mảng phụ gần màu áo bị hạ xuống Cân nhắc (2); thân đen trên áo đen bị hạ xuống Không hợp (1); lỗi nặng (1).
- Màu đã bán chạy bị hạ bậc: 2 ca.
