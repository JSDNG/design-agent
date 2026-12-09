# Luật phân loại design × màu áo, bản v4 (ba vùng, code tự quyết nhiều hơn)

> **Cập nhật 09/12/2026:** đã đưa vào tool A (`configs/rules-v4.json`) và chạy trên bộ test `trace-v0.2`: tự quyết 61, đúng 59, **1 lỗi nặng** (ca Không hợp lọt qua dòng 2b). Theo mục "Khi nào phải làm lại", đã thay bằng [luật v4.1](luat-v4-1.md). v4 không dùng nữa, giữ để so sánh.
>
> **Chưa duyệt.** (Ghi chú gốc:) Lập 09/12/2026 theo Bước 3 (Fable truy ngược từ dữ liệu), dựa trên [luật v3](luat-v3.md). v3 giữ nguyên; tool A vẫn chạy v3 cho đến khi phiên Opus đưa v4 vào. **Chưa chấm trên bộ test `trace-v0.2`** (phiên làm luật này không đọc bộ trace); lệnh chấm ở mục "Chạy lại".

## Luật

Đo riêng với **từng mã hex** của màu áo, rồi xét từ trên xuống. Mỗi dòng chỉ đúng khi đúng với **mọi mã hex**.

| # | Nếu | Kết quả | Ai quyết | Mã lý do |
|---|---|---|---|---|
| 1a | **Mảng chìm lộ ra áo (ΔE < 12) ≥ 50%** | **Rõ Không hợp** | code | `chim_net_chinh` |
| 1b | *(mới)* **Design nhỏ** (phần in ≤ 3% khung file) **và mảng chìm lộ ra áo (ΔE < 30) ≥ 90%** | **Rõ Không hợp** | code | `mau_gan_trung_mau_ao` |
| 2a | Phần in có **ΔE < 10 không quá 5%**, **ΔE < 20 không quá 20%**, **ΔE < 30 không quá 40%** | **Rõ Hợp** | code | — |
| 2b | *(mới)* **Mảng chìm lộ ra áo: ΔE < 20 không quá 1%, ΔE < 30 không quá 5%**, và phần in có **ΔE < 20 không quá 40%** | **Rõ Hợp** | code | — |
| 3 | Còn lại (kể cả khi các mã hex cho kết quả khác nhau) | **Gửi GPT** xem mockup | GPT | GPT chọn |

Dòng 1a và 2a là nguyên luật v3. Với 2a / 2b, **cùng một dòng** phải đúng với mọi mã hex (không ghép mã này đạt 2a, mã kia đạt 2b). Code không tự gán Cân nhắc.

### Thêm gì so với v3, vì sao

| Dòng | Ý nghĩa | Lý do |
|---|---|---|
| 2b | Phần gần màu áo chiếm tới 40% vẫn là rõ Hợp **nếu không có mảng nào đứng trơ trên nền áo**: mọi mảng gần màu áo đều được màu khác bao quanh (có viền, nằm trong khung, tóc đen sát mặt và mũ trên áo đen) | 169 ca Hợp v3 gửi GPT phần lớn thuộc kiểu này: nửa số ca có ΔE < 20 trên 35% diện tích nhưng mảng lộ ra áo gần bằng 0. Ca Không hợp thì ngược lại: chữ hoặc hình chìm đứng riêng trên nền áo nên mảng lộ lớn |
| 1b | Design nhỏ mà gần như toàn bộ phần in lệch dưới 30 ΔE so với áo và đứng trơ trên áo | 5 ca Không hợp v3 gửi GPT (2 ca đen trên NAVY, 2 ca kem / be nhạt trên LIGHT PINK, 1 ca xám trắng trên SPORT GREY; đều là logo hoặc hình nhỏ, phần in 1,3–2,1% khung). ΔE 12–30 nên dòng 1a không bắt được |

Dòng 1b **phải có điều kiện design nhỏ**. Bỏ điều kiện này thì bắt thêm 2 ca Không hợp nhưng kéo theo 6 ca Cân nhắc (chữ to tone trên tone, ΔE 11–20 trên toàn design, người chấm cho là còn đọc được). Trên dữ liệu hiện có, số đo màu không tách được hai nhóm này; chỉ kích thước tách được.

