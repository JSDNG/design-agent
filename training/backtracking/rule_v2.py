"""Luật v2 ba vùng (rõ Hợp / rõ Không hợp / gửi GPT): đo, tính tỷ lệ khớp, kiểm chéo theo design.

Chạy từ gốc repo:
    python -m training.backtracking.rule_v2
Lần đầu chọn mẫu và tải file design cần dùng vào data/designs; số đo lưu ở data/evaluation/rule_v2/ (không có link)
nên chạy lại không cần tải. Muốn chọn mẫu lại thì xoá thư mục đó. Luật và số liệu: training/rules/luat-v2.md.

Dữ liệu: ca Hợp là mẫu từ ca_hop.csv (màu bán chạy, mỗi design một dòng, chia đều loại áo); ca Không hợp là
ca_khong_hop.csv; trang chấm lại 2 và 4 chỉ để tham khảo. Mọi design thuộc bộ trace đều bị loại. Không đọc
labels.jsonl, trang 1, hay nhãn cũ ghi trong pairs.jsonl.
"""

import collections
import csv
import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from tools.contrast_analysis import exposed, metrics
from tools.image_analysis import load_design
from training.datasets import build_case_list, design_store, hex_table

ROOT = Path(__file__).resolve().parents[2]
TRACE = ROOT / "data/evaluation/trace_v0/cases.jsonl"
REJECTS = ROOT / "data/processed/ca_khong_hop.csv"
PAGES = [ROOT / f"data/evaluation/relabel/page-{number}" for number in (2, 4)]
FOLDER = ROOT / "data/evaluation/rule_v2"
DESIGNS = build_case_list.hop.DESIGNS

RULE_VERSION = "luat-v2"
# Rõ Hợp: với mọi mã hex của màu áo, phần in có ΔE < 20 so với áo không quá mốc này.
ACCEPT_SUBMERGED = 0.2
# Rõ Không hợp: với mọi mã hex, mảng chìm (ΔE < 10) lộ ra nền áo chiếm từ mốc này trở lên.
REJECT_DELTA = 10
REJECT_EXPOSED = 0.4

SOLD_TARGET = 330
FOLDS = 5
SEEDS = 20
# Cách suy ra mốc từ dữ liệu (dùng khi kiểm chéo): lùi một nửa so với ca Không hợp thấp nhất; cộng lề trên ca Hợp cao nhất.
ACCEPT_BACKOFF = 0.5
REJECT_MARGIN = 0.3
STEP = 0.1

ACCEPT, REJECT, ASK = "ro_hop", "ro_khong_hop", "gui_gpt"


class Link(NamedTuple):
    url: str


def zone(per_hex, accept=ACCEPT_SUBMERGED, reject=REJECT_EXPOSED):
    """Vùng của một cặp design × màu; per_hex là số đo theo từng mã hex của màu áo."""
    if all(m["exposed"] >= reject for m in per_hex):
        return REJECT
    if all(m["submerged"] <= accept for m in per_hex):
        return ACCEPT
    return ASK


def pick_cuts(cases):
    """(mốc rõ Hợp, mốc rõ Không hợp) suy từ các ca đã có nhãn, làm tròn về phía an toàn."""
    lowest_bad = min(max(m["submerged"] for m in c["per_hex"]) for c in cases if c["label"] == "khong_hop")
    highest_good = max(min(m["exposed"] for m in c["per_hex"]) for c in cases if c["label"] == "hop")
    accept = math.floor(lowest_bad * ACCEPT_BACKOFF / STEP + 1e-9) * STEP
    reject = math.ceil((highest_good + REJECT_MARGIN) / STEP - 1e-9) * STEP
    return round(accept, 2), round(reject, 2)


def fold_of(design, seed, folds=FOLDS):
    return int(hashlib.sha256(f"{seed}|{design}".encode()).hexdigest(), 16) % folds


def cross_validate(cases, seeds=SEEDS, folds=FOLDS):
    """Tìm mốc trên các design còn lại, chấm trên phần giữ ra. Mỗi design chỉ nằm ở một phía."""
    totals, cuts = collections.Counter(), collections.Counter()
    for seed in range(seeds):
        for held in range(folds):
            train = [c for c in cases if fold_of(c["design"], seed, folds) != held]
            test = [c for c in cases if fold_of(c["design"], seed, folds) == held]
            if not any(c["label"] == "khong_hop" for c in train):
                continue
            accept, reject = pick_cuts(train)
            cuts[accept, reject] += 1
            for case in test:
                totals[case["label"], zone(case["per_hex"], accept, reject)] += 1
    return totals, cuts


