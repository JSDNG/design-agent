# Luật phân loại design × màu áo, bản v4.1

> **Cập nhật 09/12/2026: tool A mặc định chạy luật này** (`configs/rules-v4.1.json`). Trên bộ test `trace-v0.2`: tự quyết 56, đúng 55, **không lỗi nặng** (đã chặn được ca v4 bị lọt), 44 cặp gửi GPT. Chấm mù vòng 3 (luật này + lời dặn GPT p4): **TB 9,2, đạt**. Vì mốc mới được thêm sau khi thấy lỗi trên bộ test, bộ test không còn độc lập hoàn toàn với dòng 2b.
>
> **Chưa duyệt.** (Ghi chú gốc, trước khi chạy bộ test:) Lập 09/12/2026 theo Bước 3 (Fable), sau khi [luật v4](luat-v4.md) chạy trên bộ test để lọt 1 ca Không hợp vào rõ Hợp qua dòng 2b. v4 giữ nguyên. Phiên làm luật này không đọc bộ trace nên **không biết số đo của ca bị lọt**; phải chạy `rule_v4_1 trace` để xem v4.1 có chặn được ca đó không (xem "Giới hạn").

## Luật

Như v4, chỉ khác **dòng 2b có thêm một điều kiện** (in đậm). Mỗi dòng chỉ đúng khi đúng với mọi mã hex.

| # | Nếu | Kết quả | Mã lý do |
|---|---|---|---|
| 1a | Mảng chìm lộ ra áo (ΔE < 12) ≥ 50% | Rõ Không hợp | `chim_net_chinh` |
| 1b | Design nhỏ (phần in ≤ 3% khung file) và mảng chìm lộ ra áo (ΔE < 30) ≥ 90% | Rõ Không hợp | `mau_gan_trung_mau_ao` |
| 2a | Phần in có ΔE < 10 không quá 5%, ΔE < 20 không quá 20%, ΔE < 30 không quá 40% | Rõ Hợp | — |
| 2b | Mảng chìm lộ ra áo: ΔE < 20 không quá 1%, ΔE < 30 không quá 5%; phần in có ΔE < 20 không quá 40%; **và phần in có ΔE < 10 không quá 15%** | Rõ Hợp | — |
| 3 | Còn lại | Gửi GPT | GPT chọn |

Ý nghĩa điều kiện mới: phần in **trùng hẳn màu áo** (ΔE < 10) quá 15% thì gửi GPT, dù phần đó được màu khác bao quanh. Phần lệch vừa (ΔE 10–20) được bao quanh vẫn được tới 40% như v4.

## Mốc mới (để đưa vào file cấu hình)

| Mốc | Giá trị | Hằng trong `rule_v4_1.py` | Số đo |
|---|---|---|---|
| ΔE < 10 tối đa ở dòng 2b | **0,15** | `ACCEPT_ENCLOSED["s10"]` | `exposed.submerged_share(rgba, hex, 10)` (đã có, là `s10` của dòng 2a) |

Các mốc khác giữ như [bảng mốc của v4](luat-v4.md). So sánh tính cả dấu bằng. Trong cấu hình: thêm `"10": 0.15` vào nhóm mốc "phần in tối đa" của dòng 2b.

### Cách chọn mốc 15%

Trong dữ liệu tìm luật **không có ca Không hợp nào** vừa không có mảng chìm lộ vừa trùng hẳn màu áo nhiều (ca duy nhất không có mảng lộ có ΔE < 10 chỉ 1%). Nên mốc được chọn dựa trên cả ca Cân nhắc (hàm `pick_same_colour`):

- Lấy các ca **không phải Hợp** (Không hợp hoặc Cân nhắc) qua được hai mốc mảng lộ của dòng 2b. Có 10 ca; phần ΔE < 10 của chúng là 0%, 1%, 5%, rồi nhảy lên **37%**, 39%, 48%, 48%, 52%, 52%, 60%.
- Mốc phải thấp hơn ít nhất 2 lần (lề như các dòng khác) so với mọi ca nằm trên mốc. Ca thấp nhất phía trên là 37%, nên mốc tối đa là 18,5%.
- Trong lưới 5% / 10% / 15% / 20% / 30%, lấy mốc nhận nhiều ca Hợp nhất còn đủ lề: **15%** (lề 2,46 lần).

| Mốc ΔE < 10 | 5% | 10% | **15%** | 20% (không đủ lề) | 30% (không đủ lề) | không có (v4) |
|---|---|---|---|---|---|---|
| Ca Hợp vào rõ Hợp (trên 325) | 180 | 196 | **211** | 215 | 230 | 238 |

## Tỷ lệ khớp

Cùng dữ liệu và số đo với v4 (325 Hợp, 50 Không hợp, 39 Cân nhắc; đã loại mọi design thuộc bộ trace).