## Số đo và các mốc (để đưa vào file cấu hình)

Chỉ dùng số đo đã có, không thêm hàm mới. Ảnh đọc bằng `tools/image_analysis/load_design.load_rgba` (cạnh dài 1024).

| Tên trong code | Nghĩa | Hàm |
|---|---|---|
| `s10`, `s20`, `s30` | % phần in có ΔE dưới 10 / 20 / 30 so với áo | `exposed.submerged_share(rgba, hex, mốc)` |
| `e12`, `e20`, `e30` | % phần in nằm trong các mảng có ΔE dưới 12 / 20 / 30 mà ít nhất nửa đường biên giáp nền áo | `exposed.exposed_share(rgba, hex, mốc)` |
| `printed` | Phần in chiếm bao nhiêu % khung file (theo design, không theo màu áo) | `metrics.describe(rgba)["printed_canvas_ratio"]` |

| Mốc | Giá trị | Hằng trong `rule_v4.py` | Dòng luật |
|---|---|---|---|
| Mảng chìm lộ ΔE < 12 tối thiểu | 0,5 | `REJECT_EXPOSED = ("e12", 0.5)` | 1a |
| Phần in tối đa để coi là design nhỏ | 0,03 | `REJECT_SMALL["printed"]` | 1b |
| Mảng chìm lộ ΔE < 30 tối thiểu | 0,9 | `REJECT_SMALL["e30"]` | 1b |
| ΔE < 10 / 20 / 30 tối đa | 0,05 / 0,2 / 0,4 | `ACCEPT_SUBMERGED` | 2a |
| Mảng chìm lộ ΔE < 20 tối đa | 0,01 | `ACCEPT_ENCLOSED["e20"]` | 2b |
| Mảng chìm lộ ΔE < 30 tối đa | 0,05 | `ACCEPT_ENCLOSED["e30"]` | 2b |
| ΔE < 20 tối đa | 0,4 | `ACCEPT_ENCLOSED["s20"]` | 2b |

Mọi so sánh đều tính cả dấu bằng. Gợi ý cho file cấu hình (phiên Opus quyết tên khoá):

```json
{
  "version": "v4",
  "reject_exposed": 0.5, "reject_delta": 12,
  "reject_small": {"printed_max": 0.03, "exposed_delta": 30, "exposed_min": 0.9},
  "accept_submerged": {"10": 0.05, "20": 0.2, "30": 0.4},
  "accept_enclosed": {"exposed_max": {"20": 0.01, "30": 0.05}, "submerged_max": {"20": 0.4}}
}
```

## Tỷ lệ khớp

Cùng dữ liệu tìm luật với v3 (`data/evaluation/rule_v3/cases.jsonl`, đã loại mọi design thuộc bộ trace): 325 cặp Hợp, 50 cặp Không hợp, 39 cặp Cân nhắc.

| Nhóm | Số cặp | Rõ Hợp v3 → v4 | Gửi GPT v3 → v4 | Rõ Không hợp v3 → v4 |
|---|---|---|---|---|
| **Hợp (đã bán)** | 325 | 156 → **238 (73%)** | 169 (52%) → **87 (27%)** | 0 → **0** |
| — Comfort Colors Tee | 68 | 50 → 61 | 18 → 7 | 0 |
| — Hoodie | 67 | 27 → 43 | 40 → 24 | 0 |
| — Sweatshirt | 66 | 26 → 41 | 40 → 25 | 0 |
| — T-Shirt | 63 | 24 → 43 | 39 → 20 | 0 |
| — Youth | 61 | 29 → 50 | 32 → 11 | 0 |
| **Cân nhắc** | 39 | 0 → **0** | 38 → 37 | 1 → **2** |
| **Không hợp** | 50 | 0 → **0** | 19 → 14 | 31 → **36 (72%)** |

