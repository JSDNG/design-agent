"""Định dạng API gợi ý title TikTok Shop US. Cùng quy ước với app/schemas/classifications.py."""

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from app.schemas.classifications import DATE_TIME, ClassificationFailure, ClassificationStatus

MAX_KEYWORDS = 20
ProductType = Literal["tshirt", "sweatshirt", "hoodie", "tank", "longsleeve"]
Personalization = Literal["yes", "no", "unknown"]
PERSONALIZED = {"yes": True, "no": False}  # unknown: không đưa vào, agent coi là chưa biết
LINK_MARKS = ("://", "www.")


def _one_line(value):
    """Gộp khoảng trắng và xuống dòng, ô trống coi như không gửi; không nhận link vì các trường này đi vào lời dặn AI."""
    if not isinstance(value, str):
        return value
    value = " ".join(value.split())
    if any(mark in value.lower() for mark in LINK_MARKS):
        raise ValueError("không được chứa link")
    return value or None


ShortText = Annotated[str, StringConstraints(max_length=120)]
Optional120 = Annotated[ShortText | None, BeforeValidator(_one_line)]
Optional500 = Annotated[Annotated[str, StringConstraints(max_length=500)] | None, BeforeValidator(_one_line)]
Keyword = Annotated[str, BeforeValidator(_one_line), StringConstraints(max_length=120)]


class TitleSuggestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    design_url: str = Field(description="Link PNG đem in, như design_url của /v1/design-classifications. Bắt buộc: AI viết title từ ảnh")
    product_type: ProductType = Field(description="Loại áo thật; title ghi loại khác bị loại")
    style_code: Optional120 = Field(None, description="Mã kiểu áo", examples=["G5000"])
    audience: Optional120 = Field(None, examples=["women"])
    material: Optional120 = Field(None, description="Title chỉ được ghi chất liệu có ở đây", examples=["100% cotton"])
    blank_brand: Optional120 = Field(None, description="Hãng phôi thật. Title chỉ được ghi hãng có ở đây", examples=["Comfort Colors"])
    personalization: Personalization = Field("unknown", description="Khách có đặt chữ riêng được không; quyết định title có được ghi Custom")
    occasion: Optional120 = Field(None, examples=["Mother's Day"])
    niche: Optional120 = Field(None, examples=["mom"])
    design_name: Optional120 = None
    main_keyword: Optional120 = Field(None, description="Keyword chính nên dùng; title thiếu nguyên cụm này bị loại", examples=["Mama Bear Shirt"])
    keywords: list[Keyword] = Field(default_factory=list, max_length=MAX_KEYWORDS, description="Keyword phụ gợi ý")
    original_title: Optional500 = Field(None, description="Có thì agent viết lại title này; không có thì viết mới")

    def to_item(self):
        """Đầu vào của agent (agents/title_writer/references/dau-vao-dau-ra.md); không có link design."""
        item = self.model_dump(exclude={"design_url", "style_code", "personalization"}, exclude_none=True)
        if self.style_code:
            item["product_style"] = self.style_code
        if self.personalization in PERSONALIZED:
            item["personalized"] = PERSONALIZED[self.personalization]
        if not self.keywords:
            del item["keywords"]
        return item


class TitleViolation(BaseModel):
    code: str = Field(description="Mã luật, vd. ip_brand, garment_color")
    level: Literal["error", "warning", "hint"] = Field(description="error: title bị loại; warning: nên xem lại; hint: chỉ là gợi ý")
    message: str = Field(description="Câu tiếng Việt cho seller")


class SuggestedTitle(BaseModel):
    rank: int
    title: str
    char_count: int
    length_group: Literal["short", "long", "free"] = Field(description="short: 130–140 ký tự; long: 190–210; free: còn lại")
    main_keyword: str
    passed: bool = Field(description="Qua hết luật cứng. false thì không đưa cho seller dùng ngay")
    severe: bool = Field(description="Có lỗi nặng: thương hiệu / IP, hoặc ghi sai sự thật về áo")
    violations: list[TitleViolation]


class TitleSuggestionResult(BaseModel):
    design_id: str = Field(description="sha256 của file design")
    mode: Literal["new", "rewrite"]
    needs_review: bool = Field(description="true: không title nào qua luật cứng, seller phải tự sửa")
    titles: list[SuggestedTitle] = Field(description="3 title, tốt nhất trước")
    note: str | None = None
    attempt_count: int = Field(description="Số lần gọi AI (1 hoặc 2)")
    rule_version: str
    prompt_version: str
    ai_model: str | None = None
    latency_ms: float

    @classmethod
    def from_result(cls, result):
        titles = [SuggestedTitle(char_count=option["chars"], **{k: option[k] for k in (
            "rank", "title", "length_group", "main_keyword", "passed", "severe", "violations")}) for option in result["options"]]
        return cls(design_id=result["design_id"], mode=result["mode"], needs_review=result["status"] == "needs_review",
                   titles=titles, note=result["note"] or None, attempt_count=result["attempts"],
                   rule_version=result["rules_version"], prompt_version=result["prompt_version"],
                   ai_model=result["ai_model"], latency_ms=result["latency_ms"])


class TitleSuggestion(BaseModel):
    """Bản ghi trạng thái một lượt gợi ý title. Không trả lại request: link design có chữ ký, không nhắc lại."""

    id: str
    status: ClassificationStatus
    created_at: str = Field(json_schema_extra=DATE_TIME)
    started_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    finished_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    result: TitleSuggestionResult | None = None
    error: ClassificationFailure | None = None

    @classmethod
    def from_job(cls, job):
        return cls(id=job["job_id"], **{key: job[key] for key in (
            "status", "created_at", "started_at", "finished_at", "result", "error")})
