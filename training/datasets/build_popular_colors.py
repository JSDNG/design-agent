"""Tạo docs/data/mau-ban-chay-6-thang.md từ CSV của sql/08-thong-ke-sach-v2.sql.

Chạy từ gốc repo: python3 training/datasets/build_popular_colors.py
"""

import collections
import csv
import re
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "training/datasets/supover-mau-ban-chay-6-thang-clean.csv"
HEX_PATH = ROOT / "docs/data/bang-mau-hex.md"
OUT_PATH = ROOT / "docs/data/mau-ban-chay-6-thang.md"

COVERAGE = 0.9
MIN_GROUP_QTY = 300
UNMATCHED = "(chưa khớp)"
OTHER = "Khác"

ALIASES = {
    "FOREST": "FOREST GREEN", "CRI": "CRIMSON", "SCHWARZ": "BLACK", "NOIR": "BLACK",
    "WEIß": "WHITE", "WEISS": "WHITE", "BLANC": "WHITE", "GRAY": "GREY",
}
NON_APPAREL = re.compile(
    r"mug|card|sticker|ornament|poster|tumbler|tote|hat|paper|plaque|\bskin\b|envelope|"  # \b: không khớp hãng "Rabbit Skins"
    r"bodysuit|keychain|ceramic", re.I)
# Mã style trong bang-mau-hex.md ứng với từng nhóm kiểu áo (chỉ các nhóm chính).
GROUP_STYLES = {
    "Comfort Colors 1717": {"C1717", "1717"},
    "Gildan 5000 tee": {"G5000", "5000"},
    "Gildan 18000 / Sweatshirt": {"G18000", "18000"},
    "Gildan 18500 / Hoodie": {"G18500", "18500"},
    "Gildan 5000B / Youth tee": {"G5000B", "5000B"},
}


