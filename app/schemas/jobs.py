"""Định dạng job của server agent. Kết quả của job có cùng dạng với CheckResponse."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.checks import CheckRequest, CheckResponse

JobStatus = Literal["queued", "running", "completed", "failed"]
ErrorCode = Literal["input_error", "download_error", "gpt_unavailable", "internal_error"]


class JobRequest(CheckRequest):
    callback_url: str | None = Field(None, description="https, máy chủ trong AGENT_CALLBACK_HOSTS; agent POST job đã xong "
                                                       "tới đây, ký header X-Agent-Signature")


class JobError(BaseModel):
    code: ErrorCode
    message: str


class JobView(BaseModel):
    """Không trả lại request: link design có chữ ký, không nhắc lại."""

    job_id: str
    status: JobStatus
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    result: CheckResponse | None = None
    error: JobError | None = None

    @classmethod
    def from_job(cls, job):
        return cls(**{key: job[key] for key in ("job_id", "status", "created_at", "started_at", "finished_at", "result",
                                                 "error")})
