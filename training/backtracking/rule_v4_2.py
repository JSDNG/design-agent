"""Luật v4.2 (bản đã duyệt 11/12/2026, sau khi chấm lại nhãn theo định nghĩa mới). Luật và số liệu:
training/rules/luat-v4-2.md (Fable quyết luật, mốc và cách dò).

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4_2                # bảng tìm luật, mốc tự chọn, kiểm chéo
    python -m training.backtracking.rule_v4_2 measure-trace  # đo số đo còn thiếu của bộ trace (không đọc nhãn)
    python -m training.backtracking.rule_v4_2 trace          # chấm luật trên bộ trace (đọc nhãn, chỉ in bảng tổng)

So với v4.1:
- Dòng 1c (mới): mảng gần cùng độ sáng lộ ra áo (le15) từ mốc trở lên → rõ Không hợp.
- Dòng 2a thêm mốc le15; dòng 2b dùng mảng chìm "chạm áo" (q20, q30: từ 15% đường biên giáp nền áo) thay mảng lộ,
  thêm mốc phần in ΔE < 30, phần in gần cùng độ sáng (l10) và le15.
- Mỗi dòng rõ Hợp dò chung một lưới gồm mọi mốc của dòng; lề an toàn tính trên cả bộ mốc; không dòng nào được nhận
  ca Cân nhắc. 2a dò trước; điểm của 2b là số ca Hợp vào rõ Hợp qua 2a hoặc 2b.

Dữ liệu tìm luật: danh sách ca của v3 đổi sang hex chuẩn (rule_v4_2_options.history_cases) cộng hai ca chuyển từ bộ
test (MOVED, đọc từ trace-v0.2 đã khoá); nhãn chấm lại theo định nghĩa mới (relabel_tone) thay nhãn cũ. Số đo ΔE, độ
sáng và mảng chạm áo lưu ở data/evaluation/rule_v4_2/; chỉ đo phần thiếu.
Luật chỉ dùng số đo, không có ngoại lệ theo màu, kiểu áo hay hãng: thêm màu / hãng thì thêm ca có nhãn và chạy lại.
"""

import argparse
import collections
import itertools
import json
from pathlib import Path

import numpy as np

from training.backtracking import rule_v2, rule_v3, rule_v4, rule_v4_1
from training.backtracking import rule_v4_2_options as options
from training.datasets import hex_table

ROOT = Path(__file__).resolve().parents[2]
RULE_VERSION = "luat-v4.2"
TRACE_V02 = ROOT / "data/evaluation/trace_v0"
TOUCHING_STORE = ROOT / "data/evaluation/rule_v4_2/touching.json"
# Ca chuyển từ bộ test sang dữ liệu tìm luật (luat-v4-2.md mục 6): ca lọt 024 và ca cùng design.
MOVED = ("trace-v0-024", "trace-v0-050")

# Số đo. s* = phần in ΔE < N; e* = mảng ΔE < N lộ ra áo (từ nửa đường biên); q* = mảng ΔE < N chạm áo (từ
# TOUCHING_BORDER đường biên); l10 = phần in |ΔL*| < 10; le15 = mảng |ΔL*| < 15 lộ ra áo.
TOUCHING_AT = {"q20": 20, "q30": 30}
TOUCHING_BORDER = 0.15

# Mốc đã chốt (luat-v4-2.md, mục "Mốc").
REJECT_EXPOSED = rule_v4_1.REJECT_EXPOSED
REJECT_SMALL = rule_v4_1.REJECT_SMALL
LIGHTNESS_KEY = "le15"
REJECT_LIGHTNESS = 0.5
ACCEPT_SUBMERGED = {"s10": 0.05, "s20": 0.2, "s30": 0.25, "le15": 0.02}
ACCEPT_ENCLOSED = {"q20": 0.02, "q30": 0.1, "s10": 0.15, "s20": 0.5, "s30": 0.6, "le15": 0.1, "l10": 0.2}
REASON_LIGHTNESS = "tuong_phan_thap_vung_lon"

