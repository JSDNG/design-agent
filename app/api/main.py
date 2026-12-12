"""Server agent: nhận job kiểm design × màu áo qua API, xử lý nền, trả kết quả khi hỏi lại hoặc gọi lại.

Không ghi database của hệ thống gọi; chỉ lưu hàng đợi job của chính nó (SQLite trong AGENT_DATA_DIR).
Cấu hình bằng biến môi trường, xem `.env.example` và docs/integration/nhung-agent-vao-inkmotion.md.

Chạy từ gốc repo:
    AGENT_API_KEY=… .venv/bin/python -m app.api.main                 # http://127.0.0.1:8000/docs
    .venv/bin/python -m app.api.main --no-auth                        # thử trên máy, chỉ 127.0.0.1
    AGENT_API_KEY=… .venv/bin/python -m app.api.main --host 0.0.0.0  # cho máy khác gọi (đặt sau HTTPS)
"""

import argparse
import contextlib
import hmac
import ipaddress
import logging
from functools import lru_cache
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from agents.color_classifier import decision, vision
from app.core import callbacks, checks, jobs
from app.core.config import MIN_KEY_LENGTH, Settings
from app.schemas.checks import MAX_COLORS, CheckRequest, CheckResponse, Health
from app.schemas.jobs import JobRequest, JobView
from tools.contrast_analysis import metrics

log = logging.getLogger("agent.server")


@lru_cache
def get_settings():
    return Settings.from_env()


@lru_cache
def get_service():
    return checks.default_service(get_settings().design_hosts)


def processor(service):
    """Xử lý một job: tải design, đo, gửi GPT ca khó; trả kết quả dạng CheckResponse."""
    def process(request):
        design = service.fetch(request["design_url"])
        result = service.check(design, request["product_style"], request["colors"], request["use_gpt"], source="job")
        return CheckResponse.from_result(result).model_dump(mode="json")
    return process


def notifier(settings, send=callbacks.send):
    """Job xong (hay lỗi) mà có callback_url thì POST job tới đó, ký bằng AGENT_API_KEY."""
    def notify(job):
        url = job["request"].get("callback_url")
        if url:
            send(url, JobView.from_job(job).model_dump(mode="json"), settings.api_key)
    return notify


@lru_cache
def get_runner():
    settings = get_settings()
    store = jobs.JobStore(settings.data_dir / "jobs.sqlite")
    return jobs.JobRunner(store, processor(get_service()), settings.workers, notifier(settings))


@contextlib.asynccontextmanager
async def lifespan(app):
    runner = get_runner()
    runner.start()
    log.info("Server agent sẵn sàng: %s luồng xử lý job", runner.workers)
    yield
    runner.stop()


def docs_urls(settings):
    """/docs và /openapi.json chỉ có khi AGENT_DOCS bật; ReDoc luôn tắt."""
    if settings.docs:
        return {"docs_url": "/docs", "redoc_url": None, "openapi_url": "/openapi.json"}
    return {"docs_url": None, "redoc_url": None, "openapi_url": None}


app = FastAPI(title="Design Color Agent", version="0.3.0", lifespan=lifespan, **docs_urls(get_settings()),
              description="Kiểm tra design hợp màu áo nào. Gợi ý cấp 1; không ghi database của hệ thống gọi.\n\n"
                          "Mọi đường dẫn `/v1/*` cần khoá: bấm **Authorize**, dán `AGENT_API_KEY` (không gõ chữ Bearer).")

# Header an toàn cho mọi response: không đoán kiểu nội dung, không lưu cache (kết quả và job), không nhúng khung,
# không gửi Referer. /docs tải Swagger UI từ CDN nên không đặt Content-Security-Policy chung.
SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                    "X-Frame-Options": "DENY"}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


SettingsDep = Annotated[Settings, Depends(get_settings)]
Service = Annotated[checks.CheckService, Depends(get_service)]
Runner = Annotated[jobs.JobRunner, Depends(get_runner)]


KEY_DESCRIPTION = "AGENT_API_KEY, gửi trong header `Authorization: Bearer <khoá>`."
# Khai báo trong OpenAPI để /docs có nút Authorize; tự kiểm khoá (auto_error=False) để mọi lỗi đều là 401 như nhau.
bearer = HTTPBearer(scheme_name="AgentApiKey", description=KEY_DESCRIPTION, auto_error=False)


def require_key(settings: SettingsDep,
                credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)] = None):
    """Header Authorization: Bearer <AGENT_API_KEY>, so khớp thời gian hằng. Không đặt khoá (--no-auth trên máy) thì bỏ qua."""
    if settings.api_key is None:
        return
    token = credentials.credentials if credentials else ""
    if not hmac.compare_digest(token.encode(), settings.api_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sai hoặc thiếu khoá API",
                            headers={"WWW-Authenticate": "Bearer"})


