"""Server agent: nhận lượt phân loại design × màu áo và lượt gợi ý title qua API, xử lý nền; bên gọi hỏi lại kết quả theo id.

Không ghi database của hệ thống gọi; chỉ lưu hàng đợi job của chính nó (SQLite trong AGENT_DATA_DIR).
Cấu hình bằng biến môi trường, xem `.env.example` và docs/integration/nhung-agent-vao-inkmotion.md.

Chạy từ gốc repo:
    AGENT_API_KEY=… .venv/bin/python -m app.api.main                 # http://127.0.0.1:8002/docs
    .venv/bin/python -m app.api.main --no-auth                        # thử trên máy, chỉ 127.0.0.1
    AGENT_API_KEY=… .venv/bin/python -m app.api.main --host 0.0.0.0  # cho máy khác gọi (đặt sau HTTPS)
"""

import argparse
import contextlib
import hmac
import ipaddress
import logging
import urllib.parse
from functools import lru_cache
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException

from agents.color_classifier import decision, shortlist, vision
from agents.title_writer import checker, writer
from app.core import classifier, colors, jobs, listings, titles
from app.core.config import MIN_KEY_LENGTH, VERSION, Settings
from app.core.joblog import JobLog, JobLogHandler
from app.schemas.classifications import (MAX_COLORS, ClassificationRequest, ClassificationResult, ColorShortlist,
                                          DesignClassification, ErrorBody, Health, ShortlistRequest)
from app.schemas.listings import ListingDraft, ListingDraftRequest, ListingDraftResult
from app.schemas.titles import TitleSuggestion, TitleSuggestionRequest, TitleSuggestionResult
from tools.contrast_analysis import metrics

log = logging.getLogger("agent.server")


@lru_cache
def get_settings():
    try:
        return Settings.from_env()
    except ValueError as error:  # vd. AGENT_AI_PROVIDER lạ: dừng ngay với một câu báo, không tự đổi giá trị
        raise SystemExit(f"Cấu hình sai: {error}") from error


@lru_cache
def get_service():
    return classifier.default_service(get_settings())


def processor(service):
    """Xử lý một lượt phân loại (design đã tải lúc nhận): đo, gửi AI ca khó; trả kết quả dạng ClassificationResult."""
    def process(request):
        design = service.design_path(request["design_sha256"])
        known, unknown = service.split_colors(request["style_code"], request["colors"])
        result = service.classify(design, request["style_code"], known, source="api")
        return ClassificationResult.from_result(result, order=request["colors"], unknown=unknown).model_dump(mode="json")
    return process


@lru_cache
def get_runner():
    settings = get_settings()
    store = jobs.JobStore(settings.queue_path)
    return jobs.JobRunner(store, processor(get_service()), settings.workers, JobLog(settings.logs_dir))


@lru_cache
def get_title_service():
    return titles.default_service(get_settings())


def title_processor(service, title_service):
    """Xử lý một lượt gợi ý title (design đã tải lúc nhận); trả kết quả dạng TitleSuggestionResult."""
    def process(request):
        result = title_service.suggest(service.design_path(request["design_sha256"]), request["item"])
        return TitleSuggestionResult.from_result(result).model_dump(mode="json")
    return process


@lru_cache
def get_title_runner():
    """Hàng đợi riêng: viết title (tới vài phút một lượt) không chiếm luồng của phân loại màu."""
    settings = get_settings()
    store = jobs.JobStore(settings.title_queue_path)
    return jobs.JobRunner(store, title_processor(get_service(), get_title_service()), settings.title_workers,
                          JobLog(settings.logs_dir))


@lru_cache
def get_listing_service():
    return listings.ListingService(catalog=listings.Catalog.load(colors.load()), colors=get_service(), titles=get_title_service())


def listing_processor(listing_service):
    """Xử lý một lượt tạo bản nháp listing (design đã tải lúc nhận); trả kết quả dạng ListingDraftResult."""
    def process(request):
        design = listing_service.colors.design_path(request["design_sha256"])
        draft = listing_service.draft(design, request["style_code"], request["title"])
        return ListingDraftResult.from_draft(draft).model_dump(mode="json")
    return process


