# Báo cáo: Agent phân loại design theo màu áo

> Ngày lập: 09/12/2026. **Bản nháp, chờ Tan duyệt.** Đang chạy thử trên máy cá nhân, chưa nối vào hệ thống.

## 1. Tóm tắt

**Agent làm gì:** với mỗi cặp **design × màu áo**, trả lời **Hợp / Cân nhắc / Không hợp** kèm lý do, để seller không bật những màu làm design bị chìm.

**Cách làm:** code đo màu và tự quyết những ca rõ ràng; ca không rõ thì đưa cho GPT xem ảnh. Agent chỉ gợi ý, không sửa design, listing hay dữ liệu tiền.

| Hạng mục | Hiện trạng |
|---|---|
| Ví dụ "Hợp" | Có đủ, lấy từ đơn bán thật |
| Ví dụ "Không hợp", "Cân nhắc" | Không có dữ liệu thật; đã tạo được **56 ca Không hợp** và **39 ca Cân nhắc** bằng cách chấm trên ảnh |
| Phần code đo màu | Đang chạy **luật v3** do Fable tìm: tự quyết 37/100 cặp kiểm tra, đúng cả 37 (luật cũ v0: 28 cặp) |
| Phần GPT xem ảnh | Code xong; mới thử 15 ca theo định dạng cũ, chưa chạy lại |
| Vòng cải thiện | Xong vòng tìm luật đầu tiên. **Chưa chấm mù**, nên chưa có điểm chính thức |

**Cần Tan quyết 5 việc** ở mục 7.

## 2. Đáp án để dạy và kiểm tra agent

Muốn biết agent trả lời đúng hay sai thì phải có sẵn đáp án: màu nào hợp, màu nào không.

### 2.1 Ca "Hợp": lấy từ đơn bán

Một design bán được **từ 3 đơn trở lên** trên một màu áo thì coi là Hợp, vì khách đã chấp nhận. Dưới 3 đơn dễ là ngẫu nhiên nên bỏ.

- Nguồn: đơn **fulfill trong 10 ngày**, các sản phẩm áo.
- Kết quả: **3.137 cặp** design × loại áo × màu đạt điều kiện. Dòng đơn ghi cùng một màu theo hai kiểu (ví dụ "forest" và "forest green") đã được gộp trước khi đếm. Mỗi dòng có design và màu áo tương ứng.
- Loại áo: Sweatshirt, Hoodie, Comfort Colors Tee, T-Shirt, Youth, Long Sleeve.

**Lưu ý:** yêu cầu ban đầu là dữ liệu 6 tháng. 10 ngày ngắn hơn nhiều, dễ bị ảnh hưởng bởi mùa lễ.

**Giả định đang dùng tạm**

| Thông tin | Cách xác định | Mức tin cậy |
|---|---|---|
| Team | Mặc định `dragon` | Dữ liệu đơn không có cột team |
| Mã màu áo | Theo mã của xưởng in | Chưa đối chiếu với nhà sản xuất phôi áo |
| Tone sáng / tối | Theo màu áo | Không phải tone do designer khai |
| Kiểu in | Có in tay áo là DTF, còn lại DTG | Chỉ 22 dòng xác định được DTF; phần lớn design chưa kiểm ảnh |

### 2.2 Ca "Không hợp": chấm trên ảnh

Yêu cầu ban đầu lấy từ việc đã xảy ra: màu bị seller hoặc designer tắt, đơn phải in lại, review chê in xấu. **Hiện không có các dữ liệu này.**

**Cách thay thế:** đặt design lên nền đúng màu áo, rồi để **người** và **AI Fable (của Anthropic)** chấm riêng, không xem bài của nhau. **Chỉ khi cả hai cùng nói Không hợp** mới tính là Không hợp.

