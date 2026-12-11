"""Luật v3 ba vùng, tìm lại trên ca Hợp, Không hợp và Cân nhắc: đo, tỷ lệ khớp, kiểm chéo theo design, chấm bộ trace.

Chạy từ gốc repo:
    python -m training.backtracking.rule_v3          # số liệu tìm luật và kiểm chéo
    python -m training.backtracking.rule_v3 trace    # chấm luật trên bộ trace (đọc labels.jsonl, chỉ in bảng tổng)
Lần đầu chọn mẫu và tải file design cần dùng vào data/designs; số đo lưu ở data/evaluation/rule_v3/ (không có link)
nên chạy lại không cần tải. Muốn chọn mẫu lại thì xoá thư mục đó. Luật và số liệu: training/rules/luat-v3.md.

Dữ liệu tìm luật: mẫu ca_hop.csv (màu bán chạy, mỗi design một dòng, chia đều loại áo), ca_khong_hop.csv và
ca_can_nhac.csv. Mọi design thuộc bộ trace đều bị loại khỏi phần tìm luật.
"""

import argparse
import collections
import csv
import itertools
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from tools.contrast_analysis import exposed
from tools.image_analysis import load_design
from training.backtracking import rule_v2
from training.datasets import build_case_list, design_store, hex_table

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / "data/evaluation/trace_v0"
RATED = {"khong_hop": ROOT / "data/processed/ca_khong_hop.csv", "can_nhac": ROOT / "data/processed/ca_can_nhac.csv"}
FOLDER = ROOT / "data/evaluation/rule_v3"
DESIGNS = build_case_list.hop.DESIGNS

RULE_VERSION = "luat-v3"
# Rõ Hợp: với mọi mã hex, phần in có ΔE dưới 10 / 20 / 30 so với áo không vượt các mốc này.
ACCEPT = {"s10": 0.05, "s20": 0.2, "s30": 0.4}
# Rõ Không hợp: với mọi mã hex, mảng chìm (ΔE < REJECT_DELTA) lộ ra nền áo chiếm từ mốc này trở lên.
REJECT_DELTA = 12
REJECT_EXPOSED = 0.5

SUBMERGED_AT = {"s10": 10, "s20": 20, "s30": 30}
EXPOSED_AT = {"e10": 10, "e12": 12}
# Các mốc được thử khi kiểm chéo; mỗi lần chia tự chọn lại trong lưới này.
ACCEPT_GRID = {"s10": (0.02, 0.05, 0.1), "s20": (0.1, 0.15, 0.2), "s30": (0.2, 0.3, 0.4)}
REJECT_GRID = {"e10": (0.3, 0.4, 0.5), "e12": (0.3, 0.4, 0.5)}
# Lề an toàn khi chọn mốc: ca Không hợp gần nhất phải vượt mốc rõ Hợp ít nhất chừng này lần;
# ca Hợp cao nhất phải thấp hơn mốc rõ Không hợp ít nhất chừng này lần.
ACCEPT_MARGIN = 2.0
REJECT_MARGIN = 2.0
FOLDS = 5
SEEDS = 20

ZONES = (rule_v2.ACCEPT, rule_v2.ASK, rule_v2.REJECT)
ZONE_NAMES = {rule_v2.ACCEPT: "rõ Hợp", rule_v2.ASK: "gửi GPT", rule_v2.REJECT: "rõ Không hợp"}
LABELS = {"hop": "Hợp (đã bán)", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}


def zone(per_hex, accept=None, reject=("e12", REJECT_EXPOSED)):
    """Vùng của một cặp design × màu; per_hex là số đo theo từng mã hex của màu áo."""
    accept = ACCEPT if accept is None else accept
    key, cut = reject
    if all(m[key] >= cut for m in per_hex):
        return rule_v2.REJECT
    if all(m[name] <= limit for m in per_hex for name, limit in accept.items()):
        return rule_v2.ACCEPT
    return rule_v2.ASK


def accept_distance(per_hex, accept):
    """Ca vượt mốc rõ Hợp bao nhiêu lần (từ 1 trở xuống là lọt vào rõ Hợp), tính theo mã hex xấu nhất."""
    return max(m[name] / limit for m in per_hex for name, limit in accept.items())


