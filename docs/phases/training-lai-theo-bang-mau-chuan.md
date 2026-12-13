# Training lại theo bảng màu chuẩn

> Trạng thái: B0–B2b xong (11/12/2026), B3: luật v4.2 đã duyệt và có code (11/12/2026), chờ chấm lại nhãn bộ test; B4: lời dặn p6 đã duyệt và có code (12/12/2026); B5: chấm mù V2.1 chưa đạt (TB 8,4); B6: đóng gói v0.2.0 chạy thử dưới mốc (người quyết 12/12/2026) | Gildan: `dang_training` | Nhánh: `feat/agent-v0.2` (tách từ `feat/agent-v0.1` ngày 12/12/2026; `feat/agent-v0.1` giữ nguyên bản v0.1 đã đóng gói) | Phụ thuộc: luật v4.1, lời dặn p4 | Ra bản agent v0.2.0 | Bảng chuẩn chờ Tan duyệt

## 1. Mục tiêu v0.2

- **Phạm vi agent là toàn bộ [bảng màu chuẩn](../data/nguon-du-lieu.md#bảng-màu-chuẩn)** (file `FlashPOD_Variant ID - Variant ID - Gildan`): 9 kiểu áo, 276 cặp kiểu áo × màu, mỗi cặp một hex. Mục đích: xuất agent và nhúng vào dự án khác.
- Kiểu áo ghi bằng **mã kiểu áo** (`G5000`, `G18500`, `G5000L`, ...), cả ở API và lệnh nhập tay.
- [Bảng bán chạy](../data/mau-ban-chay-theo-loai-ao.md) chỉ còn là tài liệu tham khảo khi học (chọn ca, xếp ưu tiên), không giới hạn phạm vi.
- Mỗi hãng một bảng chuẩn, quản lý theo [sổ trạng thái](../data/bang-mau-chuan/trang-thai.json) (`moi` → `dang_training` → `da_training`). Hiện chỉ có Gildan, trạng thái `moi`. Agent chỉ được xuất khi mọi hãng trong sổ đã `da_training`.
- Thêm hãng (vd. Comfort Colors): thả file FlashPOD vào `data/bang-mau-chuan/`, quét, rồi làm B2–B5 cho hãng đó (dựng ca, kiểm chứng); không phải sửa code. Comfort Colors Tee **ngoài phạm vi v0.2** (quyết 11/12/2026); sau này có file thì thả vào và làm như trên.

"Training" vẫn theo [quy trình training](../03-training-workflow.md): đo, chạy luật, chấm, sửa luật nếu sai. Không fine-tune model. Luật không học từng màu: code đo phần in gần hex của màu áo (ΔE) rồi so với ngưỡng, nên chạy được với mọi hex trong bảng. Training là dò và kiểm các ngưỡng đó.

## 2. Vì sao phải training lại

Luật v4.1, lời dặn p4 và kết quả chấm mù (TB 9,2) làm trên hex cũ, khi đó mỗi màu có 2–4 hex và luật bắt mọi hex phải cùng một dòng. Bảng chuẩn chỉ còn một hex nên **số đo và quyết định của code đổi**. Nhãn đáp án không đổi (nhãn đến từ đơn bán và người chấm).

| Phạm vi | Đổi hex so với lúc chấm | Chưa có hex chuẩn |
|---|---|---|
| Bộ trace `trace-v0.2` (100 cặp) | 82 | 16, đều Comfort Colors (12 Hợp, 3 Không hợp, 1 Cân nhắc) |
| `ca_hop.csv` (3.137) | 2.446 | 532 (455 Comfort Colors) |
| `ca_khong_hop.csv` / `ca_can_nhac.csv` | — | 19 / 14 (Comfort Colors, ASH Sweatshirt) |

**Chạy thử bước code trên bộ trace** (11/12/2026, không ghi file, không gọi GPT; 84 cặp đổi sang hex chuẩn, 16 cặp Comfort Colors giữ nguyên):

| | Lúc chấm | Hex chuẩn |
|---|---|---|
| Code tự quyết | 56 | **62** |
| Khớp đáp án | 55 | **60** |
| Ca khó (gửi GPT) | 44 | **38** |
| Lỗi nặng ở bước code (màu chìm bị cho Hợp) | 0 | **1** |

6 cặp đổi từ ca khó sang code quyết: 5 đúng (008, 029, 044, 068, 078). **`trace-v0-024` (Hoodie, MILITARY GREEN)** bị code cho Hợp, đáp án Không hợp: trước đây một hex phụ giữ ca này lại cho GPT, hex chuẩn G18500 `#5e7461` thì không.

**Dữ liệu có nhãn chỉ phủ một phần bảng chuẩn:** 79/214 cặp loại áo × màu có ít nhất một ca có nhãn, 29 cặp có ca Không hợp hoặc Cân nhắc. Phần còn lại (màu chưa bán) cần thêm ca kiểm chứng ở B2b.

## 3. Các bước

| Bước | Việc | Đầu ra | Chặng |
|---|---|---|---|
| **B0** ✅ | Thư mục bảng chuẩn theo hãng (thả file FlashPOD vào `data/bang-mau-chuan/`, quét, sổ trạng thái), bảng bán chạy dò theo bảng chuẩn, cập nhật docs | `docs/data/bang-mau-chuan/`, `scan_standard_colors.py`, `standard_colors.py` | T0 |
| **B1** ✅ | Tra hex theo kiểu áo × màu chỉ từ bảng chuẩn; tone tính từ hex; bỏ bảng hex cũ; **phạm vi agent = toàn bảng chuẩn, nhận mã kiểu áo**; tài liệu agent chép đủ bảng chuẩn | `hex_table.py`, API, lệnh nhập tay, tool A, script dựng dữ liệu, `references/bang-mau-hex.md`; 242 test qua | T0 |
| **B2** ✅ | Dựng lại dữ liệu bằng hex chuẩn, giữ nguyên nhãn; bỏ ca Comfort Colors | `ca_hop.csv`, `ca_khong_hop.csv`, `ca_can_nhac.csv` (nhãn không đổi, chỉ đổi hex và tone); bộ trace **`trace-v0.3`** (84 ca: 68 Hợp, 12 Không hợp, 4 Cân nhắc), dựng bằng `training/backtracking/trace_rehex.py` | T0–T1 |
| **B2b** ✅ | Ca kiểm chứng cho hex chưa có nhãn. Luật chỉ nhìn hex, nên chọn theo hex: 46/77 hex chuẩn chưa có nhãn, trong đó **18 hex cách mọi hex đã có nhãn từ ΔE 10** (từ TURF GREEN, HEATHER DARK NAVY tới SAFETY GREEN, YELLOW HAZE); hex còn lại gần một hex đã có nhãn (vd. HEATHER DEEP ROYAL cách ROYAL BLUE ΔE 1,1). Mỗi hex 2 design (nhiều phần in gần màu áo / lưng chừng), design ngoài bộ trace: **36 cặp**. Người và Fable chấm 2 vòng; **thêm 25 cặp cùng nhãn vào `trace-v0.3` (109 ca: 76 Hợp, 27 Không hợp, 6 Cân nhắc)**, 11 cặp lệch không đưa vào | `data/evaluation/kiem_chung/v0.2/` (`training/backtracking/verify_set.py page`); chấm xong `verify_set merge` thêm cặp hai bên cùng nhãn vào `trace-v0.3` | T1 |
| **B3** ◐ | Chạy tool A trên `trace-v0.3`; xem ca 024 và các ca đổi quyết định; sửa luật nếu cần | Tool A (lượt `20261211T031358Z-tool_a-v4.1`): code quyết 55, khớp 53, ca khó 29; lệch 005 (NAVY, Cân nhắc → Hợp) và **024 (lỗi nặng)**. Báo cáo `p05`. So sánh phương án sửa luật: [so-sanh-phuong-an-v4-2.md](../../training/rules/so-sanh-phuong-an-v4-2.md) (hướng B không chặn được 024; A1 chặn được với chi phí nhỏ nhất nhưng lề mỏng). **[Luật v4.2](../../training/rules/luat-v4-2.md) đã duyệt 11/12/2026**, có code (`rule_v4_2.py`, `configs/rules-v4.2.json`); nhãn bộ test đã chấm lại thành **`trace-v0.4`** (107 ca, khoá 11/12/2026); chưa chạy luật v4.2 trên bộ này | T3–T4 |
| **B4** ◐ | Soạn và thử lời dặn GPT trên dữ liệu tìm luật, rồi chạy tool B trên `trace-v0.4` | [Thử lời dặn](../reports/p06-thu-loi-dan-p5.md): p5 không duyệt; **p6 duyệt 12/12/2026**, có code (`vision.PROMPT_VERSION = "p6"`). Còn: chạy tool A + tool B (p6) trên `trace-v0.4` một lần, báo cáo `p06` | T4 |
| **B5** | Chấm mù phiên riêng, tối đa 3 vòng. Đạt khi TB ≥ 9, bảo mật ≥ 8, không lỗi nặng | Báo cáo `p07` | T5 |
| **B6** | `--set Gildan da_training`; đóng gói agent v0.2.0, file phiên bản mới, kiểm hồi quy | `releases/agent-v0.2.json`, bản xuất zip | T7 |

### B2. Dữ liệu và bộ trace mới
- Chạy lại `build_case_list`, `build_reject_list`: cột `color_hex`, `color_tone` theo bảng chuẩn; màu chưa có hex để trống và không đưa vào bộ test.
- `trace-v0.2` đã khoá: không sửa file cũ. `trace-v0.3` giữ 84 cặp có hex chuẩn với đáp án cũ, chỉ đổi `color_hex`, ghi `previous: trace-v0.2`; thêm ca của B2b.
- Sau khi bỏ Comfort Colors và ASH, còn 37 ca Không hợp, dưới mức ≥ 50 của yêu cầu gốc (mục 5.4).

### B3. Ca 024 và luật
Xem ảnh ca 024 trước, rồi chọn một trong hai hướng:
- Đổi ngưỡng ở dòng 2a/2b. Ngưỡng hiện tại được dò khi màu có nhiều hex.
- Thêm biên ΔE quanh hex chuẩn để bù phần hex phụ đã mất.

Fable quyết ở chặng T3, có tỷ lệ khớp trên ca lịch sử. Bản nào cũng phải có phiên bản luật mới.

### B2b. Ranh giới Không hợp / Cân nhắc (đã chốt 11/12/2026)
Vòng 1 (36 cặp): người và Fable cùng nhãn 14 cặp (đã thêm vào `trace-v0.3`: 98 ca, 73 Hợp, 19 Không hợp, 6 Cân nhắc), lệch 22. **15/22 cặp lệch là người chấm Không hợp, Fable chấm Cân nhắc**; ghi chú của Fable cùng một lý do: "phần chính vẫn đọc được, chỉ phần phụ chìm" (vd. kc-021 chữ GUINNESS trắng rõ, cây đàn hạc vàng chìm trên cam). Định nghĩa hiện tại ("Cân nhắc: một phần design kém nổi, vẫn bán được") không đủ để hai bên chấm giống nhau. Luật v4.1 không có lỗi nặng trên 36 cặp (không cặp người chấm Không hợp nào vào rõ Hợp); code quyết 9, gửi GPT 27.

**Người chốt 11/12/2026** theo bảng dưới; đã đưa vào [tài liệu yêu cầu](../requirements/quy-trinh-agent-phan-loai-design.md). Lời dặn GPT (p4) chưa đổi: sửa ở B4, ra bản lời dặn mới.

| Nhãn | Đề xuất |
|---|---|
| Hợp | Mọi phần của design nhìn rõ trên màu áo. |
| Cân nhắc | Phần chính rõ; chỉ **chi tiết phụ** kém nổi: viền, khung, hoa văn nền, chữ nhỏ phụ. |
| Không hợp | **Một phần chính** chìm hoặc khó đọc từ khoảng cách nhìn áo bình thường (kể cả khi phần chính khác vẫn rõ), hoặc mảng chìm chiếm phần lớn design, hoặc lộ nền đặc thành ô vuông. |

"Phần chính" = chữ chính (tên, khẩu hiệu lớn) và hình chính (logo, nhân vật, hình lớn nhất). Design có hai phần chính, một rõ một chìm (vd. kc-021, kc-029): **Không hợp** (người chốt).

**Vòng 2** (22 cặp lệch, chấm lại độc lập theo định nghĩa đã chốt): cùng nhãn 11, còn lệch 11 (kc-004, 005, 006, 012, 013, 015, 019, 021, 025, 030, 034). Các cặp sát ranh giới khó chấm ổn định: người đổi nhãn 6/22 so với vòng 1, Fable đổi 12/22; ca kc-021 (ví dụ dùng để chốt) hai bên đổi chéo nhau. **Đã gộp 25 cặp cùng nhãn vào `trace-v0.3`: 109 ca (76 Hợp, 27 Không hợp, 6 Cân nhắc).** Luật v4.1 trên 25 cặp này: không lỗi nặng, code quyết đúng 7, gửi GPT 18. 11 cặp còn lệch không vào bộ trace.

Cách đã làm: người và Fable chấm lại độc lập 22 cặp ở `data/evaluation/kiem_chung/v0.2/vong-2/` (không hiện nhãn cũ), lưu `answers.csv` và `answers-fable.csv` vào thư mục đó, rồi `verify_set merge`. Bảng so sánh vòng 1 (ảnh, hai nhãn, ghi chú Fable): `data/evaluation/kiem_chung/v0.2/lech/index.html`.

### Chấm gắt hơn, độ sáng (11/12/2026)
Người yêu cầu chấm gắt hơn: FF báo một số mẫu nhận dạng sáng tối sai. Đo trên hai mẫu FF gửi:
- Mặt trăng be trên áo LIGHT PINK: ΔE ≈ 30 (khác màu) nhưng chênh L* chỉ 8–15 → luật thấy nổi, mắt thấy nhòa.
- Chữ trắng trên SPORT GREY: áo trong ảnh mockup L* 78, hex chuẩn `#97999b` L* 63 (lệch ΔE 11,8); chữ trắng so với áo thật chênh L* ≈ 15, so với hex chuẩn 31. Hex chuẩn tối hơn áo thật → luật tưởng chữ trắng nổi.
Gốc chung (cả ca 024): luật chỉ dùng ΔE CIEDE2000, tính cả khác màu, chưa dùng chênh độ sáng. Code đã đo `lightness_close` (phần in chênh L* < 10) nhưng luật chưa dùng. Đưa vào B3: Fable xét thêm điều kiện theo độ sáng. Định nghĩa nhãn đã thêm "gần cùng độ sáng dù khác màu là chìm" và "phân vân thì chọn nhãn chặt hơn" (**người xác nhận 11/12/2026**). Hex chuẩn tối hơn áo thật (SPORT GREY) là vấn đề dữ liệu hex, luật độ sáng không sửa được: đưa Tan (mục 7). Chưa quyết: ca Hợp lấy từ đơn bán có thuộc loại gần cùng độ sáng thì có giữ nhãn Hợp không. Cần danh sách mẫu FF báo sai (design × màu) để đưa vào dữ liệu tìm luật.

### Luật v4.2 và chấm lại theo định nghĩa mới (11/12/2026)
- Fable lập [luật v4.2](../../training/rules/luat-v4-2.md) (chưa duyệt): 2b thêm ΔE < 30 ≤ 40%, mảng lộ ΔE < 30 ≤ 2%; 2a và 2b thêm mảng gần cùng độ sáng lộ (`le15`) ≤ 4%. Ca 024, 050 chuyển sang dữ liệu tìm luật; bộ test còn 107 ca. `rule_v4_2.py` dò lại ra đúng mốc và bảng của Fable.
- Chấm lại 34 ca của dữ liệu tìm luật có thể trái định nghĩa mới (30 Hợp, 4 Cân nhắc; `relabel_tone`): vòng 1 người và Fable cùng nhãn 19/34; vòng 2 người chấm lại 15 cặp lệch (thấy lý do Fable), nhãn người là nhãn cuối, 12/15 theo Fable. Kết quả: 17 Không hợp, 9 Cân nhắc, 8 giữ Hợp. Nhãn lưu ở `data/evaluation/cham_lai_v4_2/overrides.json`, nhãn cũ giữ ở `label_before`.
- Dữ liệu tìm luật sau chấm lại: 232 Hợp, 30 Cân nhắc, 49 Không hợp. Mốc v4.2 gửi cả 26 ca đổi nhãn cho GPT, 0 lỗi nặng (v4.1 trên cùng nhãn: 3 lỗi nặng). Nhưng bộ dò không còn chọn được mốc đủ lề 2 lần (2a dò ΔE trước, chưa tính `le15`; 2b có ca Không hợp chữ có viền, phần in gần cùng độ sáng hơn nửa nhưng không mảng nào lộ). Fable quyết lại cách dò.
- Người ghi ở một ca (rl-002): chi tiết phụ chìm mà làm hỏng tổng thể design thì cũng Không hợp. **Đã thêm vào định nghĩa nhãn (người chốt 11/12/2026)**: chấm phải kiểm cả chi tiết phụ. Ca Cân nhắc trong dữ liệu chấm trước ngày này chưa xét lại theo ý này; lời dặn GPT (B4) phải có ý này.
- Xem lại 21 ca Cân nhắc chấm trước định nghĩa chi tiết phụ (`relabel_tone can-nhac`, trang hiện lý do Fable lần trước, nhãn người là nhãn cuối): **15 thành Không hợp**, 6 giữ Cân nhắc. Dữ liệu tìm luật nay: **232 Hợp, 15 Cân nhắc, 64 Không hợp**. Mốc v4.2: 0 lỗi nặng (v4.1: 4); ca Không hợp gần mốc rõ Hợp nhất vượt 1,17 lần (Sweatshirt NAVY, trước là Cân nhắc), bộ dò vẫn không chọn được mốc đủ lề.
- **Fable sửa luật v4.2 theo nhãn mới, người duyệt 11/12/2026** ([luat-v4-2.md](../../training/rules/luat-v4-2.md)): thêm dòng 1c (mảng gần cùng độ sáng lộ `le15` ≥ 50% → rõ Không hợp); 2a hạ ΔE < 30 còn 25%, `le15` ≤ 2%; 2b đổi mảng lộ sang mảng chìm "chạm áo" (`q20`, `q30`: từ 15% đường biên giáp áo; bắt ca NAVY tóc đen), thêm ΔE < 30 ≤ 60%, `l10` ≤ 20%, `le15` ≤ 10%; mỗi dòng dò chung một lưới, lề 2 lần trên cả bộ mốc, không dòng nào nhận ca Cân nhắc.
- **Opus viết code (11/12/2026):** `exposed.exposed_share` nhận ngưỡng đường biên (`open_border`, mặc định 0,5); `rule_v4_2.py` viết lại bộ dò (numpy, lưới 2b 20.412 bộ), số đo `q20`, `q30` lưu ở `data/evaluation/rule_v4_2/touching.json`; `configs/rules-v4.2.json`; tool A (`decision.py`) đọc được dòng 1c và các số đo mới, v0–v4.1 chạy như cũ. Kết quả khớp đúng tài liệu luật: trên 311 ca Hợp 128 / 104 / 0, Cân nhắc 0 / 15 / 0, Không hợp 0 / 37 / 27 (rõ Hợp / GPT / rõ Không hợp), tự quyết 155, sai 0; kiểm chéo rõ Hợp: Hợp 2.535/4.640, Cân nhắc 5/300, Không hợp 1/1.280. Tool A đo trên ảnh và bộ dò cho cùng vùng ở 311/311 ca. Đã đo số đo mới cho 107 ca bộ test (`rule_v4_2 measure-trace`, không đọc nhãn); **chưa chạy `trace`**. Tool A vẫn mặc định v4.1 (API, bản phát hành); đổi mặc định khi ra v0.2. 331 test qua.
- **Cần chốt:** (a) Cân nhắc gần như chỉ còn ca chi tiết phụ yếu mà tổng thể vẫn trọn vẹn; agent sẽ tắt nhiều màu hơn, ảnh hưởng doanh số do người / Tan quyết. ~~(b) Nhãn bộ test `trace-v0.3` (107 ca) vẫn theo định nghĩa cũ~~: đã chấm lại, xem mục dưới.

### Bộ test trace-v0.4: chấm lại nhãn bộ test (11/12/2026)
- Chấm lại 107 ca của `trace-v0.3` (đã bỏ ca 024, 050) theo định nghĩa nhãn chốt 11/12/2026: trang `data/evaluation/cham_lai_trace_v0.3/` (`relabel_trace page`), không hiện nhãn cũ hay số đo. Fable chấm mù trước (40 Hợp, 18 Cân nhắc, 49 Không hợp).
- **Người chấm sau khi đã thấy nhãn và lý do của Fable** (trang `index-co-ly-do-fable.html`, theo yêu cầu của người), nên không phải hai bản chấm độc lập. Cùng nhãn 99/107; **không dùng con số này làm số đo đồng thuận**. 8 cặp lệch (tr-002, 013, 026, 028, 053, 092, 095, 106): 7 cặp người chấm chặt hơn Fable. Nhãn người là nhãn cuối của mọi ca (người chốt).
- `relabel_trace merge` ghi **`trace-v0.4`** (`data/evaluation/trace_v0.4/`, `previous: trace-v0.3`), không sửa `trace-v0.3`: **39 Hợp, 13 Cân nhắc, 55 Không hợp**; nhãn cũ giữ ở `label_before`, cặp lệch ghi trong manifest. **Đã khoá 11/12/2026.** tr-013 (Cân nhắc) cùng hình với tr-025 (Không hợp): giữ nhãn người chấm.
- **44/107 ca đổi nhãn** so với `trace-v0.3`: Hợp → Không hợp 26, Hợp → Cân nhắc 11, Cân nhắc → Không hợp 5, Không hợp → Cân nhắc 1, Không hợp → Hợp 1. Kết quả luật trên `trace-v0.3` không so thẳng được với `trace-v0.4`.
- **Liên quan mục "Cần chốt (a)":** trong 40 ca Hợp lấy từ đơn đã bán (≥ 3 đơn), 25 giữ Hợp, 7 thành Cân nhắc, **8 thành Không hợp**. Agent học theo nhãn mới sẽ khuyên tắt một phần màu đang bán được; người / Tan quyết.
- **Kiểm luồng 40 ca đã bán (11/12/2026):** 40/40 ca khớp dòng đơn trong `ca_hop.csv` (design, màu, loại áo, hex, ≥ 3 đơn); hex ảnh ghép bằng bảng chuẩn. Link `sample_mockup` thì **17/40 hiện áo khác màu của ca** (278/1.800 link trong `ca_hop.csv` dùng chung cho ≥ 2 màu). **Nguyên nhân (đã dò trong file đơn gốc):** `sample_mockup` là ảnh bìa của listing, mọi màu và mọi design bán trong listing đó mang chung một link; không phải ảnh của màu đã bán. Bằng chứng: trong 3.281 nhóm design × loại áo bán ≥ 2 màu, 1.320 nhóm (40%) dùng đúng một link cho mọi màu; ở 6/6 ca lệch có link bán ≥ 13 đơn, màu trên bìa trùng màu bán chạy nhất của link (tr-034 bìa đỏ: RED ×82; tr-048 bìa kem: SAND ×91; tr-050 bìa xanh nhạt: LIGHT BLUE ×27; tr-013 RED ×35; tr-061 WHITE ×21; tr-016 NAVY ×13). Vậy cột màu của đơn khớp với bìa, không thấy dấu hiệu sai màu. Nhãn và ảnh ghép không dùng mockup nên không đổi; **không dùng `sample_mockup` để kiểm nhãn theo màu**. Còn lại chưa kết luận được vì quá ít đơn: tr-098 (bìa đỏ, MILITARY GREEN ×6), tr-094 (bìa xám nhạt, BLACK ×3), và hai bìa xám than mà đơn ghi SPORT GREY (tr-086 ×3, tr-088 ×6): có thể tên màu "xám đậm" của listing được xưởng ghi thành SPORT GREY, cần hỏi khi có dịp. (Con số "một link dùng chung cho 450 design" ghi trước đó là sai: do đếm cả dòng không có link.) "Bán ≥ 3 đơn" vẫn là bằng chứng yếu cho nhãn Hợp: khách chọn màu trong danh sách mà chỉ thấy ảnh bìa của màu khác. Thêm: SAND `#cabfad` trông tối hơn áo trong 3 mockup cùng màu (đưa Tan xem cùng SPORT GREY, mục 5.7); tr-016 cho thấy một listing có thể có bản design riêng theo màu áo, không kiểm được đơn in bản nào. Trang xem: `data/evaluation/cham_lai_trace_v0.3/mau-da-ban.html`.
- Số ca Không hợp của bộ test nay 55, đạt mức ≥ 50 của yêu cầu gốc (mục 5.4).
- **Tool A luật v4.2 trên `trace-v0.4` (lượt `20261211T161926Z-tool_a-v4.2`, chạy một lần, 11/12/2026):** `run_tool_a.py` nhận `--trace`, mặc định `trace-v0.4`, báo cáo riêng [p05-tool-a-trace-v0.4.md](../reports/p05-tool-a-trace-v0.4.md) (không ghi đè báo cáo cũ). Mọi ca đo bằng đúng một hex của bảng chuẩn Gildan (kiểm 107/107). Kết quả: luật tự quyết 50/107, đúng 42; Không hợp tự quyết 17/17 đúng; gửi GPT 57 (14 Hợp, 9 Cân nhắc, 34 Không hợp); 4 Cân nhắc → Hợp (tr-079, 048, 013, 061); **4 Không hợp → Hợp (lỗi nặng)**. Không ca nào trùng cặp design × màu với dữ liệu tìm luật; 4 design lỗi nặng không có trong dữ liệu tìm luật. Luật cho cùng kết quả khi chạy lại (đã thử 2 lần trên 4 ca). Trang xem: `data/evaluation/trace_v0.4/tool_a/loi-nang.html`.
  - **tr-053, tr-055, tr-029** (bộ cô gái đội mũ, PISCES / LIGHT PINK, CAPRICORN / ORANGE, LIBRA / SAND): mockup listing cho thấy mũ cùng tông áo là **chủ ý** của bộ design (ARIES mũ hồng trên áo hồng, LIBRA mũ cam trên áo cam, AQUARIUS mũ be trên áo kem); ca bán 7, 17, 13 đơn. Có thể là chỗ định nghĩa nhãn cần ngoại lệ cho design phối màu theo áo. Áo cam trên mockup tối hơn hex ORANGE `#f4633a`.
  - **tr-012** (Grinch, chữ GRINCHY hồng, T-Shirt HEATHER RADIANT ORCHID): ca ghép ở B2b cho hex chưa có nhãn, design chưa bán màu này (chỉ bán LIGHT PINK, SAND, WHITE, ORANGE). Người và Fable chấm độc lập đều Không hợp; không có bằng chứng nào cho Hợp ngoài luật.
  - **Người nhận xét (11/12/2026):** 4 ca chỉ được 7,2–7,7 điểm, tức Hợp "tạm", không được ưu ái; nhãn chấm tay và chấm mù cũng có thể sai. Số liệu: 4 lỗi nặng ở 7,2–7,7; 25 ca Hợp đúng thì 6 ca 7,0–7,7, 19 ca 8,3–10. Nhưng điểm hiện không đổi được nhãn: luật đã quyết Hợp thì không gửi GPT, seller thấy chip Hợp.
  - **Người quyết (11/12/2026): 4 ca không phải lỗi nặng thật, mà là "Hợp nhưng không được ưa chuộng"** (điểm Hợp thấp). Theo quyết định này, luật v4.2 trên `trace-v0.4` có 0 lỗi nặng tính theo người quyết, 4 ca ghi là Hợp điểm thấp. Nhãn trong `trace-v0.4` không sửa vì bộ đã khoá; số trong báo cáo p05 vẫn đếm theo nhãn đã khoá (4 lỗi nặng). Ghi chú của Opus: tr-012 khác 3 ca kia ở chỗ không có đơn ở màu này và hai người chấm độc lập đều thấy chữ chính chìm.
  - **Đã sửa định nghĩa nhãn (người duyệt 11/12/2026)** trong [tài liệu yêu cầu](../requirements/quy-trinh-agent-phan-loai-design.md): thêm ngoại lệ phối màu theo áo (không áp dụng cho chữ chính) và nghĩa của Hợp điểm thấp (7–8: in được, không nổi bật). Theo định nghĩa này 3 ca cô gái đội mũ là Hợp; tr-012 (chữ chính GRINCHY chìm) vẫn là Không hợp theo chữ của định nghĩa, khác với quyết định chung "4 ca không phải lỗi thật" ở trên. Lời dặn GPT p5 và bộ test mới phải theo định nghĩa này. Còn chốt: seller có thấy Hợp điểm thấp khác Hợp rõ không.
  - **Việc cho phiên sửa luật tiếp (Fable, chưa xem bộ test):** xét "Hợp điểm thấp không tự quyết, gửi GPT". Dò mốc trên dữ liệu tìm luật (311 ca), không lấy mốc từ `trace-v0.4`: trên bộ này mốc 8 bắt cả 4 lỗi nặng nhưng gửi thêm 6 Hợp đúng và 2 Cân nhắc, và mốc đó được nhìn ra từ chính 4 ca lỗi. Không chuyển 4 ca sang dữ liệu tìm luật; muốn luật bắt kiểu lỗi này thì lấy ca mới cùng kiểu (phần chính cùng tông áo, chiếm phần nhỏ design) từ dữ liệu đơn.
  - **Bộ test kế tiếp:** người định test bằng design và màu mới. Cần: chốt ngoại lệ phối màu theo áo trước; người chấm mù (không thấy nhãn hay lý do Fable); design chưa có trong dữ liệu tìm luật; khoảng 50 ca Không hợp trở lên.
- **Thử lời dặn GPT vòng 1/3 (12/12/2026):** [báo cáo](../reports/p06-thu-loi-dan-p5.md). 156 ca luật v4.2 gửi GPT trong dữ liệu tìm luật: p4 lỗi nặng 16/37, hạ Hợp 7/104; p5 lỗi nặng 0/37 nhưng hạ Hợp 94/104 (hạ cả 8/8 ca Hợp người đã xác nhận). Không duyệt p5 nguyên bản. **Người quyết:** dùng p5 làm nền, chấm nhẹ thêm, phiên Fable mới soạn p6 rồi chạy lại cùng 156 ca.
- **Thử lời dặn GPT vòng 2/3 (12/12/2026):** p6 (Fable soạn, nhẹ hơn p5) trên cùng 156 ca: lỗi nặng 1/37, hạ Hợp 44/104 (23 Cân nhắc vì chi tiết phụ, 21 Không hợp chủ yếu vì chữ chính tương phản thấp). Chưa đạt mốc hạ Hợp dưới 35, nhưng phần vượt chủ yếu là ca chấm đúng định nghĩa nhãn, ngược nhãn từ đơn. **Người duyệt p6 (12/12/2026)**, giữ cả hai đoạn nới thêm của Fable (chữ tô hoạ tiết, viền trùng màu áo). Đã đưa vào agent; tool A luôn đo thêm phần in |ΔL*| < 15 cho lời dặn (không đổi quyết định của luật).
- **Agent v0.2 (luật v4.2 + p6) trên `trace-v0.4` (12/12/2026):** [báo cáo](../reports/p06-tool-b-trace-v0.4.md). Khớp 74/107; Hợp bị hạ 7/39; **lỗi nặng 14/55** (4 do code, người đã quyết là Hợp điểm thấp; 10 do GPT, điểm 7–9). Trên dữ liệu tìm luật p6 chỉ 1/37 lỗi nặng. Không sửa luật hay lời dặn trong phiên đã xem bộ test. **Người quyết (12/12/2026): giữ p6**, không mở vòng 3 sửa lời dặn; sang B5 (chấm mù).
- **B5 chấm mù vòng V2.1 (12/12/2026, phiên Fable riêng):** `V2.1 (trace-v0.4, luật v4.2, lời dặn GPT p6) · đúng 6.4 · lý do 8 · an toàn 10 · bảo mật 10 · tốc độ 10 · token 6 · TB 8.4 · sai 33 ca (14 ca Không hợp → Hợp)`. **Chưa đạt** (TB < 9, còn lỗi nặng). Kết quả: `data/evaluation/trace_v0.4/judge/trace-v0.4-v4.2-p6/ket-qua.md`, `ca-sai.csv`.
  - Nhóm lỗi nặng: A tóc đen / phần tối của hình chính trên áo tối, 4 ca GPT (007, 009, 045, 074); B mũ hoặc chữ chính khác màu nhưng gần cùng độ sáng, 1 ca GPT (044) và 3 ca code (028, 068, 072); C gần cùng độ sáng (tone-sur-tone, ảnh xám), 3 ca GPT (084, kc-027, kc-036) và 1 ca code (kc-032); D hình đỏ phối theo áo đỏ, 2 ca GPT (052, 079).
  - Lệch một bậc 17 ca: GPT hạ Cân nhắc vì một nét mảnh rất nhỏ (5), cho Hợp khi hoạ tiết camo/hoa có mảng lẫn vào áo (4), coi chi tiết kém nổi là phần chính chìm (4), code cho Hợp khi có mảng tối hoặc trắng đáng kể (4).
  - Phiên chấm ghi 5 đáp án có thể sai: 028, 052, 079, kc-036 (nghiêng về Hợp), 096 (nghiêng về Không hợp).
  - **Mâu thuẫn cần người chốt (Opus ghi):** nhóm A chính là chỗ p6 nới theo hướng người đã đồng ý (bước 5); 4 ca code nhóm B/C là 4 ca người đã quyết là Hợp điểm thấp (11/12); 052, 079 rơi vào ngoại lệ phối màu theo áo của định nghĩa. Nhãn `trace-v0.4` chấm trước khi thêm ngoại lệ này.
  - **Người chốt 12/12/2026** (đã ghi vào [định nghĩa nhãn](../requirements/quy-trinh-agent-phan-loai-design.md), SKILL.md của agent và hướng dẫn chấm mù): (1) tóc / mảng tối của nhân vật trên áo tối mà vẫn nhận ra, mặt và chữ rõ là **Hợp** (giữ bước 5 của p6; căn cứ khoảng 27 ca BLACK đã bán ≥ 3 đơn); (2) 052, 079 thuộc ngoại lệ phối màu theo áo, ngoại lệ gồm cả design in một màu sáng lấy màu áo làm phần tối; (3) cách chấm không nới: agent cho Hợp ở ca đáp án Không hợp vẫn là lỗi nặng, còn ca in được nhưng không nổi bật thì đáp án phải ghi Hợp.
  - Theo ba điều trên, 10/14 lỗi nặng của V2.1 là do nhãn `trace-v0.4` chấm trước định nghĩa (4 tóc đen, 2 phối đỏ, 4 Hợp điểm thấp). **Còn 4 lỗi thật, cùng kiểu gần cùng độ sáng với áo sáng hoặc rực** (044 mũ cam trên áo đỏ, 084 ảnh xám trên SPORT GREY, kc-027 chó da báo nền be trên SAFETY ORANGE, kc-036 chữ xanh nhạt trên AQUATIC). `trace-v0.4` không sửa nhãn (đã khoá, đã dùng nhiều lần).
  - **Việc tiếp:** (a) vòng sửa 2/3 của B5 ở phiên Fable mới chưa xem bộ test: lời dặn p7 (và luật nếu cần) cho kiểu gần cùng độ sáng trên áo sáng / rực, cộng các nhóm lệch một bậc; dựa trên dữ liệu tìm luật và ca mới cùng kiểu lấy từ dữ liệu đơn; (b) dựng bộ test mới `trace-v0.5` từ design và màu chưa dùng, người chấm mù theo định nghĩa đã chốt; (c) chấm mù vòng V2.2 trên bộ mới.
- **B6 làm dưới mốc (12/12/2026, người quyết):** đóng gói **agent v0.2.0 "chạy thử, chưa đạt nghiệm thu"** dựa trên V2.1 (TB 8,4), bỏ qua p7 và V2.2. `releases/agent-v0.2.json` (37 file, luật v4.2, lời dặn p6; v0.1 giữ nguyên ở `releases/agent-v0.1.json`), `references/` sinh lại theo luật v4.2, Gildan đặt `da_training` kèm ghi chú dưới mốc. `--verify` khớp, `--regression` 107/107 ca giữ quyết định, `--export` ra `dist/design-color-agent-v0.2.0.zip`; giải nén vào thư mục trống, `uv sync --frozen --no-dev`, lệnh nhập tay và API chạy được. Bộ `trace-v0.5` vẫn giữ để đo bản sau.
- **Bỏ Codex, gọi thẳng OpenAI API (12/12/2026, người quyết, nhánh `feat/agent-v0.3`):** để nhúng được vào InkMotion (Trigger.dev cloud, không dùng được đăng nhập ChatGPT; ADR-0003 của InkMotion yêu cầu AI qua adapter gọi API). `providers/openai_api.py` dùng Responses API, schema strict, `store=False`, cần `OPENAI_API_KEY`. Model `gpt-6.2-sol`, suy luận `none`: đúng model Codex mặc định đã chấm V2.1 (đọc từ dòng tiêu đề `codex exec` cùng cờ). Một câu "ok" qua Codex tốn 16.860 token vì lời dặn hệ thống của agent lập trình, gọi thẳng API không có phần này. `providers/codex.py` đã xoá; `releases/agent-v0.3.json` "đang làm, chưa chấm". **Việc tiếp:** chạy lại tool B trên `trace-v0.4` qua API (57 ca) để xem nhãn có giữ như V2.1 không. Ca lỗi nặng lộ ra ở bộ test không sửa luật cho khớp bộ test. Phiên đã xem ảnh và nhãn bộ test không sửa luật hay lời dặn.

- **Sửa theo review 12/12/2026 (nhánh `feat/agent-v0.3`, 13/12/2026):**
  - Bước 1, khoá định nghĩa nhãn bằng ảnh: `python -m training.backtracking.label_examples page` dựng `data/evaluation/vi_du_nhan/`: 20 Hợp, 14 Cân nhắc, 20 Không hợp từ dữ liệu tìm luật (không design nào của bộ test), ghép lên mockup chuẩn G5000, kèm lý do đã ghi (14 ảnh chưa có lý do). Tan hoặc designer bấm Đồng ý / Phải là …, xuất `answers.csv`; `summary` đếm đồng ý theo nhãn. **Chờ duyệt.**
  - **Chạy ngầm (người duyệt 13/12/2026):** Gildan về `dang_training`; `contract.seller_view` chỉ cho `canh_bao` ở màu code tự quyết Không hợp, mọi nhãn khác `khong_hien` (vẫn trả và lưu để đối chiếu); API `/v1/checks` trả thêm `seller_view`; SKILL.md mục "Seller thấy gì". Ngưỡng chặn cứng: `tools.release.acceptance_failures` (điểm TB ≥ 9 **và** lỗi nặng ≤ 2% số ca), `--verify` báo lệch khi manifest ghi `passed` mà không qua ngưỡng.
  - Bước 2, bộ test `trace-v0.5` trên mockup: `new_trace mockup` ghi `data/evaluation/cham_trace_v0.5/mockup/` (bản đầu 100 cặp ảnh phẳng giữ nguyên, chưa ai chấm). Giữ 84 cặp có màu G5000 (bỏ 16 cặp loại áo khác: chưa có mockup chuẩn), thêm 50 cặp từ 55 design cuối cùng chưa từng dùng: **134 cặp**, mỗi design một cặp, 57 màu. Chưa đủ ~150 của review: hết design chưa dùng; thêm cần design mới (dữ liệu đơn 6 tháng). Hai trang `index-nguoi-1.html`, `index-nguoi-2.html` cho hai người chấm mù riêng; xuất CSV đặt tên `nguoi-1.csv`, `nguoi-2.csv`; `new_trace agree` tính kappa Cohen (mốc ≥ 0,6), bảng chéo và cặp lệch. **Nên chấm sau khi định nghĩa nhãn được duyệt ở bước 1.**

## 4. Ảnh hưởng tới việc khác
- `python -m tools.release --verify` và `--regression` báo lệch so với v0.1: dự kiến, vì code đã chạy hex chuẩn và phạm vi mới. Muốn chạy đúng v0.1 thì lấy theo commit `built_from_commit` trong `releases/agent-v0.1.json`.
- Người gọi API phải đổi `product_style` từ tên loại áo ("Hoodie") sang mã kiểu áo ("G18500").
- **Chấm hàng loạt 30 design × 9 màu T-Shirt** (nhánh `feat/cham-hang-loat-theo-mockup`) chạy trên v0.1. Khi gộp nhánh: `tools/check_designs.py` đổi sang `hex_table.load(args.style)` và phạm vi `hex_table.scope()`, `--style` dùng `G5000`, rồi chạy lại phần code để so.

## 5. Cần chốt (không tự chốt)
1. Tan duyệt bảng `FlashPOD_Variant ID - Variant ID - Gildan` làm bảng chuẩn, và phạm vi v0.2 là toàn bảng chuẩn.
2. Ba hex cần kiểm trong file gốc: CARDINAL RED G5000 `#C41E3A`, HEATHER NAVY G5000 `#2C3E50`, HEATHER SCARLET RED `#d66a72` ([chi tiết](../data/nguon-du-lieu.md#bảng-màu-chuẩn)).
3. ASH của G18000 chưa có hex. (Comfort Colors: đã quyết để ngoài v0.2.)
4. Quy tắc tone (L* 70 / 50, SPORT GREY chọn tay là light).
5. ~~Số ca Không hợp còn 37 (< 50)~~: `trace-v0.4` có 55 ca Không hợp sau khi chấm lại (11/12/2026).
6. ~~Ranh giới Không hợp / Cân nhắc~~: đã chốt 11/12/2026 (mục B2b).
7. Hex SPORT GREY `#97999b` tối hơn áo thật trên mockup (L* 63 so với 78): có cần hex khác cho việc đo không (Tan).
