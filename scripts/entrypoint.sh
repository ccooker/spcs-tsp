#!/usr/bin/env bash
set -euo pipefail

uv run python -m spcs.bootstrap || exit 1
exec tail -f /dev/null
