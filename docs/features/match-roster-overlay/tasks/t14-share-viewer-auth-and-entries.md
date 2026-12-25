---
id: "T14"
title: "Share Twitch frontend authorization and package desktop and mobile entries"
layer: "ui"
deps: []
blocks: ["T15", "T16"]
acs: ["AC-04", "AC-05b", "AC-09", "AC-12"]
files_hint: ["extension/src/shared/twitchAuthorization.ts", "extension/src/config/twitchAuthorization.ts", "extension/src/config/main.tsx", "extension/src/viewer/hostContext.ts", "extension/src/viewer/main.tsx", "extension/src/viewer/mobile.tsx", "extension/viewer.html", "extension/mobile.html", "extension/vite.config.ts", "extension/src/config/twitchAuthorization.test.ts", "extension/src/viewer/hostContext.test.ts"]
owner: "Frontend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T14 — Share Twitch frontend authorization and package desktop and mobile entries

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T15 — Implement typed roster HTTP client and defensive response decoding, T16 — Implement one shared viewer polling and freshness controller.
- **Wave:** 1 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `extension/src/viewer/main.tsx` with T17; `extension/src/viewer/mobile.tsx` with T18.

## Why (user story)

> **As a** Viewer
>
> **I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface
>
> **So that** I can identify players even if I missed the match start.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** to reveal and dismiss a team independently using desktop hover or mobile tap interaction
>
> **So that** I can choose how much of the video is visible to me.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Provide independent hosted web viewer entries sharing signed authorization and host visibility/native-highlight signals without disturbing owner configuration.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> viewer.html / mobile.html           Existing desktop entry gains Helper; mobile entry packaged with explicit mode
> src/shared/                        Promote compatible authorization and HTTP/origin utilities; existing UI primitives/tokens
> vite.config.ts                      Existing multi-entry Vite build includes mobile path
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> X->>V: Supply current signed channel authorization and visibility
> V->>V: Reset selection and establish read generation
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> U1->>V1: Close extension
> U1->>V1: Reopen extension
— `sad.md §6, US-02/04 — Select and dismiss mobile player lists, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Declare `backend-service` and `web-frontend` as the two owned deployable surfaces. The web frontend is a Vite-built SPA package with existing `config.html`, desktop `viewer.html` and new `mobile.html` paths. Twitch hosts both viewer entries; its native mobile application is an external host. Keep the selected-team state in React per mounted viewer, with no global state store or client-side routing needed for this feature. Use explicit entry/platform consistency checks rather than user-agent guesswork.
— `adr/0001-share-react-viewer-core-across-twitch-surfaces.md §Decision outcome, ADR 0001, abridged` · full text: [0001-share-react-viewer-core-across-twitch-surfaces.md](../adr/0001-share-react-viewer-core-across-twitch-surfaces.md)

> Move the frontend Helper subscription and compatible claim-decoding utilities to a shared module with the previous config interface preserved. Browser claims guide presentation only. Keep tokens in memory, replace on Helper refresh, verify each service read, and cancel work or hide on invalidated context. Map match-specific auth and provider failures without leaking channel configuration or weakening existing owner endpoint error conventions.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> **Chosen:** Option 1, confirmed by the project owner. An authorized visible viewer reads immediately on entry, after an auth-context change and after visibility restoration, then at three-second intervals. Allow at most one in-flight poll per mounted viewer, with an owner-approved three-second end-to-end client deadline covering network and response decoding; abort on expiry and ignore late completion. A timeout clears the displayed roster just as an unsuccessful EBS read does, even when the prior roster was healthy. Resume polling or retry after the applicable backoff until a successful authorized snapshot is received. Polls read the canonical committed snapshot only, without contacting FACEIT. Suspend polling when the host hides the viewer or the mobile view unmounts, and reconcile on reopen. Apply fresh token and context generation to each request; abort/ignore obsolete responses. Do not cache protected results in browser or intermediaries.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

> | loading.authorization | Wait for current signed Twitch context on initial entry, auth change or restored visibility. No protected content (US-03/07). | DesktopRosterOverlay | WF-01-B |
> | hidden | Twitch hides overlay or viewer leaves. Stop polling, clear selection/status and release hit regions (AC-05, ADR 0002). | DesktopRosterOverlay | WF-01-B |
> | error.authorization | 401 invalid_token, 403 access_denied or invalid current context. Cancel old generation, clear roster, use SCR-08 (AC-09). | DesktopRosterOverlay, RosterStatus, StatusNotice | WF-08-A / WF-08-B |
— `screens.md §Screens, SCR-01 states: loading.authorization, hidden, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | loading.authorization | Extension opens or context changes and waits for verified Twitch authorization. Show “Checking Twitch authorization…” and no choices (US-03/07). | MobileRosterView, ExtensionView, StatusNotice | WF-04-B |
> | hidden | Mobile extension closed or host hides/unmounts view. Stop polling, clear selection, no extension content overlays stream (AC-05b/12). | MobileRosterView | WF-04-D |
> | error.authorization | 401, 403 or invalid context. Clear all protected content and show SCR-08 notice (AC-09). | MobileRosterView, ExtensionView, RosterStatus, StatusNotice | WF-08-C |
— `screens.md §Screens, SCR-04 states: loading.authorization, hidden, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | loading.authorization | Checking Twitch authorization. No private content or actions while context is unresolved. | ExtensionView, ChannelConfiguration, StatusNotice | WF-07-C |
> | error.authorization | 401 invalid_token, 403 access_denied or non-owner/mismatched context. Clear link/preview/proof/notice and prohibit all protected operations (AC-09). | ExtensionView, ChannelConfiguration, StatusNotice | WF-07-H |
— `screens.md §Screens, SCR-07 states: loading.authorization, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | loading.reauthorize | Fresh host context or reopen after denial. No previous roster while new authorization and snapshot pending. | DesktopRosterOverlay, MobileRosterView, StatusNotice | WF-01-B / WF-04-B |
> | error.invalid_context | 401 matches.invalid_token or missing/expired/invalid current Twitch context. Cancel old read generation, show “Twitch authorization unavailable.” when permitted and wait for fresh context or reopen. | DesktopRosterOverlay, MobileRosterView, RosterStatus, StatusNotice | WF-08-B / WF-08-C |
— `screens.md §Screens, SCR-08 states: loading.reauthorize, error.invalid_context, abridged` · full text: [screens.md](../screens.md)

