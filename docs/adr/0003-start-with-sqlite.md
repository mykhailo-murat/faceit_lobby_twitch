---
status: Accepted
owner: Unassigned
reviewers: []
updated_at: "2026-12-16"
feature_size: ""
ticket: ""
---

# 0003 — Start with SQLite

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Project owner

## Context

The backend needs durable Twitch-channel to FACEIT-profile associations. Match detection and public onboarding are still being verified. The initial backend will run as one application service.

## Decision drivers

- Preserve channel links across backend restarts.
- Run and test the first backend locally with a small operational footprint.
- Track schema changes from the first migration and preserve a path to a server database if needed.

## Considered options

1. **SQLite.** A local database file for an easy start with one backend instance. Concurrent writes and deployment topology require attention as usage grows.
2. **PostgreSQL from day one.** A client-server database suitable for concurrent writers, with an additional service to provision and maintain.

## Decision outcome

**Chosen:** SQLite for the initial implementation, accessed through SQLAlchemy and managed with Alembic. Reassess the engine after observing real match flows, write contention, and proposed deployment topology. The owner left any migration decision open.

## Consequences

**Positive**
- A local database file is sufficient to exercise durable configuration and migration behavior.

**Negative**
- A deployment using SQLite needs a persistent volume and a backup plan. Increased write concurrency or multiple writing instances may require a different engine.

**Neutral**
- The first migration runs against SQLite. A later engine change requires a tested migration and data transfer.

## Links

- [Architecture map](../architecture-map.md)
- [Idea brief](../idea-brief.md)
- [SQLite deployment guidance](https://www.sqlite.org/whentouse.html)
- [Alembic migration tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
