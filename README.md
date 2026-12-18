# FinAlly — AI Trading Workstation

A simulated trading workstation with live streaming prices, a portfolio, and an LLM chat assistant that can analyze positions and execute trades. Single container, single port (8000): FastAPI serves the API, SSE stream and the static Next.js frontend.

The full contract lives in [`SPEC.md`](SPEC.md) (mirrored for agents in [`planning/PLAN.md`](planning/PLAN.md)).

## Quick start (Podman)

```bash
cp .env.example .env          # optional: MASSIVE_API_KEY, LLM_MOCK
scripts/start_mac.sh          # macOS / Linux   (add --build to rebuild, --no-open to skip browser)
# .\scripts\start_windows.ps1 # Windows PowerShell (-Build, -NoOpen)
```

Open http://localhost:8000. Stop with `scripts/stop_mac.sh` (or `stop_windows.ps1`). Stopping removes the container but keeps the `finally-data` volume, so your portfolio persists. To wipe data: `podman volume rm finally-data`.

Equivalent with compose: `podman compose up --build -d` / `podman compose down`.

## Configuration

See [`.env.example`](.env.example):

| Variable | Purpose |
|---|---|
| `~/.claude/settings.json` (env block) | Claude credentials for LLM chat; mounted read-only into the container |
| `MASSIVE_API_KEY` | Optional real market data; simulator is used when empty |
| `LLM_MOCK` | `true` for deterministic mock LLM responses (tests) |

## Development

```bash
cd backend && uv sync && uv run pytest      # backend tests
cd frontend && npm install && npm test      # frontend tests
cd frontend && npm run dev                  # dev server, proxies /api to :8000
cd backend && uv run uvicorn app.main:app --reload
```

E2E tests (Playwright) run via `podman compose -f docker-compose.test.yml up --build`.

## Layout

`frontend/` Next.js (static export) · `backend/` FastAPI uv project · `db/` runtime volume mount · `scripts/` start/stop · `test/` E2E · `planning/` agent docs
