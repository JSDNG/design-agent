"""Tool A: áp luật trong configs/rules-v0.json lên số đo. Chỉ tính toán, không ghi gì.

Ca code không đủ cơ sở thì để label None, status needs_vision (chờ GPT xem mockup).
"""

import json
from pathlib import Path

from tools.contrast_analysis import metrics

RULES_PATH = Path(__file__).resolve().parents[2] / "configs/rules-v0.json"
# Ngưỡng vùng chìm của luật 2; số đo "submerged" phải có mốc này.
SUBMERGED_KEY = "20"


def load_rules(path=RULES_PATH):
    return json.loads(path.read_text(encoding="utf-8"))


def _verdict(on_shirt, rules):
    if on_shirt["lightness_close"] >= rules["reject_lightness_close"]:
        return "khong_hop"
    if on_shirt["submerged"][SUBMERGED_KEY] <= rules["accept_submerged_20"]:
        return "hop"
    return None


def classify(rgba, color_name, hexes, rules):
    """Một design trên một màu áo. Màu nhiều hex: các hex phải cùng kết luận."""
    measured = [metrics.on_shirt(rgba, value) for value in hexes]
    verdicts = {_verdict(m, rules) for m in measured}
    label = verdicts.pop() if len(verdicts) == 1 else None
    # Báo số đo của hex bất lợi nhất.
    worst = max(measured, key=lambda m: (m["lightness_close"], m["submerged"][SUBMERGED_KEY]))

    codes, reasons = [], []
    if label == "khong_hop":
        codes = ["tuong_phan_thap_vung_lon"]
        lowest = min(m["lightness_close"] for m in measured)
        reasons = [f"{lowest:.0%} phần in sáng gần bằng áo {color_name}, dễ bị lẫn"]
    elif label == "hop":
        reasons = [f"Gần như không có phần in nào trùng màu áo {color_name}"]
    else:
        reasons = ["Chưa đủ rõ để code quyết, cần xem mockup"]

    return {
        "color_name": color_name,
        "label": label,
        "status": "decided" if label else "needs_vision",
        "source": "code" if label else None,
        "score": None,  # chưa có cách tính
        "reason_codes": codes,
        "reasons": reasons,
        "metrics": {
            "delta_e_p50": worst["delta_e"]["p50"],
            "submerged_20": worst["submerged"][SUBMERGED_KEY],
            "lightness_close": worst["lightness_close"],
            "solid_background": metrics.describe(rgba)["opaque_bbox_ratio"] >= rules["solid_background_bbox"],
        },
        "rules_version": rules["version"],
        "metrics_version": metrics.METRICS_VERSION,
    }
