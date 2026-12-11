"""Luật v4 ba vùng: giữ hai điều kiện của v3, thêm một nhánh rõ Hợp và một nhánh rõ Không hợp để code tự quyết nhiều hơn.

Chạy từ gốc repo:
    python -m training.backtracking.rule_v4          # số liệu tìm luật, so với v3 và kiểm chéo
    python -m training.backtracking.rule_v4 trace    # chấm luật trên bộ trace (đọc labels.jsonl, chỉ in bảng tổng)
Dùng đúng danh sách ca của v3 (data/evaluation/rule_v3/cases.jsonl: mẫu ca_hop.csv, ca_khong_hop.csv, ca_can_nhac.csv,
đã loại mọi design thuộc bộ trace). Số đo lưu ở data/evaluation/rule_v4/ (không có link) nên chạy lại không cần tải.
Luật và số liệu: training/rules/luat-v4.md.
"""

import argparse
import collections
import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.contrast_analysis import exposed, metrics
from tools.image_analysis import load_design
from training.backtracking import rule_v2, rule_v3
from training.datasets import design_store

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/rule_v4"
DESIGNS = rule_v3.DESIGNS

RULE_VERSION = "luat-v4"
# Rõ Hợp, nhánh 1 (như v3): với mọi mã hex, phần in có ΔE dưới 10 / 20 / 30 so với áo không vượt các mốc này.
ACCEPT_SUBMERGED = rule_v3.ACCEPT
# Rõ Hợp, nhánh 2 (mới): với mọi mã hex, gần như không có mảng chìm nào lộ ra nền áo (mảng ΔE < 20 và ΔE < 30)
# và phần in có ΔE < 20 không vượt mốc s20. Phần gần màu áo khi đó đều được màu khác bao quanh.
ACCEPT_ENCLOSED = {"e20": 0.01, "e30": 0.05, "s20": 0.4}
# Rõ Không hợp, nhánh 1 (như v3): với mọi mã hex, mảng chìm ΔE < 12 lộ ra nền áo chiếm từ mốc này trở lên.
REJECT_EXPOSED = ("e12", rule_v3.REJECT_EXPOSED)
# Rõ Không hợp, nhánh 2 (mới): design nhỏ (phần in không quá mốc printed của khung file) và với mọi mã hex,
# mảng chìm ΔE < 30 lộ ra nền áo chiếm từ mốc e30 trở lên.
REJECT_SMALL = {"printed": 0.03, "e30": 0.9}
REASONS = {"exposed": "chim_net_chinh", "small": "mau_gan_trung_mau_ao"}

SUBMERGED_AT = {"s10": 10, "s20": 20, "s30": 30}
# e10 chỉ để nhánh của v3 tự chọn lại mốc trong lưới của v3 khi kiểm chéo.
EXPOSED_AT = {"e10": 10, "e12": 12, "e20": 20, "e30": 30}
# Lưới mốc được thử khi kiểm chéo; mỗi lần chia tự chọn lại trong lưới này (nhánh của v3 dùng lưới của v3).
ENCLOSED_GRID = {"e20": (0.01, 0.02, 0.05), "e30": (0.02, 0.05, 0.1), "s20": (0.3, 0.4, 0.5)}
SMALL_GRID = {"printed": (0.02, 0.03, 0.05), "e30": (0.8, 0.9)}
# Lề an toàn khi chọn mốc, như v3: ca Không hợp gần nhất phải vượt mốc rõ Hợp ít nhất chừng này lần;
# ca Hợp cao nhất phải thấp hơn mốc rõ Không hợp ít nhất chừng này lần.
ACCEPT_MARGIN = rule_v3.ACCEPT_MARGIN
REJECT_MARGIN = rule_v3.REJECT_MARGIN
FOLDS = rule_v3.FOLDS
SEEDS = rule_v3.SEEDS

ZONES = rule_v3.ZONES
ZONE_NAMES = rule_v3.ZONE_NAMES
LABELS = rule_v3.LABELS


def branch_distance(per_hex, branch):
    """Ca vượt một nhánh rõ Hợp bao nhiêu lần (từ 1 trở xuống là lọt vào nhánh), tính theo mã hex xấu nhất."""
    return max(m[name] / limit for m in per_hex for name, limit in branch.items())


def accept_distance(per_hex, branches):
    """Ca vượt mốc rõ Hợp bao nhiêu lần, tính theo nhánh gần nhất. Một nhánh phải đúng với mọi mã hex."""
    return min(branch_distance(per_hex, branch) for branch in branches)


def is_small_and_faint(per_hex, small):
    return all(m["printed"] <= small["printed"] and m["e30"] >= small["e30"] for m in per_hex)