- **Lỗi nặng (Không hợp thành Hợp): 0/50.** Ca Không hợp gần mốc rõ Hợp nhất vượt mốc 2,26 lần (v3: 2,5 lần).
- Hợp thành Không hợp: 0/325. Cân nhắc thành Hợp: 0/39 (cho phép tối đa 2).
- **2 ca Cân nhắc vào rõ Không hợp** (v3: 1). Ca cũ: chữ to vàng kem trên IVORY (dòng 1a). Ca mới: hình xám rất nhỏ trên SPORT GREY, phần in 0,9% khung (dòng 1b).
- Ca đổi vùng so với v3: 82 ca Hợp, 5 ca Không hợp và 1 ca Cân nhắc rời GPT sang code. Không ca nào đi chiều ngược lại.
- Code tự quyết **276/414 cặp (67%)**, sai 2 (hai ca Cân nhắc trên). v3: 188/414 (45%), sai 1. Còn 33% gửi GPT.

### Kiểm chéo theo design

5 phần × 20 lần chia như v3. Mỗi lần tự chọn lại cả bốn nhóm mốc trên 4 phần rồi chấm trên phần giữ ra; một design không bao giờ nằm ở cả hai phía.

| | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|
| Hợp (6.500 lượt) | 4.811 (74%) | 1.689 (26%) | **0** |
| Cân nhắc (780 lượt) | 24 (3%) | 716 | 40 (5%) |
| Không hợp (1.000 lượt) | **0** | 280 | 720 (72%) |

- Không có lỗi nặng trên phần giữ ra. Cân nhắc vào rõ Hợp 3%, tương đương khoảng 1,2 ca trên 39, trong giới hạn 2/39.
- 48/100 lần chia chọn đúng cả bộ mốc của luật. 96/100 lần chọn ΔE < 20 ≤ 40% cho dòng 2b (4 lần chọn 50%); mốc mảng lộ ΔE < 20 là 1% ở 80 lần, 2% ở 20 lần; mốc mảng lộ ΔE < 30 là 5% ở 80 lần, 10% ở 20 lần. Hai dòng rõ Không hợp giống nhau ở cả 100 lần.

Cách chọn mốc: dòng 1a và 2a dùng `rule_v3.pick_reject`, `rule_v3.pick_accept`. Dòng 2b (`pick_enclosed`): nhận nhiều ca Hợp nhất mà ca Không hợp gần nhất còn vượt mốc ít nhất 2 lần **và không nhận ca Cân nhắc nào của phần dùng để chọn** (khác v3: ở v3 ca Cân nhắc không tham gia chọn mốc; nếu bỏ điều kiện này, mốc tự chọn là ΔE < 20 ≤ 50%, nhận thêm khoảng 25 ca Hợp và 1–2 ca Cân nhắc). Dòng 1b (`pick_small`): bắt nhiều ca Không hợp nhất mà ca Hợp nhỏ cao nhất còn thấp hơn mốc ít nhất 2 lần.

## Giới hạn

