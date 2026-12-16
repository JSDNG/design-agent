"""Xử lý một lượt phân loại design × màu áo cho server. Không phụ thuộc web, không ghi database của hệ thống gọi."""

import hashlib
import io
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from agents.color_classifier import shortlist, workflow
from app.core import colors, download, mockups
from providers import ai

log = logging.getLogger("agent.server")

# File design hiện lớn nhất khoảng 11 MB; giới hạn để một request không làm đầy ổ đĩa.
MAX_UPLOAD_BYTES = 40 * 1024 * 1024
DESIGNS_DIR = Path(__file__).resolve().parents[2] / "data/designs"  # file design theo sha256; data/ không commit


def color_names(colors):
    """Tên màu chuẩn hoá (viết hoa, bỏ khoảng trắng hai đầu), giữ thứ tự gửi lên."""
    return [color.upper().strip() for color in colors]


class InputError(ValueError):
    """Request sai (link không nhận được, kiểu áo hay màu không có, file không phải PNG): trả 400."""


class DownloadError(RuntimeError):
    """Không tải được design từ link hợp lệ: trả 502."""


class AiUnavailable(RuntimeError):
    """Request muốn AI xem ca khó nhưng máy chưa sẵn sàng (chưa đặt OPENAI_API_KEY, chưa cài codex): trả 503."""


