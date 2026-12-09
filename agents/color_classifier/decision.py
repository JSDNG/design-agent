"""Tool A: áp luật trong configs/rules-*.json lên số đo. Chỉ tính toán, không ghi gì.

Mặc định luật v4.1 (training/rules/luat-v4-1.md); v0, v2, v3, v4 vẫn chạy được để so sánh.
Luật là các dòng xét từ trên xuống; một dòng chỉ đúng khi đúng với mọi mã hex của màu áo (decide).

Kết quả theo hợp đồng ở contract.py. Ca code không đủ cơ sở thì status needs_vision, không có nhãn (chờ GPT).
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from agents.color_classifier import contract
from tools.contrast_analysis import exposed, metrics

RULES_DIR = Path(__file__).resolve().parents[2] / "configs"
RULES_PATH = RULES_DIR / "rules-v4.1.json"
# Ngưỡng vùng chìm của luật 2; số đo "submerged" phải có mốc này.
SUBMERGED_KEY = "20"
# Luật v0 (mặc định khi file luật không ghi kind) xét độ sáng; luật v2 xét mảng chìm lộ ra nền áo.
KINDS = ("lightness", "exposed")
REJECT_CODES = {"lightness": "tuong_phan_thap_vung_lon", "exposed": "chim_net_chinh"}
SMALL_CODE = "mau_gan_trung_mau_ao"


class Line(NamedTuple):
    """Một dòng luật. holds(số đo một hex, tỷ lệ phần in) → bool; depth(số đo một hex) dùng tính điểm."""
    name: str
    label: str
    holds: Callable[[dict, float], bool]
    depth: Callable[[dict], float]
    reject_at: float = 1.0


def load_rules(path=RULES_PATH):
    return json.loads(path.read_text(encoding="utf-8"))


def rules_for(version):
    """Luật theo rule_version ghi trong kết quả (v0, v2, v3...)."""
    return load_rules(RULES_DIR / f"rules-{version}.json")


def identity(sample_id, design_id, design_version, product_style, color_id):
    """Mã định danh của một ca, gom lại cho gọn khi gọi classify."""
    return {"sample_id": sample_id, "design_id": design_id, "design_version": design_version,
            "product_style": product_style, "color_id": color_id}


def _kind(rules):
    kind = rules.get("kind", "lightness")
    if kind not in KINDS:
        raise ValueError(f"Luật lạ: {kind}")
    return kind


def _reject_share(on_shirt, rules):
    """Tỷ lệ dùng để xét Không hợp: gần cùng độ sáng (v0) hoặc mảng chìm lộ ra nền áo (v2)."""
    return on_shirt["exposed"] if _kind(rules) == "exposed" else on_shirt["lightness_close"]


def _reject_at(rules):
    return rules["reject_exposed"] if _kind(rules) == "exposed" else rules["reject_lightness_close"]


def _exposed_deltas(rules):
    deltas = set(rules.get("accept_enclosed", {}).get("exposed_max", {}))
    if "reject_small" in rules:
        deltas.add(rules["reject_small"]["exposed_delta"])
    return sorted(deltas, key=int)


def _submerged_deltas(rules):
    deltas = set(rules.get("accept_submerged", {})) | set(rules.get("accept_enclosed", {}).get("submerged_max", {}))
    return sorted(deltas, key=int)


def _measure(rgba, value, rules):
    measured = metrics.on_shirt(rgba, value)
    if _kind(rules) == "exposed":
        measured["exposed"] = exposed.exposed_share(rgba, value, rules["reject_delta"])
    if _submerged_deltas(rules):
        measured["submerged_by_delta"] = {d: exposed.submerged_share(rgba, value, int(d)) for d in _submerged_deltas(rules)}
    if _exposed_deltas(rules):
        measured["exposed_by_delta"] = {d: exposed.exposed_share(rgba, value, int(d)) for d in _exposed_deltas(rules)}
    return measured


def _accept_ratio(on_shirt, rules):
    """Mức sát mốc rõ Hợp (≤ 1 là đạt). v3 có nhiều mốc ΔE thì lấy mốc sát nhất; v0, v2 một mốc ΔE < 20."""
    if "accept_submerged" in rules:
        return max(on_shirt["submerged_by_delta"][delta] / limit for delta, limit in rules["accept_submerged"].items())
    return on_shirt["submerged"][SUBMERGED_KEY] / rules["accept_submerged_20"]


def _enclosed_ratio(on_shirt, rules):
    """Mức sát mốc rõ Hợp nhánh "mảng gần màu áo đều có viền" của v4 (≤ 1 là đạt)."""
    branch = rules["accept_enclosed"]
    ratios = [on_shirt["exposed_by_delta"][d] / limit for d, limit in branch["exposed_max"].items()]
    ratios += [on_shirt["submerged_by_delta"][d] / limit for d, limit in branch["submerged_max"].items()]
    return max(ratios)


def lines(rules):
    """Các dòng luật theo thứ tự xét: rõ Không hợp trước, rõ Hợp sau."""
    found = [Line("reject", "khong_hop", lambda m, _: _reject_share(m, rules) >= _reject_at(rules),
                  lambda m: _reject_share(m, rules), _reject_at(rules))]
    if "reject_small" in rules:
        small = rules["reject_small"]
        found.append(Line("reject_small", "khong_hop",
                          lambda m, printed: printed <= small["printed_max"]
                          and m["exposed_by_delta"][small["exposed_delta"]] >= small["exposed_min"],
                          lambda m: m["exposed_by_delta"][small["exposed_delta"]], small["exposed_min"]))
    found.append(Line("accept", "hop", lambda m, _: _accept_ratio(m, rules) <= 1, lambda m: _accept_ratio(m, rules)))
    if "accept_enclosed" in rules:
        found.append(Line("accept_enclosed", "hop", lambda m, _: _enclosed_ratio(m, rules) <= 1,
                          lambda m: _enclosed_ratio(m, rules)))
    return found


def decide(measured, printed, rules):
    """(nhãn, dòng luật) của dòng đầu tiên đúng với mọi mã hex; không dòng nào đúng thì (None, None)."""
    for line in lines(rules):
        if all(line.holds(m, printed) for m in measured):
            return line.label, line
    return None, None


def _metrics(measured, shape, rules):
    """Số đo theo hợp đồng: báo hex bất lợi nhất, giữ chi tiết từng hex để truy vết. shape = metrics.describe(rgba)."""
    worst = max(measured, key=lambda m: (_reject_share(m, rules), m["submerged"][SUBMERGED_KEY]))
    extra = {"exposed_percent": round(100 * worst["exposed"], 2)} if "exposed" in worst else {}
    for name in ("submerged_by_delta", "exposed_by_delta"):
        if name in worst:
            extra[name] = {delta: round(100 * share, 2) for delta, share in worst[name].items()}
    if "reject_small" in rules:
        extra["printed_percent"] = round(100 * shape["printed_canvas_ratio"], 2)
    return {
        "delta_e": worst["delta_e"]["p50"],
        "submerged_area_percent": round(100 * worst["submerged"][SUBMERGED_KEY], 2),
        "has_opaque_background": shape["opaque_bbox_ratio"] >= rules["solid_background_bbox"],
        "lightness_close_percent": round(100 * worst["lightness_close"], 2),
        **extra,
        "per_hex": measured,
        "algorithm_version": metrics.METRICS_VERSION,
        "threshold_version": rules["version"],
    }


def _reject_sentence(line, share, case, rules):
    color = case["color_id"]
    if line.name == "reject_small":
        return f"Design nhỏ, {share:.0%} phần in gần trùng màu áo {color} và không có viền tách, dễ mất hình"
    if _kind(rules) == "exposed":
        return f"{share:.0%} phần in là mảng gần trùng màu áo {color} mà không có viền tách, dễ mất hình"
    return f"{share:.0%} phần in sáng gần bằng áo {color}, dễ bị lẫn"


def classify(rgba, case, hexes, rules):
    """Một design trên một màu áo (case từ identity()). Màu nhiều hex: một dòng luật phải đúng với mọi hex."""
    shape = metrics.describe(rgba)
    measured = [_measure(rgba, value, rules) for value in hexes]
    label, line = decide(measured, shape["printed_canvas_ratio"], rules)
    result = {**case, "status": "completed" if label else "needs_vision", "label": label, "score": None,
              "reason_codes": [], "reasons": [], "metrics": _metrics(measured, shape, rules),
              "decision_source": "code" if label else None, "rule_version": rules["version"]}

    if label == "khong_hop":
        lowest = min(line.depth(m) for m in measured)
        code = SMALL_CODE if line.name == "reject_small" else REJECT_CODES[_kind(rules)]
        result |= {"score": contract.code_score(label, lowest, line.reject_at, 1),
                   "reason_codes": [code], "reasons": [_reject_sentence(line, lowest, case, rules)]}
    elif label == "hop":
        closest = max(line.depth(m) for m in measured)
        result["score"] = contract.code_score(label, closest, 1, 1)
    else:
        result["note"] = "Chưa đủ rõ để code quyết, cần xem ảnh"
    return contract.validate(result)