@lru_cache
def get_listing_runner():
    """Hàng đợi riêng: một lượt chấm mọi màu của mã áo và viết title, lâu hơn hẳn hai loại kia."""
    settings = get_settings()
    store = jobs.JobStore(settings.listing_queue_path)
    return jobs.JobRunner(store, listing_processor(get_listing_service()), settings.listing_workers, JobLog(settings.logs_dir))


@contextlib.asynccontextmanager
async def lifespan(app):
    runner, title_runner, listing_runner = get_runner(), get_title_runner(), get_listing_runner()
    capture = JobLogHandler(runner.journal)  # log trong lúc xử lý một lượt → logs/<id>.jsonl
    logging.getLogger().addHandler(capture)
    runner.start()
    title_runner.start()
    listing_runner.start()
    log.info("Server agent sẵn sàng tại %s: %s luồng phân loại, %s luồng viết title, %s luồng tạo listing, nhật ký theo id ở %s",
             get_settings().public_url or "(chưa đặt AGENT_URL)", runner.workers, title_runner.workers, listing_runner.workers,
             runner.journal.folder)
    yield
    runner.stop()
    title_runner.stop()
    listing_runner.stop()
    logging.getLogger().removeHandler(capture)


def docs_urls(settings):
    """/docs và /openapi.json chỉ có khi AGENT_DOCS bật; ReDoc luôn tắt."""
    if settings.docs:
        return {"docs_url": "/docs", "redoc_url": None, "openapi_url": "/openapi.json"}
    return {"docs_url": None, "redoc_url": None, "openapi_url": None}


def openapi_servers(settings):
    """Có AGENT_URL thì /docs gọi thử qua đúng địa chỉ đó (vd. sau reverse proxy)."""
    return {"servers": [{"url": settings.public_url}]} if settings.public_url else {}


app = FastAPI(title="Design Color Agent", version=VERSION, lifespan=lifespan, **docs_urls(get_settings()),
              **openapi_servers(get_settings()),
              description="Phân loại design theo từng màu áo: Hợp / Cân nhắc / Không hợp. Viết gợi ý title TikTok Shop US từ design. Tạo bản nháp listing. Chỉ gợi ý; không ghi database của hệ thống gọi.\n\n"
                          "Mọi đường dẫn `/v1/*` cần khoá: bấm **Authorize**, dán `AGENT_API_KEY` (không gõ chữ Bearer).")

# Header an toàn cho mọi response: không đoán kiểu nội dung, không lưu cache (kết quả phân loại), không nhúng khung,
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
Service = Annotated[classifier.ClassificationService, Depends(get_service)]
Runner = Annotated[jobs.JobRunner, Depends(get_runner)]
TitleRunner = Annotated[jobs.JobRunner, Depends(get_title_runner)]
Listings = Annotated[listings.ListingService, Depends(get_listing_service)]
ListingRunner = Annotated[jobs.JobRunner, Depends(get_listing_runner)]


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

# Mọi lỗi trả cùng dạng ErrorBody: {"error": {"code", "message", "details"?}} (Microsoft REST API Guidelines).
# Bên gọi phân loại bằng code.
DOMAIN_ERRORS = {classifier.InputError: (400, "invalid_input"), listings.StylePaused: (400, "style_paused"),
                 classifier.DownloadError: (502, "download_failed"),
                 classifier.AiUnavailable: (503, "ai_unavailable"), jobs.IdempotencyConflict: (409, "idempotency_conflict")}
HTTP_CODES = {401: "unauthorized", 404: "not_found", 405: "method_not_allowed"}
# Câu mặc định (tiếng Anh) của Starlette khi không có đường dẫn hay sai phương thức.
DEFAULT_MESSAGES = {"Not Found": "Không có đường dẫn này", "Method Not Allowed": "Đường dẫn không nhận phương thức này"}


