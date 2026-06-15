#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."
if [ ! -x .venv/bin/python ]; then
  echo "Criando ambiente virtual..."
  python3 -m venv .venv
fi
source .venv/bin/activate
if ! python -c "import pygame" >/dev/null 2>&1; then
  echo "Instalando dependências..."
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
fi
python main.py
