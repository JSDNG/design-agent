"""Bộ test mới trace-v0.5: design chưa từng dùng, màu theo bảng màu chuẩn, người chấm mù theo định nghĩa đã chốt.

Chạy từ gốc repo:
    python -m training.backtracking.new_trace page    # chọn cặp, dựng ảnh và trang chấm data/evaluation/cham_trace_v0.5/
    python -m training.backtracking.new_trace mockup  # bản trên mockup chuẩn G5000, 150 cặp, hai trang cho hai người chấm mù
    python -m training.backtracking.new_trace ban-chay  # bản dùng để đo: chỉ màu bán chạy, ~150 cặp, ghi ban_chay/
    python -m training.backtracking.new_trace designer # trang chấm mù cho designer (người chấm thứ hai)
    python -m training.backtracking.new_trace lech    # trang xem cặp hai người lệch, trọng tài xuất trong-tai.csv
    python -m training.backtracking.new_trace agree   # sau khi có ban_chay/nguoi-1.csv và nguoi-2.csv: kappa và cặp lệch

Bản mockup (review 12/12: ~150 cặp, hai người chấm mù, kappa ≥ 0,6): giữ cặp của bản đầu có màu G5000 trên mockup
chuẩn (bỏ cặp loại áo khác: chưa có mockup), thêm cặp mới từ design chưa dùng × màu G5000 cho đủ QUOTA_MOCKUP. Ghi ở
thư mục con mockup/, không sửa bản đầu. Hai trang chấm giống nhau, lưu câu trả lời riêng; mỗi người chỉ mở trang của mình.

"Chưa từng dùng": design không có trong dữ liệu tìm luật, các bộ trace, trang chấm, kết quả đo nào trong data/evaluation/
và ca chấm tay. Mỗi design một cặp. Cặp chọn theo phần in gần màu áo (gần màu ΔE < 20 hoặc gần cùng độ sáng
|ΔL*| < 15, lấy số lớn hơn) để có nhiều ca dễ chìm: nhóm "nguy" (≥ 50%), "giua" (20–50%), "ro" (< 5%). Trang chấm
không hiện số đo, nhóm hay câu trả lời của ai khác. Số đo chỉ dùng để chọn, không ghi vào pairs.jsonl.
"""

import argparse
import csv
import glob
import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from tools.contrast_analysis import exposed
from tools.image_analysis import load_design
from training.backtracking import rating_pairs
from training.datasets import design_store, standard_colors

ROOT = Path(__file__).resolve().parents[2]
VERSION = "trace-v0.5"
FOLDER = ROOT / "data/evaluation/cham_trace_v0.5"
GROUPS = {"nguy": (0.5, 1.01), "giua": (0.2, 0.5), "ro": (0.0, 0.05)}
QUOTA = {"nguy": 55, "giua": 30, "ro": 15}
MOCKUP_FOLDER = FOLDER / "mockup"
QUOTA_MOCKUP = {"nguy": 80, "giua": 45, "ro": 25}
RATERS = ("nguoi-1", "nguoi-2")
LABELS = {"hop": "Hợp", "can_nhac": "Cân nhắc", "khong_hop": "Không hợp"}
KAPPA_TARGET = 0.6
# Bản dựng lại theo review 12/12 bước 2 (người dùng 14/12: file đơn đang dùng thay cho đơn 6 tháng): chỉ màu bán chạy
# (90% đơn mỗi loại áo, docs/data/mau-ban-chay-theo-loai-ao.md) có mockup chuẩn G5000 cùng hex. Ít màu hơn nên mỗi hex
# được nhiều cặp hơn. Nhóm "nguy" lớn để có ≥ 50 ca Không hợp (đếm thật sau khi chấm).
BESTSELLER_FOLDER = FOLDER / "ban_chay"
QUOTA_BESTSELLER = {"nguy": 90, "giua": 40, "ro": 20}
MAX_PER_HEX_BESTSELLER = 12
# Cùng tên màu cùng hex ở mọi kiểu áo, nên mỗi màu chỉ một cặp loại áo × màu: loại áo nhiều đơn hơn trong bảng bán chạy.
GROUP_PRIORITY = ("Sweatshirt", "Hoodie", "T-Shirt", "Youth")
MOCKUP_STYLE = "G5000"
MAX_PER_HEX = 3
MEASURE_SIDE = 512  # chỉ để chọn cặp, không phải số đo của agent
CLOSE_DELTA_E, CLOSE_LIGHTNESS = 20, 15


