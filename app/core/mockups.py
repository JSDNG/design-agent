"""Bộ mockup chuẩn: kiểu áo → {màu: Mockup}, để GPT xem design trên áo như khách thấy.

`configs/mockups.json` ghi cho mỗi kiểu áo: thư mục ảnh, mẫu tên file theo màu, cỡ ảnh, vùng in dùng chung (mọi màu
của một hãng cùng một dáng áo). Ảnh không nằm trong git: đặt ở AGENT_MOCKUPS_DIR, giữ cấu trúc thư mục của bộ mockup
chuẩn (vd. `gildan-5000/sport-grey/sport-grey-front.png`). Màu chưa có ảnh thì GPT xem ảnh ghép phẳng như trước.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from agents.color_classifier.mockup import Mockup

CONFIG = Path(__file__).resolve().parents[2] / "configs/mockups.json"


@dataclass(frozen=True)
class Found:
    mockups: dict[str, dict[str, Mockup]]  # kiểu áo → {màu: Mockup}, chỉ màu có ảnh
    missing: dict[str, list[str]]  # kiểu áo → màu trong bảng màu chuẩn chưa có ảnh


def read_config(path=CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))["styles"]


def slug(color):
    """Tên màu → tên thư mục trong bộ mockup: SPORT GREY → sport-grey."""
    return color.strip().lower().replace(" ", "-")


def _box(style, entry):
    width, height = entry["image_size"]
    x, y, w, h = entry["print_area"]
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
        raise ValueError(f"mockups.json {style}: vùng in {entry['print_area']} tràn ra ngoài ảnh {width}×{height}")
    return x, y, w, h


def load(table, images_dir, path=CONFIG):
    """Mockup của mọi màu có ảnh. Kiểu áo phải có trong bảng màu chuẩn `table`; ảnh có thì phải đúng cỡ ghi trong
    cấu hình (sai là lỗi lúc khởi động). Thư mục ảnh không có thì không có mockup nào, không phải lỗi."""
    found, missing = {}, {}
    for style, entry in read_config(path).items():
        if style not in table:
            raise ValueError(f"mockups.json: kiểu áo {style} không có trong bảng màu chuẩn")
        box = _box(style, entry)
        folder = Path(images_dir) / entry["folder"]
        for color in sorted(table[style]):
            image = folder / entry["file"].format(slug=slug(color))
            if not image.is_file():
                missing.setdefault(style, []).append(color)
                continue
            with Image.open(image) as opened:
                if list(opened.size) != list(entry["image_size"]):
                    raise ValueError(f"{image.name}: ảnh {opened.width}×{opened.height}, mockups.json ghi "
                                     f"{entry['image_size'][0]}×{entry['image_size'][1]}")
            found.setdefault(style, {})[color] = Mockup(image, box)
    return Found(found, missing)
