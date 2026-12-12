<!-- Bản chép từ nhánh training `feat/agent-v0.3` (sinh bằng `python -m tools.release --write` ở đó). Đổi luật thì sinh lại ở nhánh đó rồi chép sang. -->

# Đầu vào và đầu ra

## Đầu vào
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| File design | Có | PNG nền trong suốt, đúng file đem in. File trên máy, hoặc link https từ máy chủ ảnh design của team |
| Loại áo | Có | Mã kiểu áo trong [bang-mau-hex.md](bang-mau-hex.md), vd. `G18500` |
| Màu áo | Có | 1–20 tên màu có trong bảng của kiểu áo đó |
| Gọi GPT | Không | Mặc định tắt. Bật thì chỉ ca khó được gửi ảnh ghép (design trên màu áo) tới GPT |

## Đầu ra (mỗi màu)
| Trường | Ý nghĩa |
|---|---|
| `color` | Tên màu áo |
| `status` | Trạng thái, xem bảng dưới |
| `label`, `score` | Nhãn và điểm 0–10 |
| `reason_codes`, `reasons` | Tối đa 3 mã lý do và một câu tiếng Việt cho mỗi mã; ca Hợp để trống |
| `decision_source` | `code` hoặc `gpt_vision` |
| `note` | Ghi chú khi chưa có nhãn hoặc khi nhãn GPT bị hạ |
| `metrics` | `delta_e`, `submerged_area_percent` (% phần in gần màu áo), `exposed_percent` (% mảng lộ ra nền áo), `has_opaque_background` |
| `gpt` | Bản lời dặn (p6) và thời gian chờ GPT, chỉ có ở màu đã gửi GPT |

Seller chỉ cần nhãn, điểm và câu lý do; số đo dùng để truy vết.

### Nhãn và điểm
| Nhãn | Nghĩa | Điểm |
|---|---|---|
| `hop` | Hợp | 7–10 |
| `can_nhac` | Cân nhắc | 4–6 |
| `khong_hop` | Không hợp | 0–3 |

### Trạng thái
| `status` | Ý nghĩa |
|---|---|
| `completed` | Đã có nhãn (code hoặc GPT quyết). |
| `needs_vision` | Ca khó, code không tự quyết; chờ GPT xem ảnh (chỉ khi người gọi bật gọi GPT). |
| `error` | GPT lỗi, quá giờ hoặc trả sai định dạng; không gán nhãn. |

### Mã lý do
| Mã | Ý nghĩa |
|---|---|
| `chim_net_chinh` | Nét hoặc mảng chính của chữ / hình chìm vào màu áo, không có viền tách. |
| `chim_vien_manh` | Viền hoặc nét mảnh của phần chính chìm vào màu áo, phải nhìn kỹ mới thấy dáng. |
| `nen_dac_lo_o_vuong` | Nền đặc ngoài ý muốn quanh design lộ thành ô vuông trên áo. |
| `tuong_phan_thap_vung_lon` | Một vùng lớn của design có độ sáng gần bằng màu áo, dễ bị lẫn. |
| `mau_gan_trung_mau_ao` | Design nhỏ và gần như toàn bộ phần in gần trùng màu áo. |
| `chi_tiet_manh_mat_khi_in` | Chi tiết quá mảnh trong phần chính dễ mất khi in. |

## Ví dụ một màu
```json
{
  "color": "SAND",
  "status": "completed",
  "label": "khong_hop",
  "score": 0.0,
  "reason_codes": [
    "chim_net_chinh"
  ],
  "reasons": [
    "100% phần in là mảng gần trùng màu áo SAND mà không có viền tách, dễ mất hình"
  ],
  "decision_source": "code",
  "note": null,
  "metrics": {
    "delta_e": 10.09,
    "submerged_area_percent": 100.0,
    "exposed_percent": 100.0,
    "has_opaque_background": false
  },
  "gpt": null
}
```
