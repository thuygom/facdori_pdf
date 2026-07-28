#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

if ! command -v uv >/dev/null 2>&1; then
    echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi

cd "$PROJECT_ROOT"

if [ "${1:-}" = "--hybrid" ]; then
    uv sync --extra hybrid
elif [ "$#" -gt 0 ]; then
    echo "Usage: $0 [--hybrid]" >&2
    exit 2
else
    uv sync
fi

uv pip check
echo
echo "Setup complete. Run ./scripts/run.sh to start the app."
