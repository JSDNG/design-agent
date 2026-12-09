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
| Phần GPT xem ảnh | Chạy đủ 63 ca lưng chừng, đúng định dạng, khoảng 8 giây mỗi ca. Đang chỉnh lời hướng dẫn |
| Vòng cải thiện | **Chấm mù vòng 1: 8,6/10, chưa đạt** (cần 9). Bảo mật 10/10. Không cho qua màu bị chìm nào |
| Đang làm | Chỉnh lời hướng dẫn GPT cho vòng 2 (tối đa 3 vòng) |

**Cần Tan quyết 6 việc** ở mục 7.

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

Chưa đạt yêu cầu. Mọi số dưới đây đo trên **bộ kiểm tra 100 cặp đã khoá** (80 Hợp, 15 Không hợp, 5 Cân nhắc).

### 6.1 Phần code đo màu qua các bản luật

| Luật | Code tự quyết | Đúng | Cho qua màu bị chìm | Tự bắt Không hợp | Chuyển GPT |
|---|---|---|---|---|---|
| v0 (nháp đầu) | 28 | 26 | 0 | 3/15 | 72 |
| v2 | 39 | 38 | 0 | 0/15 | 61 |
| **v3 (đang dùng)** | 37 | **37** | **0** | **5/15** | 63 |

Bản sau không tốt hơn bản trước ở mọi mặt: v2 quyết nhiều hơn nhưng mất khả năng bắt Không hợp; v3 an toàn nhất, đổi lại quyết ít hơn một chút.

### 6.2 Cả agent (code + GPT) và chấm mù

| Lần chạy | Khớp đáp án | Cho qua màu bị chìm | Ca đã bán bị hạ bậc | Chấm mù |
|---|---|---|---|---|
| Vòng 1: luật v3 + lời hướng dẫn GPT bản 1 | 58/100 | 0 | 16 | **TB 8,6, chưa đạt**: đúng 7,65 · lý do 8 · an toàn 10 · bảo mật 10 · tốc độ 10 · token 6 |
| Thử nội bộ: lời hướng dẫn GPT bản 2 | 84/100 | **8** | 0 | Không gửi chấm: có lỗi nặng nên chắc chắn trượt |

- **Vòng 1:** cả 42 ca sai đều do GPT quyết. GPT **quá khắt khe**, hạ 35 ca Hợp vì chi tiết phụ (chữ ký, nét mảnh, viền đen trên áo đen), kể cả 16 màu đã bán.
- **Bản 2** sửa chiều đó (hết hạ nhầm ca đã bán) nhưng **quá tay**: cho Hợp 8 ca bị chìm, như chữ đỏ trên áo đỏ hay ông già Noel đỏ trên áo đỏ.
- Phiên chấm mù cũng nghi **7 đáp án** của bộ kiểm tra là sai. Kể cả sửa hết, điểm vòng 1 cũng chỉ khoảng 8,7.

### 6.3 Độ ổn định của chính đáp án

| Phép đo | Kết quả |
|---|---|
| Người và AI Fable cùng chấm 544 cặp | Trùng cả ba nhãn 64%. Riêng Hợp / Không hợp thì trùng 91% |
| Người chấm lại 10 cặp đã chấm | Giống lần đầu 5/10 |

**Nhận định:**
- Phần code đã ổn: quyết ca nào đúng ca đó, không cho qua màu chìm.
- Điểm nghẽn là **GPT ở vùng ranh giới Cân nhắc**. Đổi vài câu hướng dẫn là kết quả lật từ quá khắt khe sang quá dễ dãi, vì ranh giới này mờ ngay cả với người chấm.
- **Mục tiêu 9/10 có thể không đạt được** khi đáp án còn nhiễu như vậy.
- Điều quan trọng nhất với seller là **không cho qua màu bị chìm**. Vòng 1 đã đạt 0 lỗi loại này.

## 7. Cần Tan quyết

1. Có chấp nhận ca **Không hợp do người và AI chấm trên ảnh**, thay cho dữ liệu thật không? Nếu lấy được dữ liệu màu bị tắt, in lại, review thì tốt hơn.
2. Có chấp nhận **ảnh ghép phẳng** thay mockup không, hay cung cấp được bộ mockup?
3. Chọn **Designer** chấm vòng chuyên gia và mức đồng ý tối thiểu (đề xuất 85%).
4. Dữ liệu **10 ngày** có đủ không, và các giả định ở mục 2.1 có dùng được không?
5. Cách tính **điểm 0–10** tạm ở mục 4 có dùng được không?
6. **Tiêu chí "Cân nhắc"** cần người có thẩm quyền chốt bằng ví dụ (Tan hoặc Designer), hoặc chấp nhận đo chất lượng chủ yếu bằng "không cho qua màu bị chìm". Nếu sau 3 vòng chấm mù vẫn dưới 9/10, có hạ mục tiêu hay đổi cách đo không?

## 8. Việc tiếp theo

**Đã xong**
- [x] Lọc ca Hợp từ đơn bán (3.137 cặp, đã gộp dòng trùng)
- [x] Chấm và tổng hợp ca Không hợp (56 ca) và Cân nhắc (39 ca), 8 trang
- [x] Kết quả đúng định dạng đã thống nhất, có điểm 0–10 (cách tính tạm); mỗi lần chạy lưu nối vào nhật ký
- [x] Fable tìm luật v2, rồi v3 (50 ca Không hợp, 39 ca Cân nhắc); đưa v3 vào code
- [x] Chấm lại 45 cặp tranh cãi, chốt và khoá bộ kiểm tra bản 0.2
- [x] Chạy GPT cho toàn bộ 63 ca lưng chừng
- [x] Chấm mù vòng 1 (phiên riêng, thư mục riêng): 8,6/10, chưa đạt

**Đang làm**
- [ ] Vòng 2: sửa lời hướng dẫn GPT thành bản 3 (mảng lớn của hình chính trùng màu áo thì tối đa Cân nhắc), thêm chốt chặn bằng code để GPT không cho Hợp khi số đo đã ở mức Không hợp; chạy lại GPT; chấm mù vòng 2. Chỉ chỉnh một lần rồi chấm, không chỉnh tiếp theo đáp án

**Sau đó**
- [ ] Vòng 3 nếu vòng 2 chưa đạt (vòng cuối)
- [ ] Báo Tan kết quả 3 vòng và các việc ở mục 7, dù đạt hay chưa
- [ ] Đạt thì sang Designer chấm khoảng 50 ca; cho thử nhập tay design mới
