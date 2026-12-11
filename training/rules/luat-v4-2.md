# Luật phân loại design × màu áo, bản v4.2

> **Chưa duyệt.** Lập 11/12/2026 theo bước B3 của [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md) (Fable quyết luật và mốc; Opus viết code, file cấu hình, test). Thay [luật v4.1](luat-v4-1.md) sau ca `trace-v0-024` và yêu cầu chấm gắt hơn về độ sáng. v4.1 giữ nguyên để so sánh. Số liệu đầu vào: [so sánh phương án](so-sanh-phuong-an-v4-2.md).
>
> Mốc được dò bằng script tạm ngoài repo, trên số đo đã lưu (`data/evaluation/rule_v4_2/measures.json`, `lightness.json`) cộng số đo của hai ca chuyển từ bộ test. **Chưa có `rule_v4_2.py`**: Opus viết lại bộ dò theo mục "Cách chọn mốc" và phải ra đúng các con số ở đây.

## Luật

Mỗi kiểu áo × màu có một hex chuẩn. Xét từ trên xuống. Phần **in đậm** là mới so với v4.1.

| # | Nếu | Kết quả | Mã lý do |
|---|---|---|---|
| 1a | Mảng chìm lộ ra áo (ΔE < 12) ≥ 50% | Rõ Không hợp | `chim_net_chinh` |
| 1b | Design nhỏ (phần in ≤ 3% khung file) và mảng chìm lộ ra áo (ΔE < 30) ≥ 90% | Rõ Không hợp | `mau_gan_trung_mau_ao` |
| 2a | Phần in có ΔE < 10 không quá 5%, ΔE < 20 không quá 20%, ΔE < 30 không quá 40%; **và mảng gần cùng độ sáng lộ ra áo (\|ΔL\*\| < 15) không quá 4%** | Rõ Hợp | — |
| 2b | Mảng chìm lộ ra áo: ΔE < 20 không quá 1%, ΔE < 30 không quá **2%**; phần in có ΔE < 10 không quá 15%, ΔE < 20 không quá 40%, **ΔE < 30 không quá 40%**; **và mảng gần cùng độ sáng lộ ra áo (\|ΔL\*\| < 15) không quá 4%** | Rõ Hợp | — |
| 3 | Còn lại | Gửi GPT | GPT chọn |

Luật chỉ dùng số đo (ΔE, độ sáng, kích thước), không có ngoại lệ theo tên màu, kiểu áo hay hãng. Code không tự gán Cân nhắc.

## Các quyết định

### 1. Điều kiện độ sáng: thêm vào hai dòng rõ Hợp, không thêm vào rõ Không hợp

- **Số đo:** `le15`, phần in thuộc các mảng có |ΔL\*| < 15 mà ít nhất nửa đường biên giáp nền áo. **Mốc: không quá 4%**, ở cả 2a và 2b.
- **Vì sao là mảng lộ, không phải tổng phần in gần cùng độ sáng (`l10`…`l20`):** phần gần cùng độ sáng nhưng có viền hoặc nằm trong hình thì vẫn giữ được nét. Ca Hợp trong rõ Hợp có `l15` tới 65% (chữ kẻ caro đỏ viền trắng trên FOREST GREEN). Mốc `l15` hay `l20` đủ lề 2 lần với ca 024 sẽ loại 30–40 ca Hợp ở dòng 2a.
- **Vì sao mốc 15, không phải 10 hay 20:** mẫu FF báo (mặt trăng be trên LIGHT PINK) chênh L\* 8–15, mốc 10 bỏ sót. Mốc 20 bắt nhầm màu khác hẳn tông vẫn nổi (chữ cam viền navy trên ASH GREY có `le20` 74%).
- **Vì sao không thêm dòng rõ Không hợp theo độ sáng:** không đủ lề. Ca Hợp cao nhất có `le10` 53% (chữ hai màu trên SPORT GREY), nên không mốc nào cách ca Hợp 2 lần. Thử `le10` ≥ 80% hay 90%: không bắt thêm ca Không hợp nào (10–11 ca bắt được đều đã ở dòng 1a/1b), chỉ kéo thêm 4 ca Cân nhắc (chữ to tone trên tone).

