---
status: current
mode: greenfield-bootstrap
updated_at: "2026-12-16"
reflects_commit: "84e76ae"
language: "Python (backend), TypeScript (frontend)"
build_cmd: "python -m build --wheel backend && npm --prefix extension run build"
test_cmd: "python -m pytest backend/tests && npm --prefix extension run test"
lint_cmd: "python -m ruff check backend && npm --prefix extension run lint"
migration_tool: "Alembic"
frontend: "React + TypeScript + Vite"
---

# Architecture map — faceit-lobby-twitch

This map describes the agreed target foundation for a new repository. Paths are planned scaffold paths.

## Stack

- Python and FastAPI for the HTTP backend that serves the Twitch extension and integrates with FACEIT.
- React and TypeScript with Vite for the viewer overlay and broadcaster configuration in Twitch. The two views are built as static assets for Twitch.
- SQLite for initial persistence, with SQLAlchemy for database access and Alembic for schema changes. [ADR 0003](adr/0003-start-with-sqlite.md)
- [ADR 0001](adr/0001-use-fastapi-and-react.md) records the stack decision.
- The scaffold will set supported Python and Node.js versions and lock the dependency sets. Local build, test, and lint entry points are defined in the frontmatter and the [scaffold plan](features/_scaffold/tasks.json).

## C4 — target foundation

```mermaid
C4Container
    title Target containers for the FACEIT lobby Twitch extension
    Person(viewer, "Viewer", "Inspects the current match while watching Twitch")
    Person(broadcaster, "Broadcaster", "Links a FACEIT profile to the channel")
    System_Ext(twitch, "Twitch", "Hosts and embeds extension assets")
    System_Ext(faceit, "FACEIT", "Provides match and player data")
    Container(extension, "Twitch extension", "React and TypeScript", "Viewer overlay and broadcaster configuration")
    Container(backend, "Extension backend", "Python and FastAPI", "Channel association and FACEIT match data")
    ContainerDb(database, "Application database", "SQLite", "Channel links and application state")
    Rel(viewer, extension, "Views the match and player details")
    Rel(broadcaster, extension, "Configures the channel association")
    Rel(twitch, extension, "Serves and embeds the views")
    Rel(extension, backend, "Uses the extension API", "HTTPS")
    Rel(backend, faceit, "Retrieves match and player data", "HTTPS")
    Rel(backend, database, "Reads and writes application data", "SQLAlchemy")
```

## Module inventory

| Module | Planned path | Layers | Planned wiring | Responsibility |
|---|---|---|---|---|
| Backend | `backend/` | HTTP routes, feature modules, integrations | `backend/app/main.py` | Run one FastAPI application for the extension and FACEIT integration. |
| Channel links | `backend/app/channels/` | Routing and application logic | Backend application factory | Own the broadcaster-to-FACEIT profile association. |
| Match state | `backend/app/matches/` | Routing and application logic | Backend application factory | Own the current match state exposed to the extension. |
| FACEIT integration | `backend/app/integrations/faceit/` | External integration | Backend application factory | Isolate platform-specific requests and event handling from feature logic. |
| Twitch extension | `extension/` | Viewer, configuration, shared UI | `extension/vite.config.ts` | Build viewer and configuration views independently of the backend. |

The layout is a target. [ADR 0002](adr/0002-organize-a-modular-monorepo.md) records the repository and process boundaries.

## Conventions (cited — the rules a new feature must match)

- **Module wiring / registration.** Assemble FastAPI routers and dependencies in the backend application factory. Keep HTTP handling at the module boundary. [ADR 0002](adr/0002-organize-a-modular-monorepo.md)
- **Error handling.** Use FastAPI's `detail` response field for API errors. Keep expected failures explicit and record their diagnostic context on the server. [Scaffold plan, S1](features/_scaffold/tasks.json)
- **IDs.** Treat Twitch and FACEIT identifiers as opaque strings. Use an application-generated UUID if a record needs its own identity. [Scaffold plan, S5](features/_scaffold/tasks.json)
- **Persistence / DB access.** Feature modules use injected SQLAlchemy sessions. Group related writes in one transaction. [ADR 0003](adr/0003-start-with-sqlite.md)
- **Migrations.** Keep versioned Alembic revisions under `backend/migrations/versions/`. Exercise upgrades and downgrades on a disposable SQLite file. [Scaffold plan, S3](features/_scaffold/tasks.json)
- **Tests.** Use pytest for backend and real SQLite integration checks. Use Vitest for frontend tests. Smoke-test the app boot and build both frontend entries locally. [Scaffold plan, S2](features/_scaffold/tasks.json)
- **Inter-module communication.** Use direct calls within the backend and an HTTP JSON contract between backend and extension. [ADR 0002](adr/0002-organize-a-modular-monorepo.md)
- **UI / styling.** Use React components and CSS Modules, with shared CSS variables for tokens. [Scaffold plan, S1](features/_scaffold/tasks.json)

## Datastores

| Store | Engine | Accessed via | Notes |
|---|---|---|---|
| Initial application store | SQLite | SQLAlchemy from backend modules | Stores channel-to-FACEIT profile links. The backend owns the database file and migrations. Revisit the engine based on observed deployment and write concurrency needs. |

## Frontend / UI foundation

- **Component library / design system.** Establish shared React UI primitives under `extension/src/shared/ui/` as the two views need them.
- **Design tokens.** Keep shared color, spacing, and typography variables in `extension/src/shared/styles/tokens.css`.
- **Styling approach.** Use CSS Modules for component styles and shared CSS variables for tokens.
- **Shared primitives.** Add shared primitives when a view needs them. The scaffold establishes the entry points and style foundation.
- **State / data-fetching.** Use view-local React state and browser HTTP requests. The data update strategy depends on FACEIT verification.
- **Closest UI precedent.** The scaffold will establish separate viewer and broadcaster configuration entries. [Scaffold plan](features/_scaffold/tasks.json)

## Where things live / closest precedents

- Backend routes and use-case logic go into the module that owns the behavior. Provider-specific calls go into `backend/app/integrations/faceit/`. [ADR 0002](adr/0002-organize-a-modular-monorepo.md)
- Viewer and configuration components go into `extension/src/viewer/` and `extension/src/config/`. Primitives shared across both views go into `extension/src/shared/`. [Scaffold plan](features/_scaffold/tasks.json)

## Constraints & known tech-debt

- The extension targets FACEIT CS2 5×5 in matchmaking, clubs, and tournaments. A broadcaster links a profile once and the viewer sees the current match from game start. [Idea brief](idea-brief.md)
- Automatic match discovery, public onboarding, and live statistics availability require evidence from real matches. The product scope and fallback remain documented in the [idea brief](idea-brief.md).
- The owner chose local checks for the scaffold. CI configuration is deferred.

## Reconciliation with the authored architecture doc

No authored architecture document was found. This map records the foundation and uses the [idea brief](idea-brief.md) for product constraints.
