#!/usr/bin/env bash
set -euo pipefail
execution_runtime_directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
exec "$execution_runtime_directory/.venv/bin/python" -u "$execution_runtime_directory/substancenet_run.py" "$@"
