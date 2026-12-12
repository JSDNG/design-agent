# Luật phân loại design × màu áo, bản v4.2

> **Bản chép từ nhánh training `feat/agent-v0.3`.** Các bước, script và đường dẫn `training/…`, `data/evaluation/…` nhắc dưới đây chỉ có ở nhánh đó.

> **Đã duyệt 11/12/2026** (người duyệt khi giao việc sửa bản này). Lập theo bước B3 của [kế hoạch training lại](../../docs/phases/training-lai-theo-bang-mau-chuan.md) (Fable quyết luật, mốc và cách dò; Opus viết code, file cấu hình, test). Thay [luật v4.1](luat-v4-1.md). v4.1 giữ nguyên để so sánh.
>
> Đây là **bản sửa sau khi chấm lại nhãn** theo định nghĩa mới (dữ liệu tìm luật 311 ca: 232 Hợp, 15 Cân nhắc, 64 Không hợp). Mốc dò bằng script tạm ngoài repo; `training/backtracking/rule_v4_2.py` (Opus viết lại 11/12/2026) dò lại ra đúng mốc, bảng và kiểm chéo ở đây.

## Đổi so với bản trước (bản "Chưa duyệt" cùng ngày)

| Phần | Bản trước | Bản này | Vì sao |
|---|---|---|---|
| Dòng 1c (mới) | không có | Mảng gần cùng độ sáng lộ ra áo từ 50% → rõ Không hợp | Sau chấm lại, ca Hợp cao nhất chỉ còn 25%, nên đã đủ lề 2 lần |
| 2a: ΔE < 30 | 40% | **25%** | Ca Không hợp CHARCOAL (ΔE < 30 chiếm 54%) chỉ vượt mốc cũ 1,34 lần |
| 2a: mảng gần cùng độ sáng lộ | 4% | **2%** | Dò chung với mốc ΔE; 2% và 3% nhận cùng số ca Hợp, lấy mốc chặt hơn; 4% nhận 1 ca Cân nhắc |
| 2b: mảng chìm | "lộ" (từ nửa đường biên giáp áo): ΔE < 20 ≤ 1%, ΔE < 30 ≤ 2% | **"chạm áo" (từ 15% đường biên giáp áo, số đo mới): ΔE < 20 ≤ 2%, ΔE < 30 ≤ 10%** | Ca Không hợp NAVY (tóc đen trên áo navy) có mảng chìm 41% phần in nhưng không được tính là lộ |
| 2b: phần in gần cùng độ sáng (mới) | không có | **\|ΔL\*\| < 10 không quá 20%** | Ca Không hợp chữ có viền, phần in gần cùng độ sáng nhiều mà không mảng nào lộ |
| 2b: phần in ΔE < 20 / ΔE < 30 | 40% / 40% | **50% / 60%** | Bộ dò chọn; ca 024 nay bị chặn bằng mảng chìm chạm áo, không còn nhờ mốc ΔE < 30 |
| 2b: mảng gần cùng độ sáng lộ | 4% | **10%** | Dò chung; mỗi dòng có mốc riêng |
| Cách dò 2a, 2b | Dò ΔE trước, `le15` sau, ΔE < 10 của 2b dò riêng | **Mỗi dòng dò chung một lưới gồm mọi mốc của dòng; lề 2 lần tính trên cả bộ mốc; cả hai dòng không được nhận ca Cân nhắc** | Bộ dò cũ không còn chọn được mốc nào đủ lề |

## Luật

Mỗi kiểu áo × màu có một hex chuẩn. Xét từ trên xuống.

