"""Cập nhật mô tả, giá, tồn kho và kiện hàng trong configs/listing-products.json theo file mẫu mô tả sản phẩm.

Người sửa nội dung ở agents/color_classifier/references/pod-product-description-templates.md, rồi chạy từ gốc repo:
    .venv/bin/python -m tools.listing_products

Chỉ đổi description, sizes, package. Mã áo đang bán hay ngừng bán (active, paused_reason), danh mục và loại áo sửa tay trong
file JSON. tests/test_listings.py báo lỗi khi hai file lệch nhau.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "agents/color_classifier/references/pod-product-description-templates.md"
PRODUCTS = ROOT / "configs/listing-products.json"
SECTION = re.compile(r"^## \d+\. .* --- (\w+)$", re.MULTILINE)
SIZE_ROW = re.compile(r"^> \| (\w+) \| (\d+\.\d{2}) \| (\d+) \|$", re.MULTILINE)
PACKAGE_ROW = re.compile(r"^\| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", re.MULTILINE)


def _description(section):
    """Các dòng chữ thường: bỏ khối nội bộ (>), đường kẻ, dấu ** của markdown; gộp dòng trống liền nhau."""
    lines = []
    for line in section.splitlines():
        if line.startswith(">") or re.fullmatch(r"-{3,}", line.strip()):
            continue
        line = re.sub(r"^-\s+", "- ", line.rstrip()).replace("**", "").replace("--", "–")
        if line or (lines and lines[-1]):
            lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def parse(text):
    """{"package": {...}, "styles": {mã áo: {"description": [dòng], "sizes": [{"size", "price", "stock"}]}}}."""
    head, *parts = SECTION.split(text)
    packages = PACKAGE_ROW.findall(head)
    if len(packages) != 1 or not parts:
        raise ValueError("File mẫu phải có đúng một dòng kiện hàng dùng chung và ít nhất một mẫu áo")
    styles = {}
    for style, section in zip(parts[::2], parts[1::2], strict=True):
        sizes = [{"size": size, "price": price, "stock": int(stock)} for size, price, stock in SIZE_ROW.findall(section)]
        if not sizes or style in styles:
            raise ValueError(f"Mẫu {style} thiếu bảng giá hoặc bị lặp")
        styles[style] = {"description": _description(section), "sizes": sizes}
    package = dict(zip(("weight_g", "length_cm", "width_cm", "height_cm"), map(int, packages[0]), strict=True))
    return {"package": package, "styles": styles}


def main():
    parsed = parse(TEMPLATES.read_text(encoding="utf-8"))
    products = json.loads(PRODUCTS.read_text(encoding="utf-8"))
    if set(parsed["styles"]) != set(products["styles"]):
        raise SystemExit(f"Mã áo hai file khác nhau: {sorted(set(parsed['styles']) ^ set(products['styles']))}. "
                         f"Thêm hoặc bỏ mã trong {PRODUCTS.name} trước.")
    products["package"] = parsed["package"]
    for style, content in parsed["styles"].items():
        products["styles"][style].update(content)
    PRODUCTS.write_text(json.dumps(products, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Đã cập nhật {PRODUCTS.relative_to(ROOT)}: {', '.join(parsed['styles'])}")


if __name__ == "__main__":
    main()
