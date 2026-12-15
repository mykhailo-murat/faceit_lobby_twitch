---
status: Accepted
owner: Unassigned
reviewers: []
updated_at: "2026-12-16"
feature_size: ""
ticket: ""
---

# 0002 — Organize a modular monorepo

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Project owner

## Context

The extension has two build outputs: the Python HTTP service and the Twitch frontend assets. The backend has separate responsibilities for channel links, match state, and FACEIT integration. The project starts with one repository and no deployed service.

## Decision drivers

- Keep frontend and backend changes reviewable together.
- Make the channel, match, and provider logic independently testable.
- Keep development and backend operation simple while the FACEIT data flow is being verified.

## Considered options

1. **One repository and one modular backend.** Keep independent build outputs and operate a single application service.
2. **Separate repositories.** Give the frontend and backend independent review cycles, with more coordination across their API contract.
3. **One repository and a separate event service.** Give FACEIT ingestion a separate deployment, with additional delivery and operational coordination.

## Decision outcome

**Chosen:** Keep `backend/` and `extension/` in one repository. Run one FastAPI backend with separate modules for channel links, match state, and integrations. Build the extension artifacts separately for Twitch.

## Consequences

**Positive**
- API and UI changes can be reviewed in one pull request. Backend modules can be tested independently.

**Negative**
- Backend modules share one process and deployment lifecycle. A separate process may become useful if measured ingestion demand or reliability warrants it.

**Neutral**
- The extension and backend already have independent build outputs. The ingestion deployment boundary can be revisited based on FACEIT verification and operational evidence.

## Links

- [Architecture map](../architecture-map.md)
- [Idea brief](../idea-brief.md)
- [ADR 0001](0001-use-fastapi-and-react.md)
