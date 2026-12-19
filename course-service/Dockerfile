FROM ghcr.io/astral-sh/uv:0.11.13 AS uv

FROM python:3.13-slim AS builder

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync \
        --frozen \
        --no-dev \
        --no-install-project

FROM python:3.13-slim AS runtime

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --gid 10001 course \
    && useradd --uid 10001 --gid course --no-create-home course

COPY --from=builder /app/.venv .venv

COPY src src
COPY migrations migrations
COPY alembic.ini openapi.yaml log-config.yaml ./

USER 10001:10001
EXPOSE 8000

CMD ["uvicorn", "src.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--log-config", "log-config.yaml"]
