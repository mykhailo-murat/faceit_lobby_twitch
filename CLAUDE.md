# FACEIT Lobby for Twitch

Follow the [architecture map](docs/architecture-map.md) and the [roadmap](docs/roadmap.md).

## Layout and conventions

- `backend/app/main.py` assembles the FastAPI application. Put HTTP routes and application logic in `backend/app/channels/` or `backend/app/matches/` according to the responsibility, and isolate FACEIT-specific code in `backend/app/integrations/faceit/`.
- Use FastAPI's `detail` field for API errors. Pass platform IDs as opaque strings. Generate a UUID in the application when a record needs its own identity.
- Use the application's SQLAlchemy session factory for persistence and group related writes in one transaction. Keep schema changes in `backend/migrations/versions/` and test their upgrade and downgrade paths on temporary SQLite files.
- `extension/` builds the viewer and broadcaster configuration pages with React and Vite. Place components shared by both views in `extension/src/shared/ui/`. Style components with CSS Modules and shared tokens from `extension/src/shared/styles/tokens.css`.

## Install locally

Use Python 3.14, Node.js 24, npm, and uv. Run these commands from the repository root in PowerShell:

```powershell
uv sync --locked --project backend
. .\backend\.venv\Scripts\Activate.ps1
npm --prefix extension ci
```

## Run locally

Apply the Alembic baseline, then start the backend:

```powershell
python -m alembic -c backend/alembic.ini upgrade head
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

The default SQLite file is `faceit_lobby.sqlite3` in the repository root. Set `FACEIT_LOBBY_DATABASE_URL` to use another database file. The health endpoint is `http://127.0.0.1:8000/health`.

In a separate terminal, start the frontend development server:

```powershell
npm --prefix extension run dev -- --host 127.0.0.1
```

Open `/viewer.html` or `/config.html` on the Vite URL printed in the terminal. The production assets are emitted to `extension/dist/`.

## Verify locally

```powershell
python -m build --wheel backend && npm --prefix extension run build
python -m pytest backend/tests && npm --prefix extension run test
python -m ruff check backend && npm --prefix extension run lint
```

The backend smoke tests exercise application startup, `/health`, and the Alembic upgrade, downgrade, and reapply cycle on a temporary SQLite file. The frontend smoke test renders the shared view component, and the production build emits both Twitch entry points.
