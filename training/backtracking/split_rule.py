"""Luật v1 thử: một mốc trên ΔE trung vị tách Hợp / Không hợp. Ghi docs/reports/p04-luat-v1.md.

Chạy từ gốc repo: python -m training.backtracking.split_rule
Mốc tìm trên các cặp không chung design với bộ trace; bộ trace chỉ dùng để chấm. Thiếu file design thì tự tải.
"""

from pathlib import Path

from training.backtracking import trace_set

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs/reports/p04-luat-v1.md"


def _value(case):
    return case["metrics"]["delta_e"]["p50"]


def development(pool, trace):
    """Cặp Hợp / Không hợp ngoài các design của trace, mỗi cặp design × màu một lần."""
    unique = {(c["local_path"], c["color_hex"]): c
              for c in trace_set.without_designs(pool, trace) if c["label"] != "can_nhac"}
    return list(unique.values())


def score(cases, cut):
    """{nhãn: (số đoán đúng, tổng)}; Cân nhắc: (số bị đoán Không hợp, số được đoán Hợp)."""
    result = {}
    for label in ("hop", "khong_hop"):
        values = [_value(c) for c in cases if c["label"] == label]
        result[label] = (sum((v < cut) == (label == "khong_hop") for v in values), len(values))
    unsure = [_value(c) for c in cases if c["label"] == "can_nhac"]
    result["can_nhac"] = (sum(v < cut for v in unsure), sum(v >= cut for v in unsure))
    return result


def _balanced(result):
    return sum(right / total for right, total in (result["hop"], result["khong_hop"]) if total) / 2


def find_cut(cases):
    """Mốc cho độ đúng cân bằng cao nhất (Không hợp khi ΔE trung vị dưới mốc)."""
    values = sorted({_value(c) for c in cases})
    cuts = [(low + high) / 2 for low, high in zip(values, values[1:], strict=False)]
    return max(cuts, key=lambda cut: _balanced(score(cases, cut)))


def render(sets, cut, version):
    lines = [
        "# P04 — Luật v1 thử: tách Hợp / Không hợp bằng ΔE trung vị (chưa duyệt, chưa qua Fable)\n",
        f"**Không hợp khi ΔE trung vị giữa phần in và màu áo < {cut:.1f}**, còn lại là Hợp. Mốc tìm trên phần không chung "
        f"design với bộ `{version}`. Lệnh: `python -m training.backtracking.split_rule`.\n",
        "| Tập | Số cặp | Đúng | Luôn đoán Hợp thì đúng | Không hợp bắt được | Hợp giữ đúng |\n|---|---|---|---|---|---|",
    ]
    for name, cases in sets.items():
        result = score(cases, cut)
        (hop, hops), (bad, bads) = result["hop"], result["khong_hop"]
        total = hops + bads
        lines.append(f"| {name} | {total} | {hop + bad} ({(hop + bad) / total:.0%}) | {hops / total:.0%} | "
                     f"{bad}/{bads} | {hop}/{hops} |")
    unsure_bad, unsure_good = score(sets["Bộ trace"], cut)["can_nhac"]
    lines += [
        f"\n{unsure_bad + unsure_good} ca Cân nhắc của bộ trace: đoán Không hợp {unsure_bad}, đoán Hợp {unsure_good}. "
        "Luật này không có nhãn Cân nhắc.\n",
        "## Giới hạn",
        "- Trong bộ trace, Hợp là đơn đã bán còn Không hợp là chấm tay, hai nguồn khác nhau.",
        "- Trên riêng phần chấm tay, luật **không hơn** việc luôn đoán Hợp về số ca đúng; phần này lấy mẫu lệch về ca khó.",
        "- Một người chấm tay trên ảnh phẳng, độ ổn định thấp ([ngưỡng nháp](p04-nguong-nhap.md)).",
        "- Số đo mới (viền, nét, nhìn từ xa) đã thử và không hơn ΔE trung vị khi kiểm chéo.",
        "- Tool A vẫn đang chạy [luật v0](../../training/rules/luat-v0.md).",
    ]
    return "\n".join(lines) + "\n"


def main():
    hand = trace_set.rated_cases()
    trace = trace_set.load_or_create(hand)
    dev = development(hand + trace_set.sold_cases(), trace)
    dev, trace = trace_set.measured(dev), trace_set.measured(trace)
    cut = find_cut(dev)
    sets = {"Phần tìm mốc": dev, "— trong đó chấm tay": [c for c in dev if c["label_source"] == "hand_rated"],
            "Bộ trace": trace}
    REPORT.write_text(render(sets, cut, trace_set.VERSION), encoding="utf-8")
    print(f"cut={cut:.2f} report={REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
