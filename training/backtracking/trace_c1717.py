"""Bộ test Comfort Colors trace-c1717-v0.1 (B2b cho C1717, Fable chốt 16/12/2026 trong
docs/phases/training-lai-theo-bang-mau-chuan.md, mục "B2b cho Comfort Colors C1717").

Chạy từ gốc repo, theo thứ tự:
    python -m training.backtracking.trace_c1717 download  # chọn 260 link design Comfort Colors mới và tải (chạy lại được)
    python -m training.backtracking.trace_c1717 build     # chọn 182 cặp + lô bù 28 cặp, dựng ảnh mockup C1717, hai trang chấm mù
    python -m training.backtracking.trace_c1717 agree     # sau khi có nguoi-1.csv, nguoi-2.csv: kappa theo nhóm (mốc 0,6)
    python -m training.backtracking.trace_c1717 lech      # trang cặp lệch cho người thứ ba, xuất trong-tai.csv
    python -m training.backtracking.trace_c1717 lo-bu     # chỉ khi nhãn cuối của bộ chính có dưới 50 ca Không hợp

Design: mặt trước của loại áo Comfort Colors Tee trong file đơn bán chạy, chưa tải về dự án và không phải design của các
ca đã có nhãn; thứ tự cố định theo mã băm link, ghi urls.txt lần đầu. Lúc dựng bỏ design trùng nội dung với design đã
dùng ở bất kỳ đâu (new_trace.used_designs) và design gần trùng hình nhau (dHash 64 bit, lệch ≤ NEAR_BITS bit).

Cặp: mỗi design một cặp. Ô (màu, nhóm) theo main_cells: mỗi màu một cặp Rất nguy và một cặp Nguy cao; 56 màu xếp theo
L* của hex, màu thứ lẻ một cặp Nguy vừa, thứ chẵn một cặp Giữa; mỗi màu bán chạy một cặp Rõ. Ô có ít ứng viên nhất được
chọn trước, trong ô xếp theo mã băm; ô hết ứng viên thì lùi nhóm liền dưới của cùng màu, ghi vào manifest.json. Lô bù
(lo_bu/, mã ccb-NNN) chọn cùng lúc, từ design khác, khoá tới khi lo-bu cho mở. Số đo và nhóm chỉ ở manifest.json, không
ở pairs.jsonl hay trang chấm.
"""

import argparse
import collections
import csv
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from training.backtracking import new_trace, rating_pairs, trace_v0_6
from training.datasets import design_store, popular_scope, standard_colors

ROOT = Path(__file__).resolve().parents[2]
VERSION = "trace-c1717-v0.1"
FOLDER = ROOT / "data/evaluation/cham_trace_c1717_v0.1"
RESERVE = "lo_bu"
STYLE = "C1717"
SHIRT = "Comfort Colors Tee"  # tên loại áo trong file đơn
CASE_FILES = [ROOT / "data/processed" / f"{name}.csv" for name in ("ca_hop", "ca_khong_hop", "ca_can_nhac")]
DOWNLOAD_COUNT = 260  # người dùng rút từ 900 (16/12/2026): đủ 210 cặp, chấp nhận vài ô lùi nhóm
# Từ cao xuống thấp: thứ tự này là thứ tự lùi nhóm khi ô hết ứng viên. 5–20% không thuộc nhóm nào.
GROUPS = {"rat_nguy": (0.8, 1.01), "nguy_cao": (0.65, 0.8), "nguy_vua": (0.5, 0.65), "giua": (0.2, 0.5),
          "ro": (0.0, 0.05)}
PREFIX, RESERVE_PREFIX = "cc", "ccb"
NOT_SUITABLE_TARGET = 50
NEAR_BITS = 6
HASH_SIDE = 256


def lightness(value):
    from tools.color_analysis.garment_hex import lightness as measure

    return measure(value)


