#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
OCR_PORT=${OCR_PORT:-${1:-5002}}

if ! command -v uv >/dev/null 2>&1; then
    echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi

cd "$PROJECT_ROOT"
exec uv run --no-sync opendataloader-pdf-hybrid \
    --port "$OCR_PORT" \
    --force-ocr \
    --ocr-lang "ko,en"
