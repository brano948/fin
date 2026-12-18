# Stage 1: Build the Next.js static export (frontend/out)
FROM node:20-slim AS frontend-build

WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

# Stage 2: Python runtime serving the API and the static frontend on :8000
#
# Layout (must match backend/app/main.py, which serves <app root>/static):
#   /app/backend   FastAPI project (uv env in /app/backend/.venv)
#   /app/static    Next.js export
#   /app/db        SQLite volume mount (finally.db)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    DB_PATH=/app/db/finally.db

# curl is used by container healthchecks (see docker-compose.test.yml; podman-compose compatible)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Install Python dependencies from the lockfile (no dev group)
COPY backend/ backend/
RUN cd backend && uv sync --frozen --no-dev

# Frontend build output -> /app/static
COPY --from=frontend-build /build/out/ static/

# Volume mount point for the SQLite database
RUN mkdir -p /app/db
VOLUME ["/app/db"]

EXPOSE 8000

WORKDIR /app/backend

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

# Run straight from the synced venv; `uv run` would re-sync at start-up.
CMD ["/app/backend/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
