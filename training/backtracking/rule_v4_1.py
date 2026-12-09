"""Luật v4.1: như v4, thêm vào dòng 2b một giới hạn cho phần in trùng hẳn màu áo (ΔE < 10).

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4_1          # số liệu tìm luật, so với v4 và v3, kiểm chéo
    python -m training.backtracking.rule_v4_1 trace    # chấm luật trên bộ trace (đọc labels.jsonl, chỉ in bảng tổng)
Dùng danh sách ca của v3 và số đo đã lưu của v4 (data/evaluation/rule_v4/), không đo thêm gì.
Luật và số liệu: training/rules/luat-v4-1.md.
"""

import argparse
import collections
import json

from training.backtracking import rule_v2, rule_v3, rule_v4

RULE_VERSION = "luat-v4.1"
ACCEPT_SUBMERGED = rule_v4.ACCEPT_SUBMERGED
# Dòng 2b của v4 thêm mốc s10: với mọi mã hex, phần in có ΔE < 10 (trùng hẳn màu áo) không vượt mốc này,
# kể cả khi phần đó được màu khác bao quanh.
ACCEPT_ENCLOSED = rule_v4.ACCEPT_ENCLOSED | {"s10": 0.15}
REJECT_EXPOSED = rule_v4.REJECT_EXPOSED
REJECT_SMALL = rule_v4.REJECT_SMALL

EXPOSED_LIMITS = ("e20", "e30")
# Lưới mốc s10 được thử khi kiểm chéo.
SAME_COLOUR_GRID = (0.05, 0.1, 0.15, 0.2, 0.3)
# Lề an toàn của mốc s10: ca không phải Hợp (Không hợp hoặc Cân nhắc) có phần trùng màu áo được bao quanh
# và vượt mốc thì phải vượt ít nhất chừng này lần.
SAME_COLOUR_MARGIN = rule_v4.ACCEPT_MARGIN
FOLDS = rule_v4.FOLDS
SEEDS = rule_v4.SEEDS

ZONES = rule_v4.ZONES
ZONE_NAMES = rule_v4.ZONE_NAMES
LABELS = rule_v4.LABELS


def zone(per_hex, accept=None, exposed_cut=REJECT_EXPOSED, small=None):
    """Vùng của một cặp design × màu; per_hex là số đo theo từng mã hex của màu áo."""
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED) if accept is None else accept
    return rule_v4.zone(per_hex, branches, exposed_cut, REJECT_SMALL if small is None else small)


def same_colour_share(per_hex):
    return max(m["s10"] for m in per_hex)


def pick_same_colour(cases, enclosed):
    """Mốc s10 của dòng 2b: nhận nhiều ca Hợp nhất mà mọi ca không phải Hợp, không có mảng chìm lộ (theo mốc mảng lộ
    của `enclosed`) và vượt mốc s10, đều vượt ít nhất SAME_COLOUR_MARGIN lần. Hoà thì lấy mốc chặt hơn.
    """
    exposed_limits = {name: enclosed[name] for name in EXPOSED_LIMITS}
    guards = [same_colour_share(c["per_hex"]) for c in cases
              if c["label"] != "hop" and rule_v4.branch_distance(c["per_hex"], exposed_limits) <= 1]
    good = [c["per_hex"] for c in cases if c["label"] == "hop"]
    best = None
    for limit in SAME_COLOUR_GRID:
        if any(limit < share < limit * SAME_COLOUR_MARGIN for share in guards):
            continue
        accepted = sum(rule_v4.branch_distance(per_hex, enclosed | {"s10": limit}) <= 1 for per_hex in good)
        if best is None or accepted > best[0]:
            best = (accepted, limit)
    if best is None:
        raise ValueError("Không có mốc ΔE < 10 nào của dòng 2b đủ lề an toàn")
    return best[1]


def pick(cases):
    """Như rule_v4.pick, dòng 2b có thêm mốc s10 tự chọn."""
    (submerged, enclosed), exposed_cut, small = rule_v4.pick(cases)
    return (submerged, enclosed | {"s10": pick_same_colour(cases, enclosed)}), exposed_cut, small


