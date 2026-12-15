<!-- Sinh tự động bởi `python -m tools.release --write`. Không sửa tay. -->

# Kết quả kiểm chứng

Bộ test `trace-v0.5`: 139 cặp design × màu áo có đáp án, khoá cố định. Agent chạy một lần trước khi có nhãn (khoá cho v4.2-p7-codex). Nhãn: hai người chấm mù độc lập theo định nghĩa 12/12 và trang ảnh mẫu (một người là designer), người thứ ba chưa chấm bộ này phân xử 54 cặp lệch. Trục Đúng tính bằng code; bảo mật kiểm bằng code trên phần seller thấy và phần nội bộ (không link, token, mã băm, mã nội bộ, mã lý do, email).

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | v4.2 / p7 |
| Lỗi nặng (màu chìm bị cho Hợp), **cổng cứng** | 4/34 ca Không hợp (đạt khi ≤ 2%) |
| Bảo mật, **cổng cứng** | đạt |
| Khớp đáp án | 88/139 |
| Code tự quyết / GPT quyết | 39 / 100 |
| Bắt được màu chìm | 30/34 |
| Hạ nhầm màu Hợp | 26/82 (21 thành Không hợp, 5 Cân nhắc) |
| Kappa hai người chấm | 0.32 |

**Chưa đạt mốc nghiệm thu: bản chạy thử.** Xem lỗi đã biết trước khi dùng kết quả.

## Lỗi đã biết
- Lỗi nặng 4/34 ca Không hợp (11,8%, mốc ≤ 2%): GPT cho Hợp khi phần chính chìm; 3 trong 4 ca, theo ghi chú người chấm, là nền đặc hoặc ảnh chữ nhật lộ thành khối trên áo.
- Hạ nhầm 26/82 màu Hợp, phần lớn xuống Không hợp (21).
- Kappa hai người chấm 0,32 (mốc 0,6): nhóm cặp phần in gần màu áo ≥ 50% chỉ 49% cùng nhãn; đáp án vùng ranh giới còn chưa chắc.
- Bộ test có 34 ca Không hợp (review cần ≥ 50).
