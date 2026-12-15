# FinAlly — AI Trading Workstation

A simulated trading workstation with live streaming prices, a portfolio, and an LLM chat assistant that can analyze positions and execute trades. Single container, single port (8000): FastAPI serves the API, SSE stream and the static Next.js frontend.

The full contract lives in [`SPEC.md`](SPEC.md) (mirrored for agents in [`planning/PLAN.md`](planning/PLAN.md)).

## Quick start (Docker)

```bash
cp .env.example .env          # add OPENROUTER_API_KEY to enable chat
scripts/start_mac.sh          # macOS / Linux   (add --build to rebuild, --no-open to skip browser)
# .\scripts\start_windows.ps1 # Windows PowerShell (-Build, -NoOpen)
```

Open http://localhost:8000. Stop with `scripts/stop_mac.sh` (or `stop_windows.ps1`). Stopping removes the container but keeps the `finally-data` volume, so your portfolio persists. To wipe data: `docker volume rm finally-data`.

Equivalent with compose: `docker compose up --build -d` / `docker compose down`.

## Configuration

See [`.env.example`](.env.example):

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | LLM chat (required for real chat) |
| `MASSIVE_API_KEY` | Optional real market data; simulator is used when empty |
| `LLM_MOCK` | `true` for deterministic mock LLM responses (tests) |

## Development

```bash
cd backend && uv sync && uv run pytest      # backend tests
cd frontend && npm install && npm test      # frontend tests
cd frontend && npm run dev                  # dev server, proxies /api to :8000
cd backend && uv run uvicorn app.main:app --reload
```

E2E tests (Playwright) run via `docker compose -f docker-compose.test.yml up --build`.

## Layout

`frontend/` Next.js (static export) · `backend/` FastAPI uv project · `db/` runtime volume mount · `scripts/` start/stop · `test/` E2E · `planning/` agent docs