| # | Nếu | Kết quả | Mã lý do |
|---|---|---|---|
| 1a | Mảng chìm lộ ra áo (ΔE < 12) ≥ 50% | Rõ Không hợp | `chim_net_chinh` |
| 1b | Design nhỏ (phần in ≤ 3% khung file) và mảng chìm lộ ra áo (ΔE < 30) ≥ 90% | Rõ Không hợp | `mau_gan_trung_mau_ao` |
| 1c | Mảng gần cùng độ sáng lộ ra áo (\|ΔL\*\| < 15) ≥ 50% | Rõ Không hợp | `tuong_phan_thap_vung_lon` |
| 2a | Phần in có ΔE < 10 không quá 5%, ΔE < 20 không quá 20%, ΔE < 30 không quá 25%; và mảng gần cùng độ sáng lộ ra áo (\|ΔL\*\| < 15) không quá 2% | Rõ Hợp | — |
| 2b | Mảng chìm chạm áo: ΔE < 20 không quá 2%, ΔE < 30 không quá 10%; phần in có ΔE < 10 không quá 15%, ΔE < 20 không quá 50%, ΔE < 30 không quá 60%; phần in gần cùng độ sáng (\|ΔL\*\| < 10) không quá 20%; mảng gần cùng độ sáng lộ ra áo (\|ΔL\*\| < 15) không quá 10% | Rõ Hợp | — |
| 3 | Còn lại | Gửi GPT | GPT chọn |

Luật chỉ dùng số đo, không có ngoại lệ theo tên màu, kiểu áo hay hãng. Code không tự gán Cân nhắc. So sánh tính cả dấu bằng.

### Số đo

| Tên | Nghĩa | Cách đo |
|---|---|---|
| `s10`, `s20`, `s30` | Phần in có ΔE < N so với áo | `exposed.submerged_share(rgba, hex, N)` |
| `l10` | Phần in có \|ΔL\*\| < 10 | `exposed.submerged_share(rgba, hex, 10, "lightness")` (đã lưu) |
| `e12`, `e30` | Mảng chìm **lộ**: mảng ΔE < N có từ **50%** đường biên giáp nền áo | `exposed.exposed_share(rgba, hex, N)` |
| `le15` | Mảng gần cùng độ sáng lộ: như trên với \|ΔL\*\| < 15 | `exposed.exposed_share(rgba, hex, 15, "lightness")` (đã lưu) |
| **`q20`, `q30`** (mới) | Mảng chìm **chạm áo**: mảng ΔE < N có từ **15%** đường biên giáp nền áo | như `exposed_share` nhưng ngưỡng đường biên 0,15 thay cho `OPEN_BORDER` 0,5; Opus thêm tham số, mặc định giữ 0,5 |

`q` luôn lớn hơn hoặc bằng `e` cùng mốc ΔE. Tôi đã đo `q20`, `q30` cho 311 ca bằng script tạm; kiểm 3 ca thì khớp với `exposed_share` khi đặt `OPEN_BORDER = 0.15`.

## Các quyết định

### 1. Cách dò 2a và 2b khi có cả ΔE và độ sáng

**Mỗi dòng dò chung một lưới gồm tất cả mốc của dòng đó** (ΔE, mảng chìm, độ sáng). Một bộ mốc được xét khi:

- mọi ca Không hợp vượt bộ mốc ít nhất 2 lần, tính bằng `rule_v4.branch_distance` trên **cả bộ** (ca chỉ cần vượt 2 lần ở một số đo bất kỳ);
- không ca Cân nhắc nào lọt vào dòng (trước chỉ áp cho 2b, nay áp cho cả 2a).

Trong các bộ được xét, lấy bộ nhận nhiều ca Hợp nhất. 2a dò trước; 2b tính điểm bằng số ca Hợp vào rõ Hợp qua 2a hoặc 2b. Hoà thì lấy bộ đứng trước trong lưới (lưới xếp từ chặt đến lỏng). Không còn bước dò riêng `pick_same_colour` và `pick_lightness`.

Lý do: dò ΔE trước rồi mới thêm `le15` thì ca `r09447` (Không hợp, Sweatshirt RED, mọi số đo ΔE đều trong mốc, `le15` 24,7%) chặn hết lưới ΔE, dù `le15` loại nó 12 lần. Tính lề trên cả bộ thì ca này không còn chặn.

Hệ quả: mốc `le15` của hai dòng khác nhau (2a 2%, 2b 10%), vì mỗi dòng có các ca Không hợp chặn khác nhau.

### 2. Dòng 2b thêm phần in gần cùng độ sáng: `l10` không quá 20%

Cần. Ba ca Không hợp là chữ hoặc hình có viền, phần gần cùng độ sáng nằm trong viền nên không mảng nào lộ hay chạm áo:

