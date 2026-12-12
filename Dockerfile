# Server agent kiểm màu design, đóng gói chạy riêng (xem docs/integration/nhung-agent-vao-inkmotion.md, mục 5).
# Hai tầng: tầng dựng cài thư viện bằng uv theo uv.lock; tầng chạy chỉ có Python và .venv, không có uv.
# Hai tầng phải cùng bản Python và cùng đường dẫn trình thông dịch.

FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Thư viện trước, mã sau: sửa mã không phải cài lại thư viện.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked


FROM python:3.13-slim-trixie

RUN groupadd --system --gid 999 agent \
    && useradd --system --gid 999 --uid 999 --no-create-home agent

# Codex CLI chỉ cài khi AGENT_AI_PROVIDER=codex (docker-compose.yml lấy từ .env); openai thì image không có Node.
# Ghim bản Codex để build lại ra cùng image; nâng bản thì đổi CODEX_VERSION rồi thử lại một ca khó.
ARG AGENT_AI_PROVIDER=openai
ARG CODEX_VERSION=0.174.0
RUN if [ "$AGENT_AI_PROVIDER" = "codex" ]; then \
        apt-get update \
        && apt-get install -y --no-install-recommends nodejs npm ca-certificates \
        && npm install -g "@openai/codex@${CODEX_VERSION}" \
        && npm cache clean --force \
        && rm -rf /var/lib/apt/lists/*; \
    fi

COPY --from=builder --chown=agent:agent /app /app
# Thư mục server ghi: /app/data (AGENT_DATA_DIR: queue.sqlite, designs/, runs/, logs/) và /app/codex-home
# (CODEX_HOME: đăng nhập Codex, Codex tự làm mới auth.json). Gắn volume vào cả hai.
RUN install -d -o agent -g agent /app/data /app/codex-home

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AGENT_DATA_DIR=/app/data \
    CODEX_HOME=/app/codex-home

USER agent
WORKDIR /app
EXPOSE 8000
VOLUME ["/app/data", "/app/codex-home"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

# Nghe mọi giao diện trong container; ra ngoài máy hay không do cổng publish ở docker-compose.yml quyết định.
# Không đặt AGENT_API_KEY thì server từ chối chạy.
CMD ["python", "-m", "app.api.main", "--host", "0.0.0.0", "--port", "8000"]