**So với chỉ thêm mốc ΔE (phương án A1), độ sáng bắt thêm gì:**

- Trên dữ liệu tìm luật: thêm **10 ca, đều mang nhãn Hợp** (đơn đã bán), không ca Không hợp hay Cân nhắc nào. Trên bộ test: thêm 3 ca Hợp, không ca nào khác.
- Trong 10 ca đó, theo ảnh tôi xem lại (ý kiến của tôi, chưa ai chấm): 2 ca có phần chính gần cùng độ sáng với áo (`r05244` chữ da báo trên MILITARY GREEN, `r23024` tên ban nhạc đỏ sẫm trên NAVY), 2 ca chỉ chi tiết phụ chìm (`r21009`, `r09447`), 2 ca viền vàng trên ASH GREY trông vẫn rõ (`r05116`, `r05046`).
- **Ca 024 không bị điều kiện độ sáng chặn:** `le15` của nó chỉ 0,3% vì vằn rằn ri vụn, mảng nào cũng bị màu khác bao quanh. Ca này bị chặn bằng mốc ΔE < 30 (mục 2).
- Mẫu mặt trăng be trên LIGHT PINK của FF (ΔE ≈ 30, không có trong dữ liệu): mốc ΔE không chặn, `le15` chặn nếu mặt trăng đứng trơ trên áo. Tôi chưa đo được ca này vì không có file design.
- Mẫu chữ trắng trên SPORT GREY của FF: không điều kiện nào chặn, vì hex chuẩn tối hơn áo thật (vấn đề hex, đã ghi ở kế hoạch mục 5.7).

Tóm lại, với nhãn hiện có thì độ sáng **chưa chặn được lỗi nặng nào mà ΔE bỏ sót**. Nó được thêm vì định nghĩa nhãn mới, và chi phí là 10 ca Hợp chuyển sang GPT.

### 2. Ca 024

- **Chuyển `trace-v0-024` (Không hợp) và `trace-v0-050` (cùng design, áo SAND, Hợp) sang dữ liệu tìm luật.** Bỏ hai ca này khỏi `trace-v0.3` trước khi khoá: còn 107 ca (75 Hợp, 26 Không hợp, 6 Cân nhắc). Tôi đã đọc nhãn của đúng hai ca này trong `labels.jsonl`, không dùng nhãn nào khác của bộ test để dò mốc.
- Có ca 024 thì dòng 2b của v4.1 **không còn bộ mốc nào đủ lề** trong lưới cũ. Phải thêm một điều kiện mà ca 024 vượt ít nhất 2 lần.
- **Chọn: dòng 2b thêm phần in ΔE < 30 không quá 40%** (ca 024 có 85,2%, vượt 2,13 lần). Đây là A1 với mốc chặt hơn hai điểm thử cũ.

| Điều kiện thêm vào 2b | Ca 024 vượt mốc | Ca Hợp vào rõ Hợp (trên 252, đã có mốc `le15`) |
|---|---|---|
| Không thêm | lọt | 158 |
| ΔE < 30 ≤ 80% | 1,07 lần | 157 |
| ΔE < 30 ≤ 60% | 1,42 lần | 155 |
| ΔE < 30 ≤ 50% | 1,70 lần | 149 |
| **ΔE < 30 ≤ 40%** | **2,13 lần** | **133** |

- Thay bằng mốc độ sáng thì kém hơn: chưa tính `le15`, ΔE < 30 ≤ 40% giữ 143 ca Hợp; `l15` ≤ 15% giữ 137; `l20` ≤ 20% giữ 128.
- Hướng B (biên quanh hex) đã loại ở bản so sánh: không chặn được ca 024.
- Không bắt buộc thêm ca mới vào bộ test để bù. Bộ test còn 26 ca Không hợp.

