#!/usr/bin/env bash
# Start FinAlly in Podman (macOS/Linux). Idempotent: safe to run repeatedly.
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

# Locate podman: native on Linux/macOS, or podman.exe from WSL (Windows Podman).
PODMAN="podman"
IN_WSL=false
if ! command -v podman &>/dev/null; then
    for cand in podman.exe "/mnt/c/Program Files/RedHat/Podman/podman.exe"; do
        if command -v "$cand" &>/dev/null || [[ -x "$cand" ]]; then PODMAN="$cand"; IN_WSL=true; break; fi
    done
fi
if [[ "$PODMAN" == "podman" ]] && ! command -v podman &>/dev/null; then
    echo "podman is not installed or not on PATH." >&2
    exit 1
fi
# podman.exe needs Windows-style host paths for bind mounts.
host_path() {
    # Under WSL, Podman for Windows needs a drive-letter path (UNC paths are rejected).
    if [[ "$IN_WSL" == true ]]; then
        local win; win="$(cmd.exe /c "echo %USERPROFILE%" 2>/dev/null | tr -d '\r')"
        printf '%s' "${win}\\.claude\\settings.json"
    else
        printf '%s' "$1"
    fi
}

# Claude credentials are read from ~/.claude/settings.json (mounted read-only below).
if [[ ! -f "$HOME/.claude/settings.json" ]]; then
    echo "Warning: $HOME/.claude/settings.json not found; LLM chat will not work (set LLM_MOCK=true to use mock replies)." >&2
fi

# --env-file requires the file to exist; seed it from the template on first run.
if [[ ! -f .env ]]; then
    cp .env.example .env
    echo "Created .env from .env.example."
fi

# Build if the image doesn't exist or --build was passed
if [[ "$BUILD" == true ]] || ! "$PODMAN" image inspect "$IMAGE_NAME" &>/dev/null; then
    echo "Building image..."
    "$PODMAN" build -t "$IMAGE_NAME" .
fi

# Remove any existing container (idempotent); the data volume is untouched.
"$PODMAN" rm -f "$CONTAINER_NAME" &>/dev/null || true

"$PODMAN" run -d \
    --name "$CONTAINER_NAME" \
    -p "$PORT:8000" \
    -v "$VOLUME_NAME:/app/db" \
    --env-file .env \
    -v "$(host_path "$HOME/.claude/settings.json"):/root/.claude/settings.json:ro" \
    "$IMAGE_NAME" >/dev/null

echo "FinAlly running at $URL"

if [[ "$OPEN" == true ]]; then
    if command -v open &>/dev/null; then
        open "$URL" || true
    elif command -v xdg-open &>/dev/null; then
        xdg-open "$URL" &>/dev/null || true
    fi
fi
