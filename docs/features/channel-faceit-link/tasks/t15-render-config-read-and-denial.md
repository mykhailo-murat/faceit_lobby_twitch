---
id: T15
title: "Compose configuration shell, state reader and access-denied views"
layer: "ui"
deps: ["T14"]
blocks: ["T16"]
acs: ["AC-08","AC-09","AC-10","AC-16","AC-18"]
files_hint: ["extension/src/config/main.tsx","extension/src/config/ChannelConfiguration.tsx","extension/src/config/ChannelConfiguration.module.css","extension/src/config/ProfileSummary.tsx","extension/src/config/StatusNotice.tsx","extension/src/shared/ui/ExtensionView.tsx","extension/src/shared/ui/ExtensionView.module.css","extension/src/shared/styles/tokens.css","extension/src/config/ChannelConfiguration.test.tsx","extension/src/shared/ui/ExtensionView.test.tsx","extension/package.json","extension/package-lock.json"]
owner: "Frontend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T15 — Compose configuration shell, state reader and access-denied views

## Place in the sequence

- **Blocked by:** T14 — Build typed extension API client and Twitch authorization lifecycle.
- **Blocks:** T16 — Build nickname form and current eligible profile preview.
- **Wave:** 2.
- **Lane:** Shared files with T16, T17, T18; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** the extension to protect my channel's configuration from changes originating in other channels or from viewers
> **So that** my selected FACEIT profile remains under my control.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
> **I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged
> **So that** the broadcaster's configuration stays consistent for everyone watching that channel.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

The configuration shell renders authoritative saved state and denies access without displaying protected information.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> config/                             existing entry, configuration view and local state
> shared/                            shared UI components, styles and API/auth support if reused
> viewer/                            existing viewer entry
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Twitch token lifecycle | The browser obtains current token through Extension Helper's `onAuthorized` callback. Refresh token in memory when notified. If channel/role changes, discard old configuration and preview state and ignore stale requests. No browser storage of secrets or raw tokens. | ADR 0001 |
— `sad.md §8, Twitch token lifecycle, verbatim` · full text: [sad.md](../sad.md)