### 3. Mốc mảng lộ ΔE < 30 của dòng 2b: 5% xuống 2%

Bộ dò chạy lại trên hex chuẩn; hoà thì lấy mốc chặt hơn. Với mốc ΔE < 30 ≤ 40% đã có, ba mức 2% / 5% / 10% cho bảng kết quả giống hệt nhau trên dữ liệu tìm luật, nên lấy 2%.

## Mốc mới (để đưa vào file cấu hình)

| Mốc | v4.1 | v4.2 | Số đo |
|---|---|---|---|
| 2a: mảng gần cùng độ sáng lộ, \|ΔL\*\| < 15, tối đa | không có | **0,04** | `exposed.exposed_share(rgba, hex, 15, "lightness")` (`le15`) |
| 2b: mảng gần cùng độ sáng lộ, \|ΔL\*\| < 15, tối đa | không có | **0,04** | như trên |
| 2b: phần in ΔE < 30 tối đa | không có | **0,4** | `exposed.submerged_share(rgba, hex, 30)` (`s30`) |
| 2b: mảng chìm lộ ΔE < 30 tối đa | 0,05 | **0,02** | `exposed.exposed_share(rgba, hex, 30)` (`e30`) |

Các mốc khác giữ như v4.1. So sánh tính cả dấu bằng. Gợi ý cấu hình (Opus quyết tên khoá):

```json
{
  "version": "v4.2",
  "reject_exposed": 0.5, "reject_delta": 12,
  "reject_small": {"printed_max": 0.03, "exposed_delta": 30, "exposed_min": 0.9},
  "accept_submerged": {"submerged_max": {"10": 0.05, "20": 0.2, "30": 0.4},
                       "lightness_exposed_max": {"15": 0.04}},
  "accept_enclosed": {"exposed_max": {"20": 0.01, "30": 0.02},
                      "submerged_max": {"10": 0.15, "20": 0.4, "30": 0.4},
                      "lightness_exposed_max": {"15": 0.04}}
}
```

Tool A phải đo thêm `le15` cho mỗi cặp. Ca kiểm cho test: số đo ca 024 (`s10` 0,0271; `s20` 0,2822; `s30` 0,8523; `e20` 0,0035; `e30` 0,0142; `le15` 0,0029; phần in 0,0996) phải ra **gửi GPT**.

### Cách chọn mốc

Dữ liệu tìm luật: 307 ca của bản so sánh (hex chuẩn) + ca 024 + ca 050 = **309 ca** (252 Hợp, 25 Cân nhắc, 32 Không hợp). Lề an toàn 2 lần như v3/v4.

| Nhóm mốc | Cách dò | Khác v4.1 |
|---|---|---|
| 1a | `rule_v3.pick_reject` | không |
| 1b | `rule_v4.pick_small` | không |
| 2a (ΔE) | `rule_v3.pick_accept`, lưới ΔE < 10 chỉ còn 2% / 5% | bỏ mức 10%: bản này chấm gắt hơn nên không nới mốc cũ (để nguyên lưới thì bộ dò chọn 10%, lề 2,05 lần) |
| 2b (ΔE) | như `rule_v4.pick_enclosed`, lưới thêm ΔE < 30: 30% / 40% / 50% / 60% / 80% / không giới hạn | điểm số là số ca Hợp vào rõ Hợp qua 2a **hoặc** 2b; duyệt lưới từ chặt đến lỏng, hoà thì giữ bộ chặt hơn |
| 2b ΔE < 10 | `rule_v4_1.pick_same_colour` | không |
| `le15` | Lưới 1 / 2 / 3 / 4 / 5 / 10 / 20%. Ca chặn: mọi ca không phải Hợp mà dòng 1a/1b không loại. Bỏ mốc nào có ca chặn nằm giữa mốc và 2 lần mốc. Trong các mốc còn lại lấy mốc nhận nhiều ca Hợp nhất (qua 2a hoặc 2b); hoà thì lấy mốc chặt hơn; không mốc nào qua thì lấy mốc chặt nhất của lưới | mới |

