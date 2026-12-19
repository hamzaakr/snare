# Control plane image (targets: api; worker and mcp reuse it with other commands).
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv
WORKDIR /app

FROM base AS builder
COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --locked --no-dev --no-install-project
COPY snare ./snare
COPY alembic ./alembic
COPY scripts ./scripts
RUN uv sync --locked --no-dev

FROM python:3.12-slim AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
# Pick up Debian security fixes released after the base image was built.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
RUN groupadd --system --gid 10001 snare && useradd --system --uid 10001 --gid snare --home /app snare
WORKDIR /app
COPY --from=builder --chown=snare:snare /app /app
USER snare
EXPOSE 8000
# Migrations do not run here: compose has a one-shot `migrate` service, Helm a migrate Job.
CMD ["uvicorn", "snare.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
