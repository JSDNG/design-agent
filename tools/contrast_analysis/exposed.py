"""Số đo "mảng chìm lộ ra nền áo" dùng cho luật v2. Chỉ đo, không gán nhãn.

Pixel in "chìm" khi ΔE2000 với màu áo dưới mốc. Các pixel chìm liền nhau gom thành mảng. Mảng "lộ" khi ít nhất nửa
đường biên của nó giáp nền áo (vùng trong suốt); mảng được màu khác bao quanh thì vẫn giữ được hình. Kết quả là phần
diện tích in (trọng số alpha, cùng mẫu số với metrics.py) nằm trong các mảng lộ.
"""

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab
from skimage.measure import label

from tools.contrast_analysis.metrics import ALPHA_MIN

EXPOSED_VERSION = "e1"
# Mảng chìm tính là lộ khi từ nửa đường biên trở lên giáp nền áo.
OPEN_BORDER = 0.5
_SHIFTS = ((slice(0, -2), slice(1, -1)), (slice(2, None), slice(1, -1)),
           (slice(1, -1), slice(0, -2)), (slice(1, -1), slice(2, None)))


def delta_map(rgba, shirt_hex):
    """ΔE2000 từng pixel so với màu áo, sau khi trộn pixel bán trong suốt lên áo."""
    shirt = np.array([int(shirt_hex[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    alpha = rgba[..., 3:4] / 255.0
    blended = np.round(rgba[..., :3] * alpha + shirt * (1 - alpha)).astype(np.uint32)
    keys = (blended[..., 0] << 16) | (blended[..., 1] << 8) | blended[..., 2]
    unique, inverse = np.unique(keys.ravel(), return_inverse=True)
    colors = np.stack([(unique >> 16) & 255, (unique >> 8) & 255, unique & 255], axis=1) / 255.0
    lab = rgb2lab(colors[None])[0]
    shirt_lab = rgb2lab((shirt / 255.0)[None, None])[0, 0]
    delta = deltaE_ciede2000(lab, np.broadcast_to(shirt_lab, lab.shape))
    return delta[inverse].reshape(keys.shape)


def exposed_share(rgba, shirt_hex, threshold):
    """Phần diện tích in (0–1) thuộc các mảng chìm (ΔE < threshold) lộ ra nền áo."""
    printed = rgba[..., 3] >= ALPHA_MIN
    if not printed.any():
        raise ValueError("Design rỗng: không có pixel in")
    lost = printed & (delta_map(rgba, shirt_hex) < threshold)
    blobs, count = label(lost, connectivity=2, return_num=True)
    if not count:
        return 0.0
    padded_blobs, padded_printed = np.pad(blobs, 1), np.pad(printed, 1)
    facing_shirt, facing_ink = np.zeros(count + 1), np.zeros(count + 1)
    for shift in _SHIFTS:
        border = lost & (padded_blobs[shift] == 0)
        neighbour_printed = padded_printed[shift]
        facing_shirt += np.bincount(blobs[border & ~neighbour_printed], minlength=count + 1)
        facing_ink += np.bincount(blobs[border & neighbour_printed], minlength=count + 1)
    weights = rgba[..., 3] / 255.0
    area = np.bincount(blobs.ravel(), weights=weights.ravel(), minlength=count + 1)
    is_open = facing_shirt >= OPEN_BORDER * np.maximum(facing_shirt + facing_ink, 1)
    return round(float(area[1:][is_open[1:]].sum() / weights[printed].sum()), 4)


def submerged_share(rgba, shirt_hex, threshold):
    """Phần diện tích in (0–1) có ΔE < threshold so với màu áo; dùng cho mốc mà metrics.THRESHOLDS không có."""
    printed = rgba[..., 3] >= ALPHA_MIN
    if not printed.any():
        raise ValueError("Design rỗng: không có pixel in")
    weights = rgba[..., 3] / 255.0
    lost = printed & (delta_map(rgba, shirt_hex) < threshold)
    return round(float(weights[lost].sum() / weights[printed].sum()), 4)