Mốc `le15` 4%: 35 ca chặn có `le15` từ 0 đến 3,3% (22 ca), rồi nhảy lên **9,0%**, 9,4%, 11,6%, 17%… Mốc phải nằm trên 3,3% và dưới 4,5%. **Trong lưới chỉ 4% qua được** (lề 2,25 lần với ca 9,0%); mọi mức khác đều có ca chặn nằm trong khoảng 1–2 lần mốc. Mốc này vì thế nhạy với vài ca chặn ở rìa.

| Mốc `le15` | 1% | 2% | 3% | **4%** | 5% | 10% | 20% | không có |
|---|---|---|---|---|---|---|---|---|
| Ca Hợp vào rõ Hợp (trên 252) | 128 | 131 | 133 | **133** | 134 | 137 | 140 | 143 |
| Đủ lề | không | không | không | **có** | không | không | không | — |

## Tỷ lệ khớp

Dữ liệu tìm luật, 309 ca. Tên loại áo theo dữ liệu cũ (Hoodie = G18500, Sweatshirt = G18000, T-Shirt = G5000, Youth = G5000B).

| Nhóm | Số cặp | Rõ Hợp v4.1 / **v4.2** | Gửi GPT v4.1 / **v4.2** | Rõ Không hợp v4.1 / **v4.2** |
|---|---|---|---|---|
| **Hợp (đã bán)** | 252 | 169 / **133 (53%)** | 83 / **119 (47%)** | 0 / **0** |
| — Hoodie | 68 | 46 / 31 | 22 / 37 | 0 |
| — Sweatshirt | 60 | 37 / 27 | 23 / 33 | 0 |
| — T-Shirt | 63 | 38 / 32 | 25 / 31 | 0 |
| — Youth | 61 | 48 / 43 | 13 / 18 | 0 |
| **Cân nhắc** | 25 | 2 / **1** | 21 / **22** | 2 / **2** |
| **Không hợp** | 32 | **1** (024) / **0** | 11 / **12** | 20 / **20 (63%)** |

- **Lỗi nặng: 0/32** (v4.1 trên hex chuẩn: 1, ca 024). Ca Không hợp gần mốc rõ Hợp nhất là ca 024, vượt 2,13 lần.
- **Code tự quyết 156/309 (50%)**, sai 3: 1 ca Cân nhắc vào rõ Hợp (hình nhỏ trên Hoodie MAROON, qua dòng 2a, số đo nào cũng thấp nên không mốc nào chặn được) và 2 ca Cân nhắc vào rõ Không hợp (như v4). v4.1 trên cùng dữ liệu: tự quyết 194 (63%), sai 5.
- **Chi phí: 36 ca Hợp chuyển từ rõ Hợp sang GPT.** 26 ca vì mốc ΔE < 30 của 2b, 10 ca vì `le15`. Ca Hợp gửi GPT lên **47%**, vượt mục tiêu "khoảng 35%" của v4.1. Hoodie mất nhiều nhất (46 → 31).
- 1 ca Cân nhắc (Sweatshirt CHARCOAL, ΔE < 30 chiếm 54%) rời rõ Hợp sang GPT nhờ mốc ΔE < 30.
- Ca Cân nhắc chưa vào rõ Hợp gần mốc nhất: vượt 1,17 lần ở 2b (T-Shirt NAVY), 1,34 lần ở 2a.

### Kiểm chéo theo design

5 phần × 20 lần chia, mỗi lần chọn lại mọi mốc trên 4 phần, chấm trên phần giữ ra.

| | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|
| Hợp (5.040 lượt) | 2.762 (55%) | 2.278 (45%) | **0** |
| Cân nhắc (500 lượt) | 25 (5%) | 435 | 40 (8%) |
| Không hợp (640 lượt) | **15 (2,3%)** | 248 | 377 (59%) |