- Tiêu chí chấm: chữ và hình chính có nhìn rõ không. Không xét đẹp xấu hay bán được không.
- Kết quả: **56 ca Không hợp** và **39 ca Cân nhắc** từ 8 trang chấm (744 cặp), mỗi ca có ghi lý do. Ví dụ: *"Chữ đỏ trên nền đỏ, gần như mất"*, *"Chữ chính màu trắng mất trên nền trắng"*.
- Giới hạn: đây là **ý kiến chấm, không phải dữ liệu bán hàng**; lý do do AI viết, chưa ai kiểm lại từng câu.

### 2.3 Cách gộp thành đáp án

| Thứ tự xét | Điều kiện | Đáp án | Danh sách |
|---|---|---|---|
| 1 | Đã bán từ 3 đơn trở lên | **Hợp** (dữ liệu thật, đứng trên mọi ý kiến chấm) | 3.137 cặp |
| 2 | Chưa bán; người và AI cùng chấm Không hợp | **Không hợp** | 56 ca |
| 3 | Chưa bán; người và AI cùng chấm Cân nhắc | **Cân nhắc** | 39 ca |
| 4 | Chưa bán; hai bên chấm lệch nhau | **Chưa thống nhất**, không dùng làm đáp án | |
| 5 | Chưa bán; hai bên cùng chấm Hợp | Không dùng, vì ca Hợp chỉ lấy từ đơn bán | |

Mỗi danh sách chỉ có một dòng cho mỗi cặp design × màu; cặp được chấm nhiều lần thì mọi lần đều phải cùng nhãn.

**Bộ kiểm tra** là 100 cặp tách riêng để đo agent, không được dùng khi tìm luật. Đáp án đã chốt (bản 0.2) và **khoá từ 09/12/2026**: 80 Hợp (50 đã bán, 30 do người chấm lại), 15 Không hợp, 5 Cân nhắc. Yêu cầu ban đầu là 50 / 30 / 20; bộ hiện tại thiếu Không hợp và Cân nhắc, sẽ bổ sung thành bản mới nếu vòng chấm mù cho thấy cần.

## 3. Ca lưng chừng

**Lưng chừng là ca code không đủ cơ sở để tự quyết**, nên chuyển cho GPT. Đây không phải một loại đơn hàng, và khác với kết quả "Cân nhắc".

| Khái niệm | Trả lời câu hỏi |
|---|---|
| Lưng chừng | **Ai quyết?** Chuyển GPT |
| Cân nhắc | **Kết quả là gì?** Một phần design kém nổi nhưng vẫn bán được |

Ví dụ: một design đã bán 5 đơn trên áo Navy (đáp án: Hợp), nhưng code đo thấy có phần hơi gần màu Navy, chưa đủ rõ. Ca này là lưng chừng, GPT xem ảnh rồi kết luận.

**Cách code đang chia (luật v3, Fable tìm ngày 09/12/2026)**

| Xét lần lượt, với mọi mã màu của áo | Kết quả |
|---|---|
| Từ 50% phần in trở lên là **mảng gần trùng màu áo mà không có viền tách** (lộ thẳng ra nền áo) | Không hợp |
| Phần in gần màu áo đều thấp: rất gần (ΔE dưới 10) tối đa 5%, gần (dưới 20) tối đa 20%, hơi gần (dưới 30) tối đa 40% | Hợp |
| Còn lại, hoặc các mã màu của áo cho kết quả khác nhau | Lưng chừng |

ΔE là độ khác nhau giữa hai màu, càng nhỏ càng giống. Mảng trùng màu áo nhưng được viền màu khác bao quanh (ví dụ người tuyết trắng viền đen trên áo trắng) thì không tính, vì vẫn giữ được hình.

Khi tìm luật trên 325 ca Hợp đã bán, 50 ca Không hợp và 39 ca Cân nhắc: code tự quyết 45%, **không có ca Không hợp nào bị cho Hợp**, chỉ sai 1 ca (Cân nhắc bị cho Không hợp). Code vẫn chưa bắt được ba kiểu: chữ chính chìm nhưng chiếm ít diện tích, màu tối trên áo tối (đen trên Navy), nét mảnh. Các ca này chuyển GPT.