| Ca | Áo | `s10` | `l10` | Vượt mốc 20% |
|---|---|---|---|---|
| `r20959` (quần áo đỏ của các cô gái) | T-Shirt RED | 22% | 49,5% | 2,48 lần |
| `r23095` (chữ rằn ri) | Youth FOREST GREEN | 1% | 52,3% | 2,62 lần |
| `r09108` (chữ khối hoa nhạt) | Sweatshirt LIGHT PINK | 18% | 46,0% | 2,30 lần |

| Số đo thêm vào 2b | Bộ dò chọn | Ca Hợp vào rõ Hợp (trên 232) |
|---|---|---|
| Không thêm | phải siết ΔE < 10 còn 5%, ΔE < 20 còn 30% | 116 |
| **`l10`** | **20%** | **128** |
| `l15` | 25% | 117 |
| `l20` | không mốc nào giúp | 116 |

Các mức của `l10` (giữ nguyên mốc khác): 10% → 109 ca Hợp; 15% → 123; **20% → 128**; 25% → 135 nhưng lề còn 1,84 lần; bỏ hẳn → 140, lề 1,24 lần. Tức mốc này làm **12 ca Hợp** không vào được rõ Hợp.

### 3. Mốc ΔE < 30 của dòng 2b: 40% lên 60%

Bản trước đặt 40% chỉ để chặn ca 024. Nay ca 024 bị chặn bằng mảng chìm chạm áo (`q20` 4,3%, vượt mốc 2% 2,15 lần), nên mốc ΔE < 30 không còn phải gánh ca này.

| ΔE < 30 của 2b | Ca Hợp vào rõ Hợp | Lề của 2b |
|---|---|---|
| 40% | 114 | 2,08 |
| 50% | 120 | 2,08 |
| **60%** | **128** | **2,08** |
| 80% hoặc không giới hạn | 128 | 2,08 |

60%, 80% và không giới hạn cho cùng kết quả; lấy mốc chặt nhất. Kiểm chéo chọn 60% ở 83/100 lần chia, 80% ở 17 lần.

### 4. Ca NAVY (1,17 lần) và ca CHARCOAL (1,34 lần)

**Ca NAVY** (`c-76f41303049997bb-NAVY`, T-Shirt, hình cô gái tóc đen): tóc và váy đen chiếm 41% phần in, ΔE 10–20 so với áo navy, đứng trơ trên áo. Số đo "mảng lộ" bằng 0 vì mảng tóc có đường biên trong (giáp mặt, mắt, nét vẽ) dài hơn đường biên ngoài: chỉ **30,6%** đường biên giáp áo, dưới ngưỡng 50%. Đây là lỗi của số đo, không phải ca hiếm.

- **Xử lý: dòng 2b đổi từ mảng "lộ" (50% đường biên) sang mảng "chạm áo" (15% đường biên).** Ngưỡng 15% lấy bằng nửa tỷ lệ của ca NAVY (lề 2 lần). Ca NAVY nay vượt mốc 2b 20 lần.
- Không có số đo mới thì 2b chết: muốn đủ lề với ca NAVY phải hạ ΔE < 20 xuống 20%, khi đó 2b gần trùng 2a và cả luật chỉ nhận 89–97 ca Hợp (38–42%).
- Thử các ngưỡng đường biên khác, bộ dò chạy lại từ đầu:

| Ngưỡng đường biên | 10% | **15%** | 20% | 25% | 30% | 33% trở lên |
|---|---|---|---|---|---|---|
| Ca Hợp vào rõ Hợp | 126 | **131** | 135 | 136 | 138 | 89 (không còn 2b) |

(Hàng này dò với lưới ΔE < 10 của 2b có thêm mức 20%; bỏ mức đó, như bản chốt, thì 15% cho 128.) Từ 10% đến 30% đều dùng được; 20–30% giữ thêm 4–7 ca Hợp nhưng chỉ cách tỷ lệ của ca NAVY 1,0–1,5 lần.

**Ca CHARCOAL** (`c-8c019d8ef733cff7-CHARCOAL`, Sweatshirt, chữ xanh rêu và cảnh hồ): ΔE < 30 chiếm 54%, mảng chạm áo ΔE < 30 chiếm 21%.

