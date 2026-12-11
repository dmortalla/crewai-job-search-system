FROM ghcr.io/astral-sh/uv:0.13.12 AS uv

FROM python:3.12-slim

COPY --from=uv /uv /uvx /bin/

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_NO_DEV=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./

RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
       passwd login.defs openssl libssl3t64 openssl-provider-legacy libzstd1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN uv sync --locked --no-dev --no-install-project

COPY job_hunt_assistant/ ./job_hunt_assistant/

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8080

CMD ["sh", "-c", "exec python -m streamlit run job_hunt_assistant/streamlit_app.py --server.address=0.0.0.0 --server.port=${PORT:-8080} --server.headless=true"]
