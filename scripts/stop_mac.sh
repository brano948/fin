#!/usr/bin/env bash
# Stop and remove the FinAlly container (macOS/Linux). Idempotent.
# The finally-data volume is NOT removed, so portfolio data persists.
set -euo pipefail

CONTAINER_NAME="finally"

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
host_path() { if [[ "$IN_WSL" == true ]]; then wslpath -w "$1"; else printf '%s' "$1"; fi; }

"$PODMAN" rm -f "$CONTAINER_NAME" &>/dev/null || true

echo "FinAlly stopped (data volume 'finally-data' preserved)."
