"""Luật v4.2: như v4.1 trên hex chuẩn; dòng 2b thêm mốc phần in ΔE < 30, hai dòng rõ Hợp thêm mốc mảng gần cùng độ
sáng lộ ra áo (le15: |ΔL*| < 15). Luật và số liệu: training/rules/luat-v4-2.md (Fable quyết mốc).

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4_2          # bảng tìm luật, mốc tự chọn, kiểm chéo
    python -m training.backtracking.rule_v4_2 trace    # chấm luật trên bộ trace đang dùng (chỉ in bảng tổng)

Dữ liệu tìm luật: danh sách ca của v3 đổi sang hex chuẩn (rule_v4_2_options.history_cases) cộng hai ca chuyển từ bộ
test (MOVED, đọc từ trace-v0.2 đã khoá); nhãn chấm lại theo định nghĩa mới (relabel_tone) thay nhãn cũ. Số đo ΔE và độ sáng lưu ở data/evaluation/rule_v4_2/; chỉ đo phần thiếu.
Luật chỉ dùng số đo, không có ngoại lệ theo màu, kiểu áo hay hãng: thêm màu / hãng thì thêm ca có nhãn và chạy lại.
"""

import argparse
import collections
import itertools
import json
from pathlib import Path

from training.backtracking import rule_v2, rule_v3, rule_v4, rule_v4_1
from training.backtracking import rule_v4_2_options as options
from training.datasets import hex_table

ROOT = Path(__file__).resolve().parents[2]
RULE_VERSION = "luat-v4.2"
TRACE_V02 = ROOT / "data/evaluation/trace_v0"
# Ca chuyển từ bộ test sang dữ liệu tìm luật (luat-v4-2.md mục 2): ca lọt 024 và ca cùng design.
MOVED = ("trace-v0-024", "trace-v0-050")

# Mốc đã chốt (luat-v4-2.md). s* = phần in ΔE < N; e* = mảng ΔE < N lộ ra áo; le15 = mảng |ΔL*| < 15 lộ ra áo.
ACCEPT_SUBMERGED = {"s10": 0.05, "s20": 0.2, "s30": 0.4, "le15": 0.04}
ACCEPT_ENCLOSED = {"e20": 0.01, "e30": 0.02, "s20": 0.4, "s10": 0.15, "s30": 0.4, "le15": 0.04}
REJECT_EXPOSED = rule_v4_1.REJECT_EXPOSED
REJECT_SMALL = rule_v4_1.REJECT_SMALL

# Lưới dò. 2a bỏ mức ΔE < 10 = 10% (chấm gắt hơn). 2b thêm ΔE < 30; None = không giới hạn.
SUBMERGED_GRID = {"s10": (0.02, 0.05), "s20": (0.1, 0.15, 0.2), "s30": (0.2, 0.3, 0.4)}
ENCLOSED_GRID = {"e20": (0.01, 0.02, 0.05), "e30": (0.02, 0.05, 0.1), "s20": (0.3, 0.4, 0.5),
                 "s30": (0.3, 0.4, 0.5, 0.6, 0.8, None)}
LIGHTNESS_GRID = (0.01, 0.02, 0.03, 0.04, 0.05, 0.1, 0.2)
ACCEPT_MARGIN = rule_v3.ACCEPT_MARGIN
FOLDS, SEEDS = rule_v3.FOLDS, rule_v3.SEEDS
ZONES, ZONE_NAMES, LABELS = rule_v3.ZONES, rule_v3.ZONE_NAMES, rule_v3.LABELS


def zone(per_hex, accept=None, exposed_cut=REJECT_EXPOSED, small=None):
    """Vùng của một cặp design × màu."""
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED) if accept is None else accept
    return rule_v4.zone(per_hex, branches, exposed_cut, REJECT_SMALL if small is None else small)


def enclosed_branch(values):
    """Bộ mốc 2b từ một điểm lưới; mốc None (không giới hạn) bỏ khỏi bộ."""
    return {name: limit for name, limit in values.items() if limit is not None}