# Lưới dò, mỗi mốc xếp từ chặt đến lỏng; None = không giới hạn. Thứ tự khoá quyết thứ tự duyệt (hoà thì giữ bộ đứng
# trước), không đổi.
_LIGHTNESS_LIMITS = (0.01, 0.02, 0.03, 0.04, 0.05, 0.1, 0.2)
SUBMERGED_GRID = {"s10": (0.02, 0.05), "s20": (0.1, 0.15, 0.2), "s30": (0.2, 0.25, 0.3, 0.4), "le15": _LIGHTNESS_LIMITS}
ENCLOSED_GRID = {"q20": (0.01, 0.02, 0.05), "q30": (0.02, 0.05, 0.1), "s10": (0.05, 0.1, 0.15),
                 "s20": (0.3, 0.4, 0.5), "s30": (0.3, 0.4, 0.5, 0.6, 0.8, None), "le15": _LIGHTNESS_LIMITS,
                 "l10": (0.1, 0.15, 0.2, 0.25, 0.3, None)}
REJECT_LIGHTNESS_GRID = (0.5, 0.6, 0.7, 0.8, 0.9)
ACCEPT_MARGIN = rule_v3.ACCEPT_MARGIN
REJECT_MARGIN = rule_v3.REJECT_MARGIN
FOLDS, SEEDS = rule_v3.FOLDS, rule_v3.SEEDS
ZONES, ZONE_NAMES, LABELS = rule_v3.ZONES, rule_v3.ZONE_NAMES, rule_v3.LABELS

branch_distance = rule_v4.branch_distance


def reject_reason(per_hex, exposed_cut=REJECT_EXPOSED, small=None, lightness_cut=REJECT_LIGHTNESS):
    """Mã lý do nếu ca vào rõ Không hợp (dòng 1a, 1b, rồi 1c), không thì None. lightness_cut None = không có dòng 1c."""
    found = rule_v4.reject_reason(per_hex, exposed_cut, REJECT_SMALL if small is None else small)
    if found:
        return found
    if lightness_cut is not None and all(m[LIGHTNESS_KEY] >= lightness_cut for m in per_hex):
        return REASON_LIGHTNESS
    return None


def zone(per_hex, accept=None, exposed_cut=REJECT_EXPOSED, small=None, lightness_cut=REJECT_LIGHTNESS):
    """Vùng của một cặp design × màu; một dòng phải đúng với mọi mã hex."""
    if reject_reason(per_hex, exposed_cut, small, lightness_cut):
        return rule_v2.REJECT
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED) if accept is None else accept
    return rule_v2.ACCEPT if rule_v4.accept_distance(per_hex, branches) <= 1 else rule_v2.ASK


def _limits(grid):
    """(tên số đo, mảng bộ mốc [số bộ × số đo]) theo thứ tự itertools.product; None thành vô hạn."""
    combos = [[np.inf if v is None else v for v in values] for values in itertools.product(*grid.values())]
    return list(grid), np.array(combos, dtype=float)


def _distances(cases, names, limits):
    """[số bộ × số ca]: ca vượt từng bộ mốc bao nhiêu lần (như rule_v4.branch_distance), theo mã hex xấu nhất."""
    if not cases:
        return np.zeros((len(limits), 0))
    worst = np.array([[max(m[name] for m in c["per_hex"]) for name in names] for c in cases], dtype=float)
    return (worst[None, :, :] / limits[:, None, :]).max(axis=2)


def pick_branch(cases, grid, prior=None):
    """Một dòng rõ Hợp dò chung trên lưới: bỏ bộ có ca Không hợp vượt dưới ACCEPT_MARGIN lần (tính trên cả bộ) hoặc
    nhận ca Cân nhắc; trong các bộ còn lại lấy bộ nhận nhiều ca Hợp nhất, tính cả ca đã nhận ở prior (mảng bool theo
    thứ tự ca Hợp trong cases); hoà thì giữ bộ đứng trước. Trả (bộ mốc, mảng ca Hợp được nhận) hoặc (None, None).
    """
    names, limits = _limits(grid)
    groups = collections.defaultdict(list)
    for case in cases:
        groups[case["label"]].append(case)
    usable = np.ones(len(limits), dtype=bool)
    if groups["khong_hop"]:
        usable &= _distances(groups["khong_hop"], names, limits).min(axis=1) >= ACCEPT_MARGIN
    usable &= ~(_distances(groups["can_nhac"], names, limits) <= 1).any(axis=1)
    if not usable.any():
        return None, None
    accepted = _distances(groups["hop"], names, limits) <= 1
    if prior is not None:
        accepted |= np.asarray(prior, dtype=bool)[None, :]
    score = np.where(usable, accepted.sum(axis=1), -1)
    best = int(np.argmax(score))
    return {name: float(limit) for name, limit in zip(names, limits[best], strict=True) if np.isfinite(limit)}, \
        accepted[best]


