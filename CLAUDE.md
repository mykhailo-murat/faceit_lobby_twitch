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

Apply the Alembic migrations, then start the backend:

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

## Channel FACEIT configuration

The protected configuration endpoints now require a verified Twitch Extension Helper owner token. Apply the migrations before starting the EBS and configure these runtime environment variables through your local development or hosted deployment environment:

| Variable | Purpose |
| --- | --- |
| `TWITCH_EXTENSION_SECRET` | Base64-encoded Twitch extension signing secret, available only to the EBS. |
| `FACEIT_LOBBY_PREVIEW_SECRET` | Independent high-entropy signing secret, at least 32 bytes; available only to the EBS. |
| `FACEIT_API_KEY` | Authorized FACEIT service credential; available only to the EBS. |
| `FACEIT_LOBBY_CORS_ORIGINS` | Comma-separated exact approved frontend origins, for example the local Vite origin or the authorized HTTPS extension origin. |
| `FACEIT_LOBBY_DATABASE_URL` | Durable database location for hosted operation. |
| `VITE_EBS_ORIGIN` | Frontend build-time EBS origin; a configured HTTPS origin for hosted testing. Local development defaults to `http://127.0.0.1:8000`. |

Do not include backend signing secrets or service credentials in Vite environment variables or extension assets. The EBS reads its process environment. The diagnostic probe's local credential file is not automatically loaded by the protected application.

For local automated acceptance, run the backend and frontend verification commands below after installing both dependency sets. The extension acceptance test starts and stops its own loopback EBS using the backend virtual environment, synthetic signed owner/viewer tokens and a migrated temporary database. It exercises the actual API without a live Twitch token, production credentials or persisted developer-channel data. Set `FACEIT_TEST_PYTHON` to an alternative Python executable if the backend virtual environment is installed elsewhere.

For hosted testing, configure the extension's actual Twitch Helper authorization, approved HTTPS EBS connection source and exact CORS origin. Provision the server secrets and apply migrations on its persistent database before beginning the owner and viewer acceptance exercises. See [verification evidence](docs/features/channel-faceit-link/verification.md) for the remaining hosted checks and paced local NFR commands.

## Verify locally

```powershell
python -m build --wheel backend && npm --prefix extension run build
python -m pytest backend/tests && npm --prefix extension run test
python -m ruff check backend && npm --prefix extension run lint
```

The backend tests exercise application startup, `/health`, Alembic upgrade/downgrade/reapply, channel link persistence, authorization, provider failures and concurrent configuration on temporary SQLite files. The frontend tests cover the viewer shell, configuration states and a full local UI/EBS journey. The production build emits both Twitch entry points.