- **Xử lý ở 2a: hạ mốc ΔE < 30 từ 40% xuống 25%** (thêm mức 25% vào lưới; ca này vượt 2,15 lần). 2a mất 16 ca Hợp (105 → 89), phần lớn vào lại qua 2b.
- Ở 2b ca này vượt 2,08 lần nhờ mốc mảng chạm áo ΔE < 30 ≤ 10%.
- Phương án không chọn: giữ 40% và thêm số đo mảng chạm áo vào 2a. 2a nhận nhiều hơn (95–98) nhưng tổng hai dòng giảm còn 124–126.

### 5. Dòng rõ Không hợp theo độ sáng: thêm dòng 1c

Bản trước không thêm được vì ca Hợp cao nhất có `le10` 53%. Ca đó (`r05268`, chữ hai màu trên SPORT GREY) nay là Không hợp. Ca Hợp cao nhất còn `le15` **25,0%** (`r08816`, Sweatshirt SAND).

- **Dòng 1c: `le15` ≥ 50% → rõ Không hợp.** Bắt thêm **5 ca Không hợp** mà 1a/1b không bắt: `r05268` (52,7%) và 4 ca chữ to tone trên tone (MILITARY GREEN, CHARCOAL ×2, MAROON, đều 100%). Không ca Hợp hay Cân nhắc nào bị bắt.
- Lề vừa đủ: 25,0% × 2 = 50%. Ca `r05268` chỉ cao hơn mốc 2,7 điểm. Mốc 60% trở lên thì chỉ còn 4 ca.
- Cách dò: như `rule_v3.pick_reject`, lưới 50 / 60 / 70 / 80 / 90%; bỏ mốc thấp hơn 2 lần ca Hợp cao nhất; lấy mốc bắt nhiều ca Không hợp nhất, hoà thì mốc cao hơn.
- Phương án không chọn: mảng chìm lộ ΔE < 20 ≥ 80% (ca Hợp cao nhất 27,5%) bắt 7 ca, trong đó 3 ca 1c không bắt (FOREST GREEN, SPORT GREY, ASH GREY). Chưa thêm vì chỉ dựa trên 3 ca; nên xét lại khi có thêm ca Không hợp.

### 6. Ca 024

Giữ như bản trước: `trace-v0-024` (Không hợp) và `trace-v0-050` (cùng design, Hợp) nằm trong dữ liệu tìm luật; bộ test `trace-v0.3` còn 107 ca. Khác trước: mốc chặn ca 024 không còn chỉ dựa trên chính nó. Trong kiểm chéo, khi ca 024 nằm ở phần giữ ra, nó **không lọt lần nào** (bản trước: lọt 15/20 lần).

## Mốc (để đưa vào file cấu hình)

| Dòng | Số đo | v4.1 | Bản trước | **Bản này** |
|---|---|---|---|---|
| 1c | `le15` tối thiểu | — | — | **0,5** |
| 2a | `s10` / `s20` / `s30` tối đa | 0,05 / 0,2 / 0,4 | 0,05 / 0,2 / 0,4 | 0,05 / 0,2 / **0,25** |
| 2a | `le15` tối đa | — | 0,04 | **0,02** |
| 2b | `e20` / `e30` tối đa | 0,01 / 0,05 | 0,01 / 0,02 | **bỏ**, thay bằng `q` |
| 2b | `q20` / `q30` tối đa | — | — | **0,02 / 0,1** |
| 2b | `s10` / `s20` / `s30` tối đa | 0,15 / 0,4 / — | 0,15 / 0,4 / 0,4 | 0,15 / **0,5 / 0,6** |
| 2b | `l10` tối đa | — | — | **0,2** |
| 2b | `le15` tối đa | — | 0,04 | **0,1** |

Dòng 1a, 1b giữ như v4.1. Gợi ý cấu hình (Opus quyết tên khoá):

```json
{
  "version": "v4.2",
  "reject_exposed": 0.5, "reject_delta": 12,
  "reject_small": {"printed_max": 0.03, "exposed_delta": 30, "exposed_min": 0.9},
  "reject_lightness": {"exposed_delta_l": 15, "exposed_min": 0.5},
  "accept_submerged": {"submerged_max": {"10": 0.05, "20": 0.2, "30": 0.25},
                       "lightness_exposed_max": {"15": 0.02}},
  "accept_enclosed": {"touching_border": 0.15,
                      "touching_max": {"20": 0.02, "30": 0.1},
                      "submerged_max": {"10": 0.15, "20": 0.5, "30": 0.6},
                      "lightness_submerged_max": {"10": 0.2},
                      "lightness_exposed_max": {"15": 0.1}}
}
```

