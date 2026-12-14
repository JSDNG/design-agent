"""Định dạng request / response của API chạy thử, theo ClassificationResult trong docs/02-data-contracts.md."""

from typing import Literal

from pydantic import BaseModel, Field

from agents.color_classifier import contract

Label = Literal["hop", "can_nhac", "khong_hop"]
Status = Literal["completed", "needs_vision", "error", "pending"]
MAX_COLORS = 20


class CheckRequest(BaseModel):
    design_url: str = Field(description="Link PNG đem in: https, máy chủ ảnh design của team")
    product_style: str = Field(description="Mã kiểu áo trong bảng màu chuẩn", examples=["G18500"])
    colors: list[str] = Field(min_length=1, max_length=MAX_COLORS, examples=[["BLACK", "WHITE"]])
    use_gpt: bool = Field(False, description="Ca khó gửi ảnh ghép tới OpenAI API; mặc định không gửi")


class Metrics(BaseModel):
    delta_e: float | None = None
    submerged_area_percent: float | None = None
    exposed_percent: float | None = None
    has_opaque_background: bool | None = None


class GptInfo(BaseModel):
    prompt_version: str
    image: Literal["flat", "mockup"] = "flat"  # loại ảnh GPT đã xem, quyết định bản lời dặn
    latency_ms: float


class ColorResult(BaseModel):
    color: str
    status: Status
    label: Label | None
    score: float | None
    reason_codes: list[str]
    reasons: list[str]
    decision_source: Literal["code", "gpt_vision"] | None
    seller_view: Literal["canh_bao", "khong_hien"] = Field(
        description="Chạy ngầm: chỉ canh_bao (code đo chìm rõ) được hiện cho seller; nhãn khác chỉ để lưu, đối chiếu")
    note: str | None = None
    metrics: Metrics
    gpt: GptInfo | None = None


class CheckResponse(BaseModel):
    run_id: str
    run_at: str
    design_id: str
    product_style: str
    rule_version: str
    colors: list[ColorResult]

    @classmethod
    def from_result(cls, result):
        colors = []
        for color in result["colors"]:
            r = color["result"]
            colors.append(ColorResult(
                color=color["name"], status=r["status"], label=r.get("label"), score=r.get("score"),
                reason_codes=r.get("reason_codes") or [], reasons=r.get("reasons") or [],
                decision_source=r.get("decision_source"), seller_view=contract.seller_view(r), note=r.get("note"),
                metrics=Metrics(**{k: r["metrics"].get(k) for k in Metrics.model_fields}), gpt=color.get("gpt")))
        return cls(run_id=result["run_id"], run_at=result["run_at"], design_id=result["design_id"],
                   product_style=result["product_style"], rule_version=result["colors"][0]["result"]["rule_version"],
                   colors=colors)


class Health(BaseModel):
    status: Literal["ok"]
    rule_version: str
    prompt_version: str  # bản chính (ảnh mockup)
    prompt_versions: dict[str, str]  # loại ảnh → bản lời dặn
    metrics_version: str