> - **Surface/host.** Entry `viewer.html` is the desktop video overlay. Planned `mobile.html` is the Twitch-hosted mobile webview in the chat area. Both use the shared authorized roster controller and explicit entry/platform mode (ADR 0001). Config remains `config.html`. Desktop root is transparent over the video and has no persistent title or opaque full-surface background. Only the visible icons, revealed panel or requested status may occupy video space. Make noninteractive transparent space pointer-pass-through where the host permits it, and verify that underlying video controls and native extension behavior remain usable in the hosted surface. Mobile uses its allotted extension area and never places a fixed overlay over the video.
— `screens.md §Shared viewer layout and interaction rules, shared constraints, abridged` · full text: [screens.md](../screens.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` (`getChannelRoster`). Path channel_id must equal the signed channel. JWT bearer, viewer/moderator/broadcaster in own channel. Read-only, no-store.
- Authorization and admission outcomes: `401` `matches.invalid_token` (Cache-Control, WWW-Authenticate), `403` `matches.access_denied` (Cache-Control), `503` `matches.authorization_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId getChannelRoster, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-04 — happy

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-05b — happy

> **Given** a mobile Viewer has opened the extension for a current match and a second Viewer watches the same channel on either supported surface
>
> **When** the mobile Viewer taps a team selector, taps that selector again or dismisses the team list, or switches to the other team
>
> **Then** the selected five-player list opens, closes to the two-selector view, or switches as appropriate. The selection is local to that Viewer and the second Viewer's state is unaffected. Closing and reopening the mobile extension begins again with neither team list expanded.
— `spec.md §5, AC-05b, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — authorization

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

### AC-12 — error

> **Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained
>
> **When** a Viewer accesses the roster overlay
>
> **Then** the desktop team icons and panels are hidden if there is no eligible confirmed roster, leaving the video unobstructed. The desktop compact failure status is revealed when the Viewer highlights the extension in the Twitch player menu and disappears when the native highlight ends. In the opened mobile extension, team selectors and player lists are unavailable if there is no eligible roster, and the normal no-match state is distinguishable from temporary retrieval failure. Closing the mobile extension leaves the stream unobstructed. A confirmed terminal outcome or link change always removes the now-ineligible roster.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Promote compatible existing Twitch authorization subscription/claims decoding to shared module and preserve existing config API/import behavior. Add viewer host-context subscription for explicit entry mode, host visibility and native desktop highlight with safe unsupported/missing context behavior. Browser decoding guides UI only.
- [ ] Load Twitch Helper in viewer.html and newly packaged mobile.html. Register both viewer entries and config.html in existing Vite multi-entry build, with explicit surface selection rather than user-agent guessing. Mount safe provisional viewer entry components until presentation tasks land.
- [ ] Keep tokens in memory, guard callbacks after unmount and distinguish pending, invalid, valid context. Preserve owner config and existing shared CSS token import. Do not add visible persistent desktop placeholder UI in invalid/hidden state.
- [ ] Test fresh auth, changed token/channel, missing helper, invalid browser claim, host visibility/highlight subscription lifecycle and disposal. Verify all three HTML entries build and old config tests pass.

## Edge cases

| Case | Behaviour |
|---|---|
| Helper missing or invalid | No protected display; UI can wait for fresh authorized context. |
| Host hides or reopens view | Expose visibility transition to controller without global selection. |
| Different entry or unsupported host | Use explicit safe surface, no accidental native mobile overlay. |

## Definition of Done

- [ ] Vitest auth/host lifecycle and config regressions pass. Production Vite build emits three correctly scoped HTML entries.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
