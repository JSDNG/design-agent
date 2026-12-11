"""API chạy thử trên máy: nhận design + loại áo + màu, trả nhãn từng màu.

Chỉ nghe 127.0.0.1, xử lý đồng bộ, không ghi database, không có đăng nhập: chưa dùng cho hệ thống thật (P10).

Chạy từ gốc repo:
    .venv/bin/python -m app.api.main                # http://127.0.0.1:8000/docs để thử trên trình duyệt
"""

import argparse
from functools import lru_cache
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from agents.color_classifier import decision, vision
from app.core import checks
from app.schemas.checks import MAX_COLORS, CheckRequest, CheckResponse, Health
from tools.contrast_analysis import metrics

app = FastAPI(title="Design Color Agent — API chạy thử", version="0.1.0",
              description="Kiểm tra design hợp màu áo nào. Gợi ý cấp 1, chưa duyệt; không ghi database.")


@lru_cache
def get_service():
    return checks.default_service()


Service = Annotated[checks.CheckService, Depends(get_service)]
ERRORS = {checks.InputError: 400, checks.DownloadError: 502, checks.GptUnavailable: 503}


def _error_handler(status):
    async def handle(request: Request, error: Exception):
        return JSONResponse(status_code=status, content={"detail": str(error)})
    return handle


for error_type, status_code in ERRORS.items():
    app.add_exception_handler(error_type, _error_handler(status_code))


@app.get("/health", response_model=Health)
def health():
    return Health(status="ok", rule_version=decision.load_rules()["version"], prompt_version=vision.PROMPT_VERSION,
                  metrics_version=metrics.METRICS_VERSION)


@app.get("/v1/styles", response_model=dict[str, list[str]])
def styles(service: Service):
    return service.styles()


@app.post("/v1/checks", response_model=CheckResponse)
def check_by_url(request: CheckRequest, service: Service):
    design = service.fetch(request.design_url)
    return CheckResponse.from_result(
        service.check(design, request.product_style, request.colors, request.use_gpt, source="url"))


@app.post("/v1/checks/upload", response_model=CheckResponse)
def check_by_upload(file: Annotated[UploadFile, File(description="PNG đem in")],
                    product_style: Annotated[str, Form()],
                    colors: Annotated[list[str], Form(min_length=1, max_length=MAX_COLORS)],
                    service: Service, use_gpt: Annotated[bool, Form()] = False):
    design = service.save_upload(file.file.read(checks.MAX_UPLOAD_BYTES + 1))
    return CheckResponse.from_result(service.check(design, product_style, colors, use_gpt, source="upload"))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default="127.0.0.1", help="mặc định chỉ máy này truy cập được")
    parser.add_argument("--port", type=int, default=8000)
    return parser.parse_args(argv)


def main():
    args = parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