def _accepted(cases, branches):
    return sum(rule_v4.accept_distance(c["per_hex"], branches) <= 1 for c in cases if c["label"] == "hop")


def pick_submerged(cases):
    """Dòng 2a (ΔE) như rule_v3.pick_accept, trên SUBMERGED_GRID."""
    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    good = [c["per_hex"] for c in cases if c["label"] == "hop"]
    best = None
    for values in itertools.product(*SUBMERGED_GRID.values()):
        branch = dict(zip(SUBMERGED_GRID, values, strict=True))
        margin = min(rule_v4.branch_distance(per_hex, branch) for per_hex in bad)
        if margin < ACCEPT_MARGIN:
            continue
        score = (sum(rule_v4.branch_distance(per_hex, branch) <= 1 for per_hex in good), margin)
        if best is None or score > best[0]:
            best = (score, branch)
    if best is None:
        raise ValueError("Không có bộ mốc dòng 2a nào đủ lề an toàn")
    return best[1]


def pick_enclosed(cases, submerged):
    """Dòng 2b (ΔE) như rule_v4.pick_enclosed, lưới thêm ΔE < 30. Điểm = số ca Hợp vào rõ Hợp qua 2a hoặc 2b.
    Duyệt từ chặt đến lỏng; hoà thì giữ bộ chặt hơn."""
    groups = collections.defaultdict(list)
    for case in cases:
        groups[case["label"]].append(case)
    best = None
    for values in itertools.product(*ENCLOSED_GRID.values()):
        branch = enclosed_branch(dict(zip(ENCLOSED_GRID, values, strict=True)))
        margin = min(rule_v4.branch_distance(c["per_hex"], branch) for c in groups["khong_hop"])
        if margin < ACCEPT_MARGIN or any(rule_v4.branch_distance(c["per_hex"], branch) <= 1
                                         for c in groups["can_nhac"]):
            continue
        score = _accepted(groups["hop"], (submerged, branch))
        if best is None or score > best[0]:
            best = (score, branch)
    if best is None:
        raise ValueError("Không có bộ mốc dòng 2b nào đủ lề an toàn")
    return best[1]


def pick_lightness(cases, branches, exposed_cut, small):
    """Mốc le15 cho cả 2a và 2b. Ca chặn: mọi ca không phải Hợp mà dòng 1a / 1b không loại. Bỏ mốc có ca chặn nằm giữa
    mốc và ACCEPT_MARGIN lần mốc; trong các mốc còn lại lấy mốc nhận nhiều ca Hợp nhất, hoà thì mốc chặt hơn; không mốc
    nào qua thì lấy mốc chặt nhất."""
    guards = [max(m["le15"] for m in c["per_hex"]) for c in cases
              if c["label"] != "hop" and not rule_v4.reject_reason(c["per_hex"], exposed_cut, small)]
    best = None
    for limit in LIGHTNESS_GRID:
        if any(limit < value < limit * ACCEPT_MARGIN for value in guards):
            continue
        score = _accepted(cases, tuple(branch | {"le15": limit} for branch in branches))
        if best is None or score > best[0]:
            best = (score, limit)
    return LIGHTNESS_GRID[0] if best is None else best[1]


def pick(cases):
    """(các nhánh rõ Hợp, mốc mảng chìm lộ của rõ Không hợp, mốc design nhỏ) tự chọn trên các ca đã có nhãn."""
    exposed_cut, small = rule_v3.pick_reject(cases), rule_v4.pick_small(cases)
    submerged = pick_submerged(cases)
    enclosed = pick_enclosed(cases, submerged)
    enclosed |= {"s10": rule_v4_1.pick_same_colour(cases, enclosed)}
    limit = pick_lightness(cases, (submerged, enclosed), exposed_cut, small)
    return (submerged | {"le15": limit}, enclosed | {"le15": limit}), exposed_cut, small


