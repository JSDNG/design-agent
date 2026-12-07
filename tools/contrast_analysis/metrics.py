"""Số đo của một design (mảng RGBA) và khi đặt lên một màu áo. Chỉ đo, không gán nhãn.

Mẫu số diện tích: pixel in (alpha >= ALPHA_MIN), có trọng số theo alpha.
Pixel bán trong suốt được trộn lên màu áo trong sRGB trước khi tính CIEDE2000.
"""

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab

METRICS_VERSION = "m2"
ALPHA_MIN = 16
ALPHA_OPAQUE = 250
# Các mốc để khảo sát phân bố; ngưỡng quyết định chưa chốt.
THRESHOLDS = (5, 10, 20)
PALETTE_SIZE = 5
# Chênh độ sáng L* dưới mức này coi là gần cùng sáng (khảo sát, chưa chốt).
CLOSE_LIGHTNESS = 10


def _printed(rgba):
    mask = rgba[..., 3] >= ALPHA_MIN
    if not mask.any():
        raise ValueError("Design rỗng: không có pixel in")
    return mask


def _group(pixels, shifts):
    """Gộp pixel RGBA gần nhau: (trung bình mỗi nhóm, trọng số alpha mỗi nhóm)."""
    keys = np.zeros(len(pixels), dtype=np.uint32)
    for channel, shift in enumerate(shifts):
        keys = (keys << 8) | (pixels[:, channel] >> shift)
    _, inverse = np.unique(keys, return_inverse=True)
    weights = pixels[:, 3] / 255.0
    totals = np.bincount(inverse, weights=weights)
    means = np.stack([np.bincount(inverse, weights=pixels[:, c] * weights) / totals for c in range(4)], axis=1)
    return means, totals


def _rgb(value):
    return np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


def describe(rgba):
    """Số đo không phụ thuộc màu áo: độ phủ, dấu hiệu nền đặc, màu chủ đạo."""
    mask = _printed(rgba)
    rows, cols = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    bbox_area = (rows[-1] - rows[0] + 1) * (cols[-1] - cols[0] + 1)
    pixels = rgba[mask]
    alpha = pixels[:, 3]

    # Alpha không tham gia khoá gộp của palette (shift 8 = bỏ kênh).
    means, totals = _group(pixels, (4, 4, 4, 8))
    top = np.argsort(-totals, kind="stable")[:PALETTE_SIZE]
    palette = [{"hex": "#" + "".join(f"{int(round(v)):02x}" for v in means[i, :3]),
                "share": round(float(totals[i] / totals.sum()), 4)} for i in top]
    return {
        "printed_canvas_ratio": round(float(mask.mean()), 4),
        "opaque_bbox_ratio": round(float((alpha >= ALPHA_OPAQUE).sum() / bbox_area), 4),
        "semi_transparent_ratio": round(float((alpha < ALPHA_OPAQUE).mean()), 4),
        "palette": palette,
    }


def _weighted_percentile(values, weights, percent):
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cumulative, cumulative[-1] * percent / 100)])


def on_shirt(rgba, shirt_hex):
    """Phân bố ΔE2000 giữa design (đã trộn lên áo) và màu áo."""
    means, weights = _group(rgba[_printed(rgba)], (2, 2, 2, 3))
    shirt = _rgb(shirt_hex)
    alpha = means[:, 3:4] / 255.0
    blended = means[:, :3] * alpha + shirt * (1 - alpha)
    lab = rgb2lab((blended / 255.0)[None])[0]
    shirt_lab = rgb2lab((shirt / 255.0)[None, None])[0, 0]
    delta = deltaE_ciede2000(lab, np.broadcast_to(shirt_lab, lab.shape))
    return {
        "hex": shirt_hex,
        "submerged": {str(t): round(float(weights[delta < t].sum() / weights.sum()), 4) for t in THRESHOLDS},
        "delta_e": {f"p{p}": round(_weighted_percentile(delta, weights, p), 2) for p in (10, 50, 90)},
        "lightness_close": round(float(weights[np.abs(lab[:, 0] - shirt_lab[0]) < CLOSE_LIGHTNESS].sum() / weights.sum()), 4),
    }
