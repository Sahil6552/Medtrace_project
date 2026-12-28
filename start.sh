#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import app' 2>/dev/null; then
    .venv/bin/python -m pip install -r requirements.txt
fi
export MEDTRACE_OPEN="${MEDTRACE_OPEN:-1}"
exec .venv/bin/python app.py
