"""Chấm lại cặp design × màu để làm đáp án mới. Không sửa nhãn cũ của bộ trace.

Chạy từ gốc repo:
    python -m training.backtracking.relabel pages    # tạo hai trang, tải file design lúc này
    python -m training.backtracking.relabel more     # mỗi lần thêm 2 trang từ design chưa dùng
    python -m training.backtracking.relabel report   # sau khi chép CSV đã xuất thành answers.csv của từng trang
    python -m training.backtracking.relabel disputed # một trang chấm lại cặp chấm tay của bộ trace còn lệch
    python -m training.backtracking.relabel finalize --page 9 --version trace-v0.2   # chốt đáp án mới từ trang đó
Trang 1: mọi ca Không hợp và Cân nhắc của bộ trace, trộn thêm ca đã bán. Trang 2: các cặp chấm tay dùng để tìm
mốc, trộn lại vài cặp của trang 1 để đo độ ổn định. Trang không hiện nhãn cũ hay số đo.
"""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from tools.color_analysis import garment_hex
from training.backtracking import analyze_ratings as ratings
from training.backtracking import rating_pairs, split_rule, trace_set
from training.datasets import build_case_list, design_store, hex_table, popular_scope

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data/evaluation/relabel"
SOLD = 20
REPEATS = 10
# Trang thêm: màu chưa từng bán của design mới, theo khoảng vùng chìm, cộng vài màu đã bán để đối chiếu.
NEW_DESIGNS = 260
NEW_QUOTA = {"high": 85, "mid": 51, "low": 34}
NEW_SOLD = 30


def _order(case):
    return hashlib.sha256(f"relabel|{case['local_path']}|{case['color_hex']}".encode()).hexdigest()


def plan(trace, pool):
    """(trang 1, trang 2) với pair_id không gợi ra nhãn cũ."""
    unsure = [c for c in trace if c["label"] != "hop"]
    sold = sorted((c for c in trace if c["label"] == "hop"), key=_order)[:SOLD]
    first = [{**c, "pair_id": f"l1-{n:03d}"} for n, c in enumerate(sorted(unsure + sold, key=_order), start=1)]
    development = split_rule.development([c for c in pool if c["label_source"] == "hand_rated"], trace)
    repeats = [{**p, "repeat_of": p["pair_id"]} for p in sorted(first, key=lambda c: _order(c)[::-1])[:REPEATS]]
    second = sorted(development + repeats, key=lambda c: _order(c)[::-1])
    return first, [{**c, "pair_id": f"l2-{n:03d}"} for n, c in enumerate(second, start=1)]


def compare(pairs, answers):
    """{"repeats": (giống, tổng cặp lặp), "old": (giống nhãn cũ, tổng)} trên các cặp đã chấm."""
    repeats = [(answers[p["repeat_of"]], answers[p["pair_id"]]) for p in pairs
               if "repeat_of" in p and p["repeat_of"] in answers and p["pair_id"] in answers]
    old = [(p["label"], answers[p["pair_id"]]) for p in pairs
           if "label" in p and "repeat_of" not in p and p["pair_id"] in answers]
    return {name: (sum(a == b for a, b in found), len(found)) for name, found in (("repeats", repeats), ("old", old))}


def disputed(first, mine, fable):
    """Cặp chấm tay của trang 1 mà nhãn cũ, bài chấm lại của người và của Fable chưa cùng một ý.

    Cặp đã bán không chấm lại: đơn bán là đáp án chắc. Bỏ pair_id cũ để trang mới đánh số lại.
    File xuất từ trang chấm có thể ghi mã cặp kèm ".png" (tên ảnh); bỏ phần đó trước khi so.
    """
    mine, fable = ({key.removesuffix(".png"): value for key, value in found.items()} for found in (mine, fable))
    return [{key: value for key, value in pair.items() if key != "pair_id"} | {"source_pair": pair["pair_id"]}
            for pair in first
            if pair.get("label_source") == "hand_rated"
            and not (mine.get(pair["pair_id"]) == fable.get(pair["pair_id"]) == pair["label"])]


def disputed_page():
    first = FOLDER / "page-1"
    answers = [ratings.parse_answers((first / name).read_text(encoding="utf-8")) for name in ("answers.csv", "answers-fable.csv")]
    pairs = disputed(rating_pairs.load_pairs(first), *answers)
    number = next_page(folder.name for folder in FOLDER.glob("page-*"))
    write_page(number, split(pairs, count=1, start=number)[0])


def rerate(labels, pairs, answers, source):
    """Nhãn bộ trace sau khi chấm lại: ca có trên trang lấy bài mới, ca khác giữ nguyên. Thiếu bài thì dừng."""
    answers = {key.removesuffix(".png"): value for key, value in answers.items()}
    missing = [p["pair_id"] for p in pairs if p["pair_id"] not in answers]
    if missing:
        raise ValueError(f"Chưa chấm {len(missing)} cặp: {', '.join(missing[:5])}")
    new = {p["case_id"]: answers[p["pair_id"]] for p in pairs}
    return [{"case_id": row["case_id"], "label": new[row["case_id"]], "label_source": source}
            if row["case_id"] in new else row for row in labels]


