"""Tạo bản nháp listing: chọn mã áo, viết title, chấm mọi màu rồi lấy màu Hợp điểm cao nhất, ghép mô tả, giá, kiện hàng.

Không phụ thuộc web, không ghi database của hệ thống gọi. Thiết kế: docs/integration/api-tao-listing.md.

TẠM NGƯNG BÁN: C1567 (Comfort Colors® Garment-Dyed Hoodie). Mã áo có "active": false trong configs/listing-products.json bị
chặn ngay lúc nhận request (StylePaused), không tự đổi sang mã áo khác. C1566 cũng bị chặn đến khi thông số được duyệt.
"""

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from app.core.classifier import AiUnavailable, ClassificationService, InputError
from app.core.titles import TitleService

log = logging.getLogger("agent.listings")

PRODUCTS = Path(__file__).resolve().parents[2] / "configs/listing-products.json"
MAX_LISTING_COLORS = 9  # listing TikTok có tối đa 9 ảnh chính, mỗi màu bán cần một ảnh
COMFORT_COLORS = "Comfort Colors"
COMFORT_COLORS_PATTERN = re.compile(r"\bcomfort[\s-]*colou?rs?\b\s*®?", re.IGNORECASE)


class StylePaused(InputError):
    """Mã áo đang ngừng bán hoặc chưa được duyệt: trả 400 style_paused."""


@dataclass(frozen=True)
class Product:
    style_code: str
    name: str
    product_type: str
    category: str
    comfort_colors: bool
    active: bool
    paused_reason: str | None
    size_chart_url: str | None  # link public của ảnh bảng size; None là chưa có ảnh
    description: str
    sizes: list[dict]


@dataclass(frozen=True)
class Catalog:
    """Các mã áo bán được trên listing, đọc từ configs/listing-products.json."""

    products: dict[str, Product]
    currency: str
    package: dict

    @classmethod
    def load(cls, table, path=PRODUCTS):
        return cls.build(json.loads(Path(path).read_text(encoding="utf-8")), table)

    @classmethod
    def build(cls, data, table):
        """Cấu hình sai thì ValueError lúc khởi động. `table`: bảng màu chuẩn; mã áo đang bán phải có màu trong đó."""
        products, choices = {}, set()
        for style, item in data["styles"].items():
            product = Product(style_code=style, **{**item, "description": "\n".join(item["description"])})
            choice = (product.product_type, product.comfort_colors)
            if choice in choices:
                raise ValueError(f"listing-products.json: {style} trùng với mã khác cùng loại áo và hãng")
            if product.active and style not in table:
                raise ValueError(f"listing-products.json: {style} đang bán nhưng chưa có màu trong bảng màu chuẩn")
            if product.active == bool(product.paused_reason):
                raise ValueError(f"listing-products.json: {style} chỉ ghi paused_reason, và phải ghi, khi active là false")
            choices.add(choice)
            products[style] = product
        return cls(products=products, currency=data["currency"], package=data["package"])

    def pick(self, product_type, title):
        """Mã áo theo loại áo và việc title có nhắc Comfort Colors. Mã đang chặn thì StylePaused."""
        comfort_colors = bool(COMFORT_COLORS_PATTERN.search(title))
        product = next((p for p in self.products.values()
                        if (p.product_type, p.comfort_colors) == (product_type, comfort_colors)), None)
        if product is None:
            raise InputError(f"Chưa có mã áo cho loại {product_type}")
        if not product.active:
            raise StylePaused(f"Không tạo được listing cho {product.name} ({product.style_code}): {product.paused_reason}")
        return product


def pick_colors(measured, popular):
    """Màu Hợp, điểm cao trước, tối đa MAX_LISTING_COLORS. Bằng điểm: màu bán chạy trước, rồi thứ tự trong bảng màu."""
    order = {name: index for index, name in enumerate(popular)}
    fit = [color for color in measured if color["result"]["status"] == "completed" and color["result"]["label"] == "hop"]
    fit.sort(key=lambda color: (-color["result"]["score"], order.get(color["name"], len(order))))
    return fit[:MAX_LISTING_COLORS]


@dataclass(frozen=True)
class ListingService:
    catalog: Catalog
    colors: ClassificationService
    titles: TitleService

    def _suggest_titles(self, design, product, title):
        item = {"product_type": product.product_type, "product_style": product.style_code,
                "original_title": " ".join(COMFORT_COLORS_PATTERN.sub(f"{COMFORT_COLORS} ", title).replace(" ,", ",").split())}
        if product.comfort_colors:
            item["blank_brand"] = COMFORT_COLORS
        return self.titles.suggest(design, item)

    def _choose_colors(self, design, style):
        """(kết quả chấm mọi màu, màu được chọn). Không chọn được màu nào mà có màu bị AI lỗi thì AiUnavailable."""
        references = self.colors.references(style)
        result = self.colors.classify(design, style, list(references), source="listing")
        chosen = pick_colors(result["colors"], self.colors.popular.get(style, []))
        failed = [color["name"] for color in result["colors"] if color["result"]["status"] == "error"]
        if failed:
            log.warning("AI không chấm được %d màu của %s: %s", len(failed), style, ", ".join(failed))
            if not chosen:
                raise AiUnavailable("AI chấm màu bị lỗi, hãy gửi lại với Idempotency-Key mới")
        return result, [{"color": color["name"], "hex": references[color["name"]][0], "score": color["result"]["score"],
                         "decision_source": color["result"]["decision_source"]} for color in chosen]

    def draft(self, design, style, title):
        """Bản nháp listing của một design đã tải. Viết title trước: AI title lỗi thì dừng, khỏi tốn lượt chấm màu."""
        product = self.catalog.products[style]
        titles = self._suggest_titles(design, product, title)
        result, chosen = self._choose_colors(design, style)
        return {"design_id": result["design_sha256"], "product": product, "original_title": title, "titles": titles,
                "colors": chosen, "currency": self.catalog.currency, "package": self.catalog.package,
                "rule_version": result["colors"][0]["result"]["rule_version"]}
