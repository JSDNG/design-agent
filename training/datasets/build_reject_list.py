"""Ghi data/processed/ca_khong_hop.csv và ca_can_nhac.csv: design × màu mà người và Fable cùng chấm Không hợp / Cân nhắc.

Chạy từ gốc repo, sau mỗi đợt chấm: python -m training.datasets.build_reject_list
Đọc mọi trang trong data/evaluation/relabel/ có đủ answers.csv (người) và answers-fable.csv. File người xuất từ trang
(trong .playwright-mcp hoặc Downloads) được chép vào đúng trang nếu mới hơn. Cặp đã bán từ MIN_SOLD đơn không tính.
Mỗi design × màu một dòng; cặp chấm nhiều lần (nhiều trang) thì mọi lần của cả hai bên đều phải cùng nhãn, nên một cặp
không thể vừa ở file này vừa ở file kia. Cột lý do (reject_reason / consider_reason) là ghi chú của Fable.
Có link file in nên chỉ ở trên máy.
"""

import collections
import csv
import io
import shutil
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).parent))  # các script cũ import theo tên file
import base_source as base  # noqa: E402
import build_popular_colors as popular  # noqa: E402
import hex_table  # noqa: E402
import popular_scope  # noqa: E402

from training.backtracking import analyze_ratings, rating_pairs  # noqa: E402
from training.datasets import build_case_list, design_store  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "data/evaluation/relabel"
EXPORT_FOLDERS = (ROOT / ".playwright-mcp", Path.home() / "Downloads")
BASE_COLUMNS = [c for c in build_case_list.COLUMNS if c not in ("sample_mockup", "mockup_check")]


class RatedList(NamedTuple):
    path: Path
    prefix: str
    reason: str

    @property
    def columns(self):
        return BASE_COLUMNS + [self.reason]


LISTS = {
    "khong_hop": RatedList(ROOT / "data/processed/ca_khong_hop.csv", "k", "reject_reason"),
    "can_nhac": RatedList(ROOT / "data/processed/ca_can_nhac.csv", "c", "consider_reason"),
}
OUT = LISTS["khong_hop"].path


def parse(text):
    """{pair_id: nhãn}; chấp nhận pair_id ghi kèm đuôi ảnh."""
    return {key.strip().removesuffix(".png"): value for key, value in analyze_ratings.parse_answers(text).items()}


def parse_notes(text):
    """{pair_id: ghi chú}; ghi chú có dấu phẩy mà không đặt trong ngoặc kép vẫn lấy đủ."""
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))[1:]
    return {row[0].strip().removesuffix(".png"): ",".join(row[2:]).strip() for row in rows if row}


def agreed(pairs, mine, fable, label="khong_hop"):
    """Mỗi design × màu một cặp, chỉ khi mọi lần chấm của cả hai bên đều là label."""
    groups = collections.defaultdict(list)
    for pair in pairs:
        if pair["pair_id"] in mine and pair["pair_id"] in fable:
            groups[Path(pair["local_path"]).stem, pair["color_name"]].append(pair)
    return [found[0] for found in groups.values()
            if all(mine[p["pair_id"]] == fable[p["pair_id"]] == label for p in found)]


def build(pairs, sources, raw_rows, normalize, scope, hexes, tone, sleeves, label="khong_hop"):
    """Dòng CSV cùng cột với ca_hop.csv (trừ mockup). order_count là số đơn thật của cặp, dưới MIN_SOLD.

    hexes(loại áo, màu) → [hex], tone(loại áo, màu) → tone màu áo.
    """
    sold, designs = collections.Counter(), {}
    for row in raw_rows:
        front, back = build_case_list.cell(row, "design_front"), build_case_list.cell(row, "design_back")
        color = build_case_list.pick_color(row, normalize, hexes)
        for url in (front, back):
            if url:
                sold[url, color] += int(row["qty_ff"])
                designs.setdefault(url, (front, back))

    target, cases = LISTS[label], []
    for pair in pairs:
        sha = Path(pair["local_path"]).stem
        url, color, style = sources[sha], pair["color_name"], pair["product_style"]
        if sold[url, color] >= base.MIN_SOLD:
            continue
        front, back = designs.get(url, (url, ""))
        values = {
            "case_id": f"{target.prefix}-{sha[:16]}-{color.replace(' ', '_')}", "team": build_case_list.TEAM,
            "product_style": style,
            "color_name": color, "color_name_raw": "", "color_hex": ";".join(hexes(style, color)),
            "supplier_color_names": "", "order_count": sold[url, color],
            "in_best_seller": "yes" if (style, color) in scope else "no",
            "label": label, "label_source": "hand_and_fable_agree", "design_front": front, "design_back": back,
            "color_tone": tone(style, color),
            "print_method": "DTF" if build_case_list.design_key(front or back) in sleeves else "DTG",
            target.reason: pair.get("reason", ""),
        }
        cases.append({column: values[column] for column in target.columns})
    return sorted(cases, key=lambda c: c["case_id"])


def import_export(folder):
    """Chép bản xuất mới nhất của trang vào answers.csv nếu mới hơn bản đang có."""
    number = folder.name.split("-")[1]
    found = [path for base_folder in EXPORT_FOLDERS for path in base_folder.glob("rating*lai*")
             if path.suffix == ".csv" and path.stem.replace("-", "_").split("lai_")[-1].split(" ")[0] == number]
    target = folder / "answers.csv"
    newest = max(found, key=lambda p: p.stat().st_mtime, default=None)
    if newest and (not target.exists() or newest.stat().st_mtime > target.stat().st_mtime):
        shutil.copy(newest, target)


def load_pages():
    pairs, mine, fable, notes = [], {}, {}, {}
    for folder in sorted(PAGES.glob("page-*")):
        import_export(folder)
        files = (folder / "answers.csv", folder / "answers-fable.csv")
        if not all(f.exists() for f in files):
            print(f"{folder.name}: chưa đủ bài của cả hai, bỏ qua")
            continue
        pairs += rating_pairs.load_pairs(folder)
        mine |= parse(files[0].read_text(encoding="utf-8"))
        fable |= parse(files[1].read_text(encoding="utf-8"))
        notes |= parse_notes(files[1].read_text(encoding="utf-8"))
    return [{**p, "reason": notes.get(p["pair_id"], "")} for p in pairs], mine, fable


def write(target, cases):
    if len({c["case_id"] for c in cases}) != len(cases):
        raise ValueError(f"{target.path.name}: trùng case_id")
    before = set()
    if target.path.exists():
        before = {row["case_id"] for row in csv.DictReader(io.StringIO(target.path.read_text(encoding="utf-8-sig")))}
    with target.path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, target.columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(cases)
    after = {c["case_id"] for c in cases}
    print(f"{target.path.name}: {len(cases)} ca (thêm {len(after - before)}, bớt {len(before - after)})")


def main():
    pairs, mine, fable = load_pages()
    sleeves = build_case_list.mockup_results(build_case_list.read_cases())[0]
    sources, rows = design_store.load_sources(), base.load_rows()
    normalize, scope = popular.make_color_normalizer(), popular_scope.load_scope(popular.OUT_PATH)
    for label, target in LISTS.items():
        found = agreed(pairs, mine, fable, label)
        write(target, build(found, sources, rows, normalize, scope, hex_table.hexes, hex_table.tone, sleeves, label))


if __name__ == "__main__":
    main()
