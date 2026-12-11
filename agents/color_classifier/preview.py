"""Ảnh design đặt giữa ô vuông màu áo: để người xem và để gửi GPT khi không có mockup. Chỉ dựng ảnh, không tải gì."""

from pathlib import Path

from PIL import Image

from tools.image_analysis import load_design

IMAGE_SIDE = 640
MARGIN = 40


def compose(design, color_hex, out_path):
    """Design (file PNG có sẵn trên máy) đặt giữa ô IMAGE_SIDE × IMAGE_SIDE màu color_hex; trả về out_path."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.fromarray(load_design.load_rgba(design, max_side=IMAGE_SIDE - 2 * MARGIN))
    image = image.crop(image.getchannel("A").getbbox())
    shirt = Image.new("RGBA", (IMAGE_SIDE, IMAGE_SIDE), color_hex)
    shirt.alpha_composite(image, ((IMAGE_SIDE - image.width) // 2, (IMAGE_SIDE - image.height) // 2))
    shirt.convert("RGB").save(out_path)
    return out_path