- **15 lượt lỗi nặng đều là ca 024**, ở 15/20 lần nó nằm trong phần giữ ra: không có nó, bộ dò chọn "không giới hạn" cho mốc ΔE < 30 của 2b. Tức mốc này chỉ đứng trên một ca; dữ liệu còn lại không tự tìm ra.
- 25 lượt Cân nhắc vào rõ Hợp: ca MAROON 18, ca CHARCOAL 6, ca NAVY 1.
- 49/100 lần chia chọn đúng cả bộ mốc. `le15` 4%: 96 lần. ΔE < 30 của 2b ở mức 40%: 80 lần (không giới hạn 15, 80% 4, 60% 1). Mảng lộ ΔE < 30 ở mức 2%: 92 lần. ΔE < 10 của 2b ở mức 15%: 81 lần (20%: 19). Dòng 1a chọn ΔE < 12: 80 lần (ΔE < 10: 20). Dòng 1b: 97 lần.

### Bộ test trace-v0.3 (chạy một lần, sau khi đã chốt mốc)

107 ca (đã bỏ 024 và 050). Số đo độ sáng của bộ test đo bằng script tạm.

| Luật | Hợp: rõ Hợp / GPT / rõ KH | Cân nhắc | Không hợp | Code tự quyết | Sai |
|---|---|---|---|---|---|
| v4.1 | 49 / 26 / 0 | 1 / 5 / 0 | 0 / 16 / 10 | 60 | 1 (ca 005, Cân nhắc vào rõ Hợp) |
| **v4.2** | 35 / 40 / 0 | 0 / 6 / 0 | 0 / 16 / 10 | **45 (42%)** | **0** |

Không lỗi nặng. Ca Không hợp gần mốc rõ Hợp nhất (033) vượt 1,28 lần, mỏng hơn lề 2 lần của dữ liệu tìm luật. `le15` riêng nó chuyển 3 ca Hợp sang GPT. GPT phải xem 62/107 ca (v4.1: 47).

## Nhãn Hợp từ đơn đã bán có thể trái định nghĩa mới

Chỉ đếm theo số đo, **không đổi nhãn nào**. Trong 252 ca Hợp:

| Tiêu chí theo số đo | Số ca Hợp | Trong đó v4.1 cho rõ Hợp |
|---|---|---|
| Mảng gần cùng độ sáng lộ ra áo trên 4% (mốc luật) | 21 | 11 |
| … từ 10% | 14 | 6 |
| … từ 20% | 8 | 3 |
| Hoặc từ 10%, hoặc hơn nửa phần in có \|ΔL\*\| < 15 | 29 | 7 |

Để so: mảng này từ 20% có ở 18/32 ca Không hợp và 6/25 ca Cân nhắc.

Vài ca (mã trong `rule_v3/cases.jsonl`; nhận xét là của tôi khi xem ảnh phẳng):

| Ca | Áo | `le15` | Thấy gì |
|---|---|---|---|
| `r05268` | Hoodie SPORT GREY | 53% | Chữ hai màu; ba chữ màu be gần cùng độ sáng với áo |
| `r05244` | Hoodie MILITARY GREEN | 18% | Chữ da báo, phần nâu vàng gần cùng độ sáng với áo |
| `r21009` | T-Shirt BLACK | 33% | Chữ đỏ rõ; vòng tròn và chữ phụ xanh sẫm chìm |
| `r23024` | Youth NAVY | 7% | Hình trắng rõ; tên ban nhạc đỏ sẫm kém nổi |
| `r05116`, `r05046` | Hoodie ASH GREY | 23%, 20% | Chỉ viền vàng gần cùng độ sáng; chữ chính rõ |

Số đo không phân biệt được phần chính với chi tiết phụ, nên 21 ca này không phải đều trái định nghĩa.