Authorized = [Depends(require_key)]
ERRORS = {checks.InputError: 400, checks.DownloadError: 502, checks.GptUnavailable: 503,
          jobs.IdempotencyConflict: 409}


def _error_handler(status_code):
    async def handle(request: Request, error: Exception):
        return JSONResponse(status_code=status_code, content={"detail": str(error)})
    return handle


for error_type, status_code in ERRORS.items():
    app.add_exception_handler(error_type, _error_handler(status_code))


@app.get("/health", response_model=Health)
def health():
    return Health(status="ok", rule_version=decision.load_rules()["version"], prompt_version=vision.PROMPT_VERSION,
                  metrics_version=metrics.METRICS_VERSION)


@app.get("/v1/styles", response_model=dict[str, list[str]], dependencies=Authorized)
def styles(service: Service):
    return service.styles()


@app.post("/v1/jobs", response_model=JobView, status_code=status.HTTP_202_ACCEPTED, dependencies=Authorized,
          responses={200: {"description": "Idempotency-Key đã có với cùng request: trả job cũ"},
                     409: {"description": "Idempotency-Key đã dùng cho request khác"}})
def submit_job(request: JobRequest, service: Service, runner: Runner, settings: SettingsDep, response: Response,
               idempotency_key: Annotated[str | None, Header(max_length=200)] = None):
    """Xếp hàng một job. Kiểm link, màu áo và GPT ngay; lỗi tải hay chấm báo trong job."""
    service.check_url(request.design_url)
    service.check_gpt(request.use_gpt)
    if request.callback_url and not (settings.api_key and callbacks.allowed(request.callback_url, settings.callback_hosts)):
        raise checks.InputError("callback_url không được nhận: chỉ https tới máy chủ trong AGENT_CALLBACK_HOSTS")
    job, created = runner.store.create(request.model_dump(mode="json"), idempotency_key)
    if created:
        runner.wake()
    else:
        response.status_code = status.HTTP_200_OK
    return JobView.from_job(job)


@app.get("/v1/jobs/{job_id}", response_model=JobView, dependencies=Authorized)
def read_job(job_id: str, runner: Runner):
    job = runner.store.get(job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không có job này")
    return JobView.from_job(job)


@app.post("/v1/checks", response_model=CheckResponse, dependencies=Authorized)
def check_by_url(request: CheckRequest, service: Service):
    """Chấm ngay, đợi kết quả trong response (để thử; hệ thống nên dùng /v1/jobs)."""
    design = service.fetch(request.design_url)
    return CheckResponse.from_result(
        service.check(design, request.product_style, request.colors, request.use_gpt, source="url"))


@app.post("/v1/checks/upload", response_model=CheckResponse, dependencies=Authorized)
def check_by_upload(file: Annotated[UploadFile, File(description="PNG đem in")],
                    product_style: Annotated[str, Form()],
                    colors: Annotated[list[str], Form(min_length=1, max_length=MAX_COLORS)],
                    service: Service, use_gpt: Annotated[bool, Form()] = False):
    design = service.save_upload(file.file.read(checks.MAX_UPLOAD_BYTES + 1))
    return CheckResponse.from_result(service.check(design, product_style, colors, use_gpt, source="upload"))


def _loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"


def check_startup(settings, host, no_auth):
    """Có khoá thì khoá phải đủ dài và không đi cùng --no-auth; không có khoá thì chỉ chạy --no-auth trên chính máy này."""
    if settings.api_key:
        if no_auth:
            raise SystemExit("Đã đặt AGENT_API_KEY thì không dùng --no-auth.")
        if len(settings.api_key) < MIN_KEY_LENGTH:
            raise SystemExit(f"AGENT_API_KEY quá ngắn (cần ít nhất {MIN_KEY_LENGTH} ký tự). "
                             'Tạo: python3 -c "import secrets; print(secrets.token_urlsafe(32))"')
        return
    if not no_auth:
        raise SystemExit("Chưa đặt AGENT_API_KEY. Thử trên máy thì thêm --no-auth (chỉ nghe 127.0.0.1).")
    if not _loopback(host):
        raise SystemExit("--no-auth chỉ dùng với --host 127.0.0.1")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1", help="mặc định chỉ máy này truy cập được")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-auth", action="store_true", help="bỏ kiểm khoá API, chỉ khi nghe 127.0.0.1")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    check_startup(get_settings(), args.host, args.no_auth)
    uvicorn.run(app, host=args.host, port=args.port, server_header=False)


if __name__ == "__main__":
    main()