def finalize(page, version):
    """Ghi đáp án mới vào bộ trace; bản cũ lưu thành labels-<bản cũ>.jsonl và manifest-<bản cũ>.json."""
    trace, folder = trace_set.FOLDER, FOLDER / f"page-{page}"
    manifest = json.loads((trace / "manifest.json").read_text(encoding="utf-8"))
    if manifest["version"] == version:
        raise SystemExit(f"Bộ trace đã là {version}")
    labels = [json.loads(line) for line in (trace / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    answers = ratings.parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
    rows = rerate(labels, rating_pairs.load_pairs(folder), answers, f"rerated_page_{page}")
    old = manifest["version"].removeprefix("trace-")
    for name in ("labels.jsonl", "manifest.json"):
        stem, suffix = name.split(".")
        (trace / name).rename(trace / f"{stem}-{old}.{suffix}")
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    (trace / "labels.jsonl").write_text(text, encoding="utf-8")
    counts = {label: sum(row["label"] == label for row in rows) for label in ("hop", "can_nhac", "khong_hop")}
    manifest |= {"version": version, "labels": counts, "previous": manifest["version"], "approval": None,
                 "sha256": manifest["sha256"] | {"labels.jsonl": hashlib.sha256(text.encode()).hexdigest()},
                 "note": f"đáp án {len(answers)} cặp chấm tay lấy theo bài chấm lại trang {page}; danh sách cặp không đổi"}
    (trace / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{version}: {counts}")


class Link(NamedTuple):
    url: str


def new_designs(cases, used, limit):
    """[{url, product_style, sold}] từ ca_hop.csv: design mặt trước chưa dùng, thứ tự cố định."""
    found, sold = {}, {}
    for case in cases:
        url = case["design_front"]
        if url and url not in used and case["in_best_seller"] == "yes":
            found.setdefault(url, case["product_style"])
            sold.setdefault(url, set()).add(case["color_name"])
    ordered = sorted(found, key=build_case_list.design_key)[:limit]
    return [{"url": url, "product_style": found[url], "sold": sorted(sold[url])} for url in ordered]


def split(pairs, count, start):
    """Chia đều thành các trang, trộn thứ tự, đánh pair_id theo số trang."""
    ordered = sorted(pairs, key=lambda c: _order(c)[::-1])
    return [[{**c, "pair_id": f"l{start + page}-{n:03d}"} for n, c in enumerate(ordered[page::count], start=1)]
            for page in range(count)]


def write_page(number, pairs):
    folder = FOLDER / f"page-{number}"
    (folder / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, folder)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs), encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, f"lai_{number}"), encoding="utf-8")
    print(f"page={folder / 'index.html'} pairs={len(pairs)}")


def next_page(names):
    return max((int(name.split("-")[1]) for name in names), default=0) + 1


def more():
    start = next_page(folder.name for folder in FOLDER.glob("page-*"))
    hop = build_case_list.hop
    designs = new_designs(build_case_list.read_cases(), set(design_store.load_sources().values()), NEW_DESIGNS)
    designs = [d for d in designs if hop.allowed_url(d["url"])]
    hop.DESIGNS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(hop.download, [Link(d["url"]) for d in designs]))

    shirt = {name: garment_hex.representative(values) for name, values in hex_table.load().items() if values}
    scope = popular_scope.load_scope()
    jobs, sold = [], []
    for design, (link, sha, _) in zip(designs, done, strict=True):
        if not sha:
            continue
        design_store.record(sha, link.url)
        style = design["product_style"]
        sample = {"design_id": sha[:16], "product_style": style, "files": [{"local_path": f"data/designs/{sha}.png"}]}
        jobs.append((sample, [(color, shirt[color]) for group, color in sorted(scope)
                              if group == style and color in shirt and color not in design["sold"]]))
        color = next((c for c in design["sold"] if c in shirt), None)
        if color:
            sold.append({"design_id": sha[:16], "local_path": f"data/designs/{sha}.png", "product_style": style,
                         "color_name": color, "color_hex": shirt[color], "label": "hop", "label_source": "sold"})
    print(f"tải được {len(jobs)}/{len(designs)} design")

    with ProcessPoolExecutor() as pool:
        candidates = [c for found in pool.map(rating_pairs.measure_design, jobs) for c in found]
    unsold = rating_pairs.select(candidates, NEW_QUOTA)
    used = {c["design_id"] for c in unsold}
    sold = [c for c in sorted(sold, key=_order) if c["design_id"] not in used][:NEW_SOLD]
    print(f"cặp màu chưa bán {len(unsold)}, màu đã bán {len(sold)}")
    for number, pairs in enumerate(split(unsold + sold, count=2, start=start), start=start):
        write_page(number, pairs)


def pages():
    if (FOLDER / "page-1/pairs.jsonl").exists():
        raise SystemExit(f"Đã có {FOLDER}; không tạo lại để câu trả lời không lệch cặp.")
    pool = trace_set.rated_cases()
    trace = trace_set.load_or_create(pool)
    for number, pairs in enumerate(plan(trace, pool), start=1):
        write_page(number, pairs)


def report():
    pairs, answers = [], {}
    for folder in sorted(FOLDER.glob("page-*")):
        if (folder / "answers.csv").exists():
            pairs += rating_pairs.load_pairs(folder)
            answers |= ratings.parse_answers((folder / "answers.csv").read_text(encoding="utf-8"))
    if not answers:
        raise SystemExit(f"Chưa có answers.csv trong {FOLDER}")
    result = compare(pairs, answers)
    print(f"đã chấm {len(answers)}/{len(pairs)}")
    print("chấm lại cùng cặp, giống nhau: {}/{}".format(*result["repeats"]))
    print("giống nhãn cũ: {}/{}".format(*result["old"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("pages", "more", "report", "disputed", "finalize"))
    parser.add_argument("--page", type=int, help="finalize: số trang chấm lại")
    parser.add_argument("--version", help="finalize: tên bản mới, ví dụ trace-v0.2")
    args = parser.parse_args()
    if args.command == "finalize":
        if not (args.page and args.version):
            parser.error("finalize cần --page và --version")
        finalize(args.page, args.version)
        return
    {"pages": pages, "more": more, "report": report, "disputed": disputed_page}[args.command]()


if __name__ == "__main__":
    main()
