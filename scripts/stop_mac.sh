#!/usr/bin/env bash
# Stop and remove the FinAlly container (macOS/Linux). Idempotent.
# The finally-data volume is NOT removed, so portfolio data persists.
set -euo pipefail

CONTAINER_NAME="finally"

if ! command -v docker &>/dev/null; then
    echo "docker is not installed or not on PATH." >&2
    exit 1
fi

docker rm -f "$CONTAINER_NAME" &>/dev/null || true

echo "FinAlly stopped (data volume 'finally-data' preserved)."