def _order(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main_cells(palette, bestsellers):
    """{(màu, nhóm): số cặp} của bộ chính: 56 Rất nguy, 56 Nguy cao, 28 Nguy vừa, 28 Giữa, 14 Rõ."""
    cells = {}
    for name in palette:
        cells[(name, "rat_nguy")] = 1
        cells[(name, "nguy_cao")] = 1
    for rank, name in enumerate(sorted(palette, key=lambda n: (lightness(palette[n]), n))):
        cells[(name, "nguy_vua" if rank % 2 == 0 else "giua")] = 1  # rank 0 là màu thứ nhất (lẻ)
    for name in sorted(bestsellers):
        if name in palette:
            cells[(name, "ro")] = 1
    return cells


def reserve_cells(bestsellers):
    """Lô bù: mỗi màu bán chạy một cặp Rất nguy và một cặp Nguy cao."""
    return {(name, group): 1 for name in sorted(bestsellers) for group in ("rat_nguy", "nguy_cao")}


def _lower(group):
    names = list(GROUPS)
    index = names.index(group) + 1
    return names[index] if index < len(names) else None


def select_cells(candidates, cells, prefix, used=()):
    """(cặp, manifest). Mỗi design một lần, không dùng design trong used. Lặp: ô còn thiếu có ít ứng viên chưa dùng nhất
    được chọn trước (hoà thì theo mã băm ô), lấy ứng viên đầu theo mã băm; ô hết ứng viên thì chuyển một cặp sang nhóm
    liền dưới của cùng màu (ghi fallbacks), hết nhóm thì ghi missing. pair_id <prefix>-NNN theo mã băm."""
    by_cell = collections.defaultdict(list)
    for item in candidates:
        group = new_trace.group_of(item["close"], GROUPS)
        if group:
            by_cell[(item["color_name"], group)].append(item)
    for items in by_cell.values():
        items.sort(key=lambda c: _order(f"{c['design_id']}|{c['color_hex']}"))

    need, used = dict(cells), set(used)
    picked, fallbacks, missing = [], [], []
    while any(need.values()):
        def free(cell):
            return sum(item["design_id"] not in used for item in by_cell.get(cell, ()))

        open_cells = [cell for cell, count in need.items() if count]
        cell = min(open_cells, key=lambda k: (free(k), _order(f"{k[0]}|{k[1]}")))
        need[cell] -= 1
        item = next((c for c in by_cell.get(cell, ()) if c["design_id"] not in used), None)
        if item:
            used.add(item["design_id"])
            picked.append((item, cell[1]))
            continue
        lower = _lower(cell[1])
        if lower:
            need[(cell[0], lower)] = need.get((cell[0], lower), 0) + 1
            fallbacks.append({"color": cell[0], "from": cell[1], "to": lower})
        else:
            missing.append({"color": cell[0], "group": cell[1]})

    picked.sort(key=lambda p: _order(f"{prefix}|{p[0]['design_id']}|{p[0]['color_hex']}"))
    pairs, groups = [], {}
    for n, (item, group) in enumerate(picked, start=1):
        pair_id = f"{prefix}-{n:03d}"
        pairs.append({k: v for k, v in item.items() if k != "close"} | {"pair_id": pair_id})
        groups[pair_id] = group
    return pairs, {"groups": groups, "fallbacks": fallbacks, "missing": missing}


def image_hash(path):
    """dHash 64 bit của design đặt trên nền xám (phần trong suốt thành xám), để bắt design gần trùng hình."""
    from PIL import Image

    from tools.image_analysis import load_design

    rgba = Image.fromarray(load_design.load_rgba(path, max_side=HASH_SIDE))
    flat = Image.new("RGBA", rgba.size, (128, 128, 128, 255))
    flat.alpha_composite(rgba)
    pixels = list(flat.convert("L").resize((9, 8), Image.Resampling.BILINEAR).getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (pixels[row * 9 + col] < pixels[row * 9 + col + 1])
    return bits


def drop_near_duplicates(shas, hashes, max_bits=NEAR_BITS):
    """Giữ design đầu (theo thứ tự shas) trong mỗi nhóm gần trùng hình; design không có mã hình thì giữ."""
    kept, seen = [], []
    for sha in shas:
        value = hashes.get(sha)
        if value is not None and any(bin(value ^ other).count("1") <= max_bits for other in seen):
            continue
        kept.append(sha)
        if value is not None:
            seen.append(value)
    return kept


def pick_urls(rows, known, count):
    return trace_v0_6.pick_urls(rows, known, count, shirts=(SHIRT,))


def case_urls(paths=CASE_FILES):
    """Link design (mặt trước, mặt sau) của các ca đã có nhãn: không lấy lại vào bộ test."""
    found = set()
    for path in paths:
        if path.exists():
            with path.open(encoding="utf-8-sig") as handle:
                found |= {row[side] for row in csv.DictReader(handle) for side in ("design_front", "design_back")}
    return found - {""}


def chosen_urls(folder=FOLDER, count=DOWNLOAD_COUNT):
    path = folder / "urls.txt"
    if path.exists():
        return path.read_text(encoding="utf-8").split()
    with trace_v0_6.ORDERS.open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    urls = pick_urls(rows, set(design_store.load_sources().values()) | case_urls(), count)
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{url}\n" for url in urls), encoding="utf-8")
    return urls


def designs(folder=FOLDER):
    """Mã băm đủ của design trong urls.txt đã tải, bỏ design đã dùng ở nơi khác và design gần trùng hình nhau."""
    by_url = {url: sha for sha, url in design_store.load_sources().items()}
    used = new_trace.used_designs()
    shas = sorted({by_url[url] for url in chosen_urls(folder) if url in by_url}, key=_order)
    shas = [sha for sha in shas if sha[:16] not in used]
    with ProcessPoolExecutor() as pool:
        hashes = dict(zip(shas, pool.map(_hash_or_none, shas)))
    return drop_near_duplicates(shas, hashes)


def _hash_or_none(sha):
    try:
        return image_hash(ROOT / f"data/designs/{sha}.png")
    except (OSError, ValueError):
        return None


def palette_and_bestsellers():
    from training.datasets import standard_mockups

    table = standard_mockups.rows(STYLE)
    colors = {name: value for name, value in standard_colors.load()[STYLE].items() if name in table}
    bestsellers = {name for group, name in popular_scope.load_scope() if group == SHIRT} & set(colors)
    return colors, bestsellers, table


def _write_set(folder, pairs, manifest, table, pages, store):
    from training.datasets import standard_mockups

    for pair in pairs:
        standard_mockups.compose(design_store.ensure(ROOT / pair["local_path"]), pair["color_name"],
                                 folder / "images" / f"{pair['pair_id']}.png", style=STYLE, table=table)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
                                        encoding="utf-8")
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if pages:
        write_pages(folder, store)


def write_pages(folder, store):
    pairs = new_trace._read_pairs(folder)
    for rater in new_trace.RATERS:
        (folder / f"index-{rater}.html").write_text(
            rating_pairs.render_page(pairs, f"{store}_{rater.replace('-', '_')}"), encoding="utf-8")


def _summary(manifest):
    return dict(collections.Counter(manifest["groups"].values()))


def build(folder=FOLDER):
    reserve = folder / RESERVE
    if (folder / "pairs.jsonl").exists() or (reserve / "pairs.jsonl").exists():
        raise SystemExit(f"Đã có {folder}; không tạo lại để câu trả lời không lệch cặp.")
    colors, bestsellers, table = palette_and_bestsellers()
    found = designs(folder)
    palette = [(value, STYLE, name) for name, value in colors.items()]
    with ProcessPoolExecutor() as pool:
        candidates = [c for measured in pool.map(new_trace._measure, [(sha, palette) for sha in found])
                      for c in measured]
    pairs, manifest = select_cells(candidates, main_cells(colors, bestsellers), PREFIX)
    extra, extra_manifest = select_cells(candidates, reserve_cells(bestsellers), RESERVE_PREFIX,
                                         {p["design_id"] for p in pairs})
    for data in (manifest, extra_manifest):
        data |= {"version": VERSION, "designs": len(found), "candidates": len(candidates)}
    _write_set(folder, pairs, manifest, table, pages=True, store="trace_c1717_v0_1")
    _write_set(reserve, extra, extra_manifest, table, pages=False, store="trace_c1717_v0_1_lo_bu")
    print(f"màu {len(colors)}, bán chạy {len(bestsellers)}, design {len(found)}, ứng viên {len(candidates)}")
    print(f"bộ chính {len(pairs)} cặp {_summary(manifest)}, lùi nhóm {len(manifest['fallbacks'])}, "
          f"thiếu {len(manifest['missing'])} → {folder}")
    print(f"lô bù {len(extra)} cặp {_summary(extra_manifest)} (khoá, chưa có trang chấm) → {reserve}")
    if manifest["missing"] or extra_manifest["missing"]:
        print("Còn ô thiếu: tăng DOWNLOAD_COUNT, xoá pairs.jsonl, images/ và lo_bu/, chạy download rồi build lại.")


def final_labels(ids, first, second, arbiter):
    """({cặp: nhãn cuối}, [cặp chưa có nhãn cuối]). Hai người cùng nhãn thì lấy nhãn đó, lệch thì lấy nhãn trọng tài."""
    final, missing = {}, []
    for pair_id in ids:
        if pair_id in first and first.get(pair_id) == second.get(pair_id):
            final[pair_id] = first[pair_id]
        elif pair_id in arbiter:
            final[pair_id] = arbiter[pair_id]
        else:
            missing.append(pair_id)
    return final, missing


def _answers(path):
    from training.backtracking import analyze_ratings

    return analyze_ratings.parse_answers(path.read_text(encoding="utf-8")) if path.exists() else {}


def reserve_needed(folder=FOLDER):
    """(cần mở lô bù, số ca Không hợp theo nhãn cuối của bộ chính). Dừng khi còn cặp chưa có nhãn cuối."""
    ids = [p["pair_id"] for p in new_trace._read_pairs(folder)]
    first, second = (_answers(folder / f"{rater}.csv") for rater in new_trace.RATERS)
    final, missing = final_labels(ids, first, second, _answers(folder / "trong-tai.csv"))
    if missing:
        raise SystemExit(f"Còn {len(missing)} cặp chưa có nhãn cuối (chưa chấm đủ hoặc lệch chưa phân xử): "
                         + ", ".join(missing[:10]))
    count = sum(label == "khong_hop" for label in final.values())
    return count < NOT_SUITABLE_TARGET, count


def open_reserve(folder=FOLDER):
    """Mở cả lô bù (trang chấm mù như bộ chính) khi bộ chính có dưới 50 ca Không hợp. Phải làm trước khi chạy agent."""
    needed, count = reserve_needed(folder)
    if not needed:
        print(f"Bộ chính có {count} ca Không hợp (≥ {NOT_SUITABLE_TARGET}): không mở lô bù.")
        return
    write_pages(folder / RESERVE, "trace_c1717_v0_1_lo_bu")
    print(f"Bộ chính có {count} ca Không hợp: mở lô bù → {folder / RESERVE}. Chấm mù như bộ chính, trước khi chạy agent.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("download", "build", "agree", "lech", "lo-bu"))
    parser.add_argument("--workers", type=int, default=8, help="số luồng tải (download)")
    parser.add_argument("--lo-bu", action="store_true", help="agree / lech trên lô bù thay vì bộ chính")
    args = parser.parse_args()
    folder = FOLDER / RESERVE if args.lo_bu else FOLDER
    if args.command == "download":
        trace_v0_6.download(args.workers, FOLDER, urls=chosen_urls())
    elif args.command == "build":
        build()
    elif args.command == "agree":
        new_trace.agree(folder, GROUPS)
    elif args.command == "lech":
        new_trace.disagreement_page(folder)
    else:
        open_reserve()


if __name__ == "__main__":
    main()
