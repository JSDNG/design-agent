# Luật phân loại design × màu áo, bản v3 (ba vùng)

> **Chưa duyệt.** Lập 09/12/2026 theo Bước 3 (Fable truy ngược từ dữ liệu). Tìm lại trên 50 ca Không hợp và 39 ca Cân nhắc (v2 chỉ có 17 ca Không hợp, không có Cân nhắc). [Luật v2](luat-v2.md) giữ nguyên. Tool A chạy luật v3 (`configs/rules-v3.json`) trong vòng chấm mù 1 và 2; trên bộ test `trace-v0.2` cho đúng số liệu ở mục dưới (37 tự quyết, đúng 37). **Từ vòng 3, tool A mặc định chạy [luật v4.1](luat-v4-1.md)**; v3 vẫn chạy được bằng `--rules configs/rules-v3.json`.

## Luật

Đo riêng với **từng mã hex** của màu áo, rồi xét từ trên xuống:

| # | Nếu | Kết quả | Ai quyết | Mã lý do |
|---|---|---|---|---|
| 1 | **Mảng chìm lộ ra áo (ΔE < 12) ≥ 50%** với mọi mã hex | **Rõ Không hợp** | code | `chim_net_chinh` |
| 2 | Với mọi mã hex, cả ba điều kiện: phần in có **ΔE < 10 không quá 5%**, **ΔE < 20 không quá 20%**, **ΔE < 30 không quá 40%** | **Rõ Hợp** | code | — |
| 3 | Còn lại (kể cả khi các mã hex cho kết quả khác nhau) | **Gửi GPT** xem mockup | GPT | GPT chọn |

Hai điều kiện 1 và 2 không thể cùng đúng. Code không tự gán Cân nhắc; ca Cân nhắc đúng ra phải rơi vào dòng 3.

### Khác v2 ở đâu, vì sao

| | v2 | v3 | Lý do đổi |
|---|---|---|---|
| Rõ Hợp | ΔE < 20 ≤ 20% | thêm ΔE < 10 ≤ 5% | Có ca Không hợp mới chỉ cách mốc v2 một chút (vùng chìm 20,3%): hình rõ nhưng một dòng chữ trắng mất hẳn trên áo trắng. Điều kiện mới chặn kiểu "một phần nhỏ mất hẳn" |
| | | thêm ΔE < 30 ≤ 40% | 2 ca Cân nhắc tone trên tone (đỏ trên mận, ΔE 26–29) lọt vào rõ Hợp của v2 |
| Rõ Không hợp | mảng chìm ΔE < 10 lộ ≥ 40% | ΔE < 12, lộ ≥ 50% | Bắt thêm 6 ca Không hợp, không thêm ca Hợp hay Cân nhắc nào bị xếp nhầm |

## Số đo

Chỉ tính phần có in của file PNG, đặt lên đúng màu áo. ΔE là độ khác nhau giữa hai màu (nhỏ = gần giống). Cả hai số đo nằm trong `tools/contrast_analysis/exposed.py`.

| Tên | Nghĩa | Hàm |
|---|---|---|
| **Phần in có ΔE dưới mốc** | Bao nhiêu % phần in có màu gần màu áo hơn mốc (10, 20 hoặc 30) | `submerged_share` (mới, vì `metrics.py` không có mốc 30) |
| **Mảng chìm lộ ra áo** | Bao nhiêu % phần in nằm trong các mảng gần trùng màu áo mà ít nhất nửa đường biên giáp nền áo. Mảng trùng màu áo nhưng có màu khác bao quanh thì không tính | `exposed_share` (như v2, đổi mốc ΔE từ 10 lên 12) |

## Tỷ lệ khớp

Dữ liệu tìm luật, đã loại mọi design thuộc bộ trace:

- **Hợp:** 325 cặp lấy mẫu từ `ca_hop.csv` — màu bán chạy, chỉ in mặt trước, mỗi design một dòng, chia đều 5 loại áo, 30 màu.
- **Không hợp:** 50 cặp của `ca_khong_hop.csv` (56 dòng, bỏ 6 dòng có design nằm trong bộ trace).
- **Cân nhắc:** 39 cặp của `ca_can_nhac.csv` (không dòng nào trùng design với bộ trace).

| Nhóm | Số cặp | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|
| **Hợp (đã bán)** | 325 | **156 (48%)** | 169 | **0** |
| — Comfort Colors Tee | 68 | 50 | 18 | 0 |
| — Hoodie | 67 | 27 | 40 | 0 |
| — Sweatshirt | 66 | 26 | 40 | 0 |
| — T-Shirt | 63 | 24 | 39 | 0 |
| — Youth | 61 | 29 | 32 | 0 |
| **Cân nhắc** | 39 | 0 | 38 | 1 |
| **Không hợp** | 50 | **0** | 19 | **31 (62%)** |

- **Lỗi nặng (Không hợp thành Hợp): 0/50.** Ca Không hợp gần mốc rõ Hợp nhất vẫn vượt mốc 2,5 lần.
- Hợp thành Không hợp: 0/325. Cân nhắc thành Hợp: 0/39.
- 1 ca Cân nhắc vào rõ Không hợp: chữ to vàng kem trên áo IVORY, toàn bộ phần in có ΔE < 10. Người và Fable cho là còn đọc được; số đo không phân biệt được ca này với ca mất hẳn.
- Code tự quyết **188/414 cặp (45%)**, sai 1 (ca Cân nhắc trên). Còn 55% gửi GPT.