def reject_reason(per_hex, exposed_cut=REJECT_EXPOSED, small=None):
    """Mã lý do nếu ca vào rõ Không hợp, không thì None."""
    key, cut = exposed_cut
    if all(m[key] >= cut for m in per_hex):
        return REASONS["exposed"]
    if is_small_and_faint(per_hex, REJECT_SMALL if small is None else small):
        return REASONS["small"]
    return None


def zone(per_hex, accept=None, exposed_cut=REJECT_EXPOSED, small=None):
    """Vùng của một cặp design × màu; per_hex là số đo theo từng mã hex của màu áo."""
    if reject_reason(per_hex, exposed_cut, small):
        return rule_v2.REJECT
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED) if accept is None else accept
    return rule_v2.ACCEPT if accept_distance(per_hex, branches) <= 1 else rule_v2.ASK


def pick_enclosed(cases):
    """Mốc nhánh 2 của rõ Hợp: nhận nhiều ca Hợp nhất, mọi ca Không hợp còn cách ACCEPT_MARGIN lần, không nhận ca Cân nhắc.

    Trong lưới xét từ mốc chặt đến lỏng; hoà thì giữ bộ mốc chặt hơn.
    """
    groups = collections.defaultdict(list)
    for case in cases:
        groups[case["label"]].append(case["per_hex"])
    best = None
    for values in itertools.product(*ENCLOSED_GRID.values()):
        branch = dict(zip(ENCLOSED_GRID, values, strict=True))
        margin = min(branch_distance(per_hex, branch) for per_hex in groups["khong_hop"])
        if margin < ACCEPT_MARGIN or any(branch_distance(per_hex, branch) <= 1 for per_hex in groups["can_nhac"]):
            continue
        score = (sum(branch_distance(per_hex, branch) <= 1 for per_hex in groups["hop"]), margin)
        if best is None or score > best[0]:
            best = (score, branch)
    if best is None:
        raise ValueError("Không có bộ mốc nhánh 2 của rõ Hợp nào đủ lề an toàn")
    return best[1]


def pick_small(cases):
    """Mốc nhánh 2 của rõ Không hợp: bắt nhiều ca Không hợp nhất mà ca Hợp nhỏ cao nhất còn thấp hơn mốc REJECT_MARGIN lần.

    Hoà thì lấy mốc e30 cao hơn, rồi mốc kích thước nhỏ hơn.
    """
    best = None
    for size, cut in itertools.product(*SMALL_GRID.values()):
        small = {"printed": size, "e30": cut}
        highest_good = max((min(m["e30"] for m in c["per_hex"]) for c in cases
                            if c["label"] == "hop" and all(m["printed"] <= size for m in c["per_hex"])), default=0.0)
        if highest_good * REJECT_MARGIN > cut:
            continue
        caught = sum(is_small_and_faint(c["per_hex"], small) for c in cases if c["label"] == "khong_hop")
        score = (caught, cut, -size)
        if best is None or score > best[0]:
            best = (score, small)
    if best is None:
        raise ValueError("Không có mốc nhánh 2 của rõ Không hợp nào đủ lề an toàn")
    return best[1]


def pick(cases):
    """(các nhánh rõ Hợp, mốc mảng chìm lộ của rõ Không hợp, mốc design nhỏ) tự chọn trên các ca đã có nhãn."""
    return (rule_v3.pick_accept(cases), pick_enclosed(cases)), rule_v3.pick_reject(cases), pick_small(cases)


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


def measure_design(job):
    sha, hexes = job
    rgba = load_design.load_rgba(design_store.ensure(DESIGNS / f"{sha}.png"))
    printed = metrics.describe(rgba)["printed_canvas_ratio"]
    found = {}
    for value in hexes:
        found[value] = {name: exposed.submerged_share(rgba, value, cut) for name, cut in SUBMERGED_AT.items()}
        found[value] |= {name: exposed.exposed_share(rgba, value, cut) for name, cut in EXPOSED_AT.items()}
        found[value]["printed"] = printed
    return sha, found


def measured(cases, store):
    """Gắn per_hex cho từng ca; số đo đã có thì đọc lại, chỉ tải và đo phần thiếu. Ca không tải được file thì bỏ."""
    done = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    jobs = collections.defaultdict(set)
    for case in cases:
        jobs[case["design"]].update(h for h in case["hexes"] if h not in done.get(case["design"], {}))
    todo = [(sha, sorted(hexes)) for sha, hexes in jobs.items() if hexes]
    if todo:
        with ProcessPoolExecutor(6) as pool:
            for job, found in zip(todo, pool.map(_measure_or_skip, todo, chunksize=4), strict=True):
                if found is None:
                    print(f"{job[0][:16]}: không tải được file design, bỏ qua")
                else:
                    done.setdefault(job[0], {}).update(found)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps(done), encoding="utf-8")
    return [{**case, "per_hex": [done[case["design"]][h] for h in case["hexes"]]} for case in cases
            if all(h in done.get(case["design"], {}) for h in case["hexes"])]