def cross_validate(cases, seeds=SEEDS, folds=FOLDS):
    """Chọn lại mốc trên các design còn lại, chấm trên phần giữ ra. Mỗi design chỉ nằm ở một phía."""
    totals, picked = collections.Counter(), collections.Counter()
    for seed in range(seeds):
        for held in range(folds):
            train = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) != held]
            test = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) == held]
            accept, exposed_cut, small = pick(train)
            picked[tuple(tuple(branch.values()) for branch in accept), exposed_cut, tuple(small.values())] += 1
            for case in test:
                totals[case["label"], zone(case["per_hex"], accept, exposed_cut, small)] += 1
    return totals, picked


def describe_rule():
    first, second = ACCEPT_SUBMERGED, ACCEPT_ENCLOSED
    return (f"{RULE_VERSION} (mọi mã hex). Rõ Hợp: ΔE<10 ≤ {first['s10']:.0%}, ΔE<20 ≤ {first['s20']:.0%}, "
            f"ΔE<30 ≤ {first['s30']:.0%}; hoặc mảng chìm lộ ΔE<20 ≤ {second['e20']:.0%}, ΔE<30 ≤ {second['e30']:.0%}, "
            f"ΔE<20 ≤ {second['s20']:.0%} và ΔE<10 ≤ {second['s10']:.0%}. Rõ Không hợp: như v4")


def report(cases):
    lines = [describe_rule(), "", *rule_v4.table(cases, zone), "", "Ca Hợp theo loại áo:"]
    for style in sorted({c["product_style"] for c in cases}):
        group = [c for c in cases if c["label"] == "hop" and c["product_style"] == style]
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"  {style} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))

    moved = collections.Counter((c["label"], rule_v4.zone(c["per_hex"]), zone(c["per_hex"])) for c in cases)
    lines += ["", "Ca đổi vùng so với v4 (nhóm: vùng v4 → vùng v4.1):"]
    lines += [f"  {LABELS[label]}: {ZONE_NAMES[old]} → {ZONE_NAMES[new]}: {count}"
              for (label, old, new), count in sorted(moved.items()) if old != new]

    exposed_limits = {name: ACCEPT_ENCLOSED[name] for name in EXPOSED_LIMITS}
    guards = sorted((same_colour_share(c["per_hex"]), LABELS[c["label"]]) for c in cases
                    if c["label"] != "hop" and rule_v4.branch_distance(c["per_hex"], exposed_limits) <= 1)
    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    lines += ["", "Ca không phải Hợp, không có mảng chìm lộ (ΔE<10 của từng ca): "
                  + ", ".join(f"{share:.0%} {name}" for share, name in guards),
              f"Ca Không hợp gần mốc rõ Hợp nhất vượt mốc "
              f"{min(rule_v4.accept_distance(p, (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED)) for p in bad):.2f} lần",
              "", "Cùng dữ liệu, luật v4:", *rule_v4.table(cases), "", "Cùng dữ liệu, luật v3:",
              *rule_v4.table(cases, rule_v3.zone)]

    totals, picked = cross_validate(cases)
    lines += ["", f"Mốc tự chọn trên toàn bộ dữ liệu: {pick(cases)}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:"]
    for label, name in LABELS.items():
        count = sum(totals[label, z] for z in ZONES)
        lines.append(f"  {name}: " + ", ".join(f"{ZONE_NAMES[z]} {totals[label, z]}/{count}" for z in ZONES))
    lines.append("  Mốc chọn ở các lần chia ((dòng 2a: ΔE<10, ΔE<20, ΔE<30), (dòng 2b: lộ ΔE<20, lộ ΔE<30, ΔE<20, ΔE<10); "
                 "mốc mảng chìm lộ; (phần in, lộ ΔE<30)):")
    lines += [f"    {cuts} ×{count}" for cuts, count in picked.most_common()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("trace",))
    if parser.parse_args().command:
        version = json.loads((rule_v3.TRACE / "manifest.json").read_text(encoding="utf-8"))["version"]
        print(f"{RULE_VERSION} trên {version}")
        cases = rule_v4.measured(rule_v3.trace_cases(), rule_v4.FOLDER / "trace_measures.json")
        print("\n".join(rule_v4.table(cases, zone)))
        return
    print(report(rule_v4.measured(rule_v3.load_cases(), rule_v4.FOLDER / "measures.json")))


if __name__ == "__main__":
    main()