Các bản trước: v0 (Không hợp khi từ 66% phần in sáng gần bằng áo; Hợp khi tối đa 2% phần in gần màu áo), v2 (như v3 nhưng chỉ một mốc Hợp: tối đa 20% phần in gần màu áo).

## 4. Luồng xử lý một design trên một màu áo

```
Đầu vào: file design, loại áo, màu áo
        │
        ▼
Tra mã màu, kiểm tra đầu vào
        │
        ▼
Bước A · CODE đo màu ──── rõ nổi ────────► Hợp
        │            └─── rõ chìm ───────► Không hợp
        │
        │ lưng chừng
        ▼
Bước B · GPT xem ảnh ────► Hợp / Cân nhắc / Không hợp
        │
        ▼
Gợi ý cho seller: nhãn, lý do, ai quyết (code hay GPT)
```

**Khác với yêu cầu hiện tại**
- GPT đang xem **ảnh ghép phẳng** (design trên nền một màu), chưa phải ảnh mockup áo.
- Điểm 0–10 đã có nhưng là **cách tính tạm**: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10, ca càng rõ càng xa mức giữa.
- Đầu vào nhập tay, kết quả lưu ra file; chưa hiện trên giao diện.

## 5. Luồng cải thiện agent ("training")

"Training" ở đây là **tìm và sửa bộ luật cùng lời hướng dẫn cho GPT**, không phải huấn luyện lại model AI.

```
Đáp án (Hợp, Không hợp, lưng chừng)
        │
        ▼
Fable tìm luật và ngưỡng
        │
        ▼
Opus viết code theo luật
        │
        ▼
Chạy agent trên bộ kiểm tra 100 cặp ◄──────┐
        │                                  │
        ▼                                  │
Một phiên Fable khác chấm mù               │
        │                                  │
        ├── chưa đạt ──► sửa theo nhóm lỗi ┘
        │ đạt
        ▼
Designer chấm khoảng 50 ca lưng chừng
        │
        ▼
Đóng gói luật và các ca khó để dùng lâu dài
```

| Bước | Ai làm | Kết quả |
|---|---|---|
| 1. Chuẩn bị đáp án | Người triển khai | Danh sách ca Hợp và Không hợp |
| 2. Tìm luật | Fable, **không được xem bộ kiểm tra** | Luật và ngưỡng, tỷ lệ khớp |
| 3. Viết code | Opus | Agent chạy được |
| 4. Chạy bộ kiểm tra | Code và GPT, không được xem đáp án | Kết quả 100 cặp |
| 5. Chấm mù | Phiên Fable riêng, không xem code | Điểm và danh sách ca sai |
| 6. Sửa, chạy lại | Fable, Opus | Luật phiên bản mới |
| 7. Chuyên gia kiểm | Designer | Những chỗ máy khác người |

**Điều kiện đạt:** điểm trung bình từ **9/10** và riêng điểm bảo mật từ **8/10**. Tối đa 3 vòng, chưa đạt thì báo Tan. Cho qua một màu bị chìm bị trừ điểm nặng hơn loại nhầm một màu tốt.

## 6. Kết quả đo đến nay

Chưa đạt yêu cầu. Các số dưới đây cho biết đang ở đâu.

