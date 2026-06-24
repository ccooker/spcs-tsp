#!/usr/bin/env bash
set -euo pipefail

uv run python -m spcs.bootstrap || exit 1
exec uv run uvicorn spcs.api.main:app --host 0.0.0.0 --port 8000
