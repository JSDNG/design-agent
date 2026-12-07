"""Đọc file in thành mảng RGBA sRGB, giới hạn kích thước."""

import io

import numpy as np
from PIL import Image, ImageCms

MAX_SIDE = 1024
MAX_PIXELS = 120_000_000


def _to_srgb(image):
    profile = image.info.get("icc_profile")
    if not profile or image.mode not in ("RGB", "RGBA"):
        return image
    return ImageCms.profileToProfile(
        image, ImageCms.ImageCmsProfile(io.BytesIO(profile)), ImageCms.createProfile("sRGB"))


def load_rgba(path, max_side=MAX_SIDE):
    """Mảng uint8 (cao, rộng, 4). Thu nhỏ bằng NEAREST để không sinh màu trộn."""
    with Image.open(path) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Ảnh quá lớn")
        image.load()
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA")
        image = _to_srgb(image).convert("RGBA")
        scale = max_side / max(image.size)
        if scale < 1:
            size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
            image = image.resize(size, Image.Resampling.NEAREST)
        return np.array(image)
