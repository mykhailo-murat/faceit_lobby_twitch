---
status: Accepted
owner: Unassigned
reviewers: []
updated_at: "2026-12-16"
feature_size: ""
ticket: ""
---

# 0001 — Use FastAPI and React

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Project owner

## Context

The Twitch extension needs a viewer overlay and a broadcaster configuration view. A backend will handle FACEIT integration and serve extension data over HTTP. The project owner chose Python for the backend and TypeScript for the frontend.

## Decision drivers

- Keep Python on the server and TypeScript in the browser.
- Build the extension views as static assets for Twitch's hosted workflow.
- Share reusable interface components between the extension views as they grow.

## Considered options

1. **FastAPI and Vite with TypeScript and CSS.** A small frontend dependency set with manual composition of the browser views.
2. **FastAPI and React with TypeScript and Vite.** A component model for the two views, with a frontend runtime to bundle and maintain.

## Decision outcome

**Chosen:** FastAPI for the Python backend and React with TypeScript and Vite for the Twitch views. The owner chose React so the interface can be built from reusable components.

## Consequences

**Positive**
- The two views can share UI components and browser-side logic as their needs overlap.

**Negative**
- Contributors maintain Python and JavaScript dependency sets and build steps. The viewer bundle includes the React runtime.

**Neutral**
- The server and the Twitch assets can be built independently. Their HTTP contract needs to support versions that may be in use concurrently.

## Links

- [Idea brief](../idea-brief.md)
- [Architecture map](../architecture-map.md)
- [FastAPI route organization](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [Vite multi-page builds](https://vite.dev/guide/build.html#multi-page-app)
- [Twitch asset hosting](https://dev.twitch.tv/docs/extensions/life-cycle/#asset-hosting)
