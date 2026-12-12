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

MAX_COLORS = 20
DATE_TIME = {"format": "date-time"}

Label = Literal["hop", "can_nhac", "khong_hop"]
ColorStatus = Literal["completed", "needs_vision", "error"]
DecisionSource = Literal["code", "ai_review"]
# Nguồn quyết định trong hợp đồng của agent → tên trong API.
DECISION_SOURCES = {"code": "code", "gpt_vision": "ai_review"}
ClassificationStatus = Literal["queued", "running", "completed", "failed"]
TERMINAL_STATUSES = frozenset({"completed", "failed"})
ErrorCode = Literal["unauthorized", "invalid_input", "not_found", "method_not_allowed", "idempotency_conflict",
                    "download_failed", "ai_unavailable", "internal_error"]
# Lỗi khi lượt phân loại đã nhận rồi mới hỏng (tải design, AI); lỗi lúc gửi trả ngay bằng mã HTTP.
FailureCode = Literal["invalid_input", "download_failed", "ai_unavailable", "internal_error"]


class ClassificationInput(BaseModel):
    # Trường lạ (gõ sai, tên cũ như use_gpt) báo 422 thay vì bị bỏ qua.
    model_config = ConfigDict(extra="forbid")

    style_code: str = Field(description="Mã kiểu áo trong bảng màu chuẩn (GET /v1/styles)", examples=["G5000"])
    colors: list[str] = Field(min_length=1, max_length=MAX_COLORS, description="Tên màu áo trong bảng màu chuẩn",
                              examples=[["BLACK", "WHITE"]])
    ai_review: bool = Field(False, description="Ca code chưa quyết được thì gửi ảnh ghép cho AI xem; mặc định không gửi")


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
    model: str | None = Field(None, description="Model GPT đã xem (OPENAI_MODEL)")
    latency_ms: float


class ColorResult(BaseModel):
    color: str
    status: ColorStatus = Field(description="completed: có nhãn; needs_vision: ca khó chưa gửi AI; error: AI lỗi, chưa có nhãn")
    label: Label | None
    score: float | None = Field(description="0–10: Không hợp 0–3, Cân nhắc 4–6, Hợp 7–10")
    reason_codes: list[str]
    reasons: list[str] = Field(description="Tối đa 3 lý do tiếng Việt")
    decision_source: DecisionSource | None
    note: str | None = None
    metrics: Metrics
    ai_review: AiReviewInfo | None = None


class ClassificationResult(BaseModel):
    run_id: str
    run_at: str = Field(json_schema_extra=DATE_TIME)
    design_id: str = Field(description="sha256 của file design")
    style_code: str
    rule_version: str
    colors: list[ColorResult]

    @classmethod
    def from_result(cls, result):
        colors = []
        for color in result["colors"]:
            r = color["result"]
            source = r.get("decision_source")
            colors.append(ColorResult(
                color=color["name"], status=r["status"], label=r.get("label"), score=r.get("score"),
                reason_codes=r.get("reason_codes") or [], reasons=r.get("reasons") or [],
                decision_source=DECISION_SOURCES[source] if source else None, note=r.get("note"),
                metrics=Metrics(**{k: r["metrics"].get(k) for k in Metrics.model_fields}), ai_review=color.get("gpt")))
        return cls(run_id=result["run_id"], run_at=result["run_at"], design_id=result["design_id"],
                   style_code=result["product_style"], rule_version=result["colors"][0]["result"]["rule_version"],
                   colors=colors)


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
    prompt_version: str
    ai_model: str = Field(description="Model GPT dùng khi ai_review (OPENAI_MODEL)")
    ai_provider: Literal["openai", "codex"] = Field(description="Đường gọi AI xem ca khó (AGENT_AI_PROVIDER)")
    metrics_version: str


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
