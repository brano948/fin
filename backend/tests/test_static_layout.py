"""Guard the container layout contract between main.py and the Dockerfile.

The Dockerfile copies the Next.js export to /app/static and runs the app from
/app/backend, so main.py must resolve its static dir to <backend parent>/static.
"""

import re
from pathlib import Path

import app.main as main

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_static_dir_is_sibling_of_backend():
    backend_dir = Path(main.__file__).resolve().parents[1]
    assert backend_dir.name == "backend"
    assert Path(main.static_dir).resolve() == backend_dir.parent / "static"


def test_dockerfile_matches_static_and_db_layout():
    dockerfile = (REPO_ROOT / "Dockerfile").read_text()
    # frontend export lands in /app/static (WORKDIR /app, relative "static/")
    assert re.search(r"^WORKDIR /app$", dockerfile, re.M)
    assert re.search(r"COPY --from=frontend-build /build/out/ static/", dockerfile)
    # backend lives in /app/backend and the app runs from there
    assert "COPY backend/ backend/" in dockerfile
    assert re.search(r"^WORKDIR /app/backend$", dockerfile, re.M)
    # SQLite file must live on the /app/db volume
    assert "DB_PATH=/app/db/finally.db" in dockerfile
    assert "uv sync --frozen" in dockerfile
    assert "EXPOSE 8000" in dockerfile


def test_compose_uses_named_volume_on_app_db():
    compose = (REPO_ROOT / "docker-compose.yml").read_text()
    assert "finally-data:/app/db" in compose


def test_compose_and_scripts_mount_settings_read_only():
    start = (REPO_ROOT / "scripts" / "start_mac.sh").read_text()
    assert ".claude/settings.json\"):/root/.claude/settings.json:ro" in start
    assert "host_path" in start
    assert "podman" in start
    assert "docker" not in start.lower().replace("docker-compose", "")
