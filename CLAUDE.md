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

Open `/viewer.html`, `/mobile.html` or `/config.html` on the Vite URL printed in the terminal. The production assets are emitted to `extension/dist/`.

## Channel FACEIT configuration

The protected configuration endpoints now require a verified Twitch Extension Helper owner token. Apply the migrations before starting the EBS and configure these runtime environment variables through your local development or hosted deployment environment:

| Variable | Purpose |
| --- | --- |
| `TWITCH_EXTENSION_SECRET` | Base64-encoded Twitch extension signing secret, available only to the EBS. |
| `FACEIT_LOBBY_PREVIEW_SECRET` | Independent high-entropy signing secret, at least 32 bytes; available only to the EBS. |
| `FACEIT_API_KEY` | Authorized FACEIT service credential; available only to the EBS. Used for profile and known-match verification. |
| `FACEIT_LOBBY_WEBHOOK_TOKEN` | Independent high-entropy callback credential of at least 32 UTF-8 bytes. Configure it as the FACEIT App Studio `X-Faceit-Webhook-Token` header for the approved callback. |
| `FACEIT_LOBBY_PROVIDER_STARTS_PER_MINUTE` | Optional lower limit for known-match verification starts. Default and maximum 30. |
| `FACEIT_LOBBY_WEBHOOK_EVENTS_PER_MINUTE` | Optional lower callback admission limit. Default and maximum 120. |
| `FACEIT_LOBBY_ROSTER_READS_PER_MINUTE` | Optional lower authorized viewer read limit per channel. Default and maximum 300. |
| `FACEIT_LOBBY_CORS_ORIGINS` | Comma-separated exact approved frontend origins, for example the local Vite origin or the authorized HTTPS extension origin. |
| `FACEIT_LOBBY_DATABASE_URL` | Durable database location for hosted operation. |
| `VITE_EBS_ORIGIN` | Frontend build-time EBS origin; a configured HTTPS origin for hosted testing. Local development defaults to `http://127.0.0.1:8000`. |

Do not include backend signing secrets or service credentials in Vite environment variables or extension assets. The EBS reads its process environment. The diagnostic probe's local credential file is not automatically loaded by the protected application.

For local automated acceptance, run the backend and frontend verification commands below after installing both dependency sets. The extension acceptance test starts and stops its own loopback EBS using the backend virtual environment, synthetic signed owner/viewer tokens and a migrated temporary database. It exercises the actual API without a live Twitch token, production credentials or persisted developer-channel data. Set `FACEIT_TEST_PYTHON` to an alternative Python executable if the backend virtual environment is installed elsewhere.

For hosted testing, configure the extension's actual Twitch Helper authorization, approved HTTPS EBS connection source and exact CORS origin. Provision the server secrets and apply migrations on its persistent database before beginning the owner and viewer acceptance exercises. See [verification evidence](docs/features/channel-faceit-link/verification.md) for the remaining hosted checks and paced local NFR commands.

## Match roster overlay

Apply all migrations before starting the EBS and use one Uvicorn worker with a persistent SQLite location. File-backed SQLite uses a write-ahead journal. Back up using SQLite's consistent backup facilities or stop the EBS cleanly before copying its database.

Register `POST /api/v1/matches/faceit/webhook` as the HTTPS callback for the pre-enrolled FACEIT players and the supported creation, configuring, ready, finished, cancelled and aborted events. Configure the independent callback header in App Studio and keep all credentials in server environment variables. Run the EBS with the approved exact CORS origins and set `VITE_EBS_ORIGIN` to its HTTPS origin for Twitch-hosted testing.

In Twitch Extension Manager, use `viewer.html` for the video overlay, `mobile.html` for the mobile view, and `config.html` for broadcaster configuration. Include the EBS origin in the approved connection sources. Each view uses the Twitch Extension Helper and the current signed channel authorization. The viewer uses read-only `GET /api/v1/channels/{channel_id}/match-roster` and keeps interaction state locally.

The bounded local UI acceptance fixture is started and stopped by Vitest. It uses a disposable migrated SQLite database, an injected FACEIT transport and synthetic signed contexts. See [match-roster verification](docs/features/match-roster-overlay/verification.md) for the local measurements, paced test commands and pending hosted acceptance.

## Verify locally

```powershell
python -m build --wheel backend && npm --prefix extension run build
python -m pytest backend/tests && npm --prefix extension run test
python -m ruff check backend && npm --prefix extension run lint
```

The backend tests exercise application startup, `/health`, Alembic upgrade/downgrade/reapply, channel link persistence, authorization, provider failures and concurrent configuration on temporary SQLite files. The frontend tests cover the viewer shell, configuration states and a full local UI/EBS journey. The production build emits the desktop viewer, mobile viewer and configuration entry points.
