"""Tạo bảng mockup chuẩn `configs/mockups.csv`: mỗi ảnh mặt trước một dòng, vùng in riêng của ảnh, nhóm vùng in.

Bộ mockup chuẩn: mỗi hãng một thư mục, mỗi màu một ảnh `<màu>-front.png` (áo trơn, nền trong suốt). Lệnh đo dáng áo
trong từng ảnh rồi đặt vùng in theo quy tắc rút từ mockup cũ (RULE). Ảnh cùng dáng áo ra cùng vùng in, cùng nhóm;
dáng khác thì nhóm khác. Vùng in cần sửa thì sửa thẳng dòng đó trong bảng và ghi `print_area_source`.

Chạy từ gốc repo:
    .venv/bin/python -m tools.mockup_table --mockups data/mockups --brand gildan-5000=G5000 --brand comfort-colors-1717=C1717
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from app.core import colors

OUT = Path(__file__).resolve().parents[1] / "configs/mockups.csv"
SUFFIX = "-front.png"
PRINT_RATIO = 4500 / 5400  # rộng / cao của file in chuẩn
BODY_ROW = 0.6  # đo bề ngang thân áo ở 60% chiều cao áo: dưới tay áo, trên gấu
# Quy tắc rút từ mockup cũ (data/mockups.csv, set 3: áo thun trải phẳng, 5 ảnh màu tối, trung vị): vùng in rộng
# 82,3% thân áo, mép trên cách đỉnh áo 14,7% chiều cao áo, giữa thân. Các set khác là sweatshirt, hoodie hoặc ảnh
# người mặc nên không dùng để đo.
RULE = {"width_of_body": 0.823, "top_of_height": 0.147}
RULE_SOURCE = "quy tắc mockup cũ set 3 (rộng 82,3% thân, cách đỉnh 14,7%)"
COLUMNS = ("style_code", "color_name", "file", "side", "image_width", "image_height",
           "print_x", "print_y", "print_width", "print_height", "print_area_group", "print_area_source")


@dataclass(frozen=True)
class Shirt:
    top: int
    height: int  # từ đỉnh (cổ, vai) tới gấu
    left: int
    width: int  # bề ngang thân ở BODY_ROW


def measure_shirt(path):
    """Dáng áo trong ảnh nền trong suốt."""
    with Image.open(path) as image:
        alpha = np.array(image.convert("RGBA").getchannel("A")) > 128
    rows = np.where(alpha.any(axis=1))[0]
    if not len(rows):
        raise ValueError(f"{Path(path).name}: ảnh trong suốt hết, không thấy áo")
    top, bottom = int(rows.min()), int(rows.max())
    columns = np.where(alpha[top + int(BODY_ROW * (bottom - top))])[0]
    return Shirt(top, bottom - top, int(columns.min()), int(columns.max() - columns.min()))


def print_area(shirt, rule=RULE):
    """(x, y, rộng, cao) theo quy tắc, giữa thân áo, tỷ lệ file in."""
    width = round(rule["width_of_body"] * shirt.width)
    height = round(width / PRINT_RATIO)
    x = round(shirt.left + shirt.width / 2 - width / 2)
    return x, shirt.top + round(rule["top_of_height"] * shirt.height), width, height


def color_name(path):
    return path.name[:-len(SUFFIX)].replace("-", " ").upper()


def build(root, brands, table):
    """Các dòng của bảng, theo hãng rồi theo tên file. brands: {thư mục: mã kiểu áo}."""
    rows = []
    for folder, style in brands.items():
        groups = {}
        for path in sorted((Path(root) / folder).glob(f"*{SUFFIX}")):
            name = color_name(path)
            if name not in table.get(style, {}):
                raise ValueError(f"{folder}/{path.name}: màu {name} không có trong bảng màu chuẩn của {style}")
            with Image.open(path) as image:
                size = image.size
            box = print_area(measure_shirt(path))
            group = groups.setdefault((size, box), f"{folder}-front-{len(groups) + 1}")
            rows.append({"style_code": style, "color_name": name, "file": f"{folder}/{path.name}", "side": "front",
                         "image_width": size[0], "image_height": size[1], "print_x": box[0], "print_y": box[1],
                         "print_width": box[2], "print_height": box[3], "print_area_group": group,
                         "print_area_source": RULE_SOURCE})
    return rows


def write(rows, out=OUT):
    with Path(out).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mockups", type=Path, required=True, help="thư mục bộ mockup chuẩn")
    parser.add_argument("--brand", action="append", required=True, help="thư mục=mã kiểu áo, vd. gildan-5000=G5000")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    brands = dict(item.split("=", 1) for item in args.brand)
    rows = build(args.mockups, brands, colors.load())
    write(rows, args.out)
    groups = sorted({row["print_area_group"] for row in rows})
    print(f"{len(rows)} ảnh, {len(groups)} nhóm vùng in: {', '.join(groups)} → {args.out}")


if __name__ == "__main__":
    main()
