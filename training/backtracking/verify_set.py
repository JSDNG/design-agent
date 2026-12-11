"""Bộ ca kiểm chứng cho hex chưa có nhãn của bảng màu chuẩn (bước B2b).

Chạy từ gốc repo:
    python -m training.backtracking.verify_set page    # chọn cặp, dựng trang chấm data/evaluation/kiem_chung/v0.2/
    python -m training.backtracking.verify_set merge   # sau khi có answers.csv (người) và answers-fable.csv
    python -m training.backtracking.verify_set disputes   # bảng cặp lệch (lech/) và trang chấm lại vòng 2 (vong-2/)

Luật chỉ nhìn hex, nên thứ cần kiểm là hex chưa từng có nhãn, không phải tên kiểu áo. Hex "mới" là hex cách mọi hex
đã có nhãn (ca Hợp / Không hợp / Cân nhắc, các trang chấm) từ MIN_DELTA trở lên. Mỗi hex lấy một design có nhiều phần
in gần màu áo (high) và một design lưng chừng (mid): hai loại cho nhiều thông tin nhất. Design lấy từ kho design trên
máy, trừ design của bộ trace; mỗi design dùng một lần. Trang không hiện số đo.
merge: chỉ cặp người và Fable cùng nhãn được thêm vào trace-v0.3 (chưa khoá); cặp lệch liệt kê để xem lại.
Cặp lệch được chấm lại ở vong-2/ (sau khi chốt định nghĩa nhãn); có đủ answers.csv và answers-fable.csv của vòng 2
thì merge lấy câu trả lời vòng 2 cho các cặp đó.
"""

import argparse
import csv
import glob
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.color_analysis import garment_hex
from training.backtracking import analyze_ratings, rating_pairs
from training.datasets import standard_colors

ROOT = Path(__file__).resolve().parents[2]
VERSION = "v0.2"
FOLDER = ROOT / "data/evaluation/kiem_chung" / VERSION
ROUND2 = FOLDER / "vong-2"
DISPUTES = FOLDER / "lech"
LABEL_NAMES = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
TRACE = ROOT / "data/evaluation/trace_v0.3"
OLD_TRACE = ROOT / "data/evaluation/trace_v0/cases.jsonl"
CASE_FILES = [ROOT / f"data/processed/{name}.csv" for name in ("ca_hop", "ca_khong_hop", "ca_can_nhac")]
PAGE_PAIRS = ["data/evaluation/relabel/page-*/pairs.jsonl", "data/evaluation/rating/**/pairs.jsonl"]
MIN_DELTA = 10  # đề xuất, chưa duyệt: gần hơn mức này thì coi như đã có nhãn ở hex lân cận
BINS = ("high", "mid")
DESIGN_POOL = 200


def _order(text):
    return hashlib.sha256(text.encode()).hexdigest()


