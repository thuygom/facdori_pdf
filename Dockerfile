FROM ghcr.io/astral-sh/uv:0.11.32 AS uv

FROM python:3.12-slim-bookworm AS runtime-base

COPY --from=uv /uv /uvx /bin/

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --no-install-project

COPY app.py README.md ./
COPY src ./src
COPY .streamlit ./.streamlit
COPY pdf ./pdf

RUN uv sync --no-dev

FROM runtime-base AS app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

CMD ["uv", "run", "--no-sync", "streamlit", "run", "app.py", \
     "--server.address=0.0.0.0", "--server.port=8501"]

FROM runtime-base AS hybrid

RUN uv sync --no-dev --extra hybrid

EXPOSE 5002
CMD ["uv", "run", "--no-sync", "opendataloader-pdf-hybrid", \
     "--host", "0.0.0.0", "--port", "5002", \
     "--force-ocr", "--ocr-lang", "ko,en"]
