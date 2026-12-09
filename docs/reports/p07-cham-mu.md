# Chấm mù (Bước 5): nhật ký các vòng

Mỗi vòng: tool A + tool B chạy bộ test, đóng gói bằng `python -m evaluation.evaluators.judge_pack`, một phiên Fable
riêng chấm trong thư mục ngoài repo (chỉ có ảnh, kết quả agent, đáp án; không có code, tài liệu). Kết quả gốc lưu ở
`data/evaluation/trace_v0/judge/<bộ test>-<luật>/` (`ket-qua.md`, `ca-sai.csv`). Đạt khi TB ≥ 9 và bảo mật ≥ 8.

## Dòng trace

| Vòng | Ngày | Bộ test | Luật / lời dặn GPT | Dòng trace |
|---|---|---|---|---|
| V1.1 | 09/12/2026 | trace-v0.2 | v3 / p1 | đúng 7.65 · lý do 8 · an toàn 10 · bảo mật 10 · tốc độ 10 · token 6 · **TB 8.6, chưa đạt** · sai 42 ca, chủ yếu GPT hạ Hợp xuống Cân nhắc vì chi tiết phụ hoặc phần gần màu áo nhưng vẫn rõ hình |

## V1.1: ca sai theo nhóm

Code quyết 37 ca, đúng cả 37. GPT quyết 63 ca, đúng 21. Không có ca Không hợp bị cho Hợp. 16 ca sai có đáp án từ đơn bán.
Phiên chấm làm việc ở thư mục riêng `~/cham-mu/vong-1`, tách khỏi phiên build.

| Nhóm lỗi | Số ca |
|---|---|
| Một phần gần màu áo nhưng có viền, hình vẫn rõ | 10 |
| Hạ bậc vì chi tiết phụ (chữ ký, nét mảnh) dù chữ/hình chính rõ | 10 |
| Chữ hoặc thân hình tối trên áo tối (ranh giới thật) | 6 |
| Tóc/viền đen trên áo tối, hình chính vẫn rõ | 6 |
| Mảng chính trùng màu áo nhưng chỉ hạ xuống Cân nhắc | 6 |
| Design là ảnh chụp hình vuông, bị coi là lộ nền đặc | 2 |
| Sọc trang trí chìm, chữ chính vẫn rõ | 2 |

Phiên chấm ghi thêm 7 ca **đáp án có thể sai** (011, 027, 036, 071, 034, 070, 021), vẫn tính agent sai. Nếu sửa 7 đáp án
này thì điểm Đúng khoảng 8,1, TB khoảng 8,7, vẫn chưa đạt.

## Giữa vòng 1 và vòng 2: thử nội bộ lời dặn p2 (không gửi chấm)

p2 sửa theo nhóm lỗi V1.1 (chỉ xét chữ và hình chính, có viền vẫn Hợp, ảnh chụp hình chữ nhật không tính nền đặc, phân vân
thì chọn Hợp). So với đáp án: khớp 84/100 (p1: 58), ca đã bán bị hạ 0 (p1: 16), nhưng **8 ca Không hợp bị cho Hợp**
(010, 021, 024, 029, 059, 061, 079, 082), phần lớn là nhóm "mảng chính trùng màu áo" của V1.1. Điểm Đúng tính theo thang
chấm là 8,0. Không gửi chấm vì có lỗi nặng. Kết quả lưu ở `tool_b/results-p2.jsonl`.

Lưu ý: so trực tiếp với đáp án bộ test giữa các vòng dễ làm lời dặn "học thuộc" bộ test. Từ đây mỗi vòng chỉ chỉnh một lần
theo nhóm lỗi rồi gửi chấm.
