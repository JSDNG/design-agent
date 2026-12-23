"""Viết title TikTok Shop cho một design. Không phụ thuộc web, không ghi database của hệ thống gọi."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from agents.title_writer import checker, writer
from app.core.classifier import AiUnavailable
from providers import ai

log = logging.getLogger("agent.titles")


@dataclass(frozen=True)
class TitleService:
    """Gọi agent viết title từ file design (gửi thẳng PNG đem in cho AI). Tải design và kiểm AI sẵn sàng dùng chung ClassificationService."""

    ask: Callable  # ask(image, prompt, schema, model=…) của providers
    ai_model: str  # gửi cho `ask` và ghi vào kết quả
    rules: dict = field(default_factory=checker.load_rules)

    def suggest(self, design, item):
        """Kết quả của writer.write kèm design_id, model và thời gian. AI lỗi thì ném AiUnavailable, không trả title."""
        started = time.monotonic()
        design = Path(design)
        result = writer.write(item, design, self.ask, self.rules, model=self.ai_model)
        if result["status"] == "error":
            log.warning("Viết title lỗi ở lần %s: %s", result["attempts"], result["note"])  # vào nhật ký của lượt
            raise AiUnavailable("AI viết title bị lỗi, hãy gửi lại với Idempotency-Key mới")
        return {**result, "design_id": design.stem, "ai_model": self.ai_model,
                "latency_ms": round((time.monotonic() - started) * 1000, 1)}


def default_service(settings):
    """Dịch vụ thật: AI theo AGENT_AI_PROVIDER."""
    provider = ai.get(settings.ai_provider)
    return TitleService(ask=provider.ask, ai_model=settings.ai_model)
