"""Chọn nhà cung cấp AI xem ca khó bằng biến môi trường AGENT_AI_PROVIDER.

- `openai` (mặc định): gọi thẳng OpenAI Responses API, cần OPENAI_API_KEY.
- `codex`: gọi `codex exec`, dùng tài khoản ChatGPT đã đăng nhập trên máy chạy agent.

Mọi nhà cung cấp có cùng giao diện: `ask(image, prompt, schema, model=...)`, `available()`, `UNAVAILABLE`,
và cùng báo lỗi bằng `providers.errors.ProviderError`. Lời dặn GPT và model (OPENAI_MODEL) dùng chung.
"""

import os

from providers import codex, openai_api

ENV = "AGENT_AI_PROVIDER"
DEFAULT = "openai"
PROVIDERS = {"openai": openai_api, "codex": codex}


def provider_name(env=os.environ):
    """Tên nhà cung cấp trong AGENT_AI_PROVIDER, bỏ trống thì openai; tên lạ thì báo lỗi, không tự đổi."""
    name = (env.get(ENV) or "").strip().lower() or DEFAULT
    if name not in PROVIDERS:
        raise ValueError(f"{ENV}={name} không hợp lệ. Chọn: {', '.join(PROVIDERS)}")
    return name


def get(name):
    return PROVIDERS[name]
