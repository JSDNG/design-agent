<!-- Sinh tự động bởi `python -m tools.release --write`. Không sửa tay. -->

# Luật quyết định v4.1

Code đo design trên từng mã hex của màu áo rồi xét các dòng dưới đây **từ trên xuống, dừng ở dòng đầu tiên đúng**. Một dòng chỉ được tính khi đúng với **mọi** mã hex của màu (ví dụ BLACK có 3 mã hex).

| Dòng | Điều kiện | Kết quả | Mã lý do |
|---|---|---|---|
| 1a | Mảng gần trùng màu áo (ΔE < 12) lộ ra nền áo chiếm ≥ 50% phần in | Không hợp | `chim_net_chinh` |
| 1b | Design nhỏ (phần in ≤ 3% khung file) và mảng lộ ra nền áo ở ΔE < 30 ≥ 90% phần in | Không hợp | `mau_gan_trung_mau_ao` |
| 2a | Phần in gần màu áo: ΔE < 10 ≤ 5%, ΔE < 20 ≤ 20%, ΔE < 30 ≤ 40% | Hợp | — |
| 2b | Mảng lộ ra nền áo: ΔE < 20 ≤ 1%, ΔE < 30 ≤ 5%; phần in gần màu áo: ΔE < 10 ≤ 15%, ΔE < 20 ≤ 40% | Hợp | — |
| 3 | Không dòng nào đúng, hoặc các mã hex của màu rơi vào dòng khác nhau | Ca khó → GPT | GPT chọn |

Code không tự gán Cân nhắc: ca lưng chừng luôn chuyển GPT.

## Số đo
- **ΔE**: độ khác màu giữa một điểm in và màu áo (CIEDE2000). Dưới 10 gần như trùng; 10–30 gần; trên 30 tách rõ.
- **Phần in gần màu áo ở mốc ΔE**: % điểm in (tính theo độ phủ) có ΔE với màu áo nhỏ hơn mốc đó.
- **Mảng lộ ra nền áo**: phần in gần màu áo mà ít nhất nửa đường biên giáp nền áo, tức không có viền màu khác bao quanh. Mảng có viền vẫn giữ dáng nên không tính.
- **Phần in trên khung file**: phân biệt design nhỏ (logo) với design to.
- **Nền đặc**: phần không trong suốt phủ ≥ 95% khung bao của design, dấu hiệu file còn nền.

## Điểm 0–10
Code tính điểm theo khoảng cách tới mốc của dòng luật: càng xa mốc càng chắc. Khoảng điểm theo nhãn xem [dau-vao-dau-ra.md](dau-vao-dau-ra.md).

Ngưỡng gốc (máy đọc): `configs/rules-v4.1.json`.