def pick_accept(cases):
    """Bộ mốc rõ Hợp nhận nhiều ca Hợp nhất mà mọi ca Không hợp còn cách mốc ít nhất ACCEPT_MARGIN lần."""
    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    good = [c["per_hex"] for c in cases if c["label"] == "hop"]
    best = None
    for values in itertools.product(*ACCEPT_GRID.values()):
        accept = dict(zip(ACCEPT_GRID, values, strict=True))
        margin = min(accept_distance(per_hex, accept) for per_hex in bad)
        if margin < ACCEPT_MARGIN:
            continue
        score = (sum(accept_distance(per_hex, accept) <= 1 for per_hex in good), margin)
        if best is None or score > best[0]:
            best = (score, accept)
    if best is None:
        raise ValueError("Không có bộ mốc rõ Hợp nào đủ lề an toàn")
    return best[1]


def pick_reject(cases):
    """Mốc rõ Không hợp bắt nhiều ca Không hợp nhất mà ca Hợp cao nhất còn thấp hơn mốc REJECT_MARGIN lần."""
    best = None
    for key, cuts in REJECT_GRID.items():
        highest_good = max(min(m[key] for m in c["per_hex"]) for c in cases if c["label"] == "hop")
        for cut in cuts:
            if highest_good * REJECT_MARGIN > cut:
                continue
            caught = sum(all(m[key] >= cut for m in c["per_hex"]) for c in cases if c["label"] == "khong_hop")
            score = (caught, cut, -EXPOSED_AT[key])
            if best is None or score > best[0]:
                best = (score, (key, cut))
    if best is None:
        raise ValueError("Không có mốc rõ Không hợp nào đủ lề an toàn")
    return best[1]


def cross_validate(cases, seeds=SEEDS, folds=FOLDS):
    """Chọn lại mốc trên các design còn lại, chấm trên phần giữ ra. Mỗi design chỉ nằm ở một phía."""
    totals, picked = collections.Counter(), collections.Counter()
    for seed in range(seeds):
        for held in range(folds):
            train = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) != held]
            test = [c for c in cases if rule_v2.fold_of(c["design"], seed, folds) == held]
            accept, reject = pick_accept(train), pick_reject(train)
            picked[tuple(accept.values()), reject] += 1
            for case in test:
                totals[case["label"], zone(case["per_hex"], accept, reject)] += 1
    return totals, picked


def collect():
    """Chọn ca và tải file design còn thiếu. Không in link."""
    held = {json.loads(line)["design_id"] for line in (TRACE / "cases.jsonl").read_text(encoding="utf-8").splitlines()}
    sources = design_store.load_sources()
    known = {url: sha for sha, url in sources.items()}
    DESIGNS.mkdir(parents=True, exist_ok=True)

    def download(row):
        sha = known.get(row["design_front"])
        if sha and (DESIGNS / f"{sha}.png").exists():
            return sha
        return build_case_list.hop.download(rule_v2.Link(row["design_front"]))[1]

    skip = {url for url, sha in known.items() if sha[:16] in held}
    rows = rule_v2.sample_sold(build_case_list.read_cases(), hex_table.hexes, skip)
    with ThreadPoolExecutor(8) as pool:
        digests = list(pool.map(download, rows))
    cases, seen = [], set()
    for row, sha in zip(rows, digests, strict=True):
        if not sha:
            continue
        design_store.record(sha, row["design_front"])
        if sha[:16] not in held and sha not in seen:  # hai link có thể là cùng một file
            seen.add(sha)
            cases.append({"label": "hop", "case_id": row["case_id"], "design": sha,
                          "product_style": row["product_style"], "color_name": row["color_name"],
                          "hexes": hex_table.hexes(row["product_style"], row["color_name"])})

    for label, path in RATED.items():
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                prefix = row["case_id"].split("-")[1]
                if prefix in held:
                    continue
                sha = next(s for s in sources if s.startswith(prefix))
                try:
                    design_store.ensure(DESIGNS / f"{sha}.png")
                except ValueError:
                    print(f"{row['case_id']}: không tải được file design, bỏ qua")
                    continue
                cases.append({"label": label, "case_id": row["case_id"], "design": sha,
                              "product_style": row["product_style"], "color_name": row["color_name"],
                              "hexes": hex_table.hexes(row["product_style"], row["color_name"])})
    return cases


def measure_design(job):
    sha, hexes = job
    rgba = load_design.load_rgba(design_store.ensure(DESIGNS / f"{sha}.png"))
    found = {}
    for value in hexes:
        found[value] = {name: exposed.submerged_share(rgba, value, cut) for name, cut in SUBMERGED_AT.items()}
        found[value] |= {name: exposed.exposed_share(rgba, value, cut) for name, cut in EXPOSED_AT.items()}
    return sha, found