**Đề xuất:** người chấm lại 29 ca ở dòng cuối bảng đếm (cùng trang chấm như B2b), cộng 4 ca Cân nhắc có 100% phần in gần cùng độ sáng (chữ to tone trên tone trên MILITARY GREEN, CHARCOAL ×2, MAROON), vốn chấm theo định nghĩa cũ. Ca nào đổi nhãn thì chạy lại bộ dò: khi đó mốc `le15` có ca Không hợp đỡ, thay vì chỉ dựa trên khoảng trống 3,3% → 9% như hiện nay. Trước khi có kết quả, v4.2 đã gửi cả 21 ca trên 4% cho GPT, không ca nào vào rõ Hợp.

## Giới hạn

- **Mốc ΔE < 30 của 2b chỉ dựa trên ca 024** (xem kiểm chéo). Một ca cùng kiểu mà ΔE < 30 dưới 40% vẫn lọt. Ca Hợp `r05244` (38%, dòng 2a) là kiểu này và chỉ bị giữ lại nhờ `le15`.
- **Mốc `le15` không dựa trên ca Không hợp nào nằm trong vùng rõ Hợp**; chỉ dựa trên khoảng trống trong số đo của các ca không phải Hợp. Trên nhãn hiện có nó không giảm lỗi nào.
- `le15` bỏ sót phần gần cùng độ sáng có hoạ tiết vụn hoặc có viền (ca 024). Phần chính kiểu này chỉ bị mốc ΔE chặn.
- Ở áo rất tối, |ΔL\*| phóng đại khác biệt: đen trên NAVY chênh L\* khoảng 20 nên độ sáng không thấy, phải nhờ ΔE (dòng 1a/1b và các mốc ΔE vẫn giữ).
- Hex chuẩn lệch áo thật (SPORT GREY) thì mọi số đo đều lệch theo.
- Ca Cân nhắc trong dữ liệu chấm theo định nghĩa cũ; theo định nghĩa mới một số có thể là Không hợp. Chưa chấm lại.
- Code tự quyết giảm còn 50% (bộ test 42%), GPT xem nhiều hơn. Nếu thấy quá đắt: mốc ΔE < 30 của 2b ở 50% giữ thêm 16 ca Hợp nhưng lề với ca 024 chỉ 1,70 lần. Phương án không chọn khác: thêm một dòng rõ Hợp thứ ba cho phép ΔE < 30 không giới hạn khi `l15` ≤ 15% (thêm 10 ca Hợp, lề 2,17 lần, cũng chỉ dựa trên ca 024).
- Dạng luật, lưới và số đo độ sáng được chọn sau khi đã xem toàn bộ dữ liệu tìm luật và ảnh ca 024. Bộ test chỉ chạy một lần sau khi chốt; nếu chỉnh tiếp theo kết quả đó thì nó không còn độc lập.
- Mọi giới hạn khác của [v4](luat-v4.md) và [v4.1](luat-v4-1.md) vẫn đúng (dòng 1b dựa trên 5 ca; 0/32 chỉ cho phép nói tỷ lệ lỗi nặng thật dưới khoảng 9%).

## Việc cho Opus

1. `training/backtracking/rule_v4_2.py`: hằng mốc như bảng trên, hàm `zone`, bộ dò theo "Cách chọn mốc", kiểm chéo, lệnh `trace`. Kết quả phải khớp các bảng ở đây.
2. Đưa ca 024 và 050 vào dữ liệu tìm luật (kèm số đo ΔE và độ sáng), bỏ khỏi `trace-v0.3`, cập nhật manifest (107 ca).
3. Đo `le15` trong tool A; `configs/rules-v4.2.json`; test cho từng dòng luật và ca 024.
4. Lưu số đo độ sáng của bộ test để lệnh `trace` chạy lại được.

Thêm màu hoặc hãng mới: thêm ca có nhãn, chạy lại bộ dò; không phải sửa dạng luật.

## Khi nào phải làm lại

Bộ test hoặc chấm mù có lỗi nặng; người chấm lại các ca ở mục "Nhãn Hợp từ đơn đã bán"; có danh sách mẫu FF báo sai; đổi bảng hex hoặc cách đo. Làm lại thì tạo file luật mới, không sửa đè file này.
