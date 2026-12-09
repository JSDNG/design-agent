"""Sinh tài liệu tham chiếu của agent (agents/color_classifier/references/) từ đúng dữ liệu code đang dùng.

Mỗi file chỉ chứa phần agent dùng: luật và ngưỡng, đầu vào / đầu ra, màu áo và mã hex, kết quả kiểm chứng.
Sinh lại bằng `python -m tools.release --write`; `--verify` báo lỗi khi file lệch dữ liệu.
"""

import json

LABEL_NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
TONE_NAMES = {"light": "sáng", "dark": "tối", "all": "sáng và tối"}
REASON_MEANINGS = {
    "chim_net_chinh": "Nét hoặc mảng chính của chữ / hình chìm vào màu áo, không có viền tách.",
    "chim_vien_manh": "Viền hoặc nét mảnh của phần chính chìm vào màu áo, phải nhìn kỹ mới thấy dáng.",
    "nen_dac_lo_o_vuong": "Nền đặc ngoài ý muốn quanh design lộ thành ô vuông trên áo.",
    "tuong_phan_thap_vung_lon": "Một vùng lớn của design có độ sáng gần bằng màu áo, dễ bị lẫn.",
    "mau_gan_trung_mau_ao": "Design nhỏ và gần như toàn bộ phần in gần trùng màu áo.",
    "chi_tiet_manh_mat_khi_in": "Chi tiết quá mảnh trong phần chính dễ mất khi in.",
}
STATUS_MEANINGS = {
    "completed": "Đã có nhãn (code hoặc GPT quyết).",
    "needs_vision": "Ca khó, code không tự quyết; chờ GPT xem ảnh (chỉ khi người gọi bật gọi GPT).",
    "error": "GPT lỗi, quá giờ hoặc trả sai định dạng; không gán nhãn.",
}
HEADER = "<!-- Sinh tự động bởi `python -m tools.release --write`. Không sửa tay. -->\n\n"


def _pct(value):
    return f"{value * 100:g}%"


def luat(rules):
    """Luật đang dùng, ngưỡng lấy thẳng từ file luật."""
    small, accept, enclosed = rules["reject_small"], rules["accept_submerged"], rules["accept_enclosed"]
    rows = [
        ("1a", f"Mảng gần trùng màu áo (ΔE < {rules['reject_delta']}) lộ ra nền áo chiếm ≥ {_pct(rules['reject_exposed'])} "
               "phần in", "Không hợp", "`chim_net_chinh`"),
        ("1b", f"Design nhỏ (phần in ≤ {_pct(small['printed_max'])} khung file) và mảng lộ ra nền áo ở "
               f"ΔE < {small['exposed_delta']} ≥ {_pct(small['exposed_min'])} phần in", "Không hợp", "`mau_gan_trung_mau_ao`"),
        ("2a", "Phần in gần màu áo: " + ", ".join(f"ΔE < {k} ≤ {_pct(v)}" for k, v in accept.items()), "Hợp", "—"),
        ("2b", "Mảng lộ ra nền áo: " + ", ".join(f"ΔE < {k} ≤ {_pct(v)}" for k, v in enclosed["exposed_max"].items())
               + "; phần in gần màu áo: " + ", ".join(f"ΔE < {k} ≤ {_pct(v)}" for k, v in enclosed["submerged_max"].items()),
         "Hợp", "—"),
        ("3", "Không dòng nào đúng, hoặc các mã hex của màu rơi vào dòng khác nhau", "Ca khó → GPT", "GPT chọn"),
    ]
    table = "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)
    return HEADER + f"""# Luật quyết định {rules["version"]}

Code đo design trên từng mã hex của màu áo rồi xét các dòng dưới đây **từ trên xuống, dừng ở dòng đầu tiên đúng**. \
Một dòng chỉ được tính khi đúng với **mọi** mã hex của màu (ví dụ BLACK có 3 mã hex).

| Dòng | Điều kiện | Kết quả | Mã lý do |
|---|---|---|---|
{table}

Code không tự gán Cân nhắc: ca lưng chừng luôn chuyển GPT.

## Số đo
- **ΔE**: độ khác màu giữa một điểm in và màu áo (CIEDE2000). Dưới 10 gần như trùng; 10–30 gần; trên 30 tách rõ.
- **Phần in gần màu áo ở mốc ΔE**: % điểm in (tính theo độ phủ) có ΔE với màu áo nhỏ hơn mốc đó.
- **Mảng lộ ra nền áo**: phần in gần màu áo mà ít nhất nửa đường biên giáp nền áo, tức không có viền màu khác bao quanh. \
Mảng có viền vẫn giữ dáng nên không tính.
- **Phần in trên khung file**: phân biệt design nhỏ (logo) với design to.
- **Nền đặc**: phần không trong suốt phủ ≥ {_pct(rules["solid_background_bbox"])} khung bao của design, dấu hiệu file còn nền.

## Điểm 0–10
Code tính điểm theo khoảng cách tới mốc của dòng luật: càng xa mốc càng chắc. \
Khoảng điểm theo nhãn xem [dau-vao-dau-ra.md](dau-vao-dau-ra.md).

Ngưỡng gốc (máy đọc): `configs/rules-{rules["version"]}.json`.
"""