Tool A phải đo thêm `le15`, `l10`, `q20`, `q30` cho mỗi cặp.

Ca kiểm cho test:

| Ca | Số đo | Phải ra |
|---|---|---|
| 024 | `s10` 0,0271; `s20` 0,2822; `s30` 0,8523; `q20` 0,043; `q30` 0,157; `l10` 0,1979; `le15` 0,0029; phần in 0,0996 | gửi GPT |
| NAVY | `s10` 0,001; `s20` 0,438; `s30` 0,469; `q20` 0,4057; `q30` 0,4317; `l10` 0,016; `le15` 0,001 | gửi GPT |
| `r20959` | `s10` 0,221; `s20` 0,334; `s30` 0,368; `q20` 0,0007; `q30` 0,0014; `l10` 0,495; `le15` 0,001 | gửi GPT |
| `r05268` | `le15` 0,5271; `e12` 0,001 | rõ Không hợp (1c) |

### Cách chọn mốc

Dữ liệu: `rule_v4_2.load_cases()`, 311 ca, nhãn đã chấm lại. Lề 2 lần. Lưới (từ chặt đến lỏng):

| Nhóm | Cách dò | Lưới |
|---|---|---|
| 1a | `rule_v3.pick_reject` | như cũ |
| 1b | `rule_v4.pick_small` | như cũ |
| 1c | như mục 5 | `le15`: 0,5 / 0,6 / 0,7 / 0,8 / 0,9 |
| 2a | dò chung (mục 1) | `s10`: 0,02 / 0,05 · `s20`: 0,1 / 0,15 / 0,2 · `s30`: 0,2 / 0,25 / 0,3 / 0,4 · `le15`: 0,01 / 0,02 / 0,03 / 0,04 / 0,05 / 0,1 / 0,2 |
| 2b | dò chung, điểm tính cả 2a | `q20`: 0,01 / 0,02 / 0,05 · `q30`: 0,02 / 0,05 / 0,1 · `s10`: 0,05 / 0,1 / 0,15 · `s20`: 0,3 / 0,4 / 0,5 · `s30`: 0,3 / 0,4 / 0,5 / 0,6 / 0,8 / không giới hạn · `le15`: như 2a · `l10`: 0,1 / 0,15 / 0,2 / 0,25 / 0,3 / không giới hạn |

- Lưới không có mức lỏng hơn v4.1 cho `s10` (2a tối đa 5%, 2b tối đa 15%): bản này chấm gắt hơn nên không nới phần trùng hẳn màu áo. Cho 2b thêm mức 20% thì bộ dò chọn 20% và nhận thêm 3 ca Hợp.
- Lưới 2b có 20.412 bộ; nên tính bằng mảng numpy (script tạm chạy 100 lần chia trong khoảng 20 giây).
- Không bộ 2b nào qua thì luật chỉ còn 2a. Không bộ 2a nào qua thì báo lỗi.
- Ngưỡng đường biên 15% của `q` là một phần của số đo, không nằm trong lưới.

Mốc 2a: ΔE < 30 ở 20 / 25 / 30 / 40% nhận 86 / **89** / 93 / 105 ca Hợp, lề 2,35 / **2,15** / 1,79 / 1,34. `le15` của 2a ở 1 / 2 / 3% nhận 86 / **89** / 89; từ 4% thì ca Cân nhắc MAROON (3,3%) lọt vào.

## Tỷ lệ khớp

Dữ liệu tìm luật, 311 ca, nhãn mới. Ba luật chấm trên cùng dữ liệu. Tên loại áo theo dữ liệu cũ (Hoodie = G18500, Sweatshirt = G18000, T-Shirt = G5000, Youth = G5000B).

