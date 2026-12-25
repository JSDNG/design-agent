"""Định dạng API tạo bản nháp listing. Cùng quy ước với app/schemas/classifications.py."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.classifications import DATE_TIME, DECISION_SOURCES, ClassificationFailure, ClassificationStatus, DecisionSource
from app.schemas.titles import LINK_MARKS, SuggestedTitle, TitleSuggestionResult

ListingProductType = Literal["tshirt", "sweatshirt", "hoodie"]


def _title(value):
    """Kiểm mà không sửa: original_title trả lại đúng như lúc gửi."""
    if not value.strip():
        raise ValueError("không được để trống")
    if any(mark in value.lower() for mark in LINK_MARKS):
        raise ValueError("không được chứa link")
    return value


class ListingDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(max_length=500), AfterValidator(_title)] = Field(
        description='Title gốc. Có "comfort color" thì dùng mã áo Comfort Colors, không có thì Gildan', examples=["Mama Bear Comfort Colors Shirt"])
    design_url: str = Field(description="Link PNG đem in mặt trước, như design_url của /v1/design-classifications")
    product_type: ListingProductType = Field(description="T-Shirt, Sweatshirt hoặc Hoodie")


class ListingColor(BaseModel):
    color: str
    hex: str
    score: float = Field(description="7–10: chỉ trả màu Hợp")
    decision_source: DecisionSource


class ListingSize(BaseModel):
    size: str
    price: str = Field(description="Giá bán, dạng chuỗi; mọi màu cùng giá", examples=["24.99"])
    stock: int = Field(description="Tồn kho cho từng cặp màu × size")


class ListingPackage(BaseModel):
    weight_g: int
    length_cm: int
    width_cm: int
    height_cm: int


class ListingDraftResult(BaseModel):
    design_id: str = Field(description="sha256 của file design")
    style_code: str = Field(description="Mã áo agent chọn theo product_type và title")
    category: str
    original_title: str = Field(description="Title gốc đúng như lúc gửi")
    title_options: list[SuggestedTitle] = Field(description="3 title AI viết, tốt nhất trước, kèm mọi lỗi và gợi ý")
    title_note: str | None = None
    description: str = Field(description="Mô tả, chữ thường, xuống dòng bằng \\n")
    colors: list[ListingColor] = Field(description="Tối đa 10 màu Hợp, điểm cao trước; rỗng khi không màu nào Hợp")
    sizes: list[ListingSize]
    size_chart_url: str | None = Field(None, description="Link public ảnh bảng size của mã áo (PNG); null khi chưa có ảnh")
    currency: str
    package: ListingPackage
    rule_version: str
    title_rule_version: str

    @classmethod
    def from_draft(cls, draft):
        """`draft`: kết quả của ListingService.draft."""
        product, titles = draft["product"], TitleSuggestionResult.from_result(draft["titles"])
        colors = [{**color, "decision_source": DECISION_SOURCES[color["decision_source"]]} for color in draft["colors"]]
        return cls(style_code=product.style_code, category=product.category, description=product.description, sizes=product.sizes,
                   size_chart_url=product.size_chart_url,
                   title_options=titles.titles, title_note=titles.note, title_rule_version=titles.rule_version, colors=colors,
                   **{key: draft[key] for key in ("design_id", "original_title", "currency", "package", "rule_version")})


class ListingDraft(BaseModel):
    """Bản ghi trạng thái một lượt tạo bản nháp listing. Không trả lại link design: link có chữ ký."""

    id: str
    status: ClassificationStatus
    created_at: str = Field(json_schema_extra=DATE_TIME)
    started_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    finished_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    result: ListingDraftResult | None = None
    error: ClassificationFailure | None = None

    @classmethod
    def from_job(cls, job):
        return cls(id=job["job_id"], **{key: job[key] for key in (
            "status", "created_at", "started_at", "finished_at", "result", "error")})