def pick_lightness_reject(cases):
    """Mốc dòng 1c như rule_v3.pick_reject: bỏ mốc thấp hơn REJECT_MARGIN lần ca Hợp cao nhất; lấy mốc bắt nhiều ca
    Không hợp nhất, hoà thì mốc cao hơn. Không mốc nào qua thì None (không có dòng 1c)."""
    highest_good = max((min(m[LIGHTNESS_KEY] for m in c["per_hex"]) for c in cases if c["label"] == "hop"),
                       default=0.0)
    best = None
    for cut in REJECT_LIGHTNESS_GRID:
        if highest_good * REJECT_MARGIN > cut:
            continue
        caught = sum(all(m[LIGHTNESS_KEY] >= cut for m in c["per_hex"]) for c in cases if c["label"] == "khong_hop")
        if best is None or (caught, cut) > best[0]:
            best = ((caught, cut), cut)
    return None if best is None else best[1]


def pick(cases):
    """(các nhánh rõ Hợp, mốc dòng 1a, mốc dòng 1b, mốc dòng 1c) tự chọn trên các ca đã có nhãn."""
    submerged, accepted = pick_branch(cases, SUBMERGED_GRID)
    if submerged is None:
        raise ValueError("Không có bộ mốc dòng 2a nào đủ lề an toàn")
    enclosed, _ = pick_branch(cases, ENCLOSED_GRID, accepted)
    branches = (submerged,) if enclosed is None else (submerged, enclosed)
    return branches, rule_v3.pick_reject(cases), rule_v4.pick_small(cases), pick_lightness_reject(cases)


def cross_validate(cases, seeds=SEEDS, folds=FOLDS):
    """Chọn lại mốc trên các design còn lại, chấm trên phần giữ ra. Mỗi design chỉ nằm ở một phía."""
    totals, picked = collections.Counter(), collections.Counter()
    for seed in range(seeds):
        for held in range(folds):
            train = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) != held]
            test = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) == held]
            accept, exposed_cut, small, lightness_cut = pick(train)
            picked[tuple(tuple(branch.items()) for branch in accept), exposed_cut, tuple(small.values()),
                   lightness_cut] += 1
            for case in test:
                totals[case["label"], zone(case["per_hex"], accept, exposed_cut, small, lightness_cut)] += 1
    return totals, picked


def _measure_touching(job):
    from tools.contrast_analysis import exposed
    from tools.image_analysis import load_design
    from training.datasets import design_store

    sha, hexes = job
    try:
        rgba = load_design.load_rgba(design_store.ensure(rule_v4.DESIGNS / f"{sha}.png"))
    except ValueError:
        return sha, None
    return sha, {value: {name: exposed.exposed_share(rgba, value, delta, open_border=TOUCHING_BORDER)
                         for name, delta in TOUCHING_AT.items()} for value in hexes}


def measure_touching(cases, store=TOUCHING_STORE):
    """{(design, hex): q20, q30} trên hex chuẩn; chỉ đo phần thiếu."""
    from concurrent.futures import ProcessPoolExecutor

    done = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    jobs = collections.defaultdict(set)
    for case in cases:
        if case["hex"] not in done.get(case["design"], {}):
            jobs[case["design"]].add(case["hex"])
    todo = [(sha, sorted(hexes)) for sha, hexes in jobs.items()]
    if todo:
        with ProcessPoolExecutor(6) as pool:
            for sha, found in pool.map(_measure_touching, todo, chunksize=4):
                if found is not None:
                    done.setdefault(sha, {}).update(found)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps(done, sort_keys=True), encoding="utf-8")
    return {(sha, value): m for sha, by_hex in done.items() for value, m in by_hex.items()}


def _with_measures(cases):
    """Gắn per_hex (một hex chuẩn) gồm số đo ΔE, độ sáng và mảng chạm áo; bỏ ca không tải được design."""
    delta = rule_v4.measured([{**c, "hexes": [c["hex"]]} for c in cases], options.STORE)
    light = options.measure_lightness(cases)
    touching = measure_touching(cases)
    return [{**c, "per_hex": [c["per_hex"][0] | light[c["design"], c["hex"]] | touching[c["design"], c["hex"]]]}
            for c in delta if (c["design"], c["hex"]) in light and (c["design"], c["hex"]) in touching]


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
    """Dữ liệu tìm luật; nhãn đã chấm lại thay nhãn cũ: relabel_tone (11/12), người chấm lại theo p7 (relabel_p7), rồi
    92 ca Comfort Colors chấm lại theo định nghĩa 11–12/12 (relabel_c1717, 16/12)."""
    from training.backtracking import relabel_c1717, relabel_p7, relabel_tone

    cases = _with_measures(options.history_cases() + moved_cases())
    if not apply_overrides:
        return cases
    cases = relabel_p7.apply(relabel_tone.apply(cases, relabel_tone.load_overrides()), relabel_p7.load_overrides())
    return relabel_c1717.apply(cases, relabel_c1717.load_overrides())