@dataclass(frozen=True)
class ClassificationService:
    """Phân loại một design trên các màu áo: kiểm đầu vào, tải hoặc nhận file, đo, áp luật, gửi AI ca khó."""

    scope: set
    references: Callable[[str], dict]  # loại áo → {màu: [hex]}
    ask: Callable
    download: Callable[[str], Path]
    ai_available: Callable[[], bool]
    out_dir: Path = workflow.OUT_DIR
    designs_dir: Path = DESIGNS_DIR
    measure: Callable = field(default=workflow.measure)
    ai_model: str | None = None  # chỉ để ghi vào kết quả; model thật gửi đi nằm trong `ask`
    ai_unavailable: str = ai.get(ai.DEFAULT).UNAVAILABLE  # câu báo 503 khi ai_available() sai
    popular: dict[str, list[str]] = field(default_factory=dict)  # kiểu áo → màu bán chạy, nhiều đơn trước
    mockups: dict[str, dict] = field(default_factory=dict)  # kiểu áo → {màu: Mockup}; màu không có thì ca khó không gửi AI

    def styles(self):
        """{loại áo: [màu]} kiểm tra được."""
        table = {}
        for style, color in self.scope:
            table.setdefault(style, []).append(color)
        return {style: sorted(colors) for style, colors in sorted(table.items())}

    def validate_ai(self):
        """AI xem ca khó phải sẵn sàng (khoá OpenAI hoặc lệnh codex): kiểm lúc nhận request, trước khi tải design."""
        if not self.ai_available():
            raise AiUnavailable(self.ai_unavailable)

    def split_colors(self, style, colors):
        """Tách màu gửi lên thành (màu chấm được, màu không có trong bảng màu chuẩn), giữ thứ tự gửi lên.

        Màu lạ được bỏ qua (kết quả ghi status unknown_color), không làm hỏng cả lượt. Kiểu áo lạ, hoặc không còn
        màu nào chấm được, thì báo lỗi; kiểm lúc nhận request, trước khi tải design."""
        allowed = sorted(color for known, color in self.scope if known == style)
        if not allowed:
            raise InputError(f"Không có kiểu áo {style} trong bảng màu chuẩn. "
                             f"Chọn: {', '.join(sorted({known for known, _ in self.scope}))}")
        names = color_names(colors)
        known = [name for name in names if name in allowed]
        unknown = [name for name in names if name not in allowed]
        if not known:
            raise InputError(f"{', '.join(unknown)} không có trong bảng màu chuẩn của {style}. Chọn: {', '.join(allowed)}")
        return known, unknown

    def fetch(self, url):
        """Tải design ngay (lúc nhận request): link sai → InputError (400), tải lỗi → DownloadError (502)."""
        try:
            return self.download(url)
        except download.LinkRefused as error:
            raise InputError(str(error)) from error
        except download.DownloadFailed as error:
            raise DownloadError(str(error)) from error

    def design_path(self, sha256):
        """File design đã tải lúc nhận lượt phân loại."""
        path = Path(self.designs_dir) / f"{sha256}.png"
        if not path.is_file():
            raise DownloadError("File design không còn trên máy agent, hãy gửi lại lượt phân loại")
        return path

    def save_upload(self, body):
        """Lưu file tải lên theo sha256 sau khi kiểm đúng là PNG."""
        if len(body) > MAX_UPLOAD_BYTES:
            raise InputError(f"File quá lớn: tối đa {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
        try:
            with Image.open(io.BytesIO(body)) as image:
                if image.format != "PNG":
                    raise InputError("File design phải là PNG")
                image.verify()
        except (UnidentifiedImageError, OSError, SyntaxError) as error:
            raise InputError("File design không đọc được như ảnh PNG") from error
        path = Path(self.designs_dir) / f"{hashlib.sha256(body).hexdigest()}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        return path

    def classify(self, design, style, colors, source, ai_review=True):
        """Đo, áp luật; ca khó gửi AI (GPT) xem design trên mockup trơn; ghi nối nhật ký với kênh api.

        ai_review=False chỉ dùng cho chọn sơ bộ màu (chỉ code, trả ngay)."""
        if ai_review:
            self.validate_ai()
        try:
            result = self.measure(design, style, colors, self.scope, self.references(style))
        except ValueError as error:
            raise InputError(str(error)) from error
        if ai_review:
            images = workflow.previews(design, result, self.mockups.get(style), self.out_dir)
            workflow.add_vision(result, images, self.ask, model=self.ai_model)
        result["input"] = {"source": source, "ai_review": ai_review}
        return workflow.record_run(result, Path(self.out_dir) / "runs.jsonl", channel="api")

    def validate_shortlist_style(self, style):
        """Kiểu áo phải có bảng màu bán chạy; kiểm trước khi tải design."""
        if style not in self.popular:
            raise InputError(f"Chưa có màu bán chạy của kiểu áo {style}. Chọn: {', '.join(sorted(self.popular))}")

    def shortlist(self, design, style, limit):
        """Chọn sơ bộ màu trước khi gen mockup: đo design trên các màu bán chạy (chỉ code), bỏ màu chìm rõ.

        Trả (kết quả đo đã ghi nhật ký, {"selected", "excluded", "spare"}).
        """
        self.validate_shortlist_style(style)
        result = self.classify(design, style, self.popular[style], source="shortlist", ai_review=False)
        return result, shortlist.pick(result, limit)


def default_service(settings):
    """Dịch vụ dùng dữ liệu thật: bảng màu chuẩn (configs/colors), AI theo AGENT_AI_PROVIDER (OpenAI API hoặc Codex).

    File design và nhật ký ghi trong AGENT_DATA_DIR. Không ghi link xuống đĩa: link R2 có chữ ký và có hạn.
    """
    table = colors.load()
    provider = ai.get(settings.ai_provider)
    standard = mockups.load(table, settings.mockup_images)
    for style, absent in standard.missing.items():
        log.warning("Kiểu áo %s: %d dòng trong configs/mockups.csv chưa có ảnh trong %s", style, len(absent),
                    settings.mockup_images)
    usable = mockups.for_styles(standard.mockups, table)
    for style, absent in mockups.missing(table, usable).items():
        log.info("Kiểu áo %s: %d màu chưa có mockup trơn (ca khó không gửi AI): %s", style, len(absent), ", ".join(absent))
    return ClassificationService(
        scope=colors.scope(table), references=partial(colors.references, table), ask=partial(provider.ask, model=settings.ai_model), ai_model=settings.ai_model,
        download=partial(download.save, folder=settings.designs_dir), ai_available=provider.available, ai_unavailable=provider.UNAVAILABLE,
        out_dir=settings.runs_dir, designs_dir=settings.designs_dir, popular=colors.load_popular(table),
        mockups=usable)
