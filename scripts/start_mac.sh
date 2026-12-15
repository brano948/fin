#!/usr/bin/env bash
# Start FinAlly in Docker (macOS/Linux). Idempotent: safe to run repeatedly.
#
# Usage: scripts/start_mac.sh [--build] [--no-open]
#   --build     force a rebuild of the image
#   --no-open   do not open the browser
set -euo pipefail

CONTAINER_NAME="finally"
IMAGE_NAME="finally"
VOLUME_NAME="finally-data"
PORT=8000
URL="http://localhost:$PORT"

BUILD=false
OPEN=true
for arg in "$@"; do
    case "$arg" in
        --build) BUILD=true ;;
        --no-open) OPEN=false ;;
        -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

cd "$(dirname "$0")/.."

if ! command -v docker &>/dev/null; then
    echo "docker is not installed or not on PATH." >&2
    exit 1
fi

# --env-file requires the file to exist; seed it from the template on first run.
if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example - add your OPENROUTER_API_KEY to enable chat."
fi

# Build if the image doesn't exist or --build was passed
if [[ "$BUILD" == true ]] || ! docker image inspect "$IMAGE_NAME" &>/dev/null; then
    echo "Building image..."
    docker build -t "$IMAGE_NAME" .
fi

# Remove any existing container (idempotent); the data volume is untouched.
docker rm -f "$CONTAINER_NAME" &>/dev/null || true

docker run -d \
    --name "$CONTAINER_NAME" \
    -p "$PORT:8000" \
    -v "$VOLUME_NAME:/app/db" \
    --env-file .env \
    "$IMAGE_NAME" >/dev/null

echo "FinAlly running at $URL"

if [[ "$OPEN" == true ]]; then
    if command -v open &>/dev/null; then
        open "$URL" || true
    elif command -v xdg-open &>/dev/null; then
        xdg-open "$URL" &>/dev/null || true
    fi
fi
