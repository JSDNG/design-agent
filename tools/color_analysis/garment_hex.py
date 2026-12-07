"""Đo hex màu áo từ một vùng vải trên mockup và đối chiếu hex tham chiếu (CIEDE2000)."""

from typing import NamedTuple

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab

# Ngưỡng ΔE2000 là lựa chọn triển khai, chưa được duyệt. Ảnh chụp lệch sáng nên để rộng hơn đo vải.
MATCH_MAX = 5.0
NEAR_MAX = 10.0


class Comparison(NamedTuple):
    reference: str
    delta_e: float
    verdict: str  # khop / gan / lech


def to_hex(rgb):
    return "#" + "".join(f"{int(round(channel)):02x}" for channel in rgb)


def _lab(value):
    rgb = np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.uint8)
    return rgb2lab(rgb.reshape(1, 1, 3))[0, 0]


def delta_e(first, second):
    return float(deltaE_ciede2000(_lab(first), _lab(second)))


def patch_hex(image, box):
    """Trung vị RGB trong box (x0, y0, x1, y1) tính theo tỷ lệ 0..1 của ảnh."""
    height, width = image.shape[:2]
    x0, y0, x1, y1 = box
    patch = image[int(y0 * height):int(y1 * height), int(x0 * width):int(x1 * width), :3]
    if patch.size == 0:
        raise ValueError(f"Vùng đo rỗng: {box}")
    return to_hex(np.median(patch.reshape(-1, 3), axis=0))


def representative(hexes):
    """Hex gần các hex còn lại nhất, nên một ảnh lệch sáng không kéo được kết quả."""
    return min(hexes, key=lambda value: sum(delta_e(value, other) for other in hexes))


def spread(hexes, center):
    return max(delta_e(center, value) for value in hexes)


def verdict(distance):
    if distance <= MATCH_MAX:
        return "khop"
    return "gan" if distance <= NEAR_MAX else "lech"


def compare(measured, references):
    best = min(references, key=lambda value: delta_e(measured, value))
    distance = delta_e(measured, best)
    return Comparison(best, distance, verdict(distance))
