"""Cấu hình server agent, đọc từ biến môi trường (xem `.env.example`). Không có giá trị bí mật mặc định."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Một nơi duy nhất ghi số phiên bản server; test kiểm khớp pyproject.toml và tên image trong docker-compose.yml.
VERSION = "0.3.0"
DEFAULT_DATA_DIR = ROOT / "data"  # data/ không commit
DEFAULT_WORKERS = 2
# Khoá ngắn hơn thì server từ chối chạy. Tạo: python3 -c "import secrets; print(secrets.token_urlsafe(32))" (43 ký tự).
MIN_KEY_LENGTH = 32
TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


def _hosts(value):
    return frozenset(host.strip().lower() for host in (value or "").split(",") if host.strip())


@dataclass(frozen=True)
class Settings:
    api_key: str | None  # AGENT_API_KEY: khoá InkMotion gửi trong header Authorization: Bearer …
    workers: int = DEFAULT_WORKERS  # AGENT_WORKERS: số lượt phân loại xử lý cùng lúc
    data_dir: Path = DEFAULT_DATA_DIR  # AGENT_DATA_DIR: thư mục duy nhất server ghi (hàng đợi, file design, nhật ký)
    design_hosts: frozenset = frozenset()  # thêm vào danh sách máy chủ được tải design, vd. máy chủ R2 của InkMotion
    callback_hosts: frozenset = frozenset()  # máy chủ được gọi lại khi lượt phân loại xong
    docs: bool = False  # AGENT_DOCS: bật /docs và /openapi.json; tắt trên máy chủ thật trừ khi cần

    @property
    def queue_path(self):
        return self.data_dir / "queue.sqlite"

    @property
    def designs_dir(self):
        return self.data_dir / "designs"

    @property
    def runs_dir(self):
        return self.data_dir / "runs"

    @classmethod
    def from_env(cls, env=os.environ):
        return cls(api_key=env.get("AGENT_API_KEY") or None,
                   workers=int(env.get("AGENT_WORKERS") or DEFAULT_WORKERS),
                   data_dir=Path(env.get("AGENT_DATA_DIR") or DEFAULT_DATA_DIR),
                   design_hosts=_hosts(env.get("AGENT_DESIGN_HOSTS")),
                   callback_hosts=_hosts(env.get("AGENT_CALLBACK_HOSTS")),
                   docs=(env.get("AGENT_DOCS") or "").strip().lower() in TRUE_VALUES)
