"""Bộ mockup chuẩn: kiểu áo → {màu: Mockup}, để GPT xem design trên áo như khách thấy.

`configs/mockups.csv` (tạo bằng tools/mockup_table.py): mỗi ảnh mặt trước một dòng, vùng in riêng của ảnh và nhóm vùng
in. Ảnh không nằm trong git: đặt ở AGENT_MOCKUPS_DIR, đúng đường dẫn cột `file` (vd. `gildan-5000/black-front.png`).
Màu chưa có ảnh thì GPT xem ảnh ghép phẳng như trước.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from agents.color_classifier.mockup import Mockup

CONFIG = Path(__file__).resolve().parents[2] / "configs/mockups.csv"
SIDE = "front"


@dataclass(frozen=True)
class Found:
    mockups: dict[str, dict[str, Mockup]]  # kiểu áo → {màu: Mockup}, chỉ màu có ảnh
    missing: dict[str, list[str]]  # kiểu áo → màu có trong bảng mockup mà chưa có ảnh trên máy


def read_rows(path=CONFIG):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["side"] == SIDE]


def _box(row):
    size = int(row["image_width"]), int(row["image_height"])
    x, y, width, height = (int(row[f"print_{name}"]) for name in ("x", "y", "width", "height"))
    if min(x, y) < 0 or min(width, height) <= 0 or x + width > size[0] or y + height > size[1]:
        raise ValueError(f"mockups.csv {row['file']}: vùng in tràn ra ngoài ảnh {size[0]}×{size[1]}")
    return size, (x, y, width, height)


def load(table, images_dir, path=CONFIG):
    """Mockup của mọi dòng có ảnh. Kiểu áo và màu phải có trong bảng màu chuẩn `table`, mỗi màu một dòng; ảnh có thì
    phải đúng cỡ ghi trong bảng (sai là lỗi lúc khởi động). Ảnh không có thì không có mockup, không phải lỗi."""
    found, missing = {}, {}
    for row in read_rows(path):
        style, color = row["style_code"], row["color_name"]
        if color not in table.get(style, {}):
            raise ValueError(f"mockups.csv {row['file']}: {style} {color} không có trong bảng màu chuẩn")
        if color in found.get(style, {}) or color in missing.get(style, []):
            raise ValueError(f"mockups.csv: {style} {color} có hơn một dòng mặt {SIDE}")
        size, box = _box(row)
        image = Path(images_dir) / row["file"]
        if not image.is_file():
            missing.setdefault(style, []).append(color)
            continue
        with Image.open(image) as opened:
            if opened.size != size:
                raise ValueError(f"{row['file']}: ảnh {opened.width}×{opened.height}, mockups.csv ghi {size[0]}×{size[1]}")
        found.setdefault(style, {})[color] = Mockup(image, box)
    return Found(found, missing)
