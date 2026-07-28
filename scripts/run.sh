#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
APP_HOST=${APP_HOST:-localhost}
APP_PORT=${APP_PORT:-8501}

if ! command -v uv >/dev/null 2>&1; then
    echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi

if ! command -v java >/dev/null 2>&1; then
    echo "Java 17 or newer is required for OpenDataLoader PDF." >&2
    exit 1
fi

cd "$PROJECT_ROOT"
exec uv run --no-sync streamlit run app.py \
    --server.address "$APP_HOST" \
    --server.port "$APP_PORT"