def sample_sold(rows, hexes, skip_urls, target=SOLD_TARGET):
    """Dòng ca Hợp: màu bán chạy, chỉ in mặt trước, mỗi design một dòng, chia đều loại áo rồi đến màu.

    hexes(loại áo, màu) → [hex]; màu chưa có hex bị bỏ.
    """
    def order(row):
        return hashlib.sha256(f"v2|{row['case_id']}".encode()).hexdigest()

    pools = collections.defaultdict(list)
    for row in sorted(rows, key=order):
        url = row["design_front"]
        usable = (row["in_best_seller"] == "yes" and url and not row["design_back"]
                  and hexes(row["product_style"], row["color_name"]) and build_case_list.hop.allowed_url(url))
        if usable and url not in skip_urls:
            pools[row["product_style"]].append(row)

    picked, used, colors = [], set(), collections.Counter()
    while len(picked) < target and pools:
        for style in sorted(pools):
            pool = [row for row in pools[style] if row["design_front"] not in used]
            if not pool:
                del pools[style]
                continue
            best = min(pool, key=lambda row: colors[style, row["color_name"]])
            picked.append(best)
            used.add(best["design_front"])
            colors[style, best["color_name"]] += 1
            if len(picked) == target:
                break
    return picked


def read_votes(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["pair_id"].strip().removesuffix(".png"): row["verdict"] for row in csv.DictReader(handle)}


def _case(group, case_id, sha, style, color, **extra):
    return {"group": group, "case_id": case_id, "design": sha, "product_style": style, "color_name": color,
            "hexes": hex_table.hexes(style, color), **extra}


def collect():
    """Chọn ca và tải file design còn thiếu. Không in link."""
    held = {json.loads(line)["design_id"] for line in TRACE.read_text(encoding="utf-8").splitlines()}
    sources = design_store.load_sources()
    known = {url: sha for sha, url in sources.items()}
    DESIGNS.mkdir(parents=True, exist_ok=True)

    def download(row):
        sha = known.get(row["design_front"])
        if sha and (DESIGNS / f"{sha}.png").exists():
            return sha
        return build_case_list.hop.download(Link(row["design_front"]))[1]

    skip = {url for url, sha in known.items() if sha[:16] in held}
    rows = sample_sold(build_case_list.read_cases(), hex_table.hexes, skip)
    with ThreadPoolExecutor(8) as pool:
        digests = list(pool.map(download, rows))
    cases, seen = [], set()
    for row, sha in zip(rows, digests, strict=True):
        if not sha:
            continue
        design_store.record(sha, row["design_front"])
        if sha[:16] not in held and sha not in seen:  # hai link có thể là cùng một file
            seen.add(sha)
            cases.append(_case("da_ban", row["case_id"], sha, row["product_style"], row["color_name"],
                               label="hop"))
    print(f"ca Hợp: chọn {len(rows)}, dùng được {len(cases)}")

    with REJECTS.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            prefix = row["case_id"].split("-")[1]
            if prefix in held:
                continue
            sha = next(s for s in sources if s.startswith(prefix))
            cases.append(_case("khong_hop", row["case_id"], sha, row["product_style"], row["color_name"],
                               label="khong_hop"))

    for folder in PAGES:
        mine, fable = read_votes(folder / "answers.csv"), read_votes(folder / "answers-fable.csv")
        for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines():
            pair = json.loads(line)
            pair_id = pair["pair_id"]
            if pair["design_id"] in held or pair_id not in mine or pair_id not in fable:
                continue
            cases.append(_case("tham_khao", pair_id, Path(pair["local_path"]).stem, pair["product_style"],
                               pair["color_name"], human=mine[pair_id], fable=fable[pair_id]))
    return cases


def measure_design(job):
    sha, hexes = job
    rgba = load_design.load_rgba(design_store.ensure(DESIGNS / f"{sha}.png"))
    return sha, {value: {"submerged": metrics.on_shirt(rgba, value)["submerged"]["20"],
                         "exposed": exposed.exposed_share(rgba, value, REJECT_DELTA)} for value in hexes}