def trace_cases():
    return _with_measures([c for c in options.trace_cases() if c["case_id"] not in MOVED])


def unlabelled_trace_cases():
    """Ca của bộ trace (không đọc labels.jsonl), đủ để đo."""
    return [{"case_id": c["case_id"], "design": Path(c["local_path"]).stem, "hex": c["color_hex"]}
            for c in map(json.loads, (options.TRACE / "cases.jsonl").read_text(encoding="utf-8").splitlines())
            if c["case_id"] not in MOVED]


def _zone_counts(cases, zone_of):
    return collections.Counter((c["label"], zone_of(c["per_hex"])) for c in cases)


def report(cases):
    lines = [f"{RULE_VERSION}: {len(cases)} ca", "", *rule_v4.table(cases, zone), "", "Ca Hợp theo loại áo:"]
    for style in sorted({c["product_style"] for c in cases}):
        group = [c for c in cases if c["label"] == "hop" and c["product_style"] == style]
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"  {style} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))
    reasons = collections.Counter(reject_reason(c["per_hex"]) for c in cases if c["label"] == "khong_hop")
    lines.append("Ca Không hợp vào rõ Không hợp theo mã lý do: "
                 + ", ".join(f"{code} {count}" for code, count in reasons.items() if code))

    counts = _zone_counts(cases, zone)
    decided = sum(n for (_, z), n in counts.items() if z != rule_v2.ASK)
    wrong = (counts["hop", rule_v2.REJECT] + counts["can_nhac", rule_v2.ACCEPT] + counts["can_nhac", rule_v2.REJECT]
             + counts["khong_hop", rule_v2.ACCEPT])
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED)
    bad = [c for c in cases if c["label"] == "khong_hop" and not reject_reason(c["per_hex"])]
    nearest = sorted((rule_v4.accept_distance(c["per_hex"], branches), c["case_id"]) for c in bad)[:4]
    lines += ["", f"Code tự quyết {decided}/{len(cases)}, sai {wrong}",
              "Ca Không hợp gần mốc rõ Hợp nhất: " + ", ".join(f"{case_id} {d:.2f} lần" for d, case_id in nearest),
              "", "Cùng dữ liệu, luật v4.1:", *rule_v4.table(cases, rule_v4_1.zone)]

    totals, picked = cross_validate(cases)
    lines += ["", f"Mốc tự chọn trên toàn bộ dữ liệu: {pick(cases)}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:"]
    for label, name in LABELS.items():
        count = sum(totals[label, z] for z in ZONES)
        lines.append(f"  {name}: " + ", ".join(f"{ZONE_NAMES[z]} {totals[label, z]}/{count}" for z in ZONES))
    lines.append("  Mốc chọn ở các lần chia ((2a), (2b)), 1a, 1b, 1c:")
    lines += [f"    {cuts} ×{count}" for cuts, count in picked.most_common(8)]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("trace", "measure-trace"))
    command = parser.parse_args().command
    if command == "measure-trace":
        cases = unlabelled_trace_cases()
        measured = _with_measures([c | {"label": None} for c in cases])
        print(f"Đã có số đo ΔE, độ sáng, mảng chạm áo cho {len(measured)}/{len(cases)} ca của bộ trace")
        return
    if command == "trace":
        cases = trace_cases()
        print(f"{RULE_VERSION} trên bộ trace ({len(cases)} ca, đã bỏ {', '.join(MOVED)})")
        print("\n".join(rule_v4.table(cases, zone)))
        print(f"Code tự quyết {sum(zone(c['per_hex']) != rule_v2.ASK for c in cases)}/{len(cases)}")
        print("Luật v4.1:\n" + "\n".join(rule_v4.table(cases, rule_v4_1.zone)))
        return
    print(report(load_cases()))


if __name__ == "__main__":
    main()