def load_hex_table():
    """Trả về {tên màu: tập mã style có hex}; tập rỗng nghĩa là không có hex."""
    table, section = {}, ""
    for line in HEX_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line
        if not line.startswith("| ") or line.startswith("| Màu"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|", 3)]
        if section.startswith("## Bảng"):
            styles = set()
            for group in re.findall(r"\[FP-[^:\]]+: ([^\]]+)\]", cells[3]):
                styles.update(s.strip() for s in group.split(","))
            table[cells[0]] = (len(re.findall(r"#[0-9a-f]{6}", cells[3])), styles)
        elif section.startswith("## Màu không"):
            table[cells[0]] = (0, set())
    return table


def make_color_normalizer(table):
    squashed = {re.sub("[^A-Z]", "", name): name for name in table}

    def normalize(raw):
        text = re.sub(r"_[A-Z0-9]+(?=\(|$)", "", raw.upper().strip())
        candidates = [text, re.sub(r"\(.*?\)", "", text).strip()]
        candidates += re.findall(r"\((.*?)\)", text)
        candidates += re.split(r"\s[-–]\s|–|-", text)
        for candidate in candidates:
            key = re.sub("[^A-Z]", "", candidate.replace("GRAY", "GREY"))
            key = re.sub("COMFORTCOLORS?$|COMFORT$|COMFOR$", "", key)
            if key in squashed:
                return squashed[key]
            if key in ALIASES:
                return ALIASES[key]
        return None

    return normalize


def style_group(supplier_style, supover_style):
    """Gộp tên kiểu áo bằng từ khoá. None = không phải áo."""
    name = (supover_style if supover_style != "NULL" else supplier_style).lower()
    if NON_APPAREL.search(name):
        return None
    if re.search(r"5000b|youth t-?shirt|kids|youth.?s t|toddler|infant", name) \
            and "hoodie" not in name and "sweat" not in name:
        return "Gildan 5000B / Youth tee" if re.search(r"5000b|youth|kids", name) else "Toddler/Infant tee"
    rules = [
        (r"youth sweatshirt|18000b", "Gildan 18000B / Youth sweatshirt"),
        (r"youth hoodie|18500b", "Gildan 18500B / Youth hoodie"),
        (r"sf500|sf000", "Gildan SF fleece"),
        (r"tank", "Tank top"),
        (r"wash", "Wash tee"),
        (r"babytee|baby tee", "Baby tee"),
        (r"6014|long sleeve", "Long sleeve"),
        (r"1717|comfort", "Comfort Colors 1717"),
        # Hoodie phải đứng trước sweatshirt: "Hooded Sweatshirt" là hoodie.
        (r"hoodie|hooded|18500", "Gildan 18500 / Hoodie"),
        (r"sweat|18000", "Gildan 18000 / Sweatshirt"),
        (r"5000|gildan", "Gildan 5000 tee"),
        (r"t-?shirt|tee|^shirt$", "T-shirt (hãng không rõ)"),
    ]
    for pattern, group in rules:
        if re.search(pattern, name):
            return group
    return OTHER


class Summary(NamedTuple):
    listed: dict  # {nhóm: {màu: số lượng}}, xếp theo tổng giảm dần
    small_groups: dict  # {nhóm: tổng} dưới MIN_GROUP_QTY
    apparel: int
    unrecognised: int


def summarize(totals):
    """Tách nhóm được liệt kê, nhóm quá nhỏ và số lượng không nhận diện được kiểu."""
    sizes = {group: sum(colors.values()) for group, colors in totals.items()}
    unrecognised = sizes.pop(OTHER, 0)
    ranked = sorted(sizes, key=lambda group: -sizes[group])
    return Summary(
        listed={g: totals[g] for g in ranked if sizes[g] >= MIN_GROUP_QTY},
        small_groups={g: sizes[g] for g in ranked if sizes[g] < MIN_GROUP_QTY},
        apparel=sum(sizes.values()),
        unrecognised=unrecognised,
    )


def main():
    table = load_hex_table()
    normalize = make_color_normalizer(table)
    totals = collections.defaultdict(collections.Counter)
    with CSV_PATH.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            group = style_group(row["style_xuong"], row["style_supover"])
            if group:
                totals[group][normalize(row["mau"]) or UNMATCHED] += int(row["tong_qty"])

    summary = summarize(totals)
    body, scope, style_gaps = [], set(), []
    for group, colors in summary.listed.items():
        total = sum(colors.values())
        body.append(f"\n## {group} — {total:,} áo\n\n| # | Màu | Số lượng | % | Cộng dồn % | Hex |\n|---|---|---|---|---|---|")
        cumulative = rank = 0
        for color, qty in colors.most_common():
            if color == UNMATCHED:
                continue
            if cumulative >= COVERAGE * total:
                break
            rank += 1
            cumulative += qty
            scope.add(color)
            count, styles = table.get(color, (0, set()))
            body.append(f"| {rank} | {color} | {qty:,} | {100 * qty / total:.1f} | "
                        f"{100 * cumulative / total:.1f} | {count or 'null'} |")
            if group in GROUP_STYLES and not styles & GROUP_STYLES[group]:
                style_gaps.append(f"{group}: {color}")
        if colors[UNMATCHED]:
            body.append(f"\nChưa khớp tên chuẩn: {colors[UNMATCHED]:,} áo ({100 * colors[UNMATCHED] / total:.1f}%).")

    no_hex = sorted(c for c in scope if not table.get(c, (0,))[0])
    header = [
        "# Màu áo bán chạy theo kiểu áo, 07/06/2026 – 06/12/2026 (nguồn: đơn Supover)\n",
        "> **Chưa nghiệm thu.** Số liệu theo `training/datasets/sql/08-thong-ke-sach-v2.sql`, "
        "tạo bằng `training/datasets/build_popular_colors.py`. Giới hạn đã biết: xem [Data Cleaning](data-cleaning.md).\n",
        "**Cách lấy:** `order_items` → `orders` → `fulfillments` → `supplier_defines` (nối theo tên xưởng + variant) / `supover_skus`.\n",
        "**Lọc đơn:** `ref_status` ∈ {1 đang xử lý, 2 hoàn thành}, `fulfill_status` ≠ 5 (huỷ). Chỉ giữ áo. "
        "Mỗi kiểu giữ các màu cộng dồn tới 90% số lượng.\n",
        "Cột Hex: số hex tham chiếu trong [bang-mau-hex.md](bang-mau-hex.md), tính theo tên màu (mọi kiểu áo).",
    ]
    footer = [
        "\n## Tổng hợp\n",
        f"- Áo hợp lệ có màu: {summary.apparel:,}.",
        f"- Số màu vào phạm vi: {len(scope)}. Màu không có hex nào: {', '.join(no_hex) or 'không'}.",
        f"- Nhóm dưới {MIN_GROUP_QTY} áo, không đưa vào phạm vi: "
        f"{', '.join(f'{g} ({q:,} áo)' for g, q in summary.small_groups.items()) or 'không'}.",
        f"- Không nhận diện được kiểu, không tính vào tổng áo: {summary.unrecognised:,}.",
        f"\n## Cặp kiểu áo × màu chưa có hex đúng kiểu ({len(style_gaps)})\n",
        "Chỉ kiểm 5 nhóm kiểu áo lớn nhất.\n",
        *([f"- {gap}" for gap in style_gaps] or ["Không có."]),
    ]
    OUT_PATH.write_text("\n".join(header + body + footer) + "\n", encoding="utf-8")
    print(f"apparel={summary.apparel} colors={len(scope)} no_hex={no_hex}")
    print("style gaps:", style_gaps)


if __name__ == "__main__":
    main()
