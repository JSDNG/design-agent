"""Tạo docs/data/mau-ban-chay-theo-loai-ao.md từ file gốc đơn đã fulfill.

Chạy từ gốc repo: python3 training/datasets/build_popular_colors.py
"""

import re
from pathlib import Path
from typing import NamedTuple

import base_source as base
import hex_table
import standard_colors
from color_names import NAMES

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "docs/data/mau-ban-chay-theo-loai-ao.md"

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


def make_color_normalizer(names=NAMES):
    """Hàm gom các cách viết tên màu thô về một tên trong danh sách; không khớp → None."""
    squashed = {re.sub("[^A-Z]", "", name): name for name in names}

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


def hex_cells(references, color, style_codes):
    """(ô Hex, ô Kiểu áo Gildan) của một màu trong bảng."""
    return ", ".join(references.get(color, [])) or "chưa có", ", ".join(style_codes) or "—"


def main():
    normalize = make_color_normalizer()
    totals = base.color_totals(base.load_rows(), normalize, UNMATCHED)
    standard = standard_colors.load()

    summary = summarize(totals)
    body, scope, missing = [], set(), []
    for group, colors in summary.listed.items():
        references = hex_table.load(group)
        codes = standard_colors.PRODUCT_STYLES.get(group)
        total = sum(colors.values())
        body.append(f"\n## {group} — {total:,} đơn\n")
        body.append(f"Bảng chuẩn: Gildan {', '.join(codes)}.\n" if codes else "Chưa có trong bảng chuẩn.\n")
        body.append("| # | Màu | Số đơn | % | Cộng dồn % | Hex | Kiểu áo Gildan |\n|---|---|---|---|---|---|---|")
        cumulative = rank = 0
        for color, qty in colors.most_common():
            if color == UNMATCHED:
                continue
            if cumulative >= COVERAGE * total:
                break
            rank += 1
            cumulative += qty
            scope.add(color)
            if not references.get(color):
                missing.append(f"{color} ({group})")
            hexes, styles = hex_cells(references, color, standard_colors.styles_with(standard, group, color))
            body.append(f"| {rank} | {color} | {qty:,} | {100 * qty / total:.1f} | "
                        f"{100 * cumulative / total:.1f} | {hexes} | {styles} |")
        if colors[UNMATCHED]:
            body.append(f"\nChưa khớp tên chuẩn: {colors[UNMATCHED]:,} đơn ({100 * colors[UNMATCHED] / total:.1f}%).")

    header = [
        "# Màu áo bán chạy theo loại áo\n",
        "> **Chưa nghiệm thu.** Tạo bằng `training/datasets/build_popular_colors.py`. "
        "Nguồn và giới hạn: [Nguồn dữ liệu](nguon-du-lieu.md).\n",
        "Số đơn đã fulfill. Mỗi loại giữ các màu cộng dồn tới 90% số đơn. Bảng này chỉ để tham khảo khi học "
        "(chọn ca, xếp ưu tiên); agent nhận mọi kiểu áo × màu trong "
        "[bảng màu chuẩn](nguon-du-lieu.md#bảng-màu-chuẩn).\n",
        "Cột Hex dò theo [bảng màu chuẩn](nguon-du-lieu.md#bảng-màu-chuẩn) của loại áo.",
    ]
    footer = [
        "\n## Tổng hợp\n",
        f"- Tổng đơn: {summary.apparel:,}.",
        f"- Số màu vào phạm vi: {len(scope)}.",
        f"- Chưa có hex chuẩn: {len(missing)} cặp loại áo × màu ({', '.join(missing) or 'không'}).",
        f"- Nhóm dưới {MIN_GROUP_QTY} đơn, không đưa vào phạm vi: "
        f"{', '.join(f'{g} ({q:,} đơn)' for g, q in summary.small_groups.items()) or 'không'}.",
        f"- Không nhận diện được kiểu, không tính vào tổng áo: {summary.unrecognised:,}.",
    ]
    OUT_PATH.write_text("\n".join(header + body + footer) + "\n", encoding="utf-8")
    print(f"apparel={summary.apparel} colors={len(scope)} missing={missing}")

if __name__ == "__main__":
    main()
