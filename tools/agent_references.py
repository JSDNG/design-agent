"""Sinh tài liệu tham chiếu của agent (agents/color_classifier/references/) từ đúng dữ liệu code đang dùng.

Mỗi file chỉ chứa phần agent dùng: luật và ngưỡng, đầu vào / đầu ra, màu áo và mã hex, kết quả kiểm chứng.
Sinh lại bằng `python -m tools.release --write`; `--verify` báo lỗi khi file lệch dữ liệu.
"""

import json

LABEL_NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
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


def _limits(group, measure):
    return ", ".join(f"{measure} < {k} ≤ {_pct(v)}" for k, v in group.items())


def _conditions(branch, border=None):
    """Các điều kiện của một dòng rõ Hợp, theo đúng nhóm số đo có trong file luật (v3–v4.2)."""
    parts = []
    if "exposed_max" in branch:
        parts.append("mảng lộ ra nền áo: " + _limits(branch["exposed_max"], "ΔE"))
    if "touching_max" in branch:
        parts.append(f"mảng gần màu áo chạm nền áo từ {_pct(border)} đường biên: " + _limits(branch["touching_max"], "ΔE"))
    if "submerged_max" in branch:
        parts.append("phần in gần màu áo: " + _limits(branch["submerged_max"], "ΔE"))
    if "lightness_submerged_max" in branch:
        parts.append("phần in gần cùng độ sáng: " + _limits(branch["lightness_submerged_max"], "|ΔL*|"))
    if "lightness_exposed_max" in branch:
        parts.append("mảng gần cùng độ sáng lộ ra nền áo: " + _limits(branch["lightness_exposed_max"], "|ΔL*|"))
    return "; ".join(parts)


def luat(rules):
    """Luật đang dùng, ngưỡng lấy thẳng từ file luật."""
    small, enclosed = rules["reject_small"], rules["accept_enclosed"]
    accept = rules["accept_submerged"] if "submerged_max" in rules["accept_submerged"] else {
        "submerged_max": rules["accept_submerged"]}
    rows = [
        ("1a", f"Mảng gần trùng màu áo (ΔE < {rules['reject_delta']}) lộ ra nền áo chiếm ≥ {_pct(rules['reject_exposed'])} "
               "phần in", "Không hợp", "`chim_net_chinh`"),
        ("1b", f"Design nhỏ (phần in ≤ {_pct(small['printed_max'])} khung file) và mảng lộ ra nền áo ở "
               f"ΔE < {small['exposed_delta']} ≥ {_pct(small['exposed_min'])} phần in", "Không hợp", "`mau_gan_trung_mau_ao`"),
    ]
    if "reject_lightness" in rules:
        light = rules["reject_lightness"]
        rows.append(("1c", f"Mảng gần cùng độ sáng với áo (|ΔL*| < {light['exposed_delta_l']}, khác màu vẫn tính) lộ ra "
                           f"nền áo chiếm ≥ {_pct(light['exposed_min'])} phần in", "Không hợp",
                     "`tuong_phan_thap_vung_lon`"))
    rows += [
        ("2a", "Đủ mọi điều kiện: " + _conditions(accept), "Hợp", "—"),
        ("2b", "Đủ mọi điều kiện: " + _conditions(enclosed, enclosed.get("touching_border")), "Hợp", "—"),
        ("3", "Không dòng nào đúng, hoặc các mã hex của màu rơi vào dòng khác nhau", "Ca khó → GPT", "GPT chọn"),
    ]
    # Dấu | trong |ΔL*| phải thoát, không thì cắt ô của bảng markdown.
    table = "\n".join(f"| {a} | {b.replace('|', chr(92) + '|')} | {c} | {d} |" for a, b, c, d in rows)
    return HEADER + f"""# Luật quyết định {rules["version"]}

Code đo design trên mã hex của màu áo rồi xét các dòng dưới đây **từ trên xuống, dừng ở dòng đầu tiên đúng**.

| Dòng | Điều kiện | Kết quả | Mã lý do |
|---|---|---|---|
{table}

Code không tự gán Cân nhắc: ca lưng chừng luôn chuyển GPT.

## Số đo
- **ΔE**: độ khác màu giữa một điểm in và màu áo (CIEDE2000). Dưới 10 gần như trùng; 10–30 gần; trên 30 tách rõ.
- **Phần in gần màu áo ở mốc ΔE**: % điểm in (tính theo độ phủ) có ΔE với màu áo nhỏ hơn mốc đó.
- **Mảng lộ ra nền áo**: phần in gần màu áo mà ít nhất nửa đường biên giáp nền áo, tức không có viền màu khác bao quanh. \
Mảng có viền vẫn giữ dáng nên không tính.
- **|ΔL*|**: chênh độ sáng giữa một điểm in và màu áo. Khác màu mà |ΔL*| nhỏ (tối trên áo tối, nhạt trên áo nhạt) vẫn \
khó thấy.
- **Mảng chạm nền áo**: mảng gần màu áo có từ một tỷ lệ đường biên trở lên giáp nền áo.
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
    example = {"color": "SAND", "status": "completed", "label": "khong_hop", "score": 0.0,
               "reason_codes": ["chim_net_chinh"],
               "reasons": ["100% phần in là mảng gần trùng màu áo SAND mà không có viền tách, dễ mất hình"],
               "decision_source": "code", "note": None,
               "metrics": {"delta_e": 10.09, "submerged_area_percent": 100.0, "exposed_percent": 100.0,
                           "has_opaque_background": False}, "gpt": None}
    return HEADER + f"""# Đầu vào và đầu ra

