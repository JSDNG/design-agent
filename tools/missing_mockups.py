"""Màu trong bảng màu chuẩn chưa có mockup trơn: ca khó của các màu này không gửi GPT, cần đi tạo mockup.

Chạy từ gốc repo:
    python -m tools.missing_mockups            # in danh sách
    python -m tools.missing_mockups --write    # ghi docs/data/mau-chua-co-mockup.md

Màu dùng được mockup khi có mockup cùng tên hoặc mockup màu khác lệch màu vải ΔE ≤ mockup.MAX_SHARED_DELTA (như
agent). Thêm mockup mới: đặt ảnh mặt trước vào data/mockups/, thêm một dòng vào configs/mockups.csv, chạy lại lệnh.
"""

import argparse
from pathlib import Path

from agents.color_classifier import mockup
from tools.color_analysis import garment_hex
from training.datasets import hex_table, popular_scope

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/data/mau-chua-co-mockup.md"


def missing(scope, references, mockups, bestsellers):
    """[{name, hex, styles, nearest, delta, bestseller}] màu không tìm được mockup, theo tên màu rồi hex.

    Cùng tên màu có thể khác hex giữa các kiểu áo (CARDINAL RED áo 5000 #c41e3a, áo khác #8a1538): mỗi hex xét riêng."""
    groups = {}
    for style, name in sorted(scope):
        values = references(style).get(name)
        if values:
            groups.setdefault((name, garment_hex.representative(values)), []).append(style)
    found = []
    for (name, value), styles in sorted(groups.items()):
        if mockups.find(name, value) is not None:
            continue
        delta, nearest = min((garment_hex.delta_e(value, mockups.hexes[other]), other) for other in mockups.hexes)
        found.append({"name": name, "hex": value, "styles": styles, "nearest": nearest, "delta": delta,
                      "bestseller": any((style, name) in bestsellers for style in styles)})
    return found


def render(rows):
    lines = ["# Màu chưa có mockup trơn", "",
             "> Sinh bằng `python -m tools.missing_mockups --write`; không sửa tay. GPT chỉ xem design trên mockup trơn, nên",
             "> ca khó của các màu dưới đây **không gửi GPT** (code vẫn đo và quyết ca rõ). Cần đi tạo mockup mặt trước cho",
             "> từng màu, cùng kiểu chụp với bộ Gildan 5000, đúng màu vải theo hex chuẩn; xong thì đặt vào `data/mockups/`,",
             "> thêm dòng vào `configs/mockups.csv` và chạy lại lệnh.", "",
             "> Cùng tên màu có thể khác hex giữa các kiểu áo; khi đó mỗi hex một dòng, chỉ kiểu áo ghi ở dòng đó thiếu mockup.",
             "", f"Tổng: {len(rows)} màu; thuộc nhóm bán chạy: {sum(r['bestseller'] for r in rows)}.", "",
             "| Màu | Hex chuẩn | Kiểu áo có màu này | Bán chạy | Mockup gần nhất hiện có (ΔE) |",
             "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (not r["bestseller"], r["name"])):
        lines.append(f"| {r['name']} | `{r['hex']}` | {', '.join(r['styles'])} | {'có' if r['bestseller'] else 'không'} | "
                     f"{r['nearest']} ({r['delta']:.1f}) |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help=f"ghi {OUT.relative_to(ROOT)}")
    args = parser.parse_args()
    rows = missing(hex_table.scope(), hex_table.load, mockup.load_set(hex_table.load(mockup.STYLE)),
                   popular_scope.load_scope())
    text = render(rows)
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print(f"{len(rows)} màu → {OUT}")
    else:
        print(text)


if __name__ == "__main__":
    main()