def _measure_or_skip(job):
    try:
        return measure_design(job)[1]
    except ValueError:
        return None


def table(cases, zone_of=zone):
    lines = ["Nhóm | số cặp | " + " | ".join(ZONE_NAMES[z] for z in ZONES)]
    for label, name in LABELS.items():
        group = [c for c in cases if c["label"] == label]
        found = collections.Counter(zone_of(c["per_hex"]) for c in group)
        lines.append(f"{name} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))
    return lines


def describe_rule():
    first, second = ACCEPT_SUBMERGED, ACCEPT_ENCLOSED
    return (f"{RULE_VERSION} (mọi mã hex). Rõ Hợp: ΔE<10 ≤ {first['s10']:.0%}, ΔE<20 ≤ {first['s20']:.0%}, "
            f"ΔE<30 ≤ {first['s30']:.0%}; hoặc mảng chìm lộ ΔE<20 ≤ {second['e20']:.0%}, ΔE<30 ≤ {second['e30']:.0%} "
            f"và ΔE<20 ≤ {second['s20']:.0%}. Rõ Không hợp: mảng chìm ΔE<12 lộ ≥ {REJECT_EXPOSED[1]:.0%}; hoặc phần in "
            f"≤ {REJECT_SMALL['printed']:.0%} khung và mảng chìm ΔE<30 lộ ≥ {REJECT_SMALL['e30']:.0%}")


def report(cases):
    lines = [describe_rule(), "", *table(cases), "", "Ca Hợp theo loại áo:"]
    for style in sorted({c["product_style"] for c in cases}):
        group = [c for c in cases if c["label"] == "hop" and c["product_style"] == style]
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"  {style} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))

    moved = collections.Counter((c["label"], rule_v3.zone(c["per_hex"]), zone(c["per_hex"])) for c in cases)
    lines += ["", "Ca đổi vùng so với v3 (nhóm: vùng v3 → vùng v4):"]
    lines += [f"  {LABELS[label]}: {ZONE_NAMES[old]} → {ZONE_NAMES[new]}: {count}"
              for (label, old, new), count in sorted(moved.items()) if old != new]
    reasons = collections.Counter(reject_reason(c["per_hex"]) for c in cases if c["label"] == "khong_hop")
    lines.append("  Ca Không hợp vào rõ Không hợp theo mã lý do: "
                 + ", ".join(f"{code} {count}" for code, count in reasons.items() if code))

    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    branches = (ACCEPT_SUBMERGED, ACCEPT_ENCLOSED)
    lines += ["", f"Ca Không hợp gần mốc rõ Hợp nhất vượt mốc {min(accept_distance(p, branches) for p in bad):.2f} lần "
                  f"(riêng nhánh 2: {min(branch_distance(p, ACCEPT_ENCLOSED) for p in bad):.2f} lần)",
              "", "Cùng dữ liệu, luật v3:", *table(cases, rule_v3.zone)]

    totals, picked = cross_validate(cases)
    lines += ["", f"Mốc tự chọn trên toàn bộ dữ liệu: {pick(cases)}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:"]
    for label, name in LABELS.items():
        count = sum(totals[label, z] for z in ZONES)
        lines.append(f"  {name}: " + ", ".join(f"{ZONE_NAMES[z]} {totals[label, z]}/{count}" for z in ZONES))
    lines.append("  Mốc chọn ở các lần chia ((nhánh 1: ΔE<10, ΔE<20, ΔE<30), (nhánh 2: lộ ΔE<20, lộ ΔE<30, ΔE<20); "
                 "mốc mảng chìm lộ; (phần in, lộ ΔE<30)):")
    lines += [f"    {cuts} ×{count}" for cuts, count in picked.most_common()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("trace",))
    if parser.parse_args().command:
        version = json.loads((rule_v3.TRACE / "manifest.json").read_text(encoding="utf-8"))["version"]
        print(f"{RULE_VERSION} trên {version}")
        print("\n".join(table(measured(rule_v3.trace_cases(), FOLDER / "trace_measures.json"))))
        return
    print(report(measured(rule_v3.load_cases(), FOLDER / "measures.json")))


if __name__ == "__main__":
    main()
