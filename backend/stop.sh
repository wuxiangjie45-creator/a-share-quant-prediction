#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
PID_FILE="uvicorn.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "No PID file found ($PID_FILE). Service may already be stopped."
    exit 0
fi

PID="$(cat "$PID_FILE" 2>/dev/null || true)"
if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    echo "Stopping FastAPI backend (PID=$PID)..."
    kill "$PID"
    sleep 1
    if kill -0 "$PID" 2>/dev/null; then
        kill -9 "$PID" || true
    fi
    echo "Stopped."
else
    echo "Process $PID is not running."
fi

rm -f "$PID_FILE"
