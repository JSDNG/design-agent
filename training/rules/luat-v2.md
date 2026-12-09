# Luật phân loại design × màu áo, bản v2 (ba vùng)

> **Chưa duyệt.** Lập 09/12/2026 theo Bước 3 (Fable truy ngược từ dữ liệu). [Luật v0](luat-v0.md) giữ nguyên. Tool A chạy luật v2 từ sáng 09/12/2026, chiều cùng ngày chuyển sang [luật v3](luat-v3.md); chạy v2 bằng `--rules configs/rules-v2.json`.

## Luật

Đo riêng với **từng mã hex** của màu áo, rồi xét từ trên xuống:

| # | Nếu | Kết quả | Ai quyết | Mã lý do |
|---|---|---|---|---|
| 1 | **Mảng chìm lộ ra áo ≥ 40%** với mọi mã hex | **Rõ Không hợp** | code | `chim_net_chinh` |
| 2 | **Vùng chìm ≤ 20%** với mọi mã hex | **Rõ Hợp** | code | — |
| 3 | Còn lại (kể cả khi các mã hex cho kết quả khác nhau) | **Gửi GPT** xem mockup | GPT | GPT chọn |

Hai điều kiện 1 và 2 không thể cùng đúng. Code không tự gán Cân nhắc.

## Số đo

Chỉ tính phần có in của file PNG, đặt lên đúng màu áo. ΔE là độ khác nhau giữa hai màu (nhỏ = gần giống).

| Tên | Nghĩa | Lấy ở đâu |
|---|---|---|
| **Vùng chìm** | Bao nhiêu % phần in có màu gần màu áo (ΔE < 20) | Có sẵn: `submerged["20"]` trong `tools/contrast_analysis/metrics.py` |
| **Mảng chìm lộ ra áo** | Bao nhiêu % phần in nằm trong các mảng **gần trùng màu áo (ΔE < 10)** mà **ít nhất nửa đường biên giáp nền áo**. Mảng như vậy mất hình khi in. Mảng trùng màu áo nhưng được màu khác bao quanh (ví dụ thân người tuyết trắng có viền đen) thì không tính | **Mới:** `exposed_share` trong `tools/contrast_analysis/exposed.py` |

Vì sao cần số đo mới: chỉ dùng "vùng chìm ΔE < 10 từ 40% trở lên" thì có 4 ca Hợp đã bán bị xếp nhầm vào Không hợp (design có mảng nền trùng màu áo nhưng nằm trong viền). Với số đo mới, ca Hợp cao nhất chỉ 3%.

## Tỷ lệ khớp

Dữ liệu tìm luật (đã loại mọi design thuộc bộ trace `trace-v0`):

- **Hợp:** 326 cặp lấy mẫu từ `ca_hop.csv` — màu bán chạy, chỉ in mặt trước, mỗi design một dòng, chia đều 5 loại áo, 30 màu.
- **Không hợp:** 17 cặp của `ca_khong_hop.csv` (23 dòng, bỏ 6 dòng có design nằm trong bộ trace).

| Nhóm | Số cặp | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|
| **Hợp (đã bán)** | 326 | **187 (57%)** | 139 (43%) | **0** |
| — Comfort Colors Tee | 68 | 56 | 12 | 0 |
| — Hoodie | 68 | 34 | 34 | 0 |
| — Sweatshirt | 66 | 32 | 34 | 0 |
| — T-Shirt | 64 | 27 | 37 | 0 |
| — Youth | 60 | 38 | 22 | 0 |
| **Không hợp** | 17 | **0** | 7 (41%) | **10 (59%)** |

- Code tự quyết **197/343 cặp (57%)**, không sai ca nào trong số đó. Phần gửi GPT là 43% (luật v0: khoảng 67–72%).
- **Lỗi nặng (Không hợp thành Hợp): 0/17.** Ca Không hợp thấp nhất có vùng chìm 58%, cách mốc 20% khá xa.
- Lỗi nhẹ (Hợp thành Không hợp): 0/326.

**Kiểm chéo theo design** (5 phần × 20 lần chia; mốc suy lại từ 4 phần, chấm trên phần giữ ra; một design không bao giờ nằm ở cả hai phía):

| | Rõ Hợp | Rõ Không hợp |
|---|---|---|
| Hợp (cộng dồn 6.520 lượt) | 3.749 (57,5%) | 0 |
| Không hợp (cộng dồn 340 lượt) | **0** | 200 (59%) |

98/100 lần chia cho đúng cặp mốc (20%, 40%); 2 lần cho (30%, 40%). Đổi mốc rõ Hợp trong 10–30% và mốc rõ Không hợp trong 30–50% đều không sinh ca sai trên dữ liệu này (số ca rõ Hợp là 152 / 187 / 222).

