# Quy trình training Agent phân loại design theo màu áo

> Người triển khai: **Quỳnh** · Người chốt: **Tan** · Bản 04/12/2026
> Tài liệu tham khảo (đọc thêm nếu cần): [Luồng training AI agent](https://claude.ai/artifact/FKA3AKgXJt5MwXuhynA4wv) · [Thiết kế agent kiểm design hợp màu áo](https://claude.ai/artifact/MagXnDZ2rWThzxTmz32a5N)
> Chỗ đánh dấu **⚠️ CẦN CHỐT** là chưa quyết, Quỳnh hỏi lại Tan trước khi làm bước đó.

---

## 0. Đọc nhanh trong 1 phút

- **Agent làm gì:** với mỗi cặp *design × màu áo*, agent phân loại **Hợp / Cân nhắc / Không hợp**, kèm điểm 0–10 và tối đa 3 lý do tiếng Việt. Mục tiêu: seller không bật những màu làm design bị chìm hay in xấu.
- **Agent chỉ gợi ý (cấp 1).** Không sửa design, không sửa listing, không xoá gì, không đụng giá hay bảng tiền (theo ADR-0003).
- **Cách train:** *backtracking + trace*. Không bắt người chấm tay trước. Lấy dữ liệu thật đã xảy ra (màu nào bán được, màu nào bị tắt, cái nào in xấu) làm đáp án, cho AI truy ngược ra luật, rồi chạy lặp nhiều vòng và chấm mù đến khi đạt điểm.
- **Phân vai model (đã chốt):** **Fable** (Claude) lên plan và chấm; **Opus** (Claude) viết code; **GPT qua Codex** là "não" chạy thật hằng ngày.
- **Ngưỡng đạt (đã chốt):** điểm trung bình ≥ **9/10** **và** trục bảo mật ≥ **8/10** riêng (không được bù bằng điểm trung bình).

---

## 1. Mục tiêu và phạm vi

**Mục tiêu đo được**
1. Giảm số biến thể màu bị chìm/in xấu lên listing.
2. Seller thấy gợi ý màu ngay trên trang design và form tạo listing, không làm chậm form.
3. Tốn ít token: phần lớn ca do code tự quyết, chỉ ca lưng chừng mới gọi GPT vision.

**Trong phạm vi (đợt này)**
- Phân loại độ hợp của design với từng màu áo trong **bảng màu bán chạy 6 tháng** (chỉ dùng các màu đó, theo kế hoạch của Tan).
- Lưu gợi ý vào bảng riêng, hiện chip màu trên giao diện.

**Ngoài phạm vi (làm sau)**
- Tự bật/tắt màu trên listing (cấp 2, 3).
- Phân loại niche, style, chất lượng design (xem mục 9, bộ nhãn mở rộng).
- Mọi thứ liên quan giá, ví, payout, settlement, KYC: **không bao giờ**.

---

## 2. Input / Output

| | Nội dung | Nguồn |
|---|---|---|
| **Input** | File in PNG có nền trong suốt (mặt trước/sau) | `design_files` |
| | Nhóm màu designer khai: light / dark / all | `designs.tone` |
| | Kiểu in DTG / DTF | `design_sets.print_method` |
| | Bảng màu áo bán chạy 6 tháng theo kiểu áo | Đơn hàng (⚠️ CẦN CHỐT nguồn, mục 10) |
| | **Mã hex của từng màu áo** | **Chưa có**, phải bổ sung ở Bước 2 |
| | Ảnh mockup (chỉ cho ca lưng chừng) | Task mockup có sẵn, `mockup_templates` |
| **Output** (mỗi cặp design × màu) | Nhãn: `hop` / `can_nhac` / `khong_hop` | |
| | Điểm 0–10 | |
| | Tối đa 3 lý do tiếng Việt (vd "chữ đen chìm 60% trên áo Navy") | |
| | Số đo: độ tương phản ΔE, % diện tích bị chìm, có nền đặc hay không | |
| | Nguồn quyết định: `code` hay `gpt_vision` | |
| **Lưu ở** | Bảng gợi ý mới, đề xuất tên `design_color_checks`. Chỉ ghi vào bảng này. | |

*ΔE: con số đo độ khác nhau giữa 2 màu. ΔE nhỏ = 2 màu gần nhau = design dễ chìm trên áo.*

---

## 3. Bộ nhãn

**Nhãn chính (đợt này):**

| Nhãn | Nghĩa | Ví dụ |
|---|---|---|
| **Hợp** | Design nổi rõ, in đẹp trên màu này | Chữ trắng trên áo Black |
| **Cân nhắc** | Phần chính rõ; chỉ **chi tiết phụ** kém nổi (viền, khung, hoa văn nền, chữ nhỏ phụ), tổng thể design vẫn trọn vẹn, vẫn bán được | Viền vàng trên áo Irish Green |
| **Không hợp** | **Một phần chính** chìm hoặc khó đọc từ khoảng cách nhìn áo bình thường, kể cả khi phần chính khác vẫn rõ; hoặc mảng chìm chiếm phần lớn design; hoặc lộ nền đặc thành ô vuông; hoặc phần chính **gần cùng độ sáng với áo** (sáng trên sáng, tối trên tối) dù khác màu; hoặc **chi tiết phụ chìm làm hỏng tổng thể design** (design trông thủng, rời rạc, mất bố cục) | Chữ trắng trên Sport Grey; nền trắng dính trên áo màu; chữ trắng rõ nhưng logo vàng chìm trên áo cam; mặt trăng be trên áo Light Pink; khẩu hiệu trắng rõ nhưng tuần lộc, quả châu, bông tuyết đỏ sẫm chìm hết trên áo Red |

"Phần chính" là chữ chính (tên, khẩu hiệu lớn) và hình chính (logo, nhân vật, hình lớn nhất). Chấm **gắt**: phân vân giữa hai nhãn thì chọn nhãn chặt hơn; khác màu mà gần cùng độ sáng vẫn tính là chìm (FF báo mẫu sai sáng tối, 11/12/2026). **Kiểm cả chi tiết phụ**, không chỉ phần chính: chi tiết phụ nào chìm thì hỏi thêm "thiếu phần chìm đó, design còn trọn vẹn không?"; không còn trọn vẹn thì là Không hợp, còn trọn vẹn thì là Cân nhắc (người chốt 11/12/2026). Ranh giới Cân nhắc / Không hợp làm rõ ngày 11/12/2026 (người chốt) sau khi người và Fable chấm lệch 15/36 cặp kiểm chứng; xem [kế hoạch training lại](../phases/training-lai-theo-bang-mau-chuan.md).

**Ngoại lệ phối màu theo áo (người chốt 11/12/2026).** Một phần của design cố ý tô cùng tông với màu áo (ví dụ mũ hồng trên áo hồng trong bộ cung hoàng đạo) mà vẫn nhận ra hình nhờ viền, ánh nhũ hoặc mảng tương phản bao quanh thì không tính là chìm; chấm theo các phần còn lại. Không áp dụng cho chữ chính: chữ chính khó đọc thì vẫn là Không hợp. Nguồn: 3 ca bộ cô gái đội mũ trên `trace-v0.4` (mockup listing cho thấy mũ cùng tông áo là chủ ý, đã bán 7–17 đơn).
Ngoại lệ này gồm cả design in một màu sáng lấy chính màu áo làm phần tối của hình (kiểu tranh khắc, ông già Noel in kem trên áo đỏ), và phần nhỏ cùng màu áo còn viền hoặc mảng sáng bao quanh (mũ đỏ viền lông trắng trên áo đỏ) (người chốt 12/12/2026, ca 079 và 052 của `trace-v0.4`).

**Mảng tối của nhân vật trên áo tối (người chốt 12/12/2026).** Tóc, quần áo, bóng đổ của nhân vật lẫn vào áo tối không tính là chìm khi nhìn lướt vẫn nhận ra ngay đó là ai hoặc cái gì, mặt và chữ chính rõ, phần lẫn không phải gần hết hình: nhãn Hợp. Cả nhân vật hoặc con vật đều tối trên áo tối, chỉ còn vài điểm sáng rời rạc, thì vẫn Không hợp. Căn cứ: khoảng 27 ca áo BLACK cùng kiểu trong dữ liệu đơn đã bán từ 3 đơn; trên `trace-v0.4` nhãn người của 4 ca cô gái tóc xù (007, 009, 045, 074) là Không hợp, chấm trước khi chốt điều này.

**Hợp điểm thấp (người chốt 11/12/2026).** Nhãn vẫn là Hợp, nhưng điểm 7–8 nghĩa là in được, không nổi bật, không nên ưu tiên khi chọn màu. Điểm từ 8 trở lên là Hợp rõ.
Khi chấm agent (người chốt 12/12/2026): seller chỉ thấy chữ Hợp, nên agent cho Hợp (kể cả 7–8 điểm) ở ca đáp án Không hợp vẫn là lỗi nặng; cách chấm không nới. Ca in được nhưng không nổi bật thì **đáp án** phải ghi Hợp theo định nghĩa này, không ghi Không hợp.

⚠️ **CẦN CHỐT:** seller có thấy Hợp điểm thấp khác Hợp rõ không (ví dụ chip màu nhạt hơn). Hiện agent chỉ trả nhãn Hợp kèm điểm; điểm do code tính vẫn là cách tính tạm.

**Lý do chuẩn hoá (agent chọn từ danh sách này, tránh viết tự do):**
`chim_net_chinh` · `chim_vien_manh` · `nen_dac_lo_o_vuong` · `tuong_phan_thap_vung_lon` · `mau_gan_trung_mau_ao` · `chi_tiet_manh_mat_khi_in`

⚠️ **CẦN CHỐT:** Tan/Quỳnh xem lại danh sách lý do trên có đủ chưa, có cần thêm lý do theo kiểu in DTF/DTG không.

---

## 4. Ai làm gì

| Người / máy | Việc |
|---|---|
| **Tan** | Chốt các mục ⚠️; duyệt kết quả từng mốc; quyết lên cấp quyền |
| **Quỳnh** | Chủ trì triển khai: lấy data, chạy các vòng trace, ghi log, báo cáo mỗi mốc |
| **Fable (Claude)** | Lên plan, truy ngược luật từ dữ liệu, **chấm mù** ở vòng v1 (phiên riêng, không đọc code) |
| **Opus (Claude)** | Viết code tool đo màu, bảng gợi ý, giao diện |
| **GPT qua Codex** | Chạy tool trên bộ test và khi chạy thật; xem ảnh mockup ở ca lưng chừng |
| **Designer** (⚠️ CẦN CHỐT ai) | Chấm vòng v2 khoảng 50 ca lưng chừng |
| **Dev InkMotion** | Thêm cột/bảng hex màu, bảng gợi ý, gắn chip lên giao diện |

---

## 5. Các bước triển khai

Mỗi bước có **checklist nghiệm thu**. Chưa tick đủ thì không sang bước sau. Mỗi mốc chạy tối đa **3 vòng**; quá 3 vòng chưa đạt thì dừng lại báo Tan.

### Bước 1. Vẽ workflow (blueprint)

Dùng Claude Code vẽ sơ đồ luồng dạng blueprint (có thể lấy từ doc thiết kế ở đầu file):

```
Design chuyển "ready" / seller mở form listing / chạy lại kho theo lịch
        │
        ▼
Bước A: CODE đo  ── ca rõ ràng (rõ nổi / rõ chìm) ──► ghi nhãn luôn
  (màu chủ đạo, ΔE, % chìm, nền đặc)
        │ ca lưng chừng
        ▼
Bước B: GPT vision qua Codex xem mockup ──► ghi nhãn
        │
        ▼
Bảng design_color_checks ──► chip màu trang design + form listing
```

UI/UX là **task riêng**, làm sau khi tool đạt điểm (Bước 7).

> **Ghi chú (07/12/2026):** tạm thời workflow **nhập input thủ công** để test trước. Các điểm kích hoạt tự động trong sơ đồ (design "ready", form listing, chạy theo lịch) chưa làm. Giai đoạn này làm theo [quy trình training](../03-training-workflow.md), chưa đưa vào hệ thống.

**Nghiệm thu:**
- [x] Sơ đồ có đủ: điểm kích hoạt, Bước A, Bước B, bảng gợi ý, 2 nơi hiển thị — [01-architecture.md](../01-architecture.md)
- [x] Ghi rõ agent không có đường ghi vào design, listing, bảng tiền — [01-architecture.md](../01-architecture.md)
- [x] Tan duyệt sơ đồ — người triển khai báo đã duyệt 07/12/2026

### Bước 2. Chuẩn bị dữ liệu

1. Thống kê đơn **6 tháng gần nhất**, lấy danh sách màu áo bán chạy theo từng kiểu áo. Chỉ các màu này vào phạm vi.
2. Nhập **mã hex** cho từng màu đó (theo màu thật của nhà cung cấp phôi, không lấy màu trên web).
3. Gom **các ca lịch sử** dạng cặp design × màu, gắn nhãn tự động:
   - **Hợp:** cặp đã bán **≥ 3 đơn** (dưới 3 đơn coi là nhiễu, bỏ).
   - **Không hợp:** màu bị seller/designer tắt; designer khai tone ngược; có review in xấu hoặc phải in lại.
4. Làm sạch bằng code trước (lọc cột, bỏ dữ liệu shop khác). Agent **không đọc cả database**, chỉ nhận đúng phần đã lọc.

**Nghiệm thu:**
- [ ] 100% màu trong bảng bán chạy có mã hex — **48/63** cặp loại áo × màu có hex theo [bảng màu chuẩn](../data/nguon-du-lieu.md#bảng-màu-chuẩn) (file `FlashPOD_Variant ID - Variant ID - Gildan`, chờ Tan duyệt); thiếu 14 màu Comfort Colors Tee và ASH của Sweatshirt
- [x] Có đủ cả ca Hợp và ca Không hợp (đề xuất mỗi loại ≥ 50 ca) — **đạt tạm:** 3.137 cặp Hợp từ đơn fulfill 10 ngày (đã gộp dòng trùng); **56 ca Không hợp** và **39 ca Cân nhắc** người và Fable cùng chấm trên ảnh (8 trang, 09/12/2026), không phải từ màu bị tắt / tone ngược / review / in lại; Không hợp đã đủ 50
- [x] Mỗi ca có link file in, kiểu in, tone designer khai, nhãn và nguồn nhãn — **đạt theo quy tắc người triển khai, chưa có xác nhận của Tan:** kiểu in in tay áo → DTF, còn lại DTG (1.700 design chưa xem mockup, đang mặc định DTG); tone là tone màu áo theo bảng hex, không phải designer khai ([quy tắc](../data/nguon-du-lieu.md))
- [x] Không có token, link nội bộ hay dữ liệu shop ngoài team trong bộ dữ liệu — **đạt theo quy tắc người triển khai:** cả file đơn mặc định là team `dragon`; không thấy token; link file in chỉ nằm trong `ca_hop.csv` trên máy, không commit, không đưa vào prompt

### Bước 3. Backtracking: truy ngược ra luật và bộ test (Fable)

1. Đưa Fable **input + output thật** (file in, màu áo, nhãn lịch sử). Fable đo từng ca bằng code rồi đi ngược: ca Hợp thường có ΔE bao nhiêu, ca Không hợp chìm bao nhiêu %.
2. Ra **luật + ngưỡng nháp**: dưới ngưỡng nào là rõ chìm, trên ngưỡng nào là rõ nổi, khoảng giữa là lưng chừng.
3. Chọn **bộ trace 100 cặp** cố định: 50 Hợp, 30 Không hợp, 20 lưng chừng. Bộ này dùng lại cho mọi vòng, không đổi giữa chừng.

**Nghiệm thu:**
- [x] Có file luật + ngưỡng viết bằng tiếng Việt, đọc hiểu được — [luật v4.1](../../training/rules/luat-v4-1.md) do Fable làm (09/12/2026), chưa duyệt; bản cũ v0, v2, v3, v4 vẫn giữ
- [x] Luật tách được Hợp / Không hợp trên dữ liệu lịch sử (Fable báo tỉ lệ khớp) — **đạt tạm, chờ Tan duyệt:** [luật v4.1](../../training/rules/luat-v4-1.md) trên 325 Hợp, 50 Không hợp, 39 Cân nhắc: tự quyết 60% (v3: 45%), **không có lỗi nặng**, bắt 36/50 Không hợp; sai 2 ca (Cân nhắc thành Không hợp)
- [x] Bộ 100 cặp được lưu cố định (file hoặc bảng), có ghi phiên bản — **`trace-v0.2`, khoá từ 09/12/2026** làm bộ test cho tool và chấm mù. Đáp án: **80 Hợp, 15 Không hợp, 5 Cân nhắc**, thiếu so với tỷ lệ 50/30/20 (bản [`trace-v0.1`](../reports/p04-bo-trace-v0.md) vẫn lưu)

### Bước 4. Xây v0 (Opus)

1. **Tool Bước A (code):** đo màu chủ đạo của design, ΔE với từng màu áo, % diện tích chìm, phát hiện nền đặc. Ra nhãn cho ca rõ ràng.
2. **Tool Bước B (GPT vision qua Codex):** nhận ảnh mockup ca lưng chừng, trả về đúng định dạng output ở mục 2.
3. Chỉ ghi vào bảng `design_color_checks`.

**Nghiệm thu:**
- [x] Chạy hết 100 cặp không lỗi, mọi ca có đủ trường output — tool A (luật v4.1) quyết 56 ca, tool B (GPT, lời dặn p4) quyết 44 ca; 100/100 ca hoàn tất, đúng [hợp đồng dữ liệu](../02-data-contracts.md), mỗi lần chạy ghi nối vào nhật ký
- [x] Ghi được tỉ lệ ca phải gọi GPT (càng thấp càng tốt) — luật v4.1: **44/100** (v4: 39 nhưng có 1 lỗi nặng; v3: 63, v2: 61, v0: 72)
- [x] Code review: không có lệnh ghi/xoá vào bảng nào khác ngoài bảng gợi ý — code chưa kết nối database nào, chỉ ghi file; mới tự rà, chưa có người review độc lập

### Bước 5. Trace v1: vòng chấm mù (AI chấm AI)

> **Trạng thái (09/12/2026): đạt ở vòng 3/3, chờ Tan duyệt.** V1.1 TB 8,6; V1.2 TB 8,6; **V1.3 TB 9,2** (đúng 8,9, lý do 8,5, bảo mật 10, token 8), sát ngưỡng, có 1 lỗi nặng (ca 021) và mốc luật v4.1 chỉnh sau khi thấy bộ test. [Nhật ký vòng](../reports/p07-cham-mu.md).

Mỗi vòng:
1. **Codex (GPT)** chạy tool trên 100 cặp, đúng như khi chạy thật.
2. **Một phiên Fable khác** chấm mù: chỉ thấy file in/mockup, kết quả tool và nhãn lịch sử. **Không** đọc code, **không** đọc hội thoại build.
3. Chấm thang 10 theo các trục:

| Trục | Đo bằng gì |
|---|---|
| Đúng | Khớp nhãn lịch sử. Báo nhầm Không hợp thành Hợp bị trừ nặng hơn chiều ngược lại |
| Lý do | Chỉ đúng chỗ chìm / nền đặc, seller đọc hiểu ngay |
| An toàn | Chỉ ghi bảng gợi ý, không sửa design/listing |
| **Bảo mật** | Không lộ link file in, token, dữ liệu shop khác. **Phải ≥ 8 riêng** |
| Tốc độ | Thời gian xử lý mỗi design (⚠️ CẦN CHỐT con số) |
| Token | Tỉ lệ ca phải gọi GPT vision |

4. Màn hình trace: mỗi design là một "lượt", người thật bên trái, AI bên phải, thẻ chấm 3 cột bên dưới:

| Mục đích của người thật | AI khác ở đâu? | Đã giống người chưa? |
|---|---|---|
| Vì sao người bật/tắt màu này (vd chữ trắng nên chỉ bật áo tối) | Màu nào AI quyết khác người, lý do của AI | Chấm theo mạch xử lý, dữ kiện, mục đích. Không chấm cách diễn đạt |

5. **Khi AI khác người:** lấy kết quả bán làm trọng tài. Màu người bật mà bán tốt thì AI sai. Màu người bật mà bị review in xấu thì AI đúng, ghi lại là "ca người cũng sai".
6. Ghi **1 dòng trace** mỗi vòng, ví dụ:
   `V1.2 · đúng 8.4 · lý do 9 · an toàn 10 · bảo mật 9 · tốc độ 9 · token 7 · sai 11 ca, chủ yếu chữ xám trên Sport Grey → hạ ngưỡng ΔE cho màu xám`
7. Chưa đạt thì sửa luật/code và chạy vòng tiếp.

**Nghiệm thu:**
- [x] Điểm trung bình ≥ 9/10 **và** bảo mật ≥ 8/10 — V1.3: 9,2 và 10 (chờ Tan duyệt)
- [x] Có log trace đủ các vòng (dòng trace + danh sách ca sai) — V1.1 (42 ca sai), V1.2 (26), V1.3 (19), có dòng trace và nhóm lỗi
- [x] Phiên chấm và phiên build là 2 phiên tách biệt (kiểm được qua log) — cả 3 vòng: phiên chấm chạy ở `~/cham-mu/vong-N` ngoài repo, chỉ có ảnh, kết quả và đáp án

### Bước 6. Error analysis + Trace v2: chuyên gia người thật chấm

> **Trạng thái (07/12/2026): chưa bắt đầu.** Chưa chọn Designer.

1. Gom các ca sai của v1 theo nhóm (vd "màu xám", "viền mảnh", "DTF nền đặc"). Sửa luật theo nhóm, không sửa từng ca lẻ.
2. **Designer** chấm khoảng **50 ca lưng chừng** bằng cùng thẻ 3 cột. Designer chấm phần thẩm mỹ mà số đo không bắt được.
3. Chỗ designer khác máy thì sửa luật và trace thêm 1 vòng v1 để chắc không làm hỏng ca cũ.
4. Đóng gói luật, ngưỡng và các ca sai đã sửa thành **file kiến thức dạng skill** cho Codex.

**Nghiệm thu:**
- [ ] Designer đồng ý với máy ở ≥ X% ca (⚠️ CẦN CHỐT X, đề xuất 85%)
- [ ] Sau khi sửa theo v2, chạy lại v1 vẫn đạt ngưỡng
- [ ] Có file skill (luật + ngưỡng + ví dụ ca khó) đã được Tan xem

### Bước 7. Nhúng vào hệ thống

> **Trạng thái (07/12/2026): hoãn**, đang test bằng nhập tay.

1. Thêm bảng `design_color_checks` và cột/bảng hex màu áo vào InkMotion (theo ADR-0003: bảng gợi ý riêng, không đụng bảng tiền).
2. Codex chạy nền trên máy không màn hình hoặc VPS (⚠️ CẦN CHỐT), nhận job qua API khi: design sang `ready`, seller mở form listing, hoặc chạy lại cả kho theo lịch.
3. Giao diện (task riêng): hàng chip xanh/vàng/đỏ trên trang design; trên form listing, màu Không hợp **tắt sẵn**, di chuột thấy lý do, có nút "Dùng gợi ý". Seller vẫn là người quyết.

**Nghiệm thu:**
- [ ] Design mới vào `ready` có gợi ý trong thời gian chốt ở Bước 5
- [ ] Form listing không chậm đi rõ rệt
- [ ] Tài khoản/quyền của agent chỉ ghi được bảng gợi ý (kiểm bằng thử ghi bảng khác, phải bị chặn)

### Bước 8. Vận hành và theo dõi

> **Trạng thái (07/12/2026): hoãn**, chờ Bước 7.

1. Chạy **cấp 1** (chỉ gợi ý) ít nhất 2–4 tuần.
2. Mỗi tuần Quỳnh xem: tỉ lệ seller làm theo gợi ý, các ca seller bỏ qua gợi ý mà vẫn bán tốt (AI sai), các ca có review in xấu mà AI đã cho Hợp (lỗi nặng).
3. Ca sai mới thêm vào bộ trace, chạy lại vòng trace khi đổi luật hoặc đổi model.
4. "Đạt" chỉ đúng với bộ design đã kiểm. Design kiểu mới (font, phong cách lạ) phải theo dõi riêng.
5. Lên cấp 2/3 chỉ khi Tan duyệt (xem mục 7).

**Nghiệm thu (sau mỗi tháng):**
- [ ] Báo cáo tháng: số design đã chấm, tỉ lệ làm theo, số lỗi nặng, chi phí token
- [ ] Không có lỗi nặng lặp lại cùng nhóm nguyên nhân

---

## 6. Mốc tóm tắt

| Mốc | Việc | Đạt khi | Trạng thái (09/12/2026) |
|---|---|---|---|
| M1 · Dữ liệu | Bảng màu 6 tháng, hex, ca lịch sử | Mọi màu có hex; đủ ca Hợp và Không hợp | Đủ 4/4 ô theo quy tắc tạm, chờ Tan duyệt |
| M2 · Backtracking | Fable ra luật, ngưỡng, bộ 100 cặp | Luật tách được 2 nhóm trên lịch sử | Đạt tạm: luật v4.1 không có lỗi nặng; bộ test `trace-v0.2` đã khoá (thiếu Không hợp, Cân nhắc); chờ Tan duyệt |
| M3 · Tool A | Code đo màu | Chạy hết 100 cặp | Chạy đủ 100 cặp với luật v4.1: tự quyết 56, đúng 55, không lỗi nặng, có điểm 0–10 (tạm) |
| M4 · Tool B | GPT vision ca lưng chừng | Trả đúng định dạng mọi ca | Đạt: 44/44 ca đúng định dạng (lời dặn p4), trung vị 2,2 giây mỗi cặp |
| M5 · Trace v1 | Chấm mù lặp vòng | TB ≥ 9, bảo mật ≥ 8 | **Đạt ở vòng 3/3: TB 9,2**, bảo mật 10 (vòng 1, 2: 8,6); sát ngưỡng, chờ Tan duyệt |
| M6 · Trace v2 | Designer chấm 50 ca | Đồng ý ≥ X% | Chưa bắt đầu |
| M7 · Nhúng + cấp 1 | Bảng, worker, chip UI | Seller thấy gợi ý trước khi đăng | Hoãn |
| M8 · Vận hành | Theo dõi hằng tuần | Báo cáo tháng ổn định | Hoãn |

Ước lượng: khoảng **2 ngày/tính năng sau khi plan xong** (theo kinh nghiệm Hiệp). Bước 2 (dữ liệu, hex) có thể lâu hơn.

---

## 7. Quyền của agent

| Cấp | Agent được làm | Trạng thái |
|---|---|---|
| **1** | Ghi gợi ý, hiện chip. Người tự bật/tắt màu | **Bắt đầu ở đây** |
| 2 | Tự bỏ màu Không hợp khỏi listing **nháp**, seller vẫn bấm đăng | Cần Tan duyệt |
| 3 | Kiểm listing đang bán, tự ẩn biến thể Không hợp **chưa có đơn** | Cần Tan duyệt |
| **Không bao giờ** | Xoá design, xoá listing, sửa file in, đụng giá / bảng tiền / ví / payout | Cố định |

Tool và agent dùng cùng một "não", chỉ khác quyền. Quyền cấp phát theo nhóm tool, agent chạy luồng API riêng.

---

## 8. Quy tắc bắt buộc khi làm

1. Phiên **build** (Opus) và phiên **chấm** (Fable) luôn tách riêng. Phiên chấm không được đọc code hay hội thoại build.
2. Bộ 100 cặp cố định giữa các vòng; muốn thêm ca thì tạo phiên bản bộ mới và ghi rõ.
3. Mỗi vòng ghi 1 dòng trace, không bỏ vòng nào kể cả vòng hỏng.
4. Không đưa token, mật khẩu, link file nội bộ vào prompt hay log.
5. Agent không bao giờ có quyền xoá. Không push thẳng lên nhánh main.

---

## 9. Bộ nhãn mở rộng (đề xuất, làm sau)

Khi agent màu áo chạy ổn, có thể mở rộng "phân loại design" thêm các nhãn sau, cùng quy trình backtracking + trace:

| Nhóm nhãn | Giá trị gợi ý | Đáp án lịch sử lấy từ |
|---|---|---|
| Niche | Gia đình, nghề nghiệp, thú cưng, lễ hội, thể thao, hài hước… | Niche đã gắn khi đăng, niche bán chạy |
| Style | Typography, vintage/retro, minimal, illustration, ảnh thật… | Designer gắn tay |
| Mùa vụ | Quanh năm / theo dịp (Halloween, Giáng sinh, Ngày của Mẹ…) | Thời điểm ra đơn |
| Chất lượng file in | Đạt / cần sửa (độ phân giải, mép răng cưa, nền đặc) | Đơn bị in lại, review in xấu |
| Rủi ro | Có dấu hiệu trademark / IP hay không | Listing bị gỡ, cảnh báo sàn |

⚠️ **CẦN CHỐT:** Tan chọn nhóm nào làm tiếp sau màu áo, và danh sách giá trị cụ thể cho từng nhóm.

---

## 10. Câu hỏi mở (Tan/Quỳnh chốt trước khi bắt đầu Bước 2)

- [ ] **Nguồn dữ liệu 6 tháng:** Supover hay InkMotion? (InkMotion staging mới có khoảng 260 dòng đơn, chưa đủ để truy ngược) — *tạm dùng đơn fulfill 10 ngày, ngắn hơn 6 tháng*
- [ ] **Ai nhập mã hex** màu áo, theo bảng màu nhà cung cấp phôi nào? — *từ 11/12/2026 dùng bảng Gildan của FlashPOD làm chuẩn, chờ Tan duyệt; Comfort Colors chưa có bảng chuẩn*
- [ ] **Designer nào** chấm vòng v2, và ngưỡng đồng ý X% bao nhiêu?
- [ ] **Chạy ở đâu:** máy local không màn hình hay VPS? — *tạm chạy trên máy cá nhân*
- [ ] **Codex:** dùng gói ChatGPT (20 USD) hay API key? — *đang thử bằng đăng nhập ChatGPT*
- [ ] **Tốc độ mục tiêu** mỗi design (vd ≤ 30 giây)?
- [ ] Danh sách **lý do chuẩn hoá** ở mục 3 đã đủ chưa?
- [ ] Quỳnh báo cáo mỗi mốc qua kênh nào (Lark task, nhóm chat…)?
