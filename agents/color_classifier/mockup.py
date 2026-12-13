"""Đặt design lên ảnh mockup áo trơn theo vùng in, để GPT xem như khách thấy. Chỉ dựng ảnh, không tải gì.

Cả file in (thường 4500 × 5400) được thu vừa vùng in, giữ tỷ lệ, sát mép trên và giữa theo chiều ngang: logo túi áo
nằm đúng chỗ như trên file in. Nền trong suốt của mockup thành trắng.
"""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from tools.image_analysis import load_design

BACKGROUND = (255, 255, 255)
# Đọc file in ở cỡ gấp đôi vùng in rồi thu bằng LANCZOS: nét mảnh không răng cưa, không đọc cả file 4500 × 5400.
OVERSAMPLE = 2


@dataclass(frozen=True)
class Mockup:
    path: Path  # ảnh áo trơn (PNG nền trong suốt)
    box: tuple[int, int, int, int]  # vùng in: x, y, rộng, cao (pixel trên ảnh mockup)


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