def cross_validate(cases, seeds=SEEDS, folds=FOLDS):
    """Chọn lại mốc trên các design còn lại, chấm trên phần giữ ra. Mỗi design chỉ nằm ở một phía."""
    totals, picked = collections.Counter(), collections.Counter()
    for seed in range(seeds):
        for held in range(folds):
            train = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) != held]
            test = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) == held]
            accept, exposed_cut, small = pick(train)
            picked[tuple(tuple(sorted(branch.items())) for branch in accept), exposed_cut,
                   tuple(small.values())] += 1
            for case in test:
                totals[case["label"], zone(case["per_hex"], accept, exposed_cut, small)] += 1
    return totals, picked


def _with_measures(cases):
    """Gắn per_hex (một hex chuẩn) gồm số đo ΔE và độ sáng; bỏ ca không tải được design."""
    delta = rule_v4.measured([{**c, "hexes": [c["hex"]]} for c in cases], options.STORE)
    light = options.measure_lightness(cases)
    return [{**c, "per_hex": [c["per_hex"][0] | light[c["design"], c["hex"]]]}
            for c in delta if (c["design"], c["hex"]) in light]


def moved_cases():
    labels = {row["case_id"]: row["label"]
              for row in map(json.loads, (TRACE_V02 / "labels.jsonl").read_text(encoding="utf-8").splitlines())}
    found = []
    for case in map(json.loads, (TRACE_V02 / "cases.jsonl").read_text(encoding="utf-8").splitlines()):
        if case["case_id"] in MOVED:
            [value] = hex_table.hexes(case["product_style"], case["color_name"])
            found.append({"case_id": case["case_id"], "label": labels[case["case_id"]],
                          "design": Path(case["local_path"]).stem, "product_style": case["product_style"],
                          "color_name": case["color_name"], "hex": value})
    return found


def load_cases(apply_overrides=True):
    """Dữ liệu tìm luật; nhãn đã chấm lại (relabel_tone, người và Fable cùng chọn) thay nhãn cũ."""
    from training.backtracking import relabel_tone

    cases = _with_measures(options.history_cases() + moved_cases())
    return relabel_tone.apply(cases, relabel_tone.load_overrides()) if apply_overrides else cases


def trace_cases():
    return _with_measures([c for c in options.trace_cases() if c["case_id"] not in MOVED])


def report(cases):
    lines = [f"{RULE_VERSION}: {len(cases)} ca", "", *rule_v4.table(cases, zone), "", "Ca Hợp theo loại áo:"]
    for style in sorted({c["product_style"] for c in cases}):
        group = [c for c in cases if c["label"] == "hop" and c["product_style"] == style]
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"  {style} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))
    decided = sum(zone(c["per_hex"]) != rule_v2.ASK for c in cases)
    lines += ["", f"Code tự quyết {decided}/{len(cases)}", "", "Cùng dữ liệu, luật v4.1:",
              *rule_v4.table(cases, rule_v4_1.zone)]
    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    lines.append(f"Ca Không hợp gần mốc rõ Hợp nhất vượt mốc "
                 f"{min(rule_v4.accept_distance(p, (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED)) for p in bad):.2f} lần")

    totals, picked = cross_validate(cases)
    lines += ["", f"Mốc tự chọn trên toàn bộ dữ liệu: {pick(cases)}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:"]
    for label, name in LABELS.items():
        count = sum(totals[label, z] for z in ZONES)
        lines.append(f"  {name}: " + ", ".join(f"{ZONE_NAMES[z]} {totals[label, z]}/{count}" for z in ZONES))
    lines.append("  Mốc chọn ở các lần chia:")
    lines += [f"    {cuts} ×{count}" for cuts, count in picked.most_common(8)]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("trace",))
    if parser.parse_args().command:
        cases = trace_cases()
        print(f"{RULE_VERSION} trên bộ trace ({len(cases)} ca, đã bỏ {', '.join(MOVED)})")
        print("\n".join(rule_v4.table(cases, zone)))
        print(f"Code tự quyết {sum(zone(c['per_hex']) != rule_v2.ASK for c in cases)}/{len(cases)}")
        print("Luật v4.1:\n" + "\n".join(rule_v4.table(cases, rule_v4_1.zone)))
        return
    print(report(load_cases()))


if __name__ == "__main__":
    main()