def measured(cases, store):
    """Gắn per_hex cho từng ca; số đo đã có thì đọc lại, chỉ tải và đo phần thiếu."""
    done = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    jobs = collections.defaultdict(set)
    for case in cases:
        jobs[case["design"]].update(h for h in case["hexes"] if h not in done.get(case["design"], {}))
    todo = [(sha, sorted(hexes)) for sha, hexes in jobs.items() if hexes]
    if todo:
        with ProcessPoolExecutor(6) as pool:
            for sha, found in pool.map(measure_design, todo, chunksize=4):
                done.setdefault(sha, {}).update(found)
        store.parent.mkdir(parents=True, exist_ok=True)
        store.write_text(json.dumps(done), encoding="utf-8")
    return [{**case, "per_hex": [done[case["design"]][h] for h in case["hexes"]]} for case in cases]


def load_cases():
    listing = FOLDER / "cases.jsonl"
    if listing.exists():
        return [json.loads(line) for line in listing.read_text(encoding="utf-8").splitlines()]
    cases = collect()
    FOLDER.mkdir(parents=True, exist_ok=True)
    listing.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases), encoding="utf-8")
    return cases


def trace_cases():
    """Cặp của bộ trace kèm đáp án, đo với mã hex chuẩn của loại áo × màu."""
    labels = {row["case_id"]: row["label"]
              for row in map(json.loads, (TRACE / "labels.jsonl").read_text(encoding="utf-8").splitlines())}
    return [{"label": labels[c["case_id"]], "design": Path(c["local_path"]).stem, "product_style": c["product_style"],
             "color_name": c["color_name"], "hexes": hex_table.hexes(c["product_style"], c["color_name"])}
            for c in map(json.loads, (TRACE / "cases.jsonl").read_text(encoding="utf-8").splitlines())]


def table(cases, zone_of=zone):
    lines = ["Nhóm | số cặp | " + " | ".join(ZONE_NAMES[z] for z in ZONES)]
    for label, name in LABELS.items():
        group = [c for c in cases if c["label"] == label]
        found = collections.Counter(zone_of(c["per_hex"]) for c in group)
        lines.append(f"{name} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))
    return lines


def report(cases):
    title = (f"{RULE_VERSION}: rõ Hợp khi ΔE<10 ≤ {ACCEPT['s10']:.0%}, ΔE<20 ≤ {ACCEPT['s20']:.0%}, ΔE<30 ≤ "
             f"{ACCEPT['s30']:.0%}; rõ Không hợp khi mảng chìm ΔE<{REJECT_DELTA} lộ ra áo ≥ {REJECT_EXPOSED:.0%} "
             "(mọi mã hex)")
    lines = [title, "", *table(cases), "", "Ca Hợp theo loại áo:"]
    for style in sorted({c["product_style"] for c in cases}):
        group = [c for c in cases if c["label"] == "hop" and c["product_style"] == style]
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"  {style} | {len(group)} | " + " | ".join(str(found[z]) for z in ZONES))

    bad = [c["per_hex"] for c in cases if c["label"] == "khong_hop"]
    lines += ["", f"Ca Không hợp gần mốc rõ Hợp nhất vượt mốc {min(accept_distance(p, ACCEPT) for p in bad):.2f} lần",
              "", "Cùng dữ liệu, luật v2 (ΔE<20 ≤ 20%; mảng chìm ΔE<10 lộ ≥ 40%):",
              *table(cases, lambda p: zone(p, {"s20": rule_v2.ACCEPT_SUBMERGED}, ("e10", rule_v2.REJECT_EXPOSED)))]

    totals, picked = cross_validate(cases)
    accept, reject = pick_accept(cases), pick_reject(cases)
    lines += ["", f"Mốc tự chọn trên toàn bộ dữ liệu: rõ Hợp {accept}, rõ Không hợp {reject}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:"]
    for label, name in LABELS.items():
        count = sum(totals[label, z] for z in ZONES)
        lines.append(f"  {name}: " + ", ".join(f"{ZONE_NAMES[z]} {totals[label, z]}/{count}" for z in ZONES))
    lines.append("  Mốc chọn ở các lần chia (ΔE<10, ΔE<20, ΔE<30; mốc rõ Không hợp):")
    lines += [f"    {cuts} ×{count}" for cuts, count in picked.most_common()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("trace",))
    if parser.parse_args().command:
        version = json.loads((TRACE / "manifest.json").read_text(encoding="utf-8"))["version"]
        print(f"{RULE_VERSION} trên {version}")
        print("\n".join(table(measured(trace_cases(), FOLDER / "trace_measures.json"))))
        return
    print(report(measured(load_cases(), FOLDER / "measures.json")))


if __name__ == "__main__":
    main()
