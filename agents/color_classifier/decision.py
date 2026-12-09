"""Tool A: áp luật trong configs/rules-*.json lên số đo. Chỉ tính toán, không ghi gì.

Mặc định luật v3 (training/rules/luat-v3.md); v0, v2 vẫn chạy được để so sánh.

Kết quả theo hợp đồng ở contract.py. Ca code không đủ cơ sở thì status needs_vision, không có nhãn (chờ GPT).
"""

import json
from pathlib import Path

from agents.color_classifier import contract
from tools.contrast_analysis import exposed, metrics

RULES_DIR = Path(__file__).resolve().parents[2] / "configs"
RULES_PATH = RULES_DIR / "rules-v3.json"
# Ngưỡng vùng chìm của luật 2; số đo "submerged" phải có mốc này.
SUBMERGED_KEY = "20"
# Luật v0 (mặc định khi file luật không ghi kind) xét độ sáng; luật v2 xét mảng chìm lộ ra nền áo.
KINDS = ("lightness", "exposed")
REJECT_CODES = {"lightness": "tuong_phan_thap_vung_lon", "exposed": "chim_net_chinh"}


def load_rules(path=RULES_PATH):
    return json.loads(path.read_text(encoding="utf-8"))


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


def _measure(rgba, value, rules):
    measured = metrics.on_shirt(rgba, value)
    if _kind(rules) == "exposed":
        measured["exposed"] = exposed.exposed_share(rgba, value, rules["reject_delta"])
    if "accept_submerged" in rules:
        measured["submerged_by_delta"] = {delta: exposed.submerged_share(rgba, value, int(delta))
                                          for delta in rules["accept_submerged"]}
    return measured


def _accept_ratio(on_shirt, rules):
    """Mức sát mốc rõ Hợp (≤ 1 là đạt). v3 có nhiều mốc ΔE thì lấy mốc sát nhất; v0, v2 một mốc ΔE < 20."""
    if "accept_submerged" in rules:
        return max(on_shirt["submerged_by_delta"][delta] / limit for delta, limit in rules["accept_submerged"].items())
    return on_shirt["submerged"][SUBMERGED_KEY] / rules["accept_submerged_20"]


def _verdict(on_shirt, rules):
    if _reject_share(on_shirt, rules) >= _reject_at(rules):
        return "khong_hop"
    if _accept_ratio(on_shirt, rules) <= 1:
        return "hop"
    return None


def _metrics(measured, rgba, rules):
    """Số đo theo hợp đồng: báo hex bất lợi nhất, giữ chi tiết từng hex để truy vết."""
    worst = max(measured, key=lambda m: (_reject_share(m, rules), m["submerged"][SUBMERGED_KEY]))
    extra = {"exposed_percent": round(100 * worst["exposed"], 2)} if "exposed" in worst else {}
    if "submerged_by_delta" in worst:
        extra["submerged_by_delta"] = {delta: round(100 * share, 2) for delta, share in worst["submerged_by_delta"].items()}
    return {
        "delta_e": worst["delta_e"]["p50"],
        "submerged_area_percent": round(100 * worst["submerged"][SUBMERGED_KEY], 2),
        "has_opaque_background": metrics.describe(rgba)["opaque_bbox_ratio"] >= rules["solid_background_bbox"],
        "lightness_close_percent": round(100 * worst["lightness_close"], 2),
        **extra,
        "per_hex": measured,
        "algorithm_version": metrics.METRICS_VERSION,
        "threshold_version": rules["version"],
    }


def classify(rgba, case, hexes, rules):
    """Một design trên một màu áo (case từ identity()). Màu nhiều hex: các hex phải cùng kết luận."""
    measured = [_measure(rgba, value, rules) for value in hexes]
    verdicts = {_verdict(m, rules) for m in measured}
    label = verdicts.pop() if len(verdicts) == 1 else None
    result = {**case, "status": "completed" if label else "needs_vision", "label": label, "score": None,
              "reason_codes": [], "reasons": [], "metrics": _metrics(measured, rgba, rules),
              "decision_source": "code" if label else None, "rule_version": rules["version"]}

    if label == "khong_hop":
        lowest = min(_reject_share(m, rules) for m in measured)
        kind = _kind(rules)
        sentence = (f"{lowest:.0%} phần in là mảng gần trùng màu áo {case['color_id']} mà không có viền tách, dễ mất hình"
                    if kind == "exposed" else f"{lowest:.0%} phần in sáng gần bằng áo {case['color_id']}, dễ bị lẫn")
        result |= {"score": contract.code_score(label, lowest, _reject_at(rules), 1),
                   "reason_codes": [REJECT_CODES[kind]], "reasons": [sentence]}
    elif label == "hop":
        closest = max(_accept_ratio(m, rules) for m in measured)
        result["score"] = contract.code_score(label, closest, _reject_at(rules), 1)
    else:
        result["note"] = "Chưa đủ rõ để code quyết, cần xem ảnh"
    return contract.validate(result)