def _order(text):
    return hashlib.sha256(text.encode()).hexdigest()


def group_of(close):
    return next((name for name, (low, high) in GROUPS.items() if low <= close < high), None)


def select(candidates, quota, max_per_hex=MAX_PER_HEX):
    """Đủ số mỗi nhóm, mỗi design một lần, mỗi hex tối đa max_per_hex lần; thứ tự cố định theo mã băm, pair_id t5-NNN."""
    ordered = sorted(candidates, key=lambda c: _order(f"{c['design_id']}|{c['color_hex']}"))
    picked, used, per_hex = [], set(), {}
    for name, need in quota.items():
        taken = 0
        for item in ordered:
            if taken == need:
                break
            if (item["design_id"] in used or per_hex.get(item["color_hex"], 0) >= max_per_hex
                    or group_of(item["close"]) != name):
                continue
            picked.append(item)
            used.add(item["design_id"])
            per_hex[item["color_hex"]] = per_hex.get(item["color_hex"], 0) + 1
            taken += 1
    picked.sort(key=lambda c: _order(f"t5|{c['design_id']}|{c['color_hex']}"))
    return [{key: value for key, value in c.items() if key not in ("close", "group")} | {"pair_id": f"t5-{n:03d}"}
            for n, c in enumerate(picked, start=1)]


def _strip(pair):
    return {key: value for key, value in pair.items() if key not in ("close", "group")}


def keep_on_mockup(pairs, table, style="G5000"):
    """Cặp của bản đầu có mockup chuẩn: đúng kiểu áo và có ảnh màu đó."""
    return [p for p in pairs if p["product_style"] == style and p["color_name"] in table]


def top_up(existing, candidates, quota, max_per_hex=MAX_PER_HEX):
    """Cặp mới cho đủ quota mỗi nhóm, tính cả cặp đã có (mang "close"); không lặp design, mỗi hex tối đa max_per_hex.

    pair_id nối tiếp số lớn nhất đã có; thứ tự cố định theo mã băm."""
    used = {p["design_id"] for p in existing}
    per_hex = {}
    for p in existing:
        per_hex[p["color_hex"]] = per_hex.get(p["color_hex"], 0) + 1
    have = {name: sum(group_of(p["close"]) == name for p in existing) for name in quota}
    ordered = sorted(candidates, key=lambda c: _order(f"{c['design_id']}|{c['color_hex']}"))
    picked = []
    for name, need in quota.items():
        for item in ordered:
            if have[name] >= need:
                break
            if (item["design_id"] in used or per_hex.get(item["color_hex"], 0) >= max_per_hex
                    or group_of(item["close"]) != name):
                continue
            picked.append(item)
            used.add(item["design_id"])
            per_hex[item["color_hex"]] = per_hex.get(item["color_hex"], 0) + 1
            have[name] += 1
    picked.sort(key=lambda c: _order(f"t5|{c['design_id']}|{c['color_hex']}"))
    start = max((int(p["pair_id"].split("-")[1]) for p in existing), default=0)
    return [_strip(c) | {"pair_id": f"t5-{n:03d}"} for n, c in enumerate(picked, start=start + 1)]


def cohen_kappa(first, second, labels=tuple(LABELS)):
    """Kappa của Cohen trên các cặp cả hai cùng chấm; None khi không có cặp nào hoặc kỳ vọng trùng bằng 1."""
    shared = sorted(set(first) & set(second))
    if not shared:
        return None
    n = len(shared)
    observed = sum(first[k] == second[k] for k in shared) / n
    expected = sum((sum(first[k] == label for k in shared) / n) * (sum(second[k] == label for k in shared) / n)
                   for label in labels)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def agreement_report(pairs, first, second):
    """Dòng báo cáo: số cặp, trùng, kappa (mốc KAPPA_TARGET), bảng chéo và cặp lệch."""
    shared = [p["pair_id"] for p in pairs if p["pair_id"] in first and p["pair_id"] in second]
    missing = [p["pair_id"] for p in pairs if p["pair_id"] not in first or p["pair_id"] not in second]
    same = sum(first[k] == second[k] for k in shared)
    kappa = cohen_kappa(first, second)
    verdict = "chưa tính được" if kappa is None else f"{kappa:.2f} ({'đạt' if kappa >= KAPPA_TARGET else 'chưa đạt'} mốc {KAPPA_TARGET})"
    lines = [f"Cả hai cùng chấm {len(shared)}/{len(pairs)} cặp; cùng nhãn {same}; kappa {verdict}",
             "Bảng chéo (dòng người 1, cột người 2): " + " | ".join(LABELS.values())]
    for row, name in LABELS.items():
        lines.append(f"  {name}: " + " | ".join(str(sum(first[k] == row and second[k] == col for k in shared))
                                               for col in LABELS))
    lines += [f"  lệch {k}: {LABELS[first[k]]} / {LABELS[second[k]]}" for k in shared if first[k] != second[k]]
    if missing:
        lines.append("Chưa đủ hai người chấm: " + ", ".join(missing))
    return lines


