"""Hàng đợi job của server agent: lưu trên đĩa (SQLite) để tắt máy không mất job, xử lý bằng vài luồng nền.

Trạng thái: queued → running → completed | failed. Job đang chạy dở khi server tắt được xếp lại hàng khi mở lại.
Chống trùng: cùng Idempotency-Key và cùng request trả lại job cũ; cùng khoá mà khác request là xung đột.
"""

import contextlib
import datetime
import json
import logging
import sqlite3
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path

from app.core import classifier
from app.core.joblog import JobLog

log = logging.getLogger("agent.jobs")
# Lỗi đã biết → mã lỗi trả cho bên gửi; lỗi khác là internal_error, không lộ chi tiết nội bộ.
# Mã lỗi khi lượt phân loại đã nhận rồi mới hỏng; trùng tên với mã lỗi HTTP của API (app/schemas/classifications.py ErrorCode).
ERROR_CODES = {classifier.InputError: "invalid_input", classifier.DownloadError: "download_failed",
               classifier.AiUnavailable: "ai_unavailable"}
INTERNAL_MESSAGE = "Lỗi nội bộ của agent"

SCHEMA = """
create table if not exists jobs (
  id text primary key,
  idempotency_key text unique,
  status text not null check (status in ('queued', 'running', 'completed', 'failed')),
  request text not null,
  result text,
  error_code text,
  error_message text,
  created_at text not null,
  started_at text,
  finished_at text
);
create index if not exists jobs_status_created on jobs (status, created_at);
"""


class IdempotencyConflict(ValueError):
    """Idempotency-Key đã dùng cho một request khác."""


def _now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _canonical(request):
    return json.dumps(request, ensure_ascii=False, sort_keys=True)


def _same_request(stored, text):
    """Request đã lưu có trùng request mới không. Bản cũ lưu thêm ai_review; nay AI luôn xem ca khó nên
    ai_review=true là cùng request, còn ai_review=false cho kết quả khác."""
    old = json.loads(stored)
    if old.get("ai_review") is True:
        del old["ai_review"]
    return _canonical(old) == text


class JobStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._db.execute("pragma journal_mode=wal")
            self._db.executescript(SCHEMA)

    def _row(self, row):
        if row is None:
            return None
        error = {"code": row["error_code"], "message": row["error_message"]} if row["error_code"] else None
        return {"job_id": row["id"], "status": row["status"], "request": json.loads(row["request"]),
                "result": json.loads(row["result"]) if row["result"] else None, "error": error,
                "created_at": row["created_at"], "started_at": row["started_at"], "finished_at": row["finished_at"]}

    def create(self, request, idempotency_key=None):
        """(job, True) khi tạo mới; (job cũ, False) khi khoá đã có với cùng request."""
        text = _canonical(request)
        with self._lock:
            if idempotency_key:
                old = self._db.execute("select * from jobs where idempotency_key = ?", (idempotency_key,)).fetchone()
                if old:
                    if not _same_request(old["request"], text):
                        raise IdempotencyConflict("Idempotency-Key đã dùng cho request khác")
                    return self._row(old), False
            job_id = uuid.uuid4().hex
            self._db.execute("insert into jobs (id, idempotency_key, status, request, created_at) values (?, ?, 'queued', ?, ?)",
                             (job_id, idempotency_key, text, _now()))
            return self._row(self._db.execute("select * from jobs where id = ?", (job_id,)).fetchone()), True

    def get(self, job_id):
        with self._lock:
            return self._row(self._db.execute("select * from jobs where id = ?", (job_id,)).fetchone())

    def claim_next(self):
        """Lấy job xếp hàng lâu nhất và đánh dấu running; None khi hết."""
        with self._lock:
            row = self._db.execute("update jobs set status = 'running', started_at = ? where id = ("
                                   "select id from jobs where status = 'queued' order by created_at, rowid limit 1) "
                                   "returning *", (_now(),)).fetchone()
            return self._row(row)

    def finish(self, job_id, result):
        with self._lock:
            self._db.execute("update jobs set status = 'completed', result = ?, finished_at = ? where id = ?",
                             (json.dumps(result, ensure_ascii=False), _now(), job_id))

    def fail(self, job_id, code, message):
        with self._lock:
            self._db.execute("update jobs set status = 'failed', error_code = ?, error_message = ?, finished_at = ? "
                             "where id = ?", (code, message, _now(), job_id))

    def requeue_running(self):
        with self._lock:
            return self._db.execute("update jobs set status = 'queued', started_at = null "
                                    "where status = 'running'").rowcount

    def close(self):
        with self._lock:
            self._db.close()

    def count(self, status):
        with self._lock:
            return self._db.execute("select count(*) from jobs where status = ?", (status,)).fetchone()[0]