Cách suy mốc dùng trong kiểm chéo: mốc rõ Hợp = nửa giá trị vùng chìm của ca Không hợp thấp nhất, làm tròn xuống 10%; mốc rõ Không hợp = giá trị cao nhất của ca Hợp + lề 30%, làm tròn lên 10%.

### Đối chiếu với trang chấm lại 2 và 4 (chỉ tham khảo, không dùng để tìm mốc)

175 cặp (đã bỏ design của bộ trace), phần lớn là màu chưa từng bán:

| Người chấm | Fable chấm | Số cặp | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|---|
| Hợp | Hợp | 72 | 22 | 50 | 0 |
| Hợp | Cân nhắc | 44 | 3 | 41 | 0 |
| Hợp | Không hợp | 2 | 0 | 2 | 0 |
| Cân nhắc | Hợp | 4 | 0 | 4 | 0 |
| Cân nhắc | Cân nhắc | 17 | 1 | 16 | 0 |
| Cân nhắc | Không hợp | 2 | 0 | 2 | 0 |
| Không hợp | Hợp | 5 | 0 | 5 | 0 |
| Không hợp | Cân nhắc | 12 | 0 | 9 | 3 |
| Không hợp | Không hợp | 17 | 0 | 7 | 10 |

- Không cặp nào có một phiếu Không hợp mà rơi vào rõ Hợp. Không cặp nào có một phiếu Hợp mà rơi vào rõ Không hợp.
- 21 cặp hai bên lệch nhau có dính Không hợp: 18 cặp gửi GPT, 3 cặp vào rõ Không hợp (người chấm Không hợp, Fable chấm Cân nhắc).
- 4 cặp vào rõ Hợp dù có phiếu Cân nhắc: màu khác hẳn màu áo nhưng có chi tiết nhỏ, nét mảnh. Luật này không đo độ mảnh của nét.

## Giới hạn

- **Chỉ có 17 ca Không hợp**, 10 ca là áo trắng / ASH. 0/17 lỗi nặng mới chỉ cho phép nói tỷ lệ thật **dưới khoảng 16%** (độ tin cậy 95%), chưa đủ để nói là gần 0.
- Ca Không hợp là người và Fable cùng chấm trên ảnh phẳng, không phải màu bị tắt, review in xấu hay in lại.
- Dạng luật và số đo được chọn sau khi đã xem toàn bộ dữ liệu này. Kiểm chéo chỉ cho biết **mốc ổn định** khi đổi design, không chứng minh được dạng luật đúng trên dữ liệu mới. Bộ trace chưa được dùng, để dành chấm.
- 7 ca Không hợp phải gửi GPT: 2 ca vì các mã hex của màu áo cho kết quả khác nhau (RED, IVORY); 5 ca chữ chính chìm nhưng chiếm ít diện tích, hoặc màu lệch vừa (ΔE 10–20), hoặc nét mảnh.
- Tone trên tone (ΔE khoảng 14–19, ví dụ trắng trên hồng nhạt, trắng trên be): người chấm Hợp, Fable chấm Cân nhắc. Luật để GPT quyết.
- Hex là hex xưởng, chưa đối chiếu nhà phôi. Không dùng kiểu in và tone designer khai. Chưa có điểm 0–10.
- Ca Hợp chỉ lấy dòng in một mặt trước; Long Sleeve không có trong mẫu.

## Chạy lại

```
.venv/bin/python -m training.backtracking.rule_v2
.venv/bin/python -m unittest tests.test_rule_v2 tests.test_exposed
```

- Lệnh đầu in đủ các bảng trên. Số đo đã lưu ở `data/evaluation/rule_v2/` (danh sách ca và số đo, không có link) nên chạy lại **không cần tải file design**.
- Muốn chọn mẫu và đo lại từ đầu: xoá `data/evaluation/rule_v2/` rồi chạy lệnh trên. Script tự tải khoảng 450 file (gần 4 GB) vào `data/designs/`; xong thì xoá `data/designs/`. Vài file có thể tải lỗi nên số ca Hợp có thể lệch vài cặp.
- Mốc nằm ở đầu `training/backtracking/rule_v2.py` (`ACCEPT_SUBMERGED`, `REJECT_DELTA`, `REJECT_EXPOSED`); hàm `zone` là luật.

## Khi nào phải làm lại

Có thêm ca Không hợp (nhất là từ màu bị tắt, review in xấu, in lại), đổi bảng hex, hoặc đổi cách đo (`m2`, `e1`). Làm lại thì tạo file luật mới, không sửa đè file này.
