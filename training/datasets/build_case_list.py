"""Lọc file đơn raw thành CSV ca Hợp đủ thuộc tính, không tải file design. Quy tắc: docs/data/nguon-du-lieu.md.

Chạy từ gốc repo:
    python -m training.datasets.build_case_list                      # ghi data/processed/ca_hop.csv
    python -m training.datasets.build_case_list fetch r00012 ...     # chỉ tải file design của ca cần đo
CSV có link file in nên chỉ nằm trên máy (data/ không vào git). Cột mockup_check là nơi duy nhất ghi kết quả
xem mockup: dựng lại thì đọc từ bản cũ, sửa tay một dòng thành sleeve cũng được giữ.
"""

import argparse
import collections
import csv
import hashlib
import sys
from pathlib import Path

from training.datasets import base_source as base
from training.datasets import design_store

sys.path.insert(0, str(Path(__file__).parent))  # các script cũ import theo tên file
import build_hop_samples as hop  # noqa: E402
import build_popular_colors as popular  # noqa: E402
import hex_table  # noqa: E402
import popular_scope  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/processed/ca_hop.csv"
MOCKUPS = ROOT / "data/mockups/design"
TEAM = "dragon"  # file raw không có cột team; mặc định theo người triển khai.
COLUMNS = ["case_id", "team", "product_style", "color_name", "color_name_raw", "color_hex", "supplier_color_names",
           "order_count", "in_best_seller", "label", "label_source", "design_front", "design_back", "sample_mockup",
           "color_tone", "print_method", "mockup_check"]


def design_key(url):
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def cell(row, name):
    return row[name] if base.has_value(row[name]) else ""


def pick_color(row, normalize, hexes):
    """Màu lấy theo supplier_color_names (có thể là "Moss,MOSS(comfort)"); tên nào có hex chuẩn của loại áo thì lấy,
    không có thì theo color_norm. hexes(loại áo, màu) → [hex]."""
    for name in cell(row, "supplier_color_names").split(","):
        color = normalize(name) if name.strip() else None
        if color and hexes(row["shirt_type"], color):
            return color
    return normalize(row["color_norm"])


def group_rows(rows, normalize, hexes):
    """{(front, back, kiểu áo, màu): (số dòng raw đầu tiên, dòng đó, tổng qty_ff)}.

    File raw có thể tách một cặp thành nhiều dòng (ví dụ màu ghi "forest" và "forest green" cùng là FOREST GREEN),
    nên gộp trước rồi mới xét ngưỡng đơn.
    """
    groups = {}
    for number, row in enumerate(rows, start=1):
        front, back = cell(row, "design_front"), cell(row, "design_back")
        if not (front or back):
            continue
        key = (front, back, row["shirt_type"], pick_color(row, normalize, hexes) or "")
        first, first_row, orders = groups.get(key, (number, row, 0))
        groups[key] = (first, first_row, orders + int(row["qty_ff"]))
    return groups


def build(rows, normalize, scope, hexes, tone, sleeves, reviewed):
    """Một dòng cho mỗi design × kiểu áo × màu có tổng qty_ff từ MIN_SOLD. case_id là dòng raw đầu tiên của cặp.

    hexes(loại áo, màu) → [hex], tone(loại áo, màu) → tone màu áo; màu chưa có trong bảng chuẩn để trống.
    """
    cases = []
    for (front, back, style, color), (number, row, orders) in group_rows(rows, normalize, hexes).items():
        if orders < base.MIN_SOLD:
            continue
        key = design_key(front or back)
        check = "sleeve" if key in sleeves else "no_sleeve_seen" if key in reviewed else "not_reviewed"
        cases.append({
            "case_id": f"r{number:05d}",
            "team": TEAM,
            "product_style": style,
            "color_name": color,
            "color_name_raw": row["color_norm"],
            "color_hex": ";".join(hexes(style, color)),
            "supplier_color_names": cell(row, "supplier_color_names"),
            "order_count": orders,
            "in_best_seller": "yes" if (style, color) in scope else "no",
            "label": "hop",
            "label_source": f"fulfilled_orders_ge_{base.MIN_SOLD}",
            "design_front": front,
            "design_back": back,
            "sample_mockup": cell(row, "sample_mockup"),
            "color_tone": tone(style, color),
            "print_method": "DTF" if check == "sleeve" else "DTG",
            "mockup_check": check,
        })
    return sorted(cases, key=lambda c: c["case_id"])


def mockup_results(cases):
    """({design_key in tay áo}, {design_key đã xem}) từ cột mockup_check."""
    sleeves, reviewed = set(), set()
    for case in cases:
        if case["mockup_check"] == "not_reviewed":
            continue
        key = design_key(case["design_front"] or case["design_back"])
        reviewed.add(key)
        if case["mockup_check"] == "sleeve":
            sleeves.add(key)
    return sleeves, reviewed


def read_cases(path=OUT):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_cases(cases, path=OUT):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(cases)


def fetch(case_ids):
    by_id = {c["case_id"]: c for c in read_cases()}
    unknown = [i for i in case_ids if i not in by_id]
    if unknown:
        raise ValueError(f"Không có ca: {', '.join(unknown)}")
    hop.DESIGNS.mkdir(parents=True, exist_ok=True)
    for case_id in case_ids:
        for side in ("design_front", "design_back"):
            url = by_id[case_id][side]
            if not url:
                continue
            if not hop.allowed_url(url):
                print(f"{case_id} {side}: máy chủ không được phép")
                continue
            body, error = hop.fetch(url)
            if error:
                print(f"{case_id} {side}: tải lỗi ({error})")
                continue
            sha = hashlib.sha256(body).hexdigest()
            path = hop.DESIGNS / f"{sha}.png"
            path.write_bytes(body)
            design_store.record(sha, url)
            print(f"{case_id} {side}: {path.relative_to(ROOT)}")


def fetch_row(case_id):
    """Tải file design và mockup của một dòng, trả về (dòng, {mặt: đường dẫn})."""
    fetch([case_id])
    case = next(c for c in read_cases() if c["case_id"] == case_id)
    sources = {url: sha for sha, url in design_store.load_sources().items()}
    paths = {side: hop.DESIGNS / f"{sources[case[f'design_{side}']]}.png"
             for side in ("front", "back") if case[f"design_{side}"] in sources}
    return case, paths


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("fetch",))
    parser.add_argument("case_ids", nargs="*")
    args = parser.parse_args()
    try:
        if args.command:
            fetch(args.case_ids)
            return
        sleeves, reviewed = mockup_results(read_cases() if OUT.exists() else [])
        cases = build(base.load_rows(), popular.make_color_normalizer(), popular_scope.load_scope(popular.OUT_PATH),
                      hex_table.hexes, hex_table.tone, sleeves, reviewed)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    write_cases(cases)
    for column in ("in_best_seller", "color_tone", "print_method", "mockup_check"):
        print(column, dict(collections.Counter(c[column] or "(trống)" for c in cases)))
    print(f"cases={len(cases)} file={OUT}")


if __name__ == "__main__":
    main()
