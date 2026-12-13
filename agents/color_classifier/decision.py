"""Tool A: áp luật trong configs/rules-*.json lên số đo. Chỉ tính toán, không ghi gì.

Mặc định luật v4.2 (từ agent v0.2, references/luat-v4-2-chi-tiet.md), file duy nhất trong configs/. Bộ máy vẫn đọc được
dạng luật cũ (v0–v4.1) của nhánh training `feat/agent-v0.3`, nhưng nhánh này không kèm các file đó.
Luật v4.2 (references/luat-v4-2-chi-tiet.md) thêm dòng 1c theo độ sáng (reject_lightness), số đo độ sáng ở hai dòng rõ Hợp
và mảng chìm "chạm áo" (touching) ở dòng 2b; dòng 2a ghi dạng {"submerged_max", "lightness_exposed_max"}.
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
RULES_PATH = RULES_DIR / "rules-v4.2.json"
# Ngưỡng vùng chìm của luật 2; số đo "submerged" phải có mốc này.
SUBMERGED_KEY = "20"
# Luật v0 (mặc định khi file luật không ghi kind) xét độ sáng; luật v2 xét mảng chìm lộ ra nền áo.
KINDS = ("lightness", "exposed")
REJECT_CODES = {"lightness": "tuong_phan_thap_vung_lon", "exposed": "chim_net_chinh"}
SMALL_CODE = "mau_gan_trung_mau_ao"
LIGHTNESS_CODE = "tuong_phan_thap_vung_lon"
# Khoá số đo theo từng mốc của dòng luật (giá trị % theo mốc ΔE hoặc |ΔL*|).
# Lời dặn GPT (từ p6) báo cho GPT phần in có |ΔL*| < 15 với áo; luôn đo, kể cả khi luật không dùng mốc này.
PROMPT_LIGHTNESS_DELTA = "15"
BY_DELTA = ("submerged_by_delta", "exposed_by_delta", "touching_by_delta", "lightness_submerged_by_delta",
            "lightness_exposed_by_delta")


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


def accept_submerged(rules):
    """Dòng 2a dạng {"submerged_max": …, "lightness_exposed_max": …}. v3–v4.1 ghi thẳng {mốc ΔE: tối đa}."""
    branch = rules.get("accept_submerged", {})
    return branch if "submerged_max" in branch else {"submerged_max": branch}


def _branches(rules):
    return [branch for branch in (accept_submerged(rules), rules.get("accept_enclosed", {})) if branch]


def _deltas(*groups):
    return sorted({delta for group in groups for delta in group}, key=int)


def _exposed_deltas(rules):
    small = [rules["reject_small"]["exposed_delta"]] if "reject_small" in rules else []
    return _deltas(rules.get("accept_enclosed", {}).get("exposed_max", {}), small)


def _submerged_deltas(rules):
    return _deltas(*(branch.get("submerged_max", {}) for branch in _branches(rules)))


def _lightness_exposed_deltas(rules):
    reject = [rules["reject_lightness"]["exposed_delta_l"]] if "reject_lightness" in rules else []
    return _deltas(*(branch.get("lightness_exposed_max", {}) for branch in _branches(rules)), reject)


def _lightness_submerged_deltas(rules):
    """Mốc luật cần, cộng mốc lời dặn GPT đọc (PROMPT_LIGHTNESS_DELTA); mốc thêm không đổi quyết định của luật."""
    return _deltas(*(branch.get("lightness_submerged_max", {}) for branch in _branches(rules)), [PROMPT_LIGHTNESS_DELTA])


def _touching(rules):
    """(ngưỡng đường biên, các mốc ΔE) của mảng chìm chạm áo ở dòng 2b; luật không dùng thì (None, [])."""
    branch = rules.get("accept_enclosed", {})
    return branch.get("touching_border"), _deltas(branch.get("touching_max", {}))


def _measure(rgba, value, rules):
    """Số đo của design trên một mã hex. Mỗi loại khoảng cách (ΔE, |ΔL*|) tính một lần rồi dùng cho mọi mốc."""
    measured = metrics.on_shirt(rgba, value)
    delta = exposed.distance_map(rgba, value, "delta_e")
    if _kind(rules) == "exposed":
        measured["exposed"] = exposed.exposed_share(rgba, value, rules["reject_delta"], distance=delta)
    if _submerged_deltas(rules):
        measured["submerged_by_delta"] = {d: exposed.submerged_share(rgba, value, int(d), distance=delta)
                                          for d in _submerged_deltas(rules)}
    if _exposed_deltas(rules):
        measured["exposed_by_delta"] = {d: exposed.exposed_share(rgba, value, int(d), distance=delta)
                                        for d in _exposed_deltas(rules)}
    border, touching = _touching(rules)
    if touching:
        measured["touching_by_delta"] = {d: exposed.exposed_share(rgba, value, int(d), open_border=border, distance=delta)
                                         for d in touching}
    if _lightness_submerged_deltas(rules) or _lightness_exposed_deltas(rules):
        lightness = exposed.distance_map(rgba, value, "lightness")
        if _lightness_submerged_deltas(rules):
            measured["lightness_submerged_by_delta"] = {
                d: exposed.submerged_share(rgba, value, int(d), "lightness", distance=lightness)
                for d in _lightness_submerged_deltas(rules)}
        if _lightness_exposed_deltas(rules):
            measured["lightness_exposed_by_delta"] = {
                d: exposed.exposed_share(rgba, value, int(d), "lightness", distance=lightness)
                for d in _lightness_exposed_deltas(rules)}
    return measured


# Nhóm mốc trong một dòng rõ Hợp → khoá số đo tương ứng.
_BRANCH_MEASURES = {"submerged_max": "submerged_by_delta", "exposed_max": "exposed_by_delta",
                    "touching_max": "touching_by_delta", "lightness_submerged_max": "lightness_submerged_by_delta",
                    "lightness_exposed_max": "lightness_exposed_by_delta"}


def _branch_ratio(on_shirt, branch):
    """Mức sát mốc của một dòng rõ Hợp (≤ 1 là đạt): số đo sát mốc nhất."""
    return max(on_shirt[_BRANCH_MEASURES[group]][delta] / limit
               for group, limits in branch.items() if group in _BRANCH_MEASURES for delta, limit in limits.items())


def _accept_ratio(on_shirt, rules):
    """Mức sát mốc rõ Hợp dòng 2a (≤ 1 là đạt). v3 trở đi nhiều mốc thì lấy mốc sát nhất; v0, v2 một mốc ΔE < 20."""
    if "accept_submerged" in rules:
        return _branch_ratio(on_shirt, accept_submerged(rules))
    return on_shirt["submerged"][SUBMERGED_KEY] / rules["accept_submerged_20"]


def _enclosed_ratio(on_shirt, rules):
    """Mức sát mốc rõ Hợp dòng 2b, "mảng gần màu áo đều có viền" (≤ 1 là đạt)."""
    return _branch_ratio(on_shirt, rules["accept_enclosed"])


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
    if "reject_lightness" in rules:
        dark = rules["reject_lightness"]
        found.append(Line("reject_lightness", "khong_hop",
                          lambda m, _: m["lightness_exposed_by_delta"][dark["exposed_delta_l"]] >= dark["exposed_min"],
                          lambda m: m["lightness_exposed_by_delta"][dark["exposed_delta_l"]], dark["exposed_min"]))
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
    for name in BY_DELTA:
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
    if line.name == "reject_lightness":
        return f"{share:.0%} phần in gần cùng độ sáng với áo {color} và lộ ra nền áo, dễ bị lẫn"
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
        code = {"reject_small": SMALL_CODE, "reject_lightness": LIGHTNESS_CODE}.get(line.name, REJECT_CODES[_kind(rules)])
        result |= {"score": contract.code_score(label, lowest, line.reject_at, 1),
                   "reason_codes": [code], "reasons": [_reject_sentence(line, lowest, case, rules)]}
    elif label == "hop":
        closest = max(line.depth(m) for m in measured)
        result["score"] = contract.code_score(label, closest, 1, 1)
    else:
        result["note"] = "Chưa đủ rõ để code quyết, cần xem ảnh"
    return contract.validate(result)
