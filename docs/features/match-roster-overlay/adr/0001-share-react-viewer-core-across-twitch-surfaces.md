---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0001 — Share the React viewer core across Twitch surfaces

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

The delivered channel feature has one FastAPI EBS and a Vite React configuration entry plus a placeholder viewer entry. The owner expanded the match-roster feature to desktop video overlay and Twitch-hosted mobile viewing with different input modes. Twitch permits separate viewer paths or a shared HTML entry and hosts mobile extensions as web content in the chat area.

## Decision drivers

- The feature uses the existing modular repository and React stack (SAD §2).
- Viewer interactions must stay independent, while both surfaces show the same eligible roster (spec AC-03 to AC-05b, AC-13).
- Reuse the already implemented channel authorization, origin validation and shared UI foundation.

## Considered options

1. **One React frontend with two entry points and one FastAPI EBS.** Share the viewer controller, roster contract, components and tokens, while choosing desktop hover or mobile tap according to the entry.
2. **Two separate React builds.** Desktop and mobile maintain independent implementations and deployment artifacts, with shared backend state at the cost of duplicated integration and verification logic.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.

## Consequences

- **Positive** — Shared token handling, data decoding, lifecycle controller and tests support both viewer experiences with less duplication; the existing configuration path remains compatible.
- **Negative** — Desktop hover and mobile touch still require separate UI states and hosted verification. Ensure shared styles do not introduce overlay behavior into the mobile chat-area view.
- **Neutral** — The artifact can be configured as both web overlay and mobile viewer in Twitch's console; packaging and target bindings are confirmed in hosted testing.

## Links

- [Specification, §4–5](../spec.md) · [UX flows, platform decisions](../ux-flows.md#platform-decisions) · [SAD §4 and §5](../sad.md#4-solution-strategy)
- [Project FastAPI/React ADR](../../../adr/0001-use-fastapi-and-react.md) · [Twitch mobile extension support](https://dev.twitch.tv/docs/extensions/building/#mobile-support)