| Nhóm | Số cặp | Rõ Hợp: v4.1 / bản trước / **bản này** | Gửi GPT | Rõ Không hợp |
|---|---|---|---|---|
| **Hợp (đã bán)** | 232 | 167 / 133 / **128 (55%)** | 65 / 99 / **104 (45%)** | 0 / 0 / **0** |
| — Hoodie | 64 | 45 / 31 / 36 | | |
| — Sweatshirt | 54 | 37 / 27 / 25 | | |
| — T-Shirt | 56 | 37 / 32 / 28 | | |
| — Youth | 58 | 48 / 43 / 39 | | |
| **Cân nhắc** | 15 | 2 / 1 / **0** | 13 / 14 / **15** | 0 / 0 / **0** |
| **Không hợp** | 64 | **4** / 0 / **0** | 38 / 42 / **37** | 22 / 22 / **27 (42%)** |

| | v4.1 | Bản trước | **Bản này** |
|---|---|---|---|
| Lỗi nặng (Không hợp vào rõ Hợp) | 4 | 0 | **0** |
| Ca Không hợp gần mốc rõ Hợp nhất | lọt | 1,17 lần | **2,08 lần** |
| Code tự quyết | 195 (63%) | 156 (50%) | **155 (50%)** |
| Trong đó sai | 6 | 1 | **0** |
| Bộ dò chọn được mốc đủ lề trên nhãn mới | không | không | **có** |

- Ca Không hợp gần mốc nhất: `r05244` (Hoodie MILITARY GREEN) và ca CHARCOAL, đều 2,08 lần ở 2b; rồi ca 024 (2,15), `r09108` (2,30), ORANGE (2,38), `r20959` (2,48).
- Ca Cân nhắc gần mốc nhất: Hoodie DARK CHOCOLATE vượt 1,17 lần ở 2b; Hoodie MAROON vượt 1,23 lần ở 2b và 1,64 lần ở 2a. Ca Cân nhắc không có lề 2 lần, chỉ cần không lọt.
- So với bản trước: 22 ca Hợp rời rõ Hợp (13 vì `q20`, 6 vì `l10`, 3 vì `q30`), 17 ca Hợp vào thêm. Ca Hợp vào rõ Hợp: 79 qua cả hai dòng, 10 chỉ qua 2a, 39 chỉ qua 2b.
- 27 ca rõ Không hợp: 22 theo 1a/1b, 5 theo 1c.
- 41 ca đổi nhãn: 32 ca thành Không hợp gồm 7 vào rõ Không hợp (2 có từ trước, 5 nhờ 1c) và 25 gửi GPT; 9 ca thành Cân nhắc đều gửi GPT.

### Kiểm chéo theo design

5 phần × 20 lần chia, mỗi lần chọn lại mọi mốc trên 4 phần, chấm trên phần giữ ra.

| | Rõ Hợp | Gửi GPT | Rõ Không hợp |
|---|---|---|---|
| Hợp (4.640 lượt) | 2.535 (55%) | 2.105 (45%) | **0** |
| Cân nhắc (300 lượt) | 5 (1,7%) | 295 | 0 |
| Không hợp (1.280 lượt) | **1 (0,08%)** | 741 | 538 (42%) |

- 1 lượt lỗi nặng: `r05244`. 5 lượt Cân nhắc vào rõ Hợp: đều ca MAROON.
- Bản trước: 15/640 lượt lỗi nặng (2,3%), đều ca 024. Không chạy lại được kiểm chéo của v4.1 và bản trước trên nhãn mới vì bộ dò của chúng báo "không có bộ mốc đủ lề".
- 41/100 lần chia chọn đúng cả bộ mốc. Từng phần: 2a đúng bộ 74 lần (ΔE < 30 ở 25%: 79, ở 40%: 19); 2b đúng bộ 77 lần (`q20` 2%: 97; `q30` 10%: 100; `l10` 20%: 82, 25%: 14, không giới hạn: 4; ΔE < 10 ở 15%: 84, 10%: 16); 1c ở 50%: 98; 1a ΔE < 12: 80; 1b: 97.

### Bộ test trace-v0.3

