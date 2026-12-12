"""Gọi thẳng OpenAI Responses API để GPT xem một ảnh và trả JSON theo schema. Ảnh và lời dặn được gửi tới OpenAI.

Cần biến môi trường OPENAI_API_KEY. Không lưu câu trả lời phía OpenAI (store=False).
"""

import base64
import json
import logging
import os
from pathlib import Path

import openai

from providers.errors import ProviderError

log = logging.getLogger("agent.openai")
KEY_ENV = "OPENAI_API_KEY"
UNAVAILABLE = f"Máy chạy agent chưa đặt {KEY_ENV} nên chưa gửi AI xem được"
MODEL_ENV = "OPENAI_MODEL"
# Model mà Codex dùng mặc định khi chấm V2.1 (kiểm bằng `codex exec` ngày 12/12/2026).
# Lời dặn p6 được kiểm với model này; đổi OPENAI_MODEL thì phải chấm lại bộ test trước khi tin kết quả.
MODEL = "gpt-6.2-sol"
# Mức suy luận thấp nhất API nhận cho gpt-6.2-sol: "none" bị trả 400 unsupported_value (kiểm 12/12/2026).
REASONING = "low"
IMAGE_DETAIL = "auto"  # mặc định của API
TIMEOUT = 120
MAX_RETRIES = 2  # SDK tự thử lại lỗi mạng, 429, 5xx
# Gắn vào tên file kết quả và run_id: kết quả qua API nằm riêng, không lẫn với kết quả qua Codex trước 12/12/2026.
RESULT_TAG = "api"


def available(env=os.environ):
    return bool(env.get(KEY_ENV))


def model_name(env=os.environ):
    """Model đặt trong OPENAI_MODEL, bỏ trống thì MODEL."""
    return (env.get(MODEL_ENV) or "").strip() or MODEL


def _data_url(image):
    return "data:image/png;base64," + base64.b64encode(Path(image).read_bytes()).decode("ascii")


def request(image, prompt, schema, model=MODEL):
    """Tham số gửi cho responses.create; tách riêng để test không cần mạng."""
    return {
        "model": model,
        "reasoning": {"effort": REASONING},
        "store": False,
        "input": [{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": _data_url(image), "detail": IMAGE_DETAIL},
        ]}],
        "text": {"format": {"type": "json_schema", "name": "ket_qua_cham", "strict": True, "schema": schema}},
    }


def ask(image, prompt, schema, model=MODEL, timeout=TIMEOUT, client=None):
    try:
        params = request(image, prompt, schema, model)
    except OSError as error:
        raise ProviderError(f"Không đọc được ảnh: {type(error).__name__}") from error
    try:
        client = client or openai.OpenAI(timeout=timeout, max_retries=MAX_RETRIES)
        response = client.responses.create(**params)
    except openai.OpenAIError as error:
        # Mã lỗi của OpenAI (vd. unsupported_value, insufficient_quota) để biết sửa gì; không chứa khoá hay ảnh.
        detail = [str(part) for part in (getattr(error, "status_code", None), getattr(error, "code", None)) if part]
        # Câu lỗi đầy đủ chỉ vào log (nhật ký theo id lượt phân loại), không vào kết quả trả bên gọi.
        body = getattr(error, "body", None)
        message = body.get("message") if isinstance(body, dict) and body.get("message") else getattr(error, "message", error)
        log.warning("OpenAI lỗi (%s): %s", " ".join([type(error).__name__, *detail]), message)
        raise ProviderError(" ".join([type(error).__name__, *detail])) from error
    if response.status != "completed":
        raise ProviderError(f"Câu trả lời chưa xong: {response.status} {response.incomplete_details or ''}".strip())
    try:
        return json.loads(response.output_text)
    except (TypeError, json.JSONDecodeError) as error:
        raise ProviderError("Không đọc được JSON trả về") from error
