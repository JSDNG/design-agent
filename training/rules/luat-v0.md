# Luật phân loại design × màu áo, bản nháp v0

> **Chưa duyệt, chưa dùng cho quyết định thật.** Lập 07/12/2026. Theo yêu cầu gốc, phần ra luật thuộc Fable; đây là bản làm thử.

## Số đo dùng trong luật
Chỉ tính **phần có in** của file PNG, đặt lên đúng màu áo.

| Tên | Nghĩa dễ hiểu |
|---|---|
| **Gần cùng độ sáng** | Bao nhiêu % phần in sáng hoặc tối gần bằng màu áo (chênh độ sáng L* dưới 10). Cao thì chữ dễ lẫn vào áo |
| **Vùng chìm** | Bao nhiêu % phần in có màu gần màu áo (ΔE dưới 20). Gần 0% thì mọi chỗ đều khác hẳn màu áo |

## Luật, xét lần lượt từ trên xuống

| # | Nếu | Kết quả | Ai quyết | Mã lý do |
|---|---|---|---|---|
| 1 | Gần cùng độ sáng **≥ 66%** | **Không hợp** | code | `tuong_phan_thap_vung_lon` |
| 2 | Vùng chìm **≤ 2%** | **Hợp** | code | — |
| 3 | Còn lại | **Ca khó**, chuyển GPT xem mockup | GPT | GPT chọn trong danh sách chuẩn |

Ví dụ câu lý do cho luật 1: "72% phần in sáng gần bằng áo Navy, dễ bị lẫn".

### Quy định kèm theo
- **Màu có nhiều mã hex:** chạy luật với từng mã. Các mã cho kết quả khác nhau thì coi là ca khó (đề xuất, [Q06](../../docs/decisions/README.md) chưa chốt).
- **Chưa có mockup** cho ca khó: ghi trạng thái chờ, không gán Không hợp.
- **Nền đặc** (design là ô chữ nhật) không tự động là Không hợp: các ca đã gặp là ảnh in có chủ ý và vẫn bán được. Để luật 1–3 xử lý.
- **Cân nhắc:** code không tự gán, chỉ GPT gán.
- **Tone designer khai và kiểu in:** không dùng trong luật (kiểu in trống, tone là AI đoán).

## Độ tin cậy

| Luật | Phần tìm ngưỡng (75 cặp) | Bộ trace `trace-v0.1` (100 cặp) |
|---|---|---|
| 1: Không hợp | đúng 10/10 | đúng **5/8** (2 Cân nhắc, 1 Hợp) |
| 2: Hợp | đúng 11/11 | đúng **22/25** (2 Cân nhắc, 1 Không hợp) |
| 3: Ca khó | | **67/100** cặp |

- Code chỉ tự quyết được khoảng **1/3** số cặp.
- Trên bộ trace, luật 1 chỉ bắt được **5 trong 30** ca Không hợp. Phần còn lại phụ thuộc vào GPT.
- Mốc 2% được chọn sau khi đã nhìn số liệu bộ trace, nên con số của luật 2 lạc quan.
- Nhãn Không hợp và Cân nhắc là **một người chấm tay trên ảnh phẳng**; Hợp trong bộ trace là đơn đã bán.

## Chưa bắt được
- Viền chữ giúp đọc được dù màu giống áo (chữ hồng viền trắng trên áo hồng).
- Một chi tiết nhỏ nhưng quan trọng bị mất (dòng chữ trắng nhỏ trên áo trắng).
- Nét mảnh mất khi in, chất vải heather, khác biệt DTG và DTF.
- **Điểm 0–10** (tạm, chờ Tan duyệt): Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10. Ca code quyết: càng rõ càng xa giữa (Không hợp theo % gần cùng độ sáng, Hợp theo % vùng chìm). Ca GPT quyết: GPT cho điểm, code từ chối nếu điểm không khớp nhãn.

## Khi nào phải làm lại
Có dữ liệu Không hợp thật (màu bị tắt, review in xấu, in lại), đổi bảng mã hex, hoặc đổi cách đo (hiện là `m2`). Làm lại thì tạo `luat-v1.md`, không sửa đè file này.