| Phép đo | Kết quả |
|---|---|
| Code đo màu, luật cũ (v0), trên 100 cặp | Tự quyết 28, đúng 24; bắt được 4/30 ca Không hợp; 72 cặp phải gửi GPT |
| Code đo màu, **luật mới (v2)**, trên 100 cặp | Tự quyết **39, đúng 33**; **61** cặp phải gửi GPT; không tự gán Không hợp ca nào. 3 ca đáp án cũ là Không hợp bị cho Hợp, nhưng khi chấm lại thì 2 ca được người hoặc Fable cho Hợp/Cân nhắc |
| Code đo màu, luật v2, chấm theo **đáp án đã chốt** (bản 0.2) | Tự quyết 39, **đúng 38**; 1 ca Cân nhắc bị cho Hợp; **không có lỗi nặng**; 15/15 ca Không hợp được chuyển GPT |
| Code đo màu, **luật v3**, chấm theo đáp án đã chốt (bản 0.2) | Tự quyết 37, **đúng cả 37**; tự bắt **5/15** ca Không hợp; **không có lỗi nặng**; 63 cặp chuyển GPT |
| GPT xem 15 ca lưng chừng (lần thử đầu, định dạng cũ) | Trùng người chấm 5/15 |
| Người và AI Fable cùng chấm 544 cặp | Trùng cả ba nhãn 64%. Riêng khi cả hai chọn Hợp hoặc Không hợp thì trùng 91%. Người chấm Không hợp nhiều hơn Fable |
| Người chấm lại 10 cặp đã chấm | Giống lần đầu 5/10 |

Hai dòng đầu đo trên đáp án cũ của bộ kiểm tra (chấm đợt đầu, trước khi làm rõ tiêu chí). Ví dụ 3 ca luật v2 cho Hợp mà đáp án cũ là Không hợp: chấm lại thì 2 ca được người hoặc Fable cho Hợp hay Cân nhắc; chỉ 1 ca (màu tối trên áo Navy) còn đáng lo, vì luật v2 chưa đo được kiểu tương phản thấp này.

**Nhận định:** với luật v3, phần code không sai ca nào trên bộ kiểm tra và tự bắt được 5/15 ca Không hợp. 63/100 cặp vẫn chuyển GPT, nên chất lượng cuối phụ thuộc phần GPT, **chưa đo**. Bộ kiểm tra đã khoá (bản 0.2); chỉ có 15 Không hợp và 5 Cân nhắc, ít hơn mức 30 và 20 yêu cầu. Từ đây dừng sửa luật cho đến khi chấm mù chỉ ra nhóm lỗi cụ thể.

## 7. Cần Tan quyết

1. Có chấp nhận ca **Không hợp do người và AI chấm trên ảnh**, thay cho dữ liệu thật không? Nếu lấy được dữ liệu màu bị tắt, in lại, review thì tốt hơn.
2. Có chấp nhận **ảnh ghép phẳng** thay mockup không, hay cung cấp được bộ mockup?
3. Chọn **Designer** chấm vòng chuyên gia và mức đồng ý tối thiểu (đề xuất 85%).
4. Dữ liệu **10 ngày** có đủ không, và các giả định ở mục 2.1 có dùng được không?
5. Cách tính **điểm 0–10** tạm ở mục 4 có dùng được không?

## 8. Việc tiếp theo

- [x] Lọc ca Hợp từ đơn bán (3.137 cặp, đã gộp dòng trùng)
- [x] Chấm và tổng hợp ca Không hợp (56 ca) và Cân nhắc (39 ca), 8 trang
- [x] Fable tìm luật mới (v2)
- [x] Kết quả đúng định dạng đã thống nhất, có điểm 0–10 (cách tính tạm)
- [x] Đưa luật v2 vào code, chạy bộ kiểm tra 100 cặp; mỗi lần chạy được lưu nối vào nhật ký
- [x] Chấm lại 45 cặp còn tranh cãi trong bộ kiểm tra, chốt đáp án bản 0.2 (80 Hợp, 15 Không hợp, 5 Cân nhắc)
- [x] Fable tìm lại luật (v3) với 50 ca Không hợp và 39 ca Cân nhắc; đưa v3 vào code
- [x] Khoá bộ kiểm tra bản 0.2
- [ ] Chạy GPT cho toàn bộ ca lưng chừng
- [ ] Chấm mù vòng 1
- [ ] Sửa theo nhóm lỗi chấm mù tìm ra (tối đa 3 vòng)
- [ ] (Nếu chấm mù cho thấy cần) bổ sung Không hợp và Cân nhắc cho bộ kiểm tra, thành bản mới
