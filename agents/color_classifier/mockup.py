"""Đặt design lên ảnh mockup áo trơn theo vùng in, để GPT xem như khách thấy. Chỉ dựng ảnh, không tải gì.

GPT chỉ xem design trên mockup trơn, không có ảnh ghép phẳng. Bộ mockup (configs/mockups.csv, ảnh ở data/mockups/)
hiện là Gildan 5000 mặt trước; màu tên khác mà cùng màu vải (ΔE ≤ MAX_SHARED_DELTA, vd. ROYAL của hoodie và ROYAL BLUE)
dùng chung mockup. Màu không có mockup đủ gần thì không có ảnh: ca khó của màu đó không gửi GPT.

Cả file in (thường 4500 × 5400) được thu vừa vùng in, giữ tỷ lệ, sát mép trên và giữa theo chiều ngang: logo túi áo
nằm đúng chỗ như trên file in. Nền trong suốt của mockup thành trắng.
"""

import csv
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from tools.color_analysis import garment_hex
from tools.image_analysis import load_design

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "configs/mockups.csv"
IMAGES = ROOT / "data/mockups"
STYLE = "G5000"
# Lệch màu vải tối đa để hai tên màu dùng chung một mockup: dưới ngưỡng mắt phân biệt.
MAX_SHARED_DELTA = 1.0
BACKGROUND = (255, 255, 255)
# Đọc file in ở cỡ gấp đôi vùng in rồi thu bằng LANCZOS: nét mảnh không răng cưa, không đọc cả file 4500 × 5400.
OVERSAMPLE = 2


@dataclass(frozen=True)
class Mockup:
    path: Path  # ảnh áo trơn (PNG nền trong suốt)
    box: tuple[int, int, int, int]  # vùng in: x, y, rộng, cao (pixel trên ảnh mockup)


@dataclass(frozen=True)
class MockupSet:
    mockups: dict  # tên màu → Mockup (mặt trước, kiểu áo của bộ)
    hexes: dict  # tên màu → hex chuẩn của màu đó trên kiểu áo của bộ

    def find(self, name, color_hex, max_delta=MAX_SHARED_DELTA):
        """Mockup có màu vải gần color_hex nhất trong ngưỡng max_delta (ưu tiên đúng tên); không có thì None."""
        def distance(other):
            return garment_hex.delta_e(color_hex, self.hexes[other])

        if name in self.mockups and name in self.hexes and distance(name) <= max_delta:
            return self.mockups[name]
        close = sorted((distance(other), other) for other in self.mockups if other in self.hexes)
        return self.mockups[close[0][1]] if close and close[0][0] <= max_delta else None


def load_set(references, path=TABLE, images=IMAGES, style=STYLE):
    """Bộ mockup mặt trước của một kiểu áo. references: {tên màu: [hex]} của kiểu áo đó (bảng màu chuẩn)."""
    mockups = {}
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["style_code"] == style and row["side"] == "front":
                box = tuple(int(row[k]) for k in ("print_x", "print_y", "print_width", "print_height"))
                mockups[row["color_name"]] = Mockup(Path(images) / row["file"], box)
    hexes = {name: garment_hex.representative(values) for name, values in references.items()
             if name in mockups and values}
    return MockupSet(mockups, hexes)


def _fit(design, width, height):
    """File in thu vừa khung width × height, giữ tỷ lệ."""
    art = Image.fromarray(load_design.load_rgba(design, max_side=OVERSAMPLE * max(width, height)))
    scale = min(width / art.width, height / art.height)
    size = (max(1, round(art.width * scale)), max(1, round(art.height * scale)))
    # Thu ở dạng alpha nhân sẵn để mép trong suốt không sinh viền tối.
    return art.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")


def compose(design, mockup, out_path):
    """Ảnh RGB: design đặt trong vùng in của mockup; trả về out_path."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    x, y, width, height = mockup.box
    art = _fit(design, width, height)
    with Image.open(mockup.path) as source:
        shirt = source.convert("RGBA")
    shirt.alpha_composite(art, (x + (width - art.width) // 2, y))
    image = Image.new("RGBA", shirt.size, BACKGROUND + (255,))
    image.alpha_composite(shirt)
    image.convert("RGB").save(out_path)
    return out_path
