"""Khoảng cách giữa các mã hex (CIEDE2000) và chọn hex đại diện cho màu có nhiều mã."""

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab


def _lab(value):
    rgb = np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.uint8)
    return rgb2lab(rgb.reshape(1, 1, 3))[0, 0]


def lightness(value):
    """Độ sáng L* (0–100) của mã hex."""
    return float(_lab(value)[0])


def delta_e(first, second):
    return float(deltaE_ciede2000(_lab(first), _lab(second)))


def representative(hexes):
    """Hex gần các hex còn lại nhất, nên một mã lệch không kéo được kết quả."""
    return min(hexes, key=lambda value: sum(delta_e(value, other) for other in hexes))