| Nhóm | Số cặp | Rõ Hợp v3 / v4 / **v4.1** | Gửi GPT v3 / v4 / **v4.1** | Rõ Không hợp v3 / v4 / **v4.1** |
|---|---|---|---|---|
| **Hợp (đã bán)** | 325 | 156 / 238 / **211 (65%)** | 169 / 87 / **114 (35%)** | 0 / 0 / **0** |
| — Comfort Colors Tee | 68 | 50 / 61 / 59 | 18 / 7 / 9 | 0 |
| — Hoodie | 67 | 27 / 43 / 39 | 40 / 24 / 28 | 0 |
| — Sweatshirt | 66 | 26 / 41 / 36 | 40 / 25 / 30 | 0 |
| — T-Shirt | 63 | 24 / 43 / 30 | 39 / 20 / 33 | 0 |
| — Youth | 61 | 29 / 50 / 47 | 32 / 11 / 14 | 0 |
| **Cân nhắc** | 39 | 0 / 0 / **0** | 38 / 37 / 37 | 1 / 2 / 2 |
| **Không hợp** | 50 | 0 / 0 / **0** | 19 / 14 / 14 | 31 / 36 / 36 |

- So với v4: **27 ca Hợp chuyển từ rõ Hợp sang gửi GPT** (238 → 211), không ca nào khác đổi vùng. 14 trong 27 ca là áo BLACK, 5 ca WHITE, 4 ca SPORT GREY.
- Ca Hợp gửi GPT: 35%, vừa chạm mục tiêu "khoảng 35%" (v3: 52%, v4: 27%). T-Shirt mất nhiều nhất (43 → 30).
- Lỗi nặng 0/50; ca Không hợp gần mốc rõ Hợp nhất vượt mốc 2,26 lần (như v4). Cân nhắc và Không hợp y như v4.
- Code tự quyết **249/414 cặp (60%)**, sai 2 (hai ca Cân nhắc vào rõ Không hợp, như v4).

### Kiểm chéo theo design

5 phần × 20 lần chia, mỗi lần tự chọn lại mọi mốc (kể cả mốc ΔE < 10 mới) trên 4 phần, chấm trên phần giữ ra.

| | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|
| Hợp (6.500 lượt) | 4.251 (65%) | 2.249 (35%) | **0** |
| Cân nhắc (780 lượt) | 24 (3%) | 716 | 40 (5%) |
| Không hợp (1.000 lượt) | **0** | 280 | 720 (72%) |

95/100 lần chia chọn mốc ΔE < 10 là 15%, 5 lần chọn 20%. Cân nhắc và Không hợp giống hệt kiểm chéo của v4: 24 lượt Cân nhắc vào rõ Hợp đều là ca lệch vừa (ΔE < 10 dưới 5%), mốc mới không chặn được và cũng không làm xấu thêm.

## Giới hạn

- **Chưa biết v4.1 có chặn được ca lọt trên bộ test không.** Nó chỉ bị chặn nếu phần in có ΔE < 10 của ca đó trên 15% (với ít nhất một mã hex). Nếu ca đó chìm theo kiểu lệch vừa (ΔE 10–20) thì v4.1 không giúp gì và phải xem lại mốc ΔE < 20 ≤ 40% hoặc bỏ dòng 2b.
- **Mốc 15% không dựa trên ca Không hợp nào** của dữ liệu tìm luật, chỉ dựa trên 7 ca Cân nhắc có ΔE < 10 từ 37% trở lên. Trên dữ liệu này v4.1 không giảm được lỗi nào so với v4 (cả hai đều 0 lỗi nặng); lợi ích chỉ thấy được trên bộ test.
- Nếu dùng kết quả bộ test để chỉnh tiếp mốc này thì bộ test không còn là bộ kiểm tra độc lập cho dòng 2b nữa. Nên đưa ca bị lọt (và các ca cùng design) vào dữ liệu tìm luật ở vòng sau, và thay bằng ca mới trong bộ test.
- Mọi giới hạn khác của [v4](luat-v4.md) vẫn đúng: lề mỏng với ca Cân nhắc lệch vừa (1,1 lần), dòng 1b chỉ dựa trên 5 ca, 0/50 chỉ cho phép nói tỷ lệ lỗi nặng thật dưới khoảng 6%.

## Chạy lại

```
.venv/bin/python -m training.backtracking.rule_v4_1          # bảng tìm luật, so với v4 và v3, kiểm chéo
.venv/bin/python -m training.backtracking.rule_v4_1 trace    # bảng trên bộ test (chưa chạy)
.venv/bin/python -m unittest tests.test_rule_v4_1 tests.test_rule_v4 tests.test_rule_v3
```

Không đo thêm gì: dùng danh sách ca của v3 và số đo đã lưu của v4 (`data/evaluation/rule_v4/`). Mốc nằm ở đầu `training/backtracking/rule_v4_1.py`; hàm `zone` là luật.

## Khi nào phải làm lại

Bộ test vẫn có lỗi nặng ở dòng 2b; có thêm ca Không hợp / Cân nhắc; đổi bảng hex hoặc cách đo. Làm lại thì tạo file luật mới, không sửa đè file này.
