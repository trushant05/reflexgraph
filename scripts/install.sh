#!/usr/bin/env bash
set -euo pipefail

if command -v pixi >/dev/null 2>&1; then
  echo "==> Installing ReflexGraph via Pixi (default environment)"
  pixi install -e default
  echo "Installed via Pixi. Run: pixi run smoke-test"
  exit 0
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"

if [ ! -d ".venv" ]; then
  "$PYTHON_BIN" -m venv .venv
fi

.venv/bin/pip install --upgrade pip >/dev/null
.venv/bin/pip install -e .
echo "Installed reflexgraph into .venv. Activate with: source .venv/bin/activate"