def labelled_hexes(table):
    """Hex của mọi cặp kiểu áo × màu đã có nhãn ở file ca hoặc trang chấm."""
    found = set()

    def add(style, color):
        for code in standard_colors.style_codes(style, table):
            if color in table.get(code, {}):
                found.add(table[code][color])

    for path in CASE_FILES:
        with path.open(encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                add(row["product_style"], row["color_name"])
    for pattern in PAGE_PAIRS:
        for path in glob.glob(str(ROOT / pattern), recursive=True):
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                add(row["product_style"], row["color_name"])
    return found


def novel_hexes(table, labelled, min_delta=MIN_DELTA):
    """[{hex, style_code, color_name}]: mỗi hex một lần (mã kiểu áo đầu tiên có hex đó), xa mọi hex đã có nhãn."""
    novel, seen = [], set()
    for code, colors in table.items():
        for name, value in colors.items():
            if value in seen:
                continue
            seen.add(value)
            if all(garment_hex.delta_e(value, known) >= min_delta for known in labelled):
                novel.append({"hex": value, "style_code": code, "color_name": name})
    return novel


def pick(candidates, bins=BINS):
    """Mỗi hex một cặp cho từng khoảng trong bins, mỗi design một lần; thứ tự trộn, pair_id kc-NNN."""
    by_hex = {}
    for item in sorted(candidates, key=lambda c: _order(f"{c['design_id']}|{c['color_hex']}")):
        by_hex.setdefault(item["color_hex"], []).append(item)
    # Ô (hex, khoảng) ít design phù hợp nhất được chọn trước, để không bị ô khác lấy mất design duy nhất.
    slots = sorted(((value, name) for value in by_hex for name in bins),
                   key=lambda slot: (sum(rating_pairs.bin_of(c) == slot[1] for c in by_hex[slot[0]]), slot))
    picked, used = [], set()
    for value, name in slots:
        pool = [c for c in by_hex[value] if rating_pairs.bin_of(c) == name and c["design_id"] not in used]
        if pool:
            picked.append(pool[0])
            used.add(pool[0]["design_id"])
    picked.sort(key=lambda c: _order(f"kc|{c['design_id']}|{c['color_hex']}"))
    return [{key: value for key, value in c.items() if key != "metrics"} | {"pair_id": f"kc-{n:03d}"}
            for n, c in enumerate(picked, start=1)]


def merge(pairs, human, fable, version=VERSION):
    """(ca, nhãn, pair_id lệch): chỉ cặp hai bên cùng nhãn. Thiếu câu trả lời là lỗi."""
    fable = {pair_id.removesuffix(".png"): verdict for pair_id, verdict in fable.items()}
    cases, labels, disputed = [], [], []
    for pair in pairs:
        pair_id = pair["pair_id"]
        if pair_id not in human or pair_id not in fable:
            raise ValueError(f"{pair_id}: thiếu câu trả lời của {'người' if pair_id not in human else 'Fable'}")
        if human[pair_id] != fable[pair_id]:
            disputed.append(pair_id)
            continue
        case_id = f"trace-kc-{version}-{pair_id.split('-')[1]}"
        cases.append({"case_id": case_id, "design_id": pair["design_id"], "local_path": pair["local_path"],
                      "product_style": pair["product_style"], "color_name": pair["color_name"],
                      "color_hex": pair["color_hex"]})
        labels.append({"case_id": case_id, "label": human[pair_id], "label_source": f"kiem_chung_{version}"})
    return cases, labels, disputed


def _normalize(answers):
    return {pair_id.removesuffix(".png"): verdict for pair_id, verdict in answers.items()}


def latest(first, second):
    """Câu trả lời vòng sau thay vòng trước cho cùng cặp."""
    return _normalize(first) | _normalize(second)


def disputes(pairs, human, fable, notes):
    """Cặp hai bên chấm khác nhau, kèm hai nhãn và ghi chú của Fable."""
    human, fable, notes = _normalize(human), _normalize(fable), _normalize(notes)
    return [{**pair, "human": human[pair["pair_id"]], "fable": fable[pair["pair_id"]],
             "note": notes.get(pair["pair_id"], "")}
            for pair in pairs if human.get(pair["pair_id"]) != fable.get(pair["pair_id"])]


def _read_answers(folder, name):
    path = folder / name
    return analyze_ratings.parse_answers(path.read_text(encoding="utf-8")) if path.exists() else {}


def _read_notes(folder, name):
    with (folder / name).open(encoding="utf-8-sig") as handle:
        return {row["pair_id"]: row.get("note", "") for row in csv.DictReader(handle)}


def _answers(name):
    """Câu trả lời vòng 1, thay bằng vòng 2 nếu vòng 2 đã đủ cả người và Fable."""
    first = _read_answers(FOLDER, name)
    round_two = ROUND2 / "answers.csv", ROUND2 / "answers-fable.csv"
    return latest(first, _read_answers(ROUND2, name)) if all(p.exists() for p in round_two) else _normalize(first)


def render_disputes(rows):
    """Trang xem cặp lệch: ảnh, nhãn người, nhãn và ghi chú Fable (để chốt định nghĩa, không phải trang chấm)."""
    from html import escape

    cards = "".join(
        f'<article><img src="../images/{r["pair_id"]}.png" alt="{r["pair_id"]}">'
        f'<p><b>{r["pair_id"]}</b> · {escape(r["product_style"])} · {escape(r["color_name"])}</p>'
        f'<p>Người: <b>{LABEL_NAMES[r["human"]]}</b> · Fable: <b>{LABEL_NAMES[r["fable"]]}</b></p>'
        f'<p class="note">Fable: {escape(r["note"])}</p></article>' for r in rows)
    style = ("body{font-family:system-ui;margin:20px;background:#f4f4f4}main{display:grid;gap:14px;"
             "grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}article{background:#fff;padding:10px;"
             "border-radius:10px}img{width:100%}p{margin:6px 0}.note{color:#555;font-size:14px}")
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Cặp lệch kiểm chứng {VERSION}</title>'
            f'<style>{style}</style></head><body><h1>{len(rows)} cặp người và Fable chấm khác nhau</h1>'
            f'<main>{cards}</main></body></html>')


