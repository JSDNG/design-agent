"""Mockup chuẩn mặt trước theo configs/mockups.csv (mỗi ảnh một dòng, vùng in riêng); ảnh ở data/mockups/ (không commit)."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "configs/mockups.csv"
IMAGES = ROOT / "data/mockups"
STYLE = "G5000"


def rows(style=STYLE, path=TABLE):
    """{tên màu: (file, (x, y, rộng, cao))} mặt trước của một kiểu áo."""
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["color_name"]: (row["file"], tuple(int(row[k]) for k in ("print_x", "print_y", "print_width", "print_height")))
                for row in csv.DictReader(handle) if row["style_code"] == style and row["side"] == "front"}


def compose(design, color_name, out_path, style=STYLE, table=None, images=IMAGES):
    """Ghép file in lên mockup chuẩn của màu; trả về out_path."""
    from agents.color_classifier import mockup

    file, box = (table if table is not None else rows(style))[color_name]
    return mockup.compose(design, mockup.Mockup(Path(images) / file, box), out_path)
