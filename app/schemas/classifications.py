"""Định dạng API phân loại design theo màu áo.

Quy ước (đối chiếu Zalando RESTful API Guidelines và Microsoft REST API Guidelines, xem README mục "Quy ước API"):
- đường dẫn kebab-case, danh từ số nhiều; trường JSON snake_case; mảng tên số nhiều;
- thời gian RFC 3339 UTC có `T` và `Z`; boolean không bao giờ null;
- giá trị enum viết thường snake_case (nhãn theo hợp đồng kết quả đã duyệt: hop, can_nhac, khong_hop);
- việc chạy nền theo mẫu long-running operation của Microsoft: POST trả 202 kèm bản ghi trạng thái
  (id, status, result | error); lỗi theo dạng {"error": {"code", "message", "details"?}} của Microsoft.

Kết quả từng màu lấy từ hợp đồng của agent (agents/color_classifier/contract.py); API đổi tên vài trường để không gắn
với nhà cung cấp AI (gpt → ai_review).
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agents.color_classifier import contract

MAX_COLORS = 20
DATE_TIME = {"format": "date-time"}

Label = Literal["hop", "can_nhac", "khong_hop"]
ColorStatus = Literal["completed", "needs_vision", "error", "unknown_color"]
DecisionSource = Literal["code", "ai_review"]
# Nguồn quyết định trong hợp đồng của agent → tên trong API.
DECISION_SOURCES = {"code": "code", "gpt_vision": "ai_review"}
ClassificationStatus = Literal["queued", "running", "completed", "failed"]
TERMINAL_STATUSES = frozenset({"completed", "failed"})
ErrorCode = Literal["unauthorized", "invalid_input", "style_paused", "not_found", "method_not_allowed", "idempotency_conflict",
                    "download_failed", "ai_unavailable", "internal_error"]
# Lỗi khi lượt phân loại đã nhận rồi mới hỏng (tải design, AI); lỗi lúc gửi trả ngay bằng mã HTTP.
FailureCode = Literal["invalid_input", "download_failed", "ai_unavailable", "internal_error"]


class ClassificationInput(BaseModel):
    # Trường lạ (gõ sai, tên cũ như use_gpt) báo 422 thay vì bị bỏ qua.
    model_config = ConfigDict(extra="forbid")

    style_code: str = Field(description="Mã kiểu áo trong bảng màu chuẩn (GET /v1/styles)", examples=["G5000"])
    colors: list[str] = Field(min_length=1, max_length=MAX_COLORS, description="Tên màu áo trong bảng màu chuẩn",
                              examples=[["BLACK", "WHITE"]])


class ClassificationRequest(ClassificationInput):
    design_url: str = Field(description="Link PNG đem in: https bất kỳ ra Internet (không nhận địa chỉ nội bộ). Agent tải ngay lúc nhận, "
                                        "nên link có hạn vài phút là đủ")


class Metrics(BaseModel):
    delta_e: float
    submerged_area_percent: float
    exposed_percent: float | None = None
    has_opaque_background: bool


class AiReviewInfo(BaseModel):
    prompt_version: str
    model: str | None = Field(None, description="Model GPT đã xem (OPENAI_MODEL); AI luôn xem design trên mockup trơn")
    latency_ms: float


class ColorResult(BaseModel):
    color: str
    status: ColorStatus = Field(description="completed: có nhãn; needs_vision: ca khó chưa gửi AI; error: AI lỗi, chưa có nhãn; "
                                            "unknown_color: màu không có trong bảng màu chuẩn của kiểu áo, agent bỏ qua")
    label: Label | None
    score: float | None = Field(description="0–10: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10")
    reason_codes: list[str]
    reasons: list[str] = Field(description="Tối đa 3 lý do tiếng Việt")
    decision_source: DecisionSource | None
    seller_view: Literal["canh_bao", "khong_hien"] = Field(
        description="Hiện gì cho seller. Agent đang chạy ngầm: chỉ canh_bao (code đo chìm rõ) được hiện; khong_hien "
                    "là không hiện nhãn, chip hay điểm của màu đó, kể cả Hợp. Nhãn vẫn trả để lưu và đối chiếu")
    note: str | None = Field(None, description="Ghi chú khi chưa có nhãn, vd. ca khó chưa có mockup trơn nên chưa gửi AI")
    metrics: Metrics | None = Field(description="Số đo code dùng; null khi màu bị bỏ qua (unknown_color)")
    ai_review: AiReviewInfo | None = None

    @classmethod
    def skipped(cls, color, style):
        """Màu không có trong bảng màu chuẩn: không chấm, InkMotion vẫn gen như màu chưa có nhãn."""
        return cls(color=color, status="unknown_color", label=None, score=None, reason_codes=[], reasons=[],
                   decision_source=None, seller_view="khong_hien", metrics=None,
                   note=f"Màu không có trong bảng màu chuẩn của {style} nên agent bỏ qua, không chấm")


class ClassificationResult(BaseModel):
    run_id: str
    run_at: str = Field(json_schema_extra=DATE_TIME)
    design_id: str = Field(description="sha256 của file design")
    style_code: str
    rule_version: str
    colors: list[ColorResult]

    @classmethod
    def from_result(cls, result, order=None, unknown=()):
        """`unknown`: màu bỏ qua vì không có trong bảng màu chuẩn; `order`: thứ tự màu gửi lên để trả đúng thứ tự."""
        colors = []
        for color in result["colors"]:
            r = color["result"]
            source = r.get("decision_source")
            colors.append(ColorResult(
                color=color["name"], status=r["status"], label=r.get("label"), score=r.get("score"),
                reason_codes=r.get("reason_codes") or [], reasons=r.get("reasons") or [],
                decision_source=DECISION_SOURCES[source] if source else None, seller_view=contract.seller_view(r),
                note=r.get("note"),
                metrics=Metrics(**{k: r["metrics"].get(k) for k in Metrics.model_fields}), ai_review=color.get("gpt")))
        colors += [ColorResult.skipped(name, result["product_style"]) for name in unknown]
        if order is not None:
            position = {name: index for index, name in enumerate(order)}
            colors.sort(key=lambda color: position.get(color.color, len(position)))
        return cls(run_id=result["run_id"], run_at=result["run_at"], design_id=result["design_id"],
                   style_code=result["product_style"], rule_version=result["colors"][0]["result"]["rule_version"],
                   colors=colors)


DEFAULT_SHORTLIST = 10


class ShortlistRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    design_url: str = Field(description="Link PNG một mặt design đem in (như design_url của /v1/design-classifications)")
    style_code: str = Field(description="Mã kiểu áo có bảng màu bán chạy", examples=["G18000"])
    limit: int = Field(DEFAULT_SHORTLIST, ge=1, le=MAX_COLORS, description="Số màu tối đa chọn sơ bộ")


class ExcludedColor(BaseModel):
    color: str
    reason_codes: list[str]
    reasons: list[str] = Field(description="Lý do code đo là chìm rõ, tiếng Việt")


class ColorShortlist(BaseModel):
    """Chọn sơ bộ màu trước khi gen mockup: màu bán chạy của kiểu áo, bỏ màu code đo là design chìm rõ.

    Chỉ dùng code, không gọi AI. Nhãn Hợp không dùng để xếp hạng: thứ tự là thứ tự bán chạy.
    """

    run_id: str
    run_at: str = Field(json_schema_extra=DATE_TIME)
    design_id: str = Field(description="sha256 của file design")
    style_code: str
    limit: int
    rule_version: str
    shortlist_version: str
    selected_colors: list[str] = Field(description="Màu chọn sơ bộ, nhiều đơn trước, tối đa `limit`")
    excluded_colors: list[ExcludedColor] = Field(description="Màu bán chạy bị bỏ vì design chìm rõ (code quyết)")
    spare_colors: list[str] = Field(description="Màu bán chạy không bị bỏ nhưng vượt `limit`, để người dùng thêm lại")
    colors: list[ColorResult] = Field(description="Kết quả đo từng màu bán chạy, cùng dạng /v1/design-classifications")

    @classmethod
    def from_result(cls, result, picked, limit, version):
        measured = ClassificationResult.from_result(result)
        return cls(run_id=measured.run_id, run_at=measured.run_at, design_id=measured.design_id,
                   style_code=measured.style_code, limit=limit, rule_version=measured.rule_version,
                   shortlist_version=version, selected_colors=picked["selected"],
                   excluded_colors=[ExcludedColor(**item) for item in picked["excluded"]],
                   spare_colors=picked["spare"], colors=measured.colors)


class ClassificationFailure(BaseModel):
    code: FailureCode
    message: str


class DesignClassification(BaseModel):
    """Bản ghi trạng thái một lượt phân loại. Không trả lại request: link design có chữ ký, không nhắc lại."""

    id: str
    status: ClassificationStatus
    created_at: str = Field(json_schema_extra=DATE_TIME)
    started_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    finished_at: str | None = Field(None, json_schema_extra=DATE_TIME)
    result: ClassificationResult | None = None
    error: ClassificationFailure | None = None

    @classmethod
    def from_job(cls, job):
        return cls(id=job["job_id"], **{key: job[key] for key in (
            "status", "created_at", "started_at", "finished_at", "result", "error")})

    @property
    def finished(self):
        return self.status in TERMINAL_STATUSES


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    rule_version: str
    prompt_version: str = Field(description="Bản lời dặn AI (ảnh design trên mockup trơn)")
    ai_model: str = Field(description="Model GPT dùng khi ai_review (OPENAI_MODEL)")
    ai_provider: Literal["openai", "codex"] = Field(description="Đường gọi AI xem ca khó (AGENT_AI_PROVIDER)")
    metrics_version: str
    title_rule_version: str = Field(description="Bản luật của /v1/title-suggestions")
    title_prompt_version: str = Field(description="Bản lời dặn AI của /v1/title-suggestions")


class ErrorDetailItem(BaseModel):
    code: ErrorCode
    target: str = Field(description="Trường sai, vd. colors hoặc colors.0")
    message: str


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    details: list[ErrorDetailItem] | None = Field(None, description="Chỉ khi request sai định dạng (422)")


class ErrorBody(BaseModel):
    """Mọi lỗi của API có cùng dạng; phân loại bằng code, không đọc message."""

    error: ErrorDetail
