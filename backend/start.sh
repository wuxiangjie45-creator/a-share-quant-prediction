#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ -f "$HOME/website/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$HOME/website/.env"
    set +a
fi

PORT="${PORT:-23080}"
HOST="${HOST:-0.0.0.0}"
VENV_DIR="${VENV_DIR:-.venv}"
PIP_INDEX_URL="${PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"
LOG_DIR="logs"
PID_FILE="uvicorn.pid"

mkdir -p "$LOG_DIR"

if [ -f "$PID_FILE" ]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Stopping previous backend process (PID=$OLD_PID)..."
        kill "$OLD_PID" || true
        sleep 1
    fi
    rm -f "$PID_FILE"
fi

if [ -x "$VENV_DIR/bin/python" ]; then
    PYTHON_BIN="$VENV_DIR/bin/python"
    UVICORN_BIN="$VENV_DIR/bin/uvicorn"
elif python3 -m venv "$VENV_DIR" 2>/dev/null; then
    echo "Created virtual environment in $VENV_DIR."
    PYTHON_BIN="$VENV_DIR/bin/python"
    UVICORN_BIN="$VENV_DIR/bin/uvicorn"
else
    echo "python3-venv unavailable; falling back to user site-packages (~/.local)..."
    rm -rf "$VENV_DIR"
    PYTHON_BIN="python3"
    UVICORN_BIN="$HOME/.local/bin/uvicorn"
fi

echo "Installing dependencies via $PIP_INDEX_URL..."
if [ "$PYTHON_BIN" = "python3" ]; then
    python3 -m pip install --user --quiet -i "$PIP_INDEX_URL" -r requirements.txt
else
    "$PYTHON_BIN" -m pip install --quiet -i "$PIP_INDEX_URL" --upgrade pip
    "$PYTHON_BIN" -m pip install --quiet -i "$PIP_INDEX_URL" -r requirements.txt
fi

echo "Starting FastAPI service on ${HOST}:${PORT}..."
if [ -x "$UVICORN_BIN" ]; then
    nohup "$UVICORN_BIN" app.main:app --host "$HOST" --port "$PORT" > "$LOG_DIR/uvicorn.log" 2>&1 < /dev/null &
else
    nohup "$PYTHON_BIN" -m uvicorn app.main:app --host "$HOST" --port "$PORT" > "$LOG_DIR/uvicorn.log" 2>&1 < /dev/null &
fi

NEW_PID=$!
echo "$NEW_PID" > "$PID_FILE"

sleep 2
if kill -0 "$NEW_PID" 2>/dev/null; then
    echo "Backend started successfully (PID=$NEW_PID, listening on ${HOST}:${PORT})."
else
    echo "Backend failed to start. Recent logs:" >&2
    tail -n 40 "$LOG_DIR/uvicorn.log" >&2 || true
    exit 1
fi