> **Cập nhật 11/12/2026:** nhãn bộ test đã chấm lại thành `trace-v0.4` (107 ca, khoá) và luật v4.2 đã chạy trên đó một lần: tự quyết 50/107, đúng 42, 4 ca Không hợp vào rõ Hợp (điểm 7,2–7,7). Người quyết 4 ca này là Hợp điểm thấp, không phải lỗi thật; định nghĩa nhãn đã thêm ngoại lệ phối màu theo áo. Chi tiết: [báo cáo](../../docs/reports/p05-tool-a-trace-v0.4.md), [kế hoạch](../../docs/phases/training-lai-theo-bang-mau-chuan.md). Phần dưới giữ nguyên như lúc soạn.

**Chưa chạy lại** cho bản này: chưa có `q20`, `q30`, `l10` của bộ test, và nhãn bộ test còn theo định nghĩa cũ (kế hoạch đã ghi phải chấm lại). Kết quả bản trước trên bộ test (45/107 tự quyết, 0 sai) không còn áp dụng. Chạy một lần sau khi Opus viết xong code và bộ test đã chấm lại; tôi không đọc nhãn bộ test khi sửa bản này.

## Giới hạn

- **Ngưỡng đường biên 15% và việc dùng `l10` được chọn sau khi xem ca NAVY và ba ca chữ có viền.** Kiểm chéo chọn lại mốc nhưng không chọn lại dạng luật, nên con số kiểm chéo lạc quan hơn thực tế.
- **Ca 024 đứng trên khoảng cách nhỏ:** `q20` 4,3% so với mốc 2%. Tỷ lệ là 2,15 lần nhưng tuyệt đối chỉ 2,3 điểm.
- **Dòng 1c có lề vừa đủ 2,0 lần** và dựa trên 5 ca, trong đó 4 ca là chữ to tone trên tone.
- **Ca Cân nhắc MAROON** (hình nhỏ, mọi số đo thấp) chỉ bị giữ ngoài 2a nhờ `le15` 3,3% so với mốc 2%; nó lọt 5/20 lần khi nằm ở phần giữ ra.
- Số đo không phân biệt phần chính với chi tiết phụ, cũng không thấy "chi tiết phụ chìm làm hỏng tổng thể". 37/64 ca Không hợp vẫn phải nhờ GPT; lời dặn GPT (B4) phải mang định nghĩa mới.
- Code tự quyết vẫn khoảng 50%; ca Hợp gửi GPT 45%, cao hơn mục tiêu "khoảng 35%" của v4.1.
- `le15` và `q` bỏ sót phần chìm có hoạ tiết vụn nằm hẳn trong hình; phần này chỉ bị `s` và `l10` chặn.
- Ở áo rất tối, |ΔL\*| phóng đại khác biệt (đen trên NAVY chênh L\* khoảng 20), nên ca NAVY phải bắt bằng ΔE.
- Hex chuẩn lệch áo thật (SPORT GREY) thì mọi số đo lệch theo.
- 0/64 lỗi nặng chỉ cho phép nói tỷ lệ lỗi nặng thật dưới khoảng 5%. Dòng 1b vẫn dựa trên 5 ca.

## Việc cho Opus

1. `tools/contrast_analysis/exposed.py`: `exposed_share` nhận ngưỡng đường biên (mặc định 0,5 như cũ). Đo và lưu `q20`, `q30` cho dữ liệu tìm luật và bộ test, cạnh `lightness.json`.
2. `training/backtracking/rule_v4_2.py`: hằng mốc, `zone` có dòng 1c, bộ dò và lưới theo "Cách chọn mốc", kiểm chéo. Phải ra đúng: mốc tự chọn bằng mốc ở đây; bảng 128/104/0, 0/15/0, 0/37/27; kiểm chéo 2.535 / 5 / 1.
3. Tool A đo `le15`, `l10`, `q20`, `q30`; `configs/rules-v4.2.json`; test cho từng dòng luật và bốn ca kiểm.
4. Chấm lại nhãn bộ test theo định nghĩa mới rồi mới chạy lệnh `trace`.

Thêm màu hoặc hãng mới: thêm ca có nhãn, chạy lại bộ dò; không phải sửa dạng luật.

## Khi nào phải làm lại

Bộ test hoặc chấm mù có lỗi nặng; đổi nhãn thêm; có danh sách mẫu FF báo sai; đổi bảng hex hoặc cách đo. Làm lại thì tạo file luật mới, không sửa đè file này.