def error_response(status_code, code, message, details=None, headers=None):
    body = ErrorBody(error={"code": code, "message": message, "details": details})
    return JSONResponse(status_code=status_code, content=body.model_dump(mode="json", exclude_none=True), headers=headers)


def _domain_handler(status_code, code):
    async def handle(request: Request, error: Exception):
        # Bị từ chối lúc gửi thì chưa có id: ghi vào log chung của server. Câu lỗi không chứa link.
        log.warning("Từ chối %s %s: %s %s", request.method, request.url.path, code, error)
        return error_response(status_code, code, str(error))
    return handle


for error_type, (status_code, code) in DOMAIN_ERRORS.items():
    app.add_exception_handler(error_type, _domain_handler(status_code, code))


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, error: StarletteHTTPException):
    code = HTTP_CODES.get(error.status_code, "internal_error" if error.status_code >= 500 else "invalid_input")
    message = DEFAULT_MESSAGES.get(str(error.detail), str(error.detail))
    return error_response(error.status_code, code, message, headers=getattr(error, "headers", None))


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    """Chỉ trả tên trường và lý do; không nhắc lại giá trị gửi lên (link design có chữ ký)."""
    details = [{"code": "invalid_input", "target": ".".join(str(part) for part in item["loc"] if part != "body"),
                "message": item["msg"]} for item in error.errors()]
    return error_response(422, "invalid_input", "Request sai định dạng", details)


@app.exception_handler(Exception)
async def internal_error(request: Request, error: Exception):
    log.exception("Lỗi nội bộ ở %s %s", request.method, request.url.path)
    return error_response(500, "internal_error", jobs.INTERNAL_MESSAGE)


def _errors(*codes):
    """Khai báo trong OpenAPI các mã lỗi một đường dẫn có thể trả, cùng dạng ErrorBody."""
    described = {400: "Request sai: link không phải https hoặc trỏ vào mạng nội bộ, kiểu áo hay màu không có, file không phải PNG",
                 401: "Sai hoặc thiếu khoá API", 404: "Không có lượt này",
                 409: "Idempotency-Key đã dùng cho request khác", 422: "Request sai định dạng (thiếu trường, sai kiểu)",
                 502: "Không tải được design từ link (máy chủ lỗi, hết giờ, file cụt hoặc không phải PNG)", 503: "Muốn AI xem mà máy agent chưa sẵn sàng (AGENT_AI_PROVIDER=openai: chưa đặt OPENAI_API_KEY; codex: chưa cài Codex CLI)"}
    return {code: {"model": ErrorBody, "description": described[code]} for code in codes}


@app.get("/health", response_model=Health)
def health(settings: SettingsDep):
    return Health(status="ok", version=VERSION, rule_version=decision.load_rules()["version"], prompt_version=vision.PROMPT_VERSION,
                  ai_model=settings.ai_model, ai_provider=settings.ai_provider, metrics_version=metrics.METRICS_VERSION,
                  title_rule_version=checker.load_rules()["version"], title_prompt_version=writer.PROMPT_VERSION)


@app.get("/v1/styles", response_model=dict[str, list[str]], dependencies=Authorized, responses=_errors(401))
def list_styles(service: Service):
    """Mã kiểu áo → tên màu kiểm được (bảng màu chuẩn)."""
    return service.styles()


@app.post("/v1/design-classifications", response_model=DesignClassification, status_code=status.HTTP_202_ACCEPTED, dependencies=Authorized,
          responses={200: {"model": DesignClassification,
                           "description": "Idempotency-Key đã có với cùng file, kiểu áo, màu: trả lượt phân loại cũ"},
                     **_errors(400, 401, 409, 422, 502, 503)})