- **Chưa chấm trên bộ test.** Số liệu trên chỉ là dữ liệu tìm luật và kiểm chéo. Phải chạy `rule_v4 trace` và xem có lỗi nặng không trước khi thay v3 trong tool A.
- **0/50 lỗi nặng** chỉ cho phép nói tỷ lệ thật dưới khoảng 6% (độ tin cậy 95%), như v3. Dòng 2b nới điều kiện rõ Hợp nên rủi ro thật cao hơn v3 dù con số trên dữ liệu vẫn là 0.
- **Lề của dòng 2b mỏng với ca Cân nhắc:** ca Cân nhắc gần nhất chỉ vượt mốc 1,1 lần (ΔE < 20 chiếm 44% so với mốc 40%); 5 ca Cân nhắc khác vượt dưới 1,5 lần, trong đó 1 ca chìm chỉ 30% và bị chặn riêng nhờ mốc mảng lộ. Với ca Không hợp lề là 2,26 lần.
- Dòng 2b dựa vào "mảng chìm không lộ ra áo". Một phần chính trùng màu áo nhưng dính liền với phần màu khác (không đứng riêng) sẽ không bị tính là lộ. Trong 50 ca Không hợp có 2 ca kiểu này (mảng lộ dưới 5%: đại bàng đen trên NAVY, chữ nâu đen trên DARK CHOCOLATE); cả hai bị chặn nhờ mốc ΔE < 20 ≤ 40% (chìm 90% và 60%). Một ca Không hợp kiểu này mà chìm dưới 40% sẽ lọt vào rõ Hợp.
- Dòng 1b chỉ dựa trên 5 ca Không hợp và 14 ca Hợp nhỏ (mảng lộ ΔE < 30 của ca Hợp nhỏ cao nhất là 3%, so với mốc 90%). `printed` tính theo khung file designer nộp, không phải kích thước in thật; file bị cắt sát hình sẽ không được coi là nhỏ.
- **Kiểu "màu in gần trùng màu áo trên gần như toàn design" với design to vẫn gửi GPT.** Trên dữ liệu tìm luật, kiểu này ở design to là 6 ca Cân nhắc và 2 ca Không hợp, số đo không tách được. Ca chữ đỏ trên áo đỏ trong dữ liệu đều là "chữ chìm, hình còn rõ" (chìm 25–60% diện tích), cũng vẫn gửi GPT.
- **14 ca Không hợp vẫn gửi GPT:** chữ chính chìm nhưng hình còn rõ (đỏ trên RED, trắng trên WHITE / ASH); đen hoặc nâu đen trên NAVY, DARK CHOCOLATE, BLACK khi design to; nét mảnh.
- 87 ca Hợp còn gửi GPT: 64 ca vì ΔE < 20 trên 40% diện tích, 23 ca chỉ vì có mảng gần màu áo đứng trơ trên nền áo.
- Dạng luật, lưới mốc và lề an toàn được chọn sau khi đã xem toàn bộ dữ liệu tìm luật; kiểm chéo có chọn lại mốc nhưng không chọn lại dạng luật. Gợi ý kiểu lỗi từ vòng chấm mù (không có ca cụ thể) đã được dùng để chọn hướng cho dòng 2b và 1b.
- Các giới hạn về dữ liệu của v3 vẫn đúng: ít ca màu tối, ca Không hợp / Cân nhắc do người và Fable chấm trên ảnh phẳng, hex xưởng chưa đối chiếu nhà phôi, không có Long Sleeve, chưa có điểm 0–10.

## Chạy lại

```
.venv/bin/python -m training.backtracking.rule_v4          # bảng tìm luật, so với v3, kiểm chéo
.venv/bin/python -m training.backtracking.rule_v4 trace    # bảng trên bộ test (chưa chạy)
.venv/bin/python -m unittest tests.test_rule_v4 tests.test_rule_v3 tests.test_exposed
```

- Số đo đã lưu ở `data/evaluation/rule_v4/measures.json` (không có link) nên lệnh đầu chạy lại không cần tải file design. Lệnh `trace` sẽ đo lại bộ trace với các mốc mới và cần file design của bộ trace trong `data/designs/`.
- Danh sách ca lấy từ `data/evaluation/rule_v3/cases.jsonl`. Khi `ca_khong_hop.csv` / `ca_can_nhac.csv` có thêm ca: xoá `data/evaluation/rule_v3/` và `data/evaluation/rule_v4/` rồi chạy lại (tải khoảng 4 GB vào `data/designs/`, xong thì xoá).
- Mốc nằm ở đầu `training/backtracking/rule_v4.py`; hàm `zone` là luật, `reject_reason` trả mã lý do. Dòng "Mốc tự chọn trên toàn bộ dữ liệu" cho biết dữ liệu mới có còn ủng hộ mốc này không.

## Khi nào phải làm lại

Bộ test cho thấy lỗi nặng ở dòng 2b hoặc ca Hợp rơi vào dòng 1b; có thêm ca Không hợp / Cân nhắc; đổi bảng hex hoặc cách đo. Làm lại thì tạo file luật mới, không sửa đè file này.
