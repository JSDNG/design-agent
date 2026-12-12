<!-- Bản chép từ nhánh training `feat/agent-v0.3` (sinh bằng `python -m tools.release --write` ở đó). Đổi luật thì sinh lại ở nhánh đó rồi chép sang. -->

# Luật quyết định v4.2

Code đo design trên mã hex của màu áo rồi xét các dòng dưới đây **từ trên xuống, dừng ở dòng đầu tiên đúng**.

| Dòng | Điều kiện | Kết quả | Mã lý do |
|---|---|---|---|
| 1a | Mảng gần trùng màu áo (ΔE < 12) lộ ra nền áo chiếm ≥ 50% phần in | Không hợp | `chim_net_chinh` |
| 1b | Design nhỏ (phần in ≤ 3% khung file) và mảng lộ ra nền áo ở ΔE < 30 ≥ 90% phần in | Không hợp | `mau_gan_trung_mau_ao` |
| 1c | Mảng gần cùng độ sáng với áo (\|ΔL*\| < 15, khác màu vẫn tính) lộ ra nền áo chiếm ≥ 50% phần in | Không hợp | `tuong_phan_thap_vung_lon` |
| 2a | Đủ mọi điều kiện: phần in gần màu áo: ΔE < 10 ≤ 5%, ΔE < 20 ≤ 20%, ΔE < 30 ≤ 25%; mảng gần cùng độ sáng lộ ra nền áo: \|ΔL*\| < 15 ≤ 2% | Hợp | — |
| 2b | Đủ mọi điều kiện: mảng gần màu áo chạm nền áo từ 15% đường biên: ΔE < 20 ≤ 2%, ΔE < 30 ≤ 10%; phần in gần màu áo: ΔE < 10 ≤ 15%, ΔE < 20 ≤ 50%, ΔE < 30 ≤ 60%; phần in gần cùng độ sáng: \|ΔL*\| < 10 ≤ 20%; mảng gần cùng độ sáng lộ ra nền áo: \|ΔL*\| < 15 ≤ 10% | Hợp | — |
| 3 | Không dòng nào đúng, hoặc các mã hex của màu rơi vào dòng khác nhau | Ca khó → GPT | GPT chọn |

Code không tự gán Cân nhắc: ca lưng chừng luôn chuyển GPT.

## Số đo
- **ΔE**: độ khác màu giữa một điểm in và màu áo (CIEDE2000). Dưới 10 gần như trùng; 10–30 gần; trên 30 tách rõ.
- **Phần in gần màu áo ở mốc ΔE**: % điểm in (tính theo độ phủ) có ΔE với màu áo nhỏ hơn mốc đó.
- **Mảng lộ ra nền áo**: phần in gần màu áo mà ít nhất nửa đường biên giáp nền áo, tức không có viền màu khác bao quanh. Mảng có viền vẫn giữ dáng nên không tính.
- **|ΔL*|**: chênh độ sáng giữa một điểm in và màu áo. Khác màu mà |ΔL*| nhỏ (tối trên áo tối, nhạt trên áo nhạt) vẫn khó thấy.
- **Mảng chạm nền áo**: mảng gần màu áo có từ một tỷ lệ đường biên trở lên giáp nền áo.
- **Phần in trên khung file**: phân biệt design nhỏ (logo) với design to.
- **Nền đặc**: phần không trong suốt phủ ≥ 95% khung bao của design, dấu hiệu file còn nền.

## Điểm 0–10
Code tính điểm theo khoảng cách tới mốc của dòng luật: càng xa mốc càng chắc. Khoảng điểm theo nhãn xem [dau-vao-dau-ra.md](dau-vao-dau-ra.md).

Ngưỡng gốc (máy đọc): `configs/rules-v4.2.json`.