def used_designs():
    """16 ký tự đầu mã băm của mọi design đã xuất hiện ở dữ liệu đánh giá, ca chấm tay và dữ liệu tìm luật."""
    from training.backtracking import rule_v4_2

    files = [path for pattern in ("**/*.jsonl", "**/*.json", "**/*.csv")
             for path in glob.glob(str(ROOT / "data/evaluation" / pattern), recursive=True)]
    files.append(str(ROOT / "data/processed/hand_labelled_samples.jsonl"))
    found = set()
    for path in files:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        found |= {sha[:16] for sha in re.findall(r"[0-9a-f]{64}", text)}
        found |= set(re.findall(r'"design_id": "([0-9a-f]{16})"', text))
    return found | {case["design"][:16] for case in rule_v4_2.load_cases()}


def free_designs():
    used = used_designs()
    with (ROOT / "data/processed/design_sources.csv").open(encoding="utf-8") as handle:
        shas = [row["sha256"] for row in csv.DictReader(handle)]
    return sorted({sha for sha in shas if sha[:16] not in used})


def colours():
    """Mỗi hex chuẩn một lần, kèm mã kiểu áo và tên màu đầu tiên có hex đó."""
    seen = {}
    for code, names in standard_colors.load().items():
        for name, value in names.items():
            seen.setdefault(value, (code, name))
    return [(value, code, name) for value, (code, name) in seen.items()]


def _measure(job):
    sha, palette = job
    local_path = f"data/designs/{sha}.png"
    try:
        rgba = load_design.load_rgba(design_store.ensure(ROOT / local_path), max_side=MEASURE_SIDE)
    except ValueError:
        return []  # không tải được design: bỏ qua
    return [{"design_id": sha[:16], "local_path": local_path, "product_style": code, "color_name": name,
             "color_hex": value,
             "close": max(exposed.submerged_share(rgba, value, CLOSE_DELTA_E),
                          exposed.submerged_share(rgba, value, CLOSE_LIGHTNESS, "lightness"))}
            for value, code, name in palette]


def page(folder=FOLDER):
    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    designs, palette = free_designs(), colours()
    with ProcessPoolExecutor() as pool:
        candidates = [c for found in pool.map(_measure, [(sha, palette) for sha in designs]) for c in found]
    pairs = select(candidates, QUOTA)
    (folder / "images").mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rating_pairs.render_image(pair, folder)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (folder / "index.html").write_text(rating_pairs.render_page(pairs, "cham_trace_v0_5"), encoding="utf-8")
    measured = len({c["design_id"] for c in candidates})
    print(f"design chưa dùng {len(designs)}, đo được {measured}, hex {len(palette)}, cặp {len(pairs)} → "
          f"{folder / 'index.html'}")