class JobRunner:
    """Chạy job đang xếp hàng. `process(request) -> result`. Có `journal` thì ghi nhật ký theo id từng job."""

    def __init__(self, store: JobStore, process: Callable[[dict], dict], workers: int, journal: JobLog | None = None):
        self.store, self.process, self.workers, self.journal = store, process, workers, journal
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._busy = 0
        self._busy_lock = threading.Lock()
        self._threads = []

    def run_one(self):
        job = self.store.claim_next()
        if job is None:
            return False
        with self._busy_lock:
            self._busy += 1
        job_id = job["job_id"]
        try:
            with self._bound(job_id):
                self._record(job_id, "started")
                start = time.monotonic()
                try:
                    result = self.process(job["request"])
                except Exception as error:  # job lỗi không được làm chết luồng
                    code = next((c for kind, c in ERROR_CODES.items() if isinstance(error, kind)), "internal_error")
                    if code == "internal_error":
                        log.exception("Job %s lỗi nội bộ", job_id)  # traceback vào nhật ký của job
                    self._record(job_id, "failed", code=code, message=str(error),
                                 duration_s=round(time.monotonic() - start, 3))
                    self.store.fail(job_id, code, str(error) if code != "internal_error" else INTERNAL_MESSAGE)
                else:
                    self._record(job_id, "completed", duration_s=round(time.monotonic() - start, 3), result=result)
                    self.store.finish(job_id, result)
        finally:
            with self._busy_lock:
                self._busy -= 1
        return True

    def record(self, job_id, event, **fields):
        """Ghi một sự kiện vào nhật ký của job (vd. lúc API nhận request)."""
        self._record(job_id, event, **fields)

    def _record(self, job_id, event, **fields):
        if self.journal:
            try:
                self.journal.write(job_id, event, **fields)
            except OSError:  # đĩa đầy hay lỗi ghi: không được làm hỏng job
                log.warning("Không ghi được nhật ký job %s", job_id, exc_info=True)

    def _bound(self, job_id):
        return self.journal.bind(job_id) if self.journal else contextlib.nullcontext()

    def run_pending(self):
        """Chạy hết hàng đợi ngay trên luồng gọi (dùng cho test và chạy tay)."""
        while self.run_one():
            pass

    def _loop(self):
        while not self._stop.is_set():
            if not self.run_one():
                self._wake.wait(timeout=1)
                self._wake.clear()

    def start(self):
        requeued = self.store.requeue_running()
        if requeued:
            log.info("Xếp lại %s job đang chạy dở", requeued)
        for number in range(self.workers):
            thread = threading.Thread(target=self._loop, name=f"agent-job-{number}", daemon=True)
            thread.start()
            self._threads.append(thread)

    def wake(self):
        self._wake.set()

    def wait_idle(self, timeout):
        """True khi hàng đợi trống và không job nào đang chạy trong `timeout` giây."""
        stop_at = threading.Event()
        deadline = datetime.datetime.now() + datetime.timedelta(seconds=timeout)
        while datetime.datetime.now() < deadline:
            with self._busy_lock:
                busy = self._busy
            if busy == 0 and self.store.count("queued") == 0:
                return True
            stop_at.wait(0.05)
        return False

    def stop(self):
        self._stop.set()
        self._wake.set()
        for thread in self._threads:
            thread.join(timeout=5)
        self._threads.clear()
