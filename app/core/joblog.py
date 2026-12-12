"""Nhật ký theo id lượt phân loại: `AGENT_DATA_DIR/logs/<id>.jsonl`, mỗi dòng một sự kiện JSON.

Sự kiện: received (lúc nhận), repeated (gửi lại cùng Idempotency-Key), started, completed (kèm kết quả đầy đủ),
failed (mã và câu lỗi), log (mọi dòng log phát ra trong lúc xử lý lượt đó, vd. câu lỗi đầy đủ của OpenAI,
traceback của lỗi nội bộ). Không ghi link design (link có chữ ký); request ghi sha256 của file.

Xem: docker exec design-color-agent cat /app/data/logs/<id>.jsonl
"""

import contextlib
import contextvars
import datetime
import json
import logging
import re
import threading
from pathlib import Path

# Lượt phân loại đang xử lý trên luồng hiện tại; JobLogHandler dựa vào đây để biết ghi vào file nào.
current_job = contextvars.ContextVar("current_job", default=None)
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class JobLog:
    def __init__(self, folder):
        self.folder = Path(folder)
        self._lock = threading.Lock()

    def path(self, job_id):
        if not SAFE_ID.match(job_id):
            raise ValueError("id lượt phân loại không hợp lệ")
        return self.folder / f"{job_id}.jsonl"

    def write(self, job_id, event, **fields):
        line = json.dumps({"at": _now(), "event": event, **fields}, ensure_ascii=False, default=str)
        path = self.path(job_id)
        with self._lock:
            self.folder.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as file:
                file.write(line + "\n")

    def read(self, job_id):
        path = self.path(job_id)
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]

    @contextlib.contextmanager
    def bind(self, job_id):
        """Trong khối này, log phát ra trên luồng hiện tại được ghi vào nhật ký của `job_id`."""
        token = current_job.set(job_id)
        try:
            yield
        finally:
            current_job.reset(token)


class JobLogHandler(logging.Handler):
    """Chép các dòng log phát ra trong lúc xử lý một lượt phân loại vào nhật ký của lượt đó."""

    def __init__(self, journal: JobLog, level=logging.INFO):
        super().__init__(level)
        self.journal = journal
        self._formatter = logging.Formatter()

    def emit(self, record):
        job_id = current_job.get()
        if job_id is None:
            return
        fields = {"level": record.levelname, "logger": record.name, "message": record.getMessage()}
        if record.exc_info:
            fields["traceback"] = self._formatter.formatException(record.exc_info)
        try:
            self.journal.write(job_id, "log", **fields)
        except Exception:  # ghi nhật ký lỗi không được làm hỏng lượt phân loại
            self.handleError(record)
