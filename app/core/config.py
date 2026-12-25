"""Cấu hình server agent, đọc từ biến môi trường (xem `.env.example`). Không có giá trị bí mật mặc định."""

import os
from dataclasses import dataclass
from pathlib import Path

from providers import ai, openai_api

ROOT = Path(__file__).resolve().parents[2]
# Một nơi duy nhất ghi số phiên bản server; test kiểm khớp pyproject.toml và tên image trong docker-compose.yml.
VERSION = "0.5.0"
DEFAULT_DATA_DIR = ROOT / "data"  # data/ không commit
# Bộ ảnh mockup mặt trước đi cùng repo (đúng cột file của configs/mockups.csv); Docker gắn đúng thư mục này vào /app/mockups.
DEFAULT_MOCKUPS_DIR = ROOT / "mockups"
DEFAULT_WORKERS = 2
DEFAULT_TITLE_WORKERS = 1
DEFAULT_LISTING_WORKERS = 1
# Khoá ngắn hơn thì server từ chối chạy. Tạo: python3 -c "import secrets; print(secrets.token_urlsafe(32))" (43 ký tự).
MIN_KEY_LENGTH = 32
TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


@dataclass(frozen=True)
class Settings:
    api_key: str | None  # AGENT_API_KEY: khoá InkMotion gửi trong header Authorization: Bearer …
    workers: int = DEFAULT_WORKERS  # AGENT_WORKERS: số lượt phân loại xử lý cùng lúc
    title_workers: int = DEFAULT_TITLE_WORKERS  # AGENT_TITLE_WORKERS: số lượt gợi ý title xử lý cùng lúc
    listing_workers: int = DEFAULT_LISTING_WORKERS  # AGENT_LISTING_WORKERS: số lượt tạo bản nháp listing xử lý cùng lúc
    data_dir: Path = DEFAULT_DATA_DIR  # AGENT_DATA_DIR: thư mục duy nhất server ghi (hàng đợi, file design, nhật ký)
    docs: bool = False  # AGENT_DOCS: bật /docs và /openapi.json; tắt trên máy chủ thật trừ khi cần
    ai_model: str = openai_api.MODEL  # OPENAI_MODEL: model GPT xem ca khó; ghi vào từng kết quả AI xem
    ai_provider: str = ai.DEFAULT  # AGENT_AI_PROVIDER: openai (OpenAI API, mặc định) hoặc codex (Codex CLI đã đăng nhập)
    public_url: str | None = None  # AGENT_URL: địa chỉ bên ngoài gọi vào agent; deploy thì là https://<tên miền>
    mockups_dir: Path = DEFAULT_MOCKUPS_DIR  # AGENT_MOCKUPS_DIR: bộ mockup chuẩn (chỉ đọc); bỏ trống: mockups/ của repo

    @property
    def mockup_images(self):
        return self.mockups_dir

    @property
    def queue_path(self):
        return self.data_dir / "queue.sqlite"

    @property
    def title_queue_path(self):
        return self.data_dir / "title-queue.sqlite"

    @property
    def listing_queue_path(self):
        return self.data_dir / "listing-queue.sqlite"

    @property
    def designs_dir(self):
        return self.data_dir / "designs"

    @property
    def runs_dir(self):
        return self.data_dir / "runs"

    @property
    def logs_dir(self):
        return self.data_dir / "logs"

    @classmethod
    def from_env(cls, env=os.environ):
        return cls(api_key=env.get("AGENT_API_KEY") or None,
                   workers=int(env.get("AGENT_WORKERS") or DEFAULT_WORKERS),
                   title_workers=int(env.get("AGENT_TITLE_WORKERS") or DEFAULT_TITLE_WORKERS),
                   listing_workers=int(env.get("AGENT_LISTING_WORKERS") or DEFAULT_LISTING_WORKERS),
                   data_dir=Path(env.get("AGENT_DATA_DIR") or DEFAULT_DATA_DIR),
                   docs=(env.get("AGENT_DOCS") or "").strip().lower() in TRUE_VALUES,
                   ai_model=openai_api.model_name(env),
                   ai_provider=ai.provider_name(env),
                   public_url=(env.get("AGENT_URL") or "").strip().rstrip("/") or None,
                   mockups_dir=Path(env.get("AGENT_MOCKUPS_DIR") or DEFAULT_MOCKUPS_DIR))