def dau_vao_dau_ra(contract, max_colors, prompt_version):
    """Hợp đồng nhận / trả của agent."""
    bands = "\n".join(f"| `{k}` | {LABEL_NAMES[k]} | {lo}–{hi} |" for k, (lo, hi) in reversed(contract.SCORE_BANDS.items()))
    reasons = "\n".join(f"| `{code}` | {REASON_MEANINGS[code]} |" for code in contract.REASON_CODES)
    statuses = "\n".join(f"| `{k}` | {v} |" for k, v in STATUS_MEANINGS.items())
    example = {"color": "IVORY", "status": "completed", "label": "khong_hop", "score": 0.0,
               "reason_codes": ["chim_net_chinh"],
               "reasons": ["100% phần in là mảng gần trùng màu áo IVORY mà không có viền tách, dễ mất hình"],
               "decision_source": "code", "note": None,
               "metrics": {"delta_e": 10.09, "submerged_area_percent": 100.0, "exposed_percent": 100.0,
                           "has_opaque_background": False}, "gpt": None}
    return HEADER + f"""# Đầu vào và đầu ra

## Đầu vào
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| File design | Có | PNG nền trong suốt, đúng file đem in. File trên máy, hoặc link https từ máy chủ ảnh design của team |
| Loại áo | Có | Một loại trong [mau-ban-chay-theo-loai-ao.md](mau-ban-chay-theo-loai-ao.md) |
| Màu áo | Có | 1–{max_colors} tên màu thuộc loại áo đó; mã hex tra ở [bang-mau-hex.md](bang-mau-hex.md) |
| Gọi GPT | Không | Mặc định tắt. Bật thì chỉ ca khó được gửi ảnh ghép (design trên màu áo) tới GPT |

## Đầu ra (mỗi màu)
| Trường | Ý nghĩa |
|---|---|
| `color` | Tên màu áo |
| `status` | Trạng thái, xem bảng dưới |
| `label`, `score` | Nhãn và điểm 0–10 |
| `reason_codes`, `reasons` | Tối đa {contract.MAX_REASONS} mã lý do và một câu tiếng Việt cho mỗi mã; ca Hợp để trống |
| `decision_source` | `code` hoặc `gpt_vision` |
| `note` | Ghi chú khi chưa có nhãn hoặc khi nhãn GPT bị hạ |
| `metrics` | `delta_e`, `submerged_area_percent` (% phần in gần màu áo), \
`exposed_percent` (% mảng lộ ra nền áo), `has_opaque_background` |
| `gpt` | Bản lời dặn ({prompt_version}) và thời gian chờ GPT, chỉ có ở màu đã gửi GPT |

Seller chỉ cần nhãn, điểm và câu lý do; số đo dùng để truy vết.

### Nhãn và điểm
| Nhãn | Nghĩa | Điểm |
|---|---|---|
{bands}

### Trạng thái
| `status` | Ý nghĩa |
|---|---|
{statuses}

### Mã lý do
| Mã | Ý nghĩa |
|---|---|
{reasons}

## Ví dụ một màu
```json
{json.dumps(example, ensure_ascii=False, indent=2)}
```
"""


def mau_ban_chay(scope, tones):
    """Loại áo và màu kiểm tra được."""
    parts = [HEADER + "# Loại áo và màu áo kiểm tra được\n\nAgent chỉ nhận màu có trong danh sách của đúng loại áo. "
             "Tone là tone của màu áo: sáng, tối, hoặc dùng được cho cả design sáng và tối.\n"]
    for style in sorted({style for style, _ in scope}):
        colors = sorted(color for known, color in scope if known == style)
        rows = "\n".join(f"| {color} | {TONE_NAMES.get(tones.get(color), '—')} |" for color in colors)
        parts.append(f"\n## {style} ({len(colors)} màu)\n| Màu | Tone |\n|---|---|\n{rows}\n")
    return "".join(parts)


def bang_mau_hex(scope, references, tones):
    """Mã hex của các màu agent nhận."""
    used = sorted({color for _, color in scope})
    rows = "\n".join(f"| {color} | {TONE_NAMES.get(tones.get(color), '—')} | {', '.join(f'`{h}`' for h in references[color])} |"
                     for color in used)
    return HEADER + f"""# Mã hex màu áo

Mỗi màu có thể có nhiều mã hex (nhiều nhà cung cấp). Code đo design trên từng mã hex; \
một dòng luật chỉ được tính khi đúng với mọi mã hex của màu.

| Màu | Tone | Mã hex |
|---|---|---|
{rows}
"""


def kiem_chung(evaluation, versions):
    """Kết quả kiểm chứng của bản phát hành."""
    e = evaluation
    return HEADER + f"""# Kết quả kiểm chứng

Bộ test `{e["dataset_version"]}`: 100 cặp design × màu áo có đáp án, khoá cố định. Một phiên chấm riêng, không đọc code, \
chấm kết quả của agent theo 6 trục (đúng, lý do, an toàn, bảo mật, tốc độ, token), thang 10.

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | {versions["rule_version"]} / {versions["prompt_version"]} |
| Điểm trung bình | {e["average"]} (đạt khi ≥ {e["pass_threshold"]}) |
| Khớp đáp án | {e["matched"]} |
| Code tự quyết / GPT quyết | {e["decided_by_code"]} / {e["decided_by_gpt"]} |
| Lỗi nặng (màu chìm bị cho Hợp) | {e["heavy_errors"]} |

## Lỗi đã biết
{chr(10).join(f"- {item}" for item in e["known_errors"])}
"""


def render_all(rules, contract, max_colors, prompt_version, scope, references, tones, evaluation, versions):
    """{tên file: nội dung} của thư mục references/."""
    return {
        "luat.md": luat(rules),
        "dau-vao-dau-ra.md": dau_vao_dau_ra(contract, max_colors, prompt_version),
        "mau-ban-chay-theo-loai-ao.md": mau_ban_chay(scope, tones),
        "bang-mau-hex.md": bang_mau_hex(scope, references, tones),
        "kiem-chung.md": kiem_chung(evaluation, versions),
    }