def measured(cases):
    """Gắn per_hex cho từng ca; số đo đã có thì đọc lại, chỉ tải và đo phần thiếu."""
    store = FOLDER / "measures.json"
    done = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    jobs = collections.defaultdict(set)
    for case in cases:
        jobs[case["design"]].update(h for h in case["hexes"] if h not in done.get(case["design"], {}))
    todo = [(sha, sorted(hexes)) for sha, hexes in jobs.items() if hexes]
    if todo:
        with ProcessPoolExecutor(6) as pool:
            for sha, found in pool.map(measure_design, todo, chunksize=4):
                done.setdefault(sha, {}).update(found)
        store.write_text(json.dumps({"metrics": metrics.METRICS_VERSION, "exposed": exposed.EXPOSED_VERSION} | done),
                         encoding="utf-8")
    return [{**case, "per_hex": [done[case["design"]][h] for h in case["hexes"]]} for case in cases]


def load_cases():
    listing = FOLDER / "cases.jsonl"
    if listing.exists():
        return [json.loads(line) for line in listing.read_text(encoding="utf-8").splitlines()]
    cases = collect()
    FOLDER.mkdir(parents=True, exist_ok=True)
    listing.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases), encoding="utf-8")
    return cases


def unique_pairs(cases):
    """Mỗi design × màu một lần trong từng nhóm (trang chấm lại có cặp lặp)."""
    return list({(c["group"], c["design"], c["color_name"]): c for c in cases}.values())


def report(cases):
    names = {ACCEPT: "rõ Hợp", ASK: "gửi GPT", REJECT: "rõ Không hợp"}
    order = (ACCEPT, ASK, REJECT)
    labelled = [c for c in cases if c["group"] != "tham_khao"]
    title = (f"{RULE_VERSION}: rõ Hợp khi vùng chìm ΔE<20 ≤ {ACCEPT_SUBMERGED:.0%}; rõ Không hợp khi mảng chìm "
             f"ΔE<{REJECT_DELTA} lộ ra áo ≥ {REJECT_EXPOSED:.0%} (mọi mã hex)")
    lines = [title, "", "Nhóm | số cặp | " + " | ".join(names[z] for z in order)]

    def row(name, group):
        found = collections.Counter(zone(c["per_hex"]) for c in group)
        lines.append(f"{name} | {len(group)} | " + " | ".join(str(found[z]) for z in order))

    row("Hợp (đã bán)", [c for c in labelled if c["label"] == "hop"])
    for style in sorted({c["product_style"] for c in labelled}):
        row(f"  {style}", [c for c in labelled if c["label"] == "hop" and c["product_style"] == style])
    row("Không hợp", [c for c in labelled if c["label"] == "khong_hop"])
    lines.append("")
    reference = [c for c in cases if c["group"] == "tham_khao"]
    for votes in sorted({(c["human"], c["fable"]) for c in reference}):
        row(f"Tham khảo người={votes[0]} Fable={votes[1]}", [c for c in reference if (c["human"], c["fable"]) == votes])

    lines += ["", "Đổi mốc (rõ Hợp, rõ Không hợp) | Hợp→rõ Hợp | Không hợp→rõ Hợp | Hợp→rõ Không hợp | Không hợp→rõ Không hợp"]
    for accept in (0.1, 0.2, 0.3):
        for reject in (0.3, 0.4, 0.5):
            found = collections.Counter((c["label"], zone(c["per_hex"], accept, reject)) for c in labelled)
            lines.append(f"{accept}, {reject} | {found['hop', ACCEPT]} | {found['khong_hop', ACCEPT]} | "
                         f"{found['hop', REJECT]} | {found['khong_hop', REJECT]}")

    totals, cuts = cross_validate(labelled)
    good = sum(totals["hop", z] for z in order)
    bad = sum(totals["khong_hop", z] for z in order)
    lines += ["", f"Mốc suy từ toàn bộ dữ liệu: {pick_cuts(labelled)}",
              f"Kiểm chéo theo design ({FOLDS} phần × {SEEDS} lần chia), cộng dồn trên phần giữ ra:",
              f"  Hợp: rõ Hợp {totals['hop', ACCEPT]}/{good}, rõ Không hợp {totals['hop', REJECT]}/{good}",
              f"  Không hợp: rõ Hợp {totals['khong_hop', ACCEPT]}/{bad}, rõ Không hợp {totals['khong_hop', REJECT]}/{bad}",
              "  Mốc tìm được ở các lần chia: " + ", ".join(f"{cut} ×{n}" for cut, n in sorted(cuts.items()))]
    return "\n".join(lines)


def main():
    print(report(measured(unique_pairs(load_cases()))))


if __name__ == "__main__":
    main()
