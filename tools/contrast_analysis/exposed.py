"""Số đo "mảng chìm lộ ra nền áo" dùng cho luật v2. Chỉ đo, không gán nhãn.

Pixel in "chìm" khi khoảng cách tới màu áo dưới mốc. Khoảng cách (measure): "delta_e" là ΔE2000 (tính cả khác màu),
"lightness" là chênh độ sáng |ΔL*| (bỏ qua khác màu: be trên hồng nhạt khác màu nhưng gần cùng sáng thì vẫn nhòa). Các pixel chìm liền nhau gom thành mảng. Mảng "lộ" khi ít nhất nửa
đường biên của nó giáp nền áo (vùng trong suốt); mảng được màu khác bao quanh thì vẫn giữ được hình. Kết quả là phần
diện tích in (trọng số alpha, cùng mẫu số với metrics.py) nằm trong các mảng lộ.
Hạ ngưỡng đường biên (open_border) thì đo mảng "chạm áo": luật v4.2 dùng 0,15 cho mảng chìm có đường biên trong dài
(tóc đen quanh mặt trên áo navy) mà vẫn đứng trơ trên áo.
"""

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab
from skimage.measure import label

from tools.contrast_analysis.metrics import ALPHA_MIN

EXPOSED_VERSION = "e1"
# Mảng chìm tính là lộ khi từ nửa đường biên trở lên giáp nền áo.
OPEN_BORDER = 0.5
# Mảng chìm "chạm áo" (luật v4.2, dòng 2b): từ 15% đường biên giáp nền áo.
TOUCHING_BORDER = 0.15
_SHIFTS = ((slice(0, -2), slice(1, -1)), (slice(2, None), slice(1, -1)),
           (slice(1, -1), slice(0, -2)), (slice(1, -1), slice(2, None)))


def _lab_map(rgba, shirt_hex):
    """(Lab của các màu khác nhau, Lab màu áo, chỉ số từng pixel) sau khi trộn pixel bán trong suốt lên áo."""
    shirt = np.array([int(shirt_hex[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    alpha = rgba[..., 3:4] / 255.0
    blended = np.round(rgba[..., :3] * alpha + shirt * (1 - alpha)).astype(np.uint32)
    keys = (blended[..., 0] << 16) | (blended[..., 1] << 8) | blended[..., 2]
    unique, inverse = np.unique(keys.ravel(), return_inverse=True)
    colors = np.stack([(unique >> 16) & 255, (unique >> 8) & 255, unique & 255], axis=1) / 255.0
    return rgb2lab(colors[None])[0], rgb2lab((shirt / 255.0)[None, None])[0, 0], inverse.reshape(keys.shape)


def delta_map(rgba, shirt_hex):
    """ΔE2000 từng pixel so với màu áo, sau khi trộn pixel bán trong suốt lên áo."""
    lab, shirt_lab, index = _lab_map(rgba, shirt_hex)
    return deltaE_ciede2000(lab, np.broadcast_to(shirt_lab, lab.shape))[index]


def lightness_map(rgba, shirt_hex):
    """Chênh độ sáng |ΔL*| từng pixel so với màu áo, sau khi trộn pixel bán trong suốt lên áo."""
    lab, shirt_lab, index = _lab_map(rgba, shirt_hex)
    return np.abs(lab[:, 0] - shirt_lab[0])[index]


MEASURES = {"delta_e": delta_map, "lightness": lightness_map}


def distance_map(rgba, shirt_hex, measure="delta_e"):
    if measure not in MEASURES:
        raise ValueError(f"measure {measure!r} không hợp lệ: {', '.join(MEASURES)}")
    return MEASURES[measure](rgba, shirt_hex)


def _distance(rgba, shirt_hex, measure, distance):
    """Bản đồ khoảng cách đã tính sẵn (cùng rgba, màu áo, measure) hoặc tính mới."""
    return distance_map(rgba, shirt_hex, measure) if distance is None else distance


def exposed_share(rgba, shirt_hex, threshold, measure="delta_e", open_border=OPEN_BORDER, distance=None):
    """Phần diện tích in (0–1) thuộc các mảng chìm (khoảng cách < threshold) có từ open_border đường biên giáp nền áo.

    distance: distance_map(rgba, shirt_hex, measure) đã tính, để đo nhiều mốc trên cùng màu áo không phải tính lại.
    """
    if not 0 < open_border <= 1:
        raise ValueError(f"open_border phải trong (0, 1]: {open_border}")
    printed = rgba[..., 3] >= ALPHA_MIN
    if not printed.any():
        raise ValueError("Design rỗng: không có pixel in")
    lost = printed & (_distance(rgba, shirt_hex, measure, distance) < threshold)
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
    is_open = facing_shirt >= open_border * np.maximum(facing_shirt + facing_ink, 1)
    return round(float(area[1:][is_open[1:]].sum() / weights[printed].sum()), 4)


def submerged_share(rgba, shirt_hex, threshold, measure="delta_e", distance=None):
    """Phần diện tích in (0–1) có khoảng cách < threshold tới màu áo; dùng cho mốc mà metrics.THRESHOLDS không có.

    distance: như exposed_share.
    """
    printed = rgba[..., 3] >= ALPHA_MIN
    if not printed.any():
        raise ValueError("Design rỗng: không có pixel in")
    weights = rgba[..., 3] / 255.0
    lost = printed & (_distance(rgba, shirt_hex, measure, distance) < threshold)
    return round(float(weights[lost].sum() / weights[printed].sum()), 4)