## Đầu vào
| Trường | Bắt buộc | Giá trị |
|---|---|---|
| File design | Có | PNG nền trong suốt, đúng file đem in. File trên máy, hoặc link https từ máy chủ ảnh design của team |
| Loại áo | Có | Mã kiểu áo trong [bang-mau-hex.md](bang-mau-hex.md), vd. `G18500` |
| Màu áo | Có | 1–{max_colors} tên màu có trong bảng của kiểu áo đó |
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


def bang_mau_hex(rows):
    """Kiểu áo, màu và mã hex agent nhận: các cặp đang dùng của từng hãng, theo thứ tự trong file."""
    brands = {}
    for row in rows:
        brands.setdefault(row["brand"], {}).setdefault((row["style_code"], row["product_type"]), []).append(row)
    parts = [HEADER + "# Kiểu áo, màu và mã hex\n\nCác cặp kiểu áo × màu đang dùng, hex theo bảng FlashPOD của từng hãng. "
             "Agent nhận **mọi kiểu áo × màu trong file này**: loại áo là mã kiểu áo (vd. `G18500`), màu là tên màu "
             "trong bảng của kiểu áo đó. Mỗi kiểu áo × màu một mã hex. "
             f"Hãng: {', '.join(brands)}.\n"]
    for brand, groups in brands.items():
        parts.append(f"\n# {brand}\n")
        for (code, product), found in groups.items():
            table = "\n".join(f"| {row['color_name']} | `{row['hex']}` |" for row in found)
            parts.append(f"\n## {code} — {product} ({len(found)} màu)\n| Màu | Mã hex |\n|---|---|\n{table}\n")
    return "".join(parts)


def kiem_chung(evaluation, versions):
    """Kết quả kiểm chứng của bản phát hành."""
    e = evaluation
    method = e.get("method") or ("Một phiên chấm riêng, không đọc code, chấm kết quả của agent theo 6 trục (đúng, lý do, an "
                                 "toàn, bảo mật, tốc độ, token), thang 10.")
    optional = [("Bắt được màu chìm", e.get("caught")), ("Hạ nhầm màu Hợp", e.get("hop_downgraded")),
                ("Kappa hai người chấm", e.get("kappa")),
                ("Điểm trung bình 6 trục (chỉ tham khảo, không phải cổng)", e.get("average"))]
    extra = "".join(f"| {name} | {value} |\n" for name, value in optional if value is not None)
    return HEADER + f"""# Kết quả kiểm chứng

Bộ test `{e["dataset_version"]}`: {e["cases"]} cặp design × màu áo có đáp án, khoá cố định. {method}

| Chỉ số | Kết quả |
|---|---|
| Luật / lời dặn GPT | {versions["rule_version"]} / {versions["prompt_version"]} |
| Lỗi nặng (màu chìm bị cho Hợp), **cổng cứng** | {e["heavy_errors"]}/{e["khong_hop_cases"]} ca Không hợp (đạt khi ≤ 2%) |
| Bảo mật, **cổng cứng** | {"đạt" if e["security_passed"] else "chưa đạt"} |
| Khớp đáp án | {e["matched"]} |
| Code tự quyết / GPT quyết | {e["decided_by_code"]} / {e["decided_by_gpt"]} |
{extra}
{"" if e["passed"] else "**Chưa đạt mốc nghiệm thu: bản chạy thử.** Xem lỗi đã biết trước khi dùng kết quả." + chr(10)}
## Lỗi đã biết
{chr(10).join(f"- {item}" for item in e["known_errors"])}
"""


def render_all(rules, contract, max_colors, prompt_version, standard_rows, evaluation, versions):
    """{tên file: nội dung} của thư mục references/."""
    return {
        "luat.md": luat(rules),
        "dau-vao-dau-ra.md": dau_vao_dau_ra(contract, max_colors, prompt_version),
        "bang-mau-hex.md": bang_mau_hex(standard_rows),
        "kiem-chung.md": kiem_chung(evaluation, versions),
    }
