"""Xử lý một request kiểm tra design × màu áo cho API chạy thử. Không phụ thuộc web, không ghi database."""

import hashlib
import io
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from agents.color_classifier import workflow
from app.core import colors, download
from providers import openai_api

# File design hiện lớn nhất khoảng 11 MB; giới hạn để một request không làm đầy ổ đĩa.
MAX_UPLOAD_BYTES = 40 * 1024 * 1024
DESIGNS_DIR = Path(__file__).resolve().parents[2] / "data/designs"  # file design theo sha256; data/ không commit


class InputError(ValueError):
    """Request sai (link lạ, loại áo hay màu không có, file không phải PNG): trả 400."""


class DownloadError(RuntimeError):
    """Không tải được design từ link hợp lệ: trả 502."""


class GptUnavailable(RuntimeError):
    """Request muốn gọi GPT nhưng máy chưa đặt OPENAI_API_KEY: trả 503."""


@dataclass(frozen=True)
class CheckService:
    scope: set
    references: Callable[[str], dict]  # loại áo → {màu: [hex]}
    ask: Callable
    download: Callable[[str], Path]
    gpt_available: Callable[[], bool]
    out_dir: Path = workflow.OUT_DIR
    designs_dir: Path = DESIGNS_DIR
    measure: Callable = field(default=workflow.measure)
    extra_hosts: frozenset = frozenset()  # máy chủ tải design thêm, vd. R2 của InkMotion (AGENT_DESIGN_HOSTS)

    def styles(self):
        """{loại áo: [màu]} kiểm tra được."""
        table = {}
        for style, color in self.scope:
            table.setdefault(style, []).append(color)
        return {style: sorted(colors) for style, colors in sorted(table.items())}

    def hosts(self):
        return download.DEFAULT_HOSTS | self.extra_hosts

    def check_url(self, url):
        """Link lạ bị từ chối trước khi tải; câu lỗi không chứa link."""
        if not download.allowed(url, self.hosts()):
            raise InputError(f"Link không được nhận: chỉ https từ {', '.join(sorted(self.hosts()))}")

    def check_gpt(self, use_gpt):
        if use_gpt and not self.gpt_available():
            raise GptUnavailable("Máy chạy API chưa đặt OPENAI_API_KEY nên chưa gọi được GPT")

    def fetch(self, url):
        """Tải design từ link đã kiểm."""
        self.check_url(url)
        try:
            return self.download(url)
        except (ValueError, OSError) as error:
            raise DownloadError(str(error)) from error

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

    def check(self, design, style, colors, use_gpt, source):
        """Đo, áp luật; ca khó gửi GPT khi use_gpt; ghi nối nhật ký với kênh api."""
        self.check_gpt(use_gpt)
        try:
            result = self.measure(design, style, colors, self.scope, self.references(style))
        except ValueError as error:
            raise InputError(str(error)) from error
        if use_gpt:
            images = workflow.previews(design, result, self.references(style), self.out_dir)
            workflow.add_vision(result, images, self.ask)
        result["input"] = {"source": source, "use_gpt": use_gpt}
        return workflow.record_run(result, Path(self.out_dir) / "runs.jsonl", channel="api")


def default_service(extra_hosts=frozenset()):
    """Dịch vụ dùng dữ liệu thật: bảng màu chuẩn (configs/colors), GPT qua OpenAI API.

    Không ghi link xuống đĩa: link R2 có chữ ký và có hạn.
    """
    table = colors.load()
    hosts = download.DEFAULT_HOSTS | frozenset(extra_hosts)
    return CheckService(scope=colors.scope(table), references=partial(colors.references, table), ask=openai_api.ask,
                        download=partial(download.save, folder=DESIGNS_DIR, hosts=hosts),
                        gpt_available=openai_api.available, extra_hosts=frozenset(extra_hosts))