def _read_pairs(folder):
    return [json.loads(line) for line in (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]


def mockup_page(source=FOLDER, folder=MOCKUP_FOLDER):
    from training.datasets import standard_mockups

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    table = standard_mockups.rows()
    palette = [(value, "G5000", name) for name, value in standard_colors.load()["G5000"].items() if name in table]
    kept = keep_on_mockup(_read_pairs(source), table)
    with ProcessPoolExecutor() as pool:
        kept = [p | {"close": m["close"]} for p, found in zip(kept, pool.map(
                    _measure, [(Path(p["local_path"]).stem, [(p["color_hex"], "G5000", p["color_name"])]) for p in kept]))
                for m in found]
        designs = free_designs()
        candidates = [c for found in pool.map(_measure, [(sha, palette) for sha in designs]) for c in found]
    pairs = [_strip(p) for p in kept] + top_up(kept, candidates, QUOTA_MOCKUP)
    for pair in pairs:
        standard_mockups.compose(design_store.ensure(ROOT / pair["local_path"]), pair["color_name"],
                                 folder / "images" / f"{pair['pair_id']}.png", table=table)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    for rater in RATERS:
        (folder / f"index-{rater}.html").write_text(
            rating_pairs.render_page(pairs, f"trace_v0_5_{rater.replace('-', '_')}"), encoding="utf-8")
    groups = {name: sum(group_of(p["close"]) == name for p in kept) for name in QUOTA_MOCKUP}
    print(f"giữ {len(kept)} cặp bản đầu {groups}, thêm {len(pairs) - len(kept)} từ {len(designs)} design chưa dùng, "
          f"tổng {len(pairs)} → {folder}")


def bestseller_palette(scope, standard, mockups, mockup_style=MOCKUP_STYLE, priority=GROUP_PRIORITY):
    """([(hex, mã kiểu áo, màu)], {(loại áo, màu): lý do bỏ}) cho các cặp (loại áo, màu) bán chạy.

    Giữ khi loại áo có mã trong bảng màu chuẩn (lấy mã đầu), màu có hex chuẩn ở mã đó, có mockup chuẩn, và hex trùng
    hex của mockup (mockup tô theo hex của mockup_style). Màu bán chạy ở nhiều loại áo chỉ giữ loại áo đứng trước
    trong priority."""
    from training.datasets import standard_colors

    def rank(item):
        group, name = item
        return (name, priority.index(group) if group in priority else len(priority), group)

    palette, skipped, kept = [], {}, set()
    for group, name in sorted(scope, key=rank):
        if name in kept:
            continue
        codes = standard_colors.PRODUCT_STYLES.get(group)
        value = standard.get(codes[0], {}).get(name) if codes else None
        if value is None:
            skipped[(group, name)] = "loại áo chưa có bảng màu chuẩn" if not codes else "màu chưa có hex chuẩn"
        elif name not in mockups:
            skipped[(group, name)] = "chưa có mockup chuẩn"
        elif standard.get(mockup_style, {}).get(name) != value:
            skipped[(group, name)] = f"hex khác mockup {mockup_style}"
        else:
            palette.append((value, codes[0], name))
            kept.add(name)
    return palette, skipped


def trace_designs(folder=FOLDER):
    """Design (mã băm đủ) của các bản trace-v0.5 chưa ai chấm: dùng lại được khi dựng lại bộ test."""
    found = set()
    for path in (folder / "pairs.jsonl", folder / "mockup" / "pairs.jsonl"):
        if path.exists():
            found |= {Path(p["local_path"]).stem for p in _read_pairs(path.parent)}
    return found


def bestseller_page(folder=BESTSELLER_FOLDER):
    from training.datasets import popular_scope, standard_mockups

    if (folder / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    for rater in RATERS:
        if (FOLDER / "mockup" / f"{rater}.csv").exists():
            raise SystemExit("Đã có người chấm bản mockup cũ; hỏi người trước khi bỏ bản đó.")
    table = standard_mockups.rows()
    palette, skipped = bestseller_palette(popular_scope.load_scope(), standard_colors.load(), table)
    designs = sorted(set(free_designs()) | trace_designs())
    with ProcessPoolExecutor() as pool:
        candidates = [c for found in pool.map(_measure, [(sha, palette) for sha in designs]) for c in found]
    pairs = select(candidates, QUOTA_BESTSELLER, MAX_PER_HEX_BESTSELLER)
    for pair in pairs:
        standard_mockups.compose(design_store.ensure(ROOT / pair["local_path"]), pair["color_name"],
                                 folder / "images" / f"{pair['pair_id']}.png", table=table)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    for rater in RATERS:
        (folder / f"index-{rater}.html").write_text(
            rating_pairs.render_page(pairs, f"trace_v0_5_ban_chay_{rater.replace('-', '_')}"), encoding="utf-8")
    groups = {name: sum(group_of(c["close"]) == name for c in candidates) for name in QUOTA_BESTSELLER}
    print(f"màu bán chạy dùng được {len(palette)} (bỏ {len(skipped)}: "
          + "; ".join(f"{g} {n}: {why}" for (g, n), why in skipped.items()) + ")")
    print(f"design {len(designs)}, ứng viên theo nhóm {groups}, chọn {len(pairs)} cặp, "
          f"{len({p['color_hex'] for p in pairs})} hex → {folder}")


DISAGREEMENT_TEMPLATE = Path(__file__).with_name("new_trace_lech.html")


def disagreements(pairs, first, second):
    """Cặp hai người chấm khác nhau, lệch ngược hẳn (Hợp ↔ Không hợp) trước, rồi lệch một bậc; giữ thứ tự cặp.

    first, second: {cặp: (nhãn, ghi chú)}."""
    rows = []
    for p in pairs:
        pair_id = p["pair_id"]
        if pair_id not in first or pair_id not in second or first[pair_id][0] == second[pair_id][0]:
            continue
        kind = "nguoc" if {first[pair_id][0], second[pair_id][0]} == {"hop", "khong_hop"} else "mot_bac"
        rows.append({"id": pair_id, "kind": kind, "color": p["color_name"], "style": p["product_style"],
                     "first": first[pair_id][0], "first_note": first[pair_id][1],
                     "second": second[pair_id][0], "second_note": second[pair_id][1]})
    return sorted(rows, key=lambda row: row["kind"] != "nguoc")


def disagreement_page(folder=BESTSELLER_FOLDER):
    """Trang xem cặp lệch (lech.html) cạnh images/ của bộ test; trọng tài chọn nhãn cuối, xuất trong-tai.csv."""
    def answers(rater):
        with (folder / f"{rater}.csv").open(encoding="utf-8") as handle:
            return {row["pair_id"]: (row["verdict"], (row.get("note") or "").strip())
                    for row in csv.DictReader(handle) if row["verdict"]}

    rows = disagreements(_read_pairs(folder), *(answers(rater) for rater in RATERS))
    page = DISAGREEMENT_TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(rows, ensure_ascii=False))
    (folder / "lech.html").write_text(page, encoding="utf-8")
    print(f"{len(rows)} cặp lệch ({sum(r['kind'] == 'nguoc' for r in rows)} ngược hẳn) → {folder / 'lech.html'}")


def designer_page(folder=BESTSELLER_FOLDER):
    """Trang chấm mù cho designer (người chấm thứ hai đúng review 12/12, thay Fable): chỗ lưu riêng, không có nhãn hay ghi
    chú của ai, không có kết quả agent."""
    page = rating_pairs.render_page(_read_pairs(folder), "trace_v0_5_ban_chay_designer")
    (folder / "index-designer.html").write_text(page, encoding="utf-8")
    print(f"trang designer → {folder / 'index-designer.html'}; chỉ gửi trang này và thư mục images/")


def kappa_by_group(first, second, groups):
    """Mỗi nhóm chọn cặp (nguy, giua, ro) một dòng: số cặp, cùng nhãn, kappa. Ca khó là chỗ đáp án cần vững nhất."""
    lines = []
    for name in GROUPS:
        ids = [k for k, group in groups.items() if group == name and k in first and k in second]
        if not ids:
            lines.append(f"  {name}: 0 cặp")
            continue
        same = sum(first[k] == second[k] for k in ids)
        kappa = cohen_kappa({k: first[k] for k in ids}, {k: second[k] for k in ids})
        lines.append(f"  {name}: {len(ids)} cặp, cùng nhãn {same} ({same / len(ids):.0%}), kappa "
                     + ("chưa tính được" if kappa is None else f"{kappa:.2f}"))
    return lines


def pair_groups(pairs):
    """{cặp: nhóm} đo lại từ design và hex (pairs.jsonl không ghi số đo để trang chấm không lộ)."""
    jobs = [(Path(p["local_path"]).stem, [(p["color_hex"], p["product_style"], p["color_name"])]) for p in pairs]
    with ProcessPoolExecutor() as pool:
        found = list(pool.map(_measure, jobs))
    return {p["pair_id"]: group_of(m[0]["close"]) for p, m in zip(pairs, found) if m}


def agree(folder=MOCKUP_FOLDER):
    from training.backtracking import analyze_ratings

    answers = [analyze_ratings.parse_answers((folder / f"{rater}.csv").read_text(encoding="utf-8")) for rater in RATERS]
    pairs = _read_pairs(folder)
    print("\n".join(agreement_report(pairs, *answers)))
    print("Theo nhóm chọn cặp:\n" + "\n".join(kappa_by_group(*answers, pair_groups(pairs))))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("page", "mockup", "ban-chay", "agree", "lech", "designer"))
    parser.add_argument("--folder", type=Path, default=BESTSELLER_FOLDER, help="thư mục của bản cần tính kappa (agree)")
    args = parser.parse_args()
    if args.command == "agree":
        agree(args.folder)
    elif args.command == "lech":
        disagreement_page(args.folder)
    elif args.command == "designer":
        designer_page(args.folder)
    else:
        {"page": page, "mockup": mockup_page, "ban-chay": bestseller_page}[args.command]()


if __name__ == "__main__":
    main()