def disputes_pages():
    pairs = rating_pairs.load_pairs(FOLDER)
    rows = disputes(pairs, _read_answers(FOLDER, "answers.csv"), _read_answers(FOLDER, "answers-fable.csv"),
                    _read_notes(FOLDER, "answers-fable.csv"))
    DISPUTES.mkdir(exist_ok=True)
    (DISPUTES / "index.html").write_text(render_disputes(rows), encoding="utf-8")
    if (ROUND2 / "pairs.jsonl").exists():
        print(f"Đã có {ROUND2}; không tạo lại trang chấm vòng 2.")
    else:
        again = [{key: value for key, value in pair.items() if key not in ("human", "fable", "note")} for pair in rows]
        again.sort(key=lambda pair: _order(f"vong-2|{pair['pair_id']}"))
        (ROUND2 / "images").mkdir(parents=True)
        for pair in again:
            rating_pairs.render_image(pair, ROUND2)
        (ROUND2 / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in again),
                                            encoding="utf-8")
        (ROUND2 / "index.html").write_text(rating_pairs.render_page(again, f"kiem_chung_{VERSION}_vong_2"),
                                           encoding="utf-8")
    print(f"cặp lệch {len(rows)} → {DISPUTES / 'index.html'}; chấm lại → {ROUND2 / 'index.html'}")


def _design_pool(exclude):
    with (ROOT / "data/processed/design_sources.csv").open(encoding="utf-8") as handle:
        shas = [row["sha256"] for row in csv.DictReader(handle)]
    found = [sha for sha in shas if sha[:16] not in exclude and (ROOT / f"data/designs/{sha}.png").exists()]
    return sorted(set(found), key=lambda sha: _order(f"kc-pool|{sha}"))[:DESIGN_POOL]


def page():
    if (FOLDER / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {FOLDER}; không tạo lại để câu trả lời không lệch cặp.")
    table = standard_colors.load()
    novel = novel_hexes(table, labelled_hexes(table))
    style = {n["hex"]: n["style_code"] for n in novel}
    exclude = {json.loads(line)["design_id"] for line in OLD_TRACE.read_text(encoding="utf-8").splitlines()}
    jobs = [({"design_id": sha[:16], "product_style": "", "files": [{"local_path": f"data/designs/{sha}.png"}]},
             [(n["color_name"], n["hex"]) for n in novel]) for sha in _design_pool(exclude)]
    with ProcessPoolExecutor() as pool:
        candidates = [c | {"product_style": style[c["color_hex"]]}
                      for found in pool.map(rating_pairs.measure_design, jobs) for c in found]
    pairs = pick(candidates)
    (FOLDER / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, FOLDER)
    (FOLDER / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (FOLDER / "index.html").write_text(rating_pairs.render_page(pairs, f"kiem_chung_{VERSION}"), encoding="utf-8")
    print(f"hex mới {len(novel)}, design {len(jobs)}, cặp {len(pairs)} → {FOLDER / 'index.html'}")


def merge_into_trace():
    pairs = rating_pairs.load_pairs(FOLDER)
    cases, labels, disputed = merge(pairs, _answers("answers.csv"), _answers("answers-fable.csv"))
    manifest = json.loads((TRACE / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("frozen"):
        raise SystemExit(f"{manifest['version']} đã khoá; tạo bản trace mới")
    old_cases = [json.loads(line) for line in (TRACE / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    old_labels = [json.loads(line) for line in (TRACE / "labels.jsonl").read_text(encoding="utf-8").splitlines()]
    keep = lambda rows: [r for r in rows if not r["case_id"].startswith(f"trace-kc-{VERSION}-")]  # noqa: E731
    all_cases, all_labels = keep(old_cases) + cases, keep(old_labels) + labels
    digests = {}
    for name, rows in (("cases.jsonl", all_cases), ("labels.jsonl", all_labels)):
        text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        (TRACE / name).write_text(text, encoding="utf-8")
        digests[name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    counts = {}
    for row in all_labels:
        counts[row["label"]] = counts.get(row["label"], 0) + 1
    manifest |= {"cases": len(all_cases), "labels": counts, "sha256": digests,
                 "verification": {"source": str(FOLDER.relative_to(ROOT)), "added": len(cases), "disputed": disputed}}
    (TRACE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"thêm {len(cases)} ca vào {manifest['version']} ({len(all_cases)} ca {counts}); lệch {len(disputed)}: "
          f"{', '.join(disputed)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "merge", "disputes"))
    args = parser.parse_args()
    {"page": page, "merge": merge_into_trace, "disputes": disputes_pages}[args.command]()


if __name__ == "__main__":
    main()
