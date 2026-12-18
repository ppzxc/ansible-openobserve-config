#!/usr/bin/env bash
set -eo pipefail
uv run pytest -m "not slow" -q -n 4 --dist loadgroup "$@"
