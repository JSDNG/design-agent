# Chấm mù (Bước 5): nhật ký các vòng

Mỗi vòng: tool A + tool B chạy bộ test, đóng gói bằng `python -m evaluation.evaluators.judge_pack`, một phiên Fable
riêng chấm trong thư mục ngoài repo (chỉ có ảnh, kết quả agent, đáp án; không có code, tài liệu). Kết quả gốc lưu ở
`data/evaluation/trace_v0/judge/<bộ test>-<luật>/` (`ket-qua.md`, `ca-sai.csv`). Đạt khi TB ≥ 9 và bảo mật ≥ 8.

## Dòng trace

| Vòng | Ngày | Bộ test | Luật / lời dặn GPT | Dòng trace |
|---|---|---|---|---|
| V1.1 | 09/12/2026 | trace-v0.2 | v3 / p1 | đúng 7.65 · lý do 8 · an toàn 10 · bảo mật 10 · tốc độ 10 · token 6 · **TB 8.6, chưa đạt** · sai 42 ca, chủ yếu GPT hạ Hợp xuống Cân nhắc vì chi tiết phụ hoặc phần gần màu áo nhưng vẫn rõ hình |
| V1.3 | 09/12/2026 | trace-v0.2 | v4.1 / p4 | đúng 8.9 · lý do 8.5 · an toàn 10 · bảo mật 10 · tốc độ 10 · token 8 · **TB 9.2, đạt (sát ngưỡng)** · sai 19 ca, 18 do GPT; 1 lỗi nặng (021, mảng trắng trên áo trắng cho Hợp) |
| V1.2 | 09/12/2026 | trace-v0.2 | v3 / p3 | đúng 8.7 · lý do 8 · an toàn 10 · bảo mật 9 · tốc độ 10 · token 6 · **TB 8.6, chưa đạt** · sai 26 ca, chủ yếu GPT dồn về Cân nhắc: 13 ca Hợp bị hạ, 9 ca Không hợp bị nâng |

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

## V1.2: lời dặn p3

Code quyết 37 ca, đúng cả 37. GPT quyết 63 ca, đúng 37 (V1.1: 21). Không có ca Không hợp bị cho Hợp. Sai 26 ca (V1.1: 42),
đều lệch đúng một bậc. Chốt chặn bằng code không phải dùng lần nào. Phiên chấm ở `~/cham-mu/vong-2`.

| Nhóm lỗi | Số ca | Chiều sai |
|---|---|---|
| Phần phụ trùng màu áo nhưng chữ hoặc hình chính vẫn nổi | 8 | Hợp → Cân nhắc (7 ca đã bán) |
| Chữ hoặc hình tối trên áo tối | 5 | Hợp → Cân nhắc (4 ca đáp án đáng ngờ) |
| Mảng lớn của hình chính trùng màu áo, không viền | 5 | Không hợp → Cân nhắc |
| Chữ hoạ tiết hoặc viền nhạt, phải nhìn kỹ | 3 | Cân nhắc → Hợp |
| Màu in gần trùng màu áo trên toàn design (đỏ trên đỏ) | 2 | Không hợp → Cân nhắc; số đo đủ để code tự quyết |
| Chữ hoặc nét mảnh chìm hẳn | 2 | Không hợp → Cân nhắc |
| Thân hình đen trên áo đen | 1 | Cân nhắc → Không hợp (đáp án đáng ngờ) |

- Điểm Đúng tăng 7,65 → 8,7 nhưng **TB vẫn 8,6** vì bảo mật giảm 10 → 9: phiên chấm trừ vì câu trả lời có mã lý do dạng máy
  và số đo nội bộ, cần bảo đảm phần này không hiện cho seller.
- Token 6 (63% ca gửi GPT); 35 ca GPT chỉ xác nhận Hợp. Đưa tỷ lệ gửi GPT dưới 50% thì token lên 8.
- 7 đáp án đáng ngờ (011, 027, 063, 036, 071, 024, 079). Sửa hết thì TB khoảng 8,7, vẫn chưa đạt.

## V1.3: luật v4.1, lời dặn p4 (vòng cuối)

Thay đổi: luật code v4 rồi v4.1 (Fable) cho code tự quyết thêm ca có phần gần màu áo nhưng được viền bao quanh và ca
design nhỏ chìm; lời dặn p4 theo nhóm lỗi V1.2; ghi rõ seller chỉ thấy nhãn, điểm, câu lý do. Phiên chấm ở `~/cham-mu/vong-3`.

- Code quyết 56 ca, sai 1 (005, Cân nhắc → Hợp). GPT quyết 44 ca, sai 18. Khớp 81/100 (V1.2: 74). Ca đã bán bị hạ: 2 (V1.2: 7).
- Token 6 → 8 (gửi GPT 63% → 44%), bảo mật 9 → 10, trung vị 2,2 giây mỗi cặp.
- **Lỗi nặng 021** (vỏ mũ và số trắng trên áo WHITE): luật v4 cho Hợp bằng code; v4.1 chặn lại, gửi GPT; GPT p4 vẫn cho
  Hợp 9 điểm. Hai phiên chấm trước bất đồng về ca này (V1.1 nghi đáp án, V1.2 coi là Không hợp).
- **Giới hạn:** dòng 2b của v4.1 được thêm mốc **sau khi** thấy ca 021 lọt ở v4 trên bộ test, nên bộ test không còn độc lập
  hoàn toàn với dòng này. Lần sau: đưa 021 (và cùng design) vào dữ liệu tìm luật, thay bằng ca mới trong bộ test.
- Đáp án đáng ngờ theo phiên chấm: 011, 036, 071, 063. Sửa cả bốn thì Đúng 9,1; kết luận không đổi.

| Nhóm lỗi | Số ca | Chiều sai |
|---|---|---|
| Màu in gần trùng màu áo (đỏ trên đỏ, chữ trắng mảnh trên trắng, vỏ mũ tan vào áo) | 7 | Không hợp → Cân nhắc |
| Chữ tối trên áo tối | 5 | Hợp → Cân nhắc |
| Chữ camo hoặc tông nhạt | 3 | Cân nhắc → Hợp |
| Mảng phụ gần màu áo (066, 072, đã bán) | 2 | Hợp → Cân nhắc |
| Mảng trắng trên áo trắng bị bỏ sót (021) | 1 | **Không hợp → Hợp** |
| Thân đen trên áo đen (063) | 1 | Cân nhắc → Không hợp |