def create_classification(request: ClassificationRequest, service: Service, runner: Runner, response: Response,
                          idempotency_key: Annotated[str | None, Header(max_length=200)] = None):
    """Nhận một lượt phân loại; ca khó luôn gửi AI xem design trên mockup trơn. Kiểm kiểu áo, màu, AI rồi **tải design ngay**: link sai hay không tải được thì báo lỗi luôn,
    tải được mới xếp hàng. Hàng đợi giữ sha256 của file, không giữ link (link có hạn, có chữ ký); chống trùng cũng so
    theo file nên InkMotion thử lại bằng link ký mới vẫn nhận lại lượt cũ."""
    service.split_colors(request.style_code, request.colors)
    service.validate_ai()
    design = service.fetch(request.design_url)
    queued = {"design_sha256": design.stem, "style_code": request.style_code,
              "colors": classifier.color_names(request.colors)}
    job, created = runner.store.create(queued, idempotency_key)
    runner.record(job["job_id"], "received" if created else "repeated", request=queued,
                  idempotency_key=idempotency_key)
    if created:
        runner.wake()
    else:
        response.status_code = status.HTTP_200_OK
    return DesignClassification.from_job(job)


@app.get("/v1/design-classifications/{classification_id}", response_model=DesignClassification,
         dependencies=Authorized, responses=_errors(401, 404, 422))