> | Logging and privacy | Log categories, duration and request correlation without raw tokens, confidential keys or sensitive payloads. Scope configuration responses to confirmed public display metadata and authorized channel state, and prevent inappropriate browser/intermediary caching of private responses. | Spec §6.1 |
— `sad.md §8, Logging and privacy, verbatim` · full text: [sad.md](../sad.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | GET 200 linked, including reopen/restart (AC-08/09/13/17). Display last confirmed nickname and public link, Change profile and Unlink, plus the enrollment notice. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A |
> | loading.authorization | Waiting for initial Twitch authorization context or a new channel context (SAD Flows 3/7). No private profile data or actions. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C |
> | loading.configuration | Authorized initial GET, reload, or retry after failed load (AC-08/10). Show loading state without inferring absence. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C |
> | empty | GET 200 with link null (AC-08/14). Explain absence and show the nickname input and Search. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm | WF-01-D |
> | error.load | channel_links.storage_read_failed (500) or GET transport failure. State remains unresolved. Display Retry, keep protected mutation and lookup controls unavailable pending a successful read (AC-10). | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-F |
> | error.authorization | 401 channel_links.invalid_token or 403 channel_links.access_denied from any operation, or known non-owner context (AC-16/18). Clear all protected content and transition to SCR-04; do not retry failed mutation. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-04-A / WF-04-B |
— `screens.md §Screens, SCR-01: default, loading.authorization, loading.configuration, empty, error.load, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | Known non-owner or unavailable verified owner authority (AC-16/18). Show a concise configuration access message without profile data, search or mutation controls. | ExtensionView, NEW: StatusNotice | WF-04-A |
> | error.invalid_token | 401 channel_links.invalid_token, missing/expired/invalid authorization (SAD Flows 3/7). Explain Twitch authorization recovery. Do not reveal token contents, identity or account-linked data. | ExtensionView, NEW: StatusNotice | WF-04-B |
> | error.access_denied | 403 channel_links.access_denied, Viewer/non-owner role or channel mismatch (AC-16/18). Display the generic owner-only explanation. Avoid exposing a requested channel ID or its state. | ExtensionView, NEW: StatusNotice | WF-04-A |
> | loading.authorization_refresh | A fresh authorization context arrives from Twitch. Clear obsolete UI state, check current authorized configuration via GET; while waiting keep private content inaccessible (SAD Flow 3). | ExtensionView, NEW: StatusNotice | WF-04-C |
> | N/A: empty / validation / success | This screen exposes no configuration records or editable fields. A successfully authorized read enters SCR-01 and any further action requires its own explicit confirmation. | ExtensionView, NEW: StatusNotice | WF-04-A / WF-01-C |
— `screens.md §Screens, SCR-04: default, error.invalid_token, error.access_denied, loading.authorization_refresh, N/A: empty / validation / success, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | Viewer opens extension on a Twitch channel. Retain existing title-only overlay; no channel configuration data or actions. | ExtensionView | WF-05-A |
> | error.protected_configuration | Viewer or another unauthorized actor attempts protected configuration, including direct lookup/read/mutation (AC-18). A direct denied request leaves viewer entry unchanged; navigation to configuration shows SCR-04. | ExtensionView, NEW: StatusNotice (SCR-04 only) | WF-05-A / WF-04-A / WF-04-B |
— `screens.md §Screens, SCR-05: default, error.protected_configuration, abridged` · full text: [screens.md](../screens.md)

> - **Observed reusable component:** [ExtensionView](../../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
> - **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.
— `screens.md §Source, observed component and theme, abridged` · full text: [screens.md](../screens.md)

> | ChannelConfiguration | The existing title-only ExtensionView has no authorized configuration content, request/selection lifecycle or action orchestration. | pending |
> | ProfileSummary | The scaffold has no reusable public-profile summary or public link. This composes saved, preview and unlink identity display. | pending |
> | StatusNotice | The scaffold has no shared accessible status, error, warning or retry presentation. Reuse for enrollment notice, success and failures. | pending |
— `screens.md §New components, reuse-first new components, verbatim` · full text: [screens.md](../screens.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — domain invariant

> **Given** a saved FACEIT profile later changes its nickname
> **When** the saved association is used or reopened
> **Then** it still identifies the same FACEIT Player ID, and the configuration displays the last confirmed nickname until the Broadcaster successfully reconfirms that profile. A lookup or canceled selection alone leaves saved display information unchanged.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

### AC-10 — error

> **Given** a Broadcaster opens the configuration
> **When** the system cannot load the current channel link state
> **Then** the configuration explains that loading failed and provides a way to retry. It reserves the unconfigured state for a channel whose association has been successfully checked.
— `spec.md §5, AC-10, verbatim` · full text: [spec.md](../spec.md)

### AC-16 — authorization

> **Given** a Broadcaster is authenticated for one Twitch channel
> **When** that Broadcaster attempts to search profiles for, access or change another channel's private configuration
> **Then** the system denies the action, protects the other channel's configuration, and leaves both associations unchanged.
— `spec.md §5, AC-16, verbatim` · full text: [spec.md](../spec.md)

### AC-18 — authorization

> **Given** a Viewer or another actor lacks the channel owner's configuration authority
> **When** that actor attempts to search for a profile in the channel configuration, read private configuration, create, change or unlink the channel's profile association
> **Then** the system denies the action and leaves the broadcaster's configuration unchanged.
— `spec.md §5, AC-18, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Extend existing ExtensionView to compose optional configuration content and preserve title-only viewer DOM. Add ChannelConfiguration, ProfileSummary and StatusNotice as justified in screens.md, using existing tokens, system font and CSS Modules.
- [ ] Integrate actual config entry with T14 auth/client. On valid context read current link; show pending, linked, confirmed empty, load failure/retry, and owner-only refusal. Clear protected state and ignore obsolete responses on context change. Keep pending/failed read actions unavailable. General enrollment notice appears only with saved association.
- [ ] Use existing Vitest; add only the dev-only DOM harness needed for interaction tests, with updated package lock if required. Test SCR-01 load/open/reopen/absence/failure/retry and SCR-04 denial/refresh/context switch, plus preserve existing SCR-05 viewer smoke.

## Edge cases

| Case | Behaviour |
|---|---|
| GET failure | Show retry and unresolved state, not absence. |
| Known non-owner or invalid authorization | Clear protected content and show SCR-04. |
| Late GET from old context | Discard response before display. |
| Viewer entry | Existing title-only surface has no configuration controls. |

## Definition of Done

- [ ] React/Vitest interaction tests cover saved/empty/loading/read-error/auth-denied states and context changes; viewer smoke and frontend build remain green.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