Luật v2 trên cùng dữ liệu này: Hợp 186 rõ Hợp; Cân nhắc 2 rõ Hợp, 1 rõ Không hợp; Không hợp 0 rõ Hợp, 25 rõ Không hợp. v3 đổi 30 ca Hợp từ code sang GPT để lấy lề an toàn và bắt thêm 6 ca Không hợp.

### Kiểm chéo theo design

5 phần × 20 lần chia. Mỗi lần **tự chọn lại mốc** trên 4 phần (trong lưới mốc cố định, có lề an toàn) rồi chấm trên phần giữ ra; một design không bao giờ nằm ở cả hai phía.

| | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|
| Hợp (6.500 lượt) | 3.146 (48%) | 3.354 | **0** |
| Cân nhắc (780 lượt) | 0 | 760 | 20 |
| Không hợp (1.000 lượt) | **0** | 380 | 620 (62%) |

80/100 lần chia chọn đúng bộ mốc của luật; 20 lần chọn mốc ΔE < 10 là 10% thay vì 5% và vẫn không sinh lỗi nặng trên phần giữ ra. Mốc rõ Không hợp giống nhau ở cả 100 lần.

Cách chọn mốc (hàm `pick_accept`, `pick_reject`): rõ Hợp lấy bộ mốc nhận nhiều ca Hợp nhất mà ca Không hợp gần nhất còn vượt mốc ít nhất 2 lần; rõ Không hợp lấy mốc bắt nhiều ca Không hợp nhất mà ca Hợp cao nhất còn thấp hơn mốc ít nhất 2 lần. Ca Cân nhắc không tham gia chọn mốc, chỉ dùng để chấm.

### Trên bộ test `trace-v0.2` (100 cặp, không dùng để tìm luật)

| Đáp án | Số cặp | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|
| Hợp | 80 | 32 | 48 | 0 |
| Cân nhắc | 5 | 0 | 5 | 0 |
| Không hợp | 15 | **0** | 10 | 5 |

Code tự quyết 37/100 cặp, đúng cả 37. Luật v2 trên cùng bộ: 39 cặp tự quyết, trong đó 1 ca Cân nhắc bị xếp rõ Hợp và không bắt được ca Không hợp nào (0/15).

## Giới hạn

- **0/50 lỗi nặng** chỉ cho phép nói tỷ lệ thật dưới khoảng 6% (độ tin cậy 95%); trên bộ test là 0/15. Tốt hơn v2 (dưới 16%) nhưng chưa phải gần 0.
- 21 trong 50 ca Không hợp là áo WHITE / ASH, 8 ca áo RED. Màu tối (NAVY, BLACK, DARK CHOCOLATE) còn ít ca.
- Ca Không hợp và Cân nhắc là người và Fable cùng chấm trên ảnh phẳng, không phải màu bị tắt, review in xấu hay in lại.
- Dạng luật, lưới mốc và lề an toàn được chọn sau khi đã xem toàn bộ dữ liệu tìm luật. Kiểm chéo có chọn lại mốc nhưng không chọn lại dạng luật. Bộ test đã được xem kết quả tổng của v2 trước khi làm v3 (không xem từng ca).
- **19 ca Không hợp vẫn phải gửi GPT**, chủ yếu ba kiểu mà số đo diện tích không bắt được:
  - chữ chính chìm nhưng chỉ chiếm phần nhỏ diện tích, hình còn rõ (chữ đỏ trên áo đỏ, chữ trắng trên áo trắng);
  - đen trên NAVY, nâu đen trên DARK CHOCOLATE: ΔE 12–20, lệch vừa nhưng người xem thấy chìm;
  - nét mảnh, design nhỏ.
- Phần gửi GPT tăng từ 43% (v2) lên khoảng 52% trên ca Hợp. Đây là cái giá của lề an toàn.
- Hex là hex xưởng, chưa đối chiếu nhà phôi. Không dùng kiểu in và tone designer khai. Chưa có điểm 0–10.
- Ca Hợp chỉ lấy dòng in một mặt trước; Long Sleeve không có trong mẫu.

## Chạy lại

```
.venv/bin/python -m training.backtracking.rule_v3          # bảng tìm luật và kiểm chéo
.venv/bin/python -m training.backtracking.rule_v3 trace    # bảng trên bộ test
.venv/bin/python -m unittest tests.test_rule_v3 tests.test_exposed
```

- Số đo đã lưu ở `data/evaluation/rule_v3/` (danh sách ca và số đo, không có link) nên hai lệnh đầu chạy lại **không cần tải file design**.
- Khi `ca_khong_hop.csv` / `ca_can_nhac.csv` có thêm ca: xoá `data/evaluation/rule_v3/` rồi chạy lại. Script tự tải file thiếu vào `data/designs/` (cả mẫu khoảng 4 GB); xong thì xoá `data/designs/`. Vài file có thể tải lỗi nên số ca có thể lệch vài cặp.
- Mốc nằm ở đầu `training/backtracking/rule_v3.py` (`ACCEPT`, `REJECT_DELTA`, `REJECT_EXPOSED`); hàm `zone` là luật. Dòng "Mốc tự chọn trên toàn bộ dữ liệu" cho biết dữ liệu mới có còn ủng hộ mốc này không.

## Khi nào phải làm lại

Có thêm ca Không hợp / Cân nhắc (nhất là màu tối, hoặc từ màu bị tắt, review in xấu, in lại), đổi bảng hex, hoặc đổi cách đo. Làm lại thì tạo file luật mới, không sửa đè file này.