def get_classification(classification_id: str, runner: Runner):
    """`classification_id` là trường `id` của lượt phân loại."""
    job = runner.store.get(classification_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không có lượt phân loại này")
    return DesignClassification.from_job(job)


@app.post("/v1/instant-classifications", response_model=ClassificationResult, dependencies=Authorized,
          responses=_errors(400, 401, 422, 503))
def create_instant_classification(file: Annotated[UploadFile, File(description="PNG đem in")],
                         style_code: Annotated[str, Form()],
                         colors: Annotated[list[str], Form(min_length=1, max_length=MAX_COLORS)],
                         service: Service):
    """Chỉ để người thử: tải file PNG lên, đợi kết quả ngay trong response. Hệ thống gọi dùng /v1/design-classifications."""
    known, unknown = service.split_colors(style_code, colors)
    service.validate_ai()
    design = service.save_upload(file.file.read(classifier.MAX_UPLOAD_BYTES + 1))
    result = service.classify(design, style_code, known, source="upload")
    return ClassificationResult.from_result(result, order=classifier.color_names(colors), unknown=unknown)


@app.post("/v1/color-shortlists", response_model=ColorShortlist, dependencies=Authorized,
          responses=_errors(400, 401, 422, 502))
def create_color_shortlist(request: ShortlistRequest, service: Service):
    """Chọn sơ bộ màu trước khi gen mockup, **trả ngay** (không xếp hàng, không gọi AI): đo design trên các màu bán
    chạy của kiểu áo, bỏ màu code đo là chìm rõ, giữ tối đa `limit` màu theo thứ tự bán chạy. Kiểm kỹ các màu đã chọn
    thì gửi tiếp /v1/design-classifications."""
    service.validate_shortlist_style(request.style_code)
    design = service.fetch(request.design_url)
    result, picked = service.shortlist(design, request.style_code, request.limit)
    return ColorShortlist.from_result(result, picked, request.limit, shortlist.SHORTLIST_VERSION)


@app.post("/v1/title-suggestions", response_model=TitleSuggestion, status_code=status.HTTP_202_ACCEPTED, dependencies=Authorized,
          responses={200: {"model": TitleSuggestion,
                           "description": "Idempotency-Key đã có với cùng file và thông tin áo: trả lượt cũ"},
                     **_errors(400, 401, 409, 422, 502, 503)})
def create_title_suggestion(request: TitleSuggestionRequest, service: Service, runner: TitleRunner, response: Response,
                            idempotency_key: Annotated[str | None, Header(max_length=200)] = None):
    """Nhận một lượt gợi ý title, xử lý nền: AI xem design viết 3 title, code kiểm theo luật, không title nào qua thì viết
    lại một lần. **Tải design ngay lúc nhận** như /v1/design-classifications; hàng đợi giữ sha256 của file, không giữ link."""
    service.validate_ai()
    design = service.fetch(request.design_url)
    queued = {"design_sha256": design.stem, "item": request.to_item()}
    job, created = runner.store.create(queued, idempotency_key)
    runner.record(job["job_id"], "received" if created else "repeated", request=queued, idempotency_key=idempotency_key)
    if created:
        runner.wake()
    else:
        response.status_code = status.HTTP_200_OK
    return TitleSuggestion.from_job(job)


@app.get("/v1/title-suggestions/{suggestion_id}", response_model=TitleSuggestion, dependencies=Authorized,
         responses=_errors(401, 404, 422))
def get_title_suggestion(suggestion_id: str, runner: TitleRunner):
    """`suggestion_id` là trường `id` của lượt gợi ý title."""
    job = runner.store.get(suggestion_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không có lượt gợi ý title này")
    return TitleSuggestion.from_job(job)


@app.post("/v1/listing-drafts", response_model=ListingDraft, status_code=status.HTTP_202_ACCEPTED, dependencies=Authorized,
          responses={200: {"model": ListingDraft, "description": "Idempotency-Key đã có với cùng file, title và loại áo: trả lượt cũ"},
                     **_errors(400, 401, 409, 422, 502, 503)})
def create_listing_draft(request: ListingDraftRequest, service: Service, listing_service: Listings, runner: ListingRunner,
                         response: Response, idempotency_key: Annotated[str | None, Header(max_length=200)] = None):
    """Nhận một lượt tạo bản nháp listing, xử lý nền: chọn mã áo, viết 3 title, chấm mọi màu của mã áo và lấy tối đa 10 màu
    Hợp, kèm mô tả, giá, tồn kho, kiện hàng. Mã áo ngừng bán (vd. C1567) bị từ chối trước khi tải design: `style_paused`."""
    product = listing_service.catalog.pick(request.product_type, request.title)
    service.validate_ai()
    design = service.fetch(request.design_url)
    queued = {"design_sha256": design.stem, "style_code": product.style_code, "title": request.title}
    job, created = runner.store.create(queued, idempotency_key)
    runner.record(job["job_id"], "received" if created else "repeated", request=queued, idempotency_key=idempotency_key)
    if created:
        runner.wake()
    else:
        response.status_code = status.HTTP_200_OK
    return ListingDraft.from_job(job)


@app.get("/v1/listing-drafts/{draft_id}", response_model=ListingDraft, dependencies=Authorized, responses=_errors(401, 404, 422))
def get_listing_draft(draft_id: str, runner: ListingRunner):
    """`draft_id` là trường `id` của lượt tạo bản nháp."""
    job = runner.store.get(draft_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không có bản nháp listing này")
    return ListingDraft.from_job(job)


def _loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"


def check_public_url(url):
    """AGENT_URL phải là http(s) có tên máy chủ; ngoài chính máy này (127.0.0.1, localhost) thì phải https."""
    if url is None:
        return
    parts = urllib.parse.urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise SystemExit("AGENT_URL phải có dạng https://<tên miền> (máy thử: http://127.0.0.1:8002)")
    if parts.scheme != "https" and not _loopback(parts.hostname):
        raise SystemExit("AGENT_URL phải là https khi không chạy trên chính máy này: khoá API đi qua mạng")


def check_startup(settings, host, no_auth):
    """Có khoá thì khoá phải đủ dài và không đi cùng --no-auth; không có khoá thì chỉ chạy --no-auth trên chính máy này.
    AGENT_URL (nếu đặt) phải đúng dạng, và là https khi không phải chính máy này."""
    check_public_url(settings.public_url)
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
    parser.add_argument("--port", type=int, default=8002)
    parser.add_argument("--no-auth", action="store_true", help="bỏ kiểm khoá API, chỉ khi nghe 127.0.0.1")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    check_startup(settings, args.host, args.no_auth)
    if not get_service().ai_available():
        log.warning("AI xem ca khó (%s) chưa sẵn sàng: %s. Request phân loại sẽ nhận 503.",
                    settings.ai_provider, get_service().ai_unavailable)
    uvicorn.run(app, host=args.host, port=args.port, server_header=False)


if __name__ == "__main__":
    main()
