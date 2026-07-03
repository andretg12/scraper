#!/usr/bin/env bash
set -euo pipefail

mkdir -p ~/.streamlit/

echo "\
[server]
port = ${PORT:-8501}
enableCORS = false
headless = true
" > ~/.streamlit/config.toml

python -m playwright install chromium
