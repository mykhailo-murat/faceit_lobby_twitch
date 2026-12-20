---
id: T14
title: "Build typed extension API client and Twitch authorization lifecycle"
layer: "ui"
deps: []
blocks: ["T15"]
acs: ["AC-10b","AC-16","AC-18","AC-06b"]
files_hint: ["extension/src/config/api.ts","extension/src/config/twitchAuthorization.ts","extension/src/config/api.test.ts","extension/src/config/twitchAuthorization.test.ts","extension/config.html"]
owner: "Frontend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T14 — Build typed extension API client and Twitch authorization lifecycle

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T15 — Compose configuration shell, state reader and access-denied views.
- **Wave:** 1.
- **Lane:** Own lane; can run in parallel with independent tasks.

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

The typed client and authorization lifecycle define how the configuration UI exchanges trusted context and receives contract outcomes.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> config/                             existing entry, configuration view and local state
> shared/                            shared UI components, styles and API/auth support if reused
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Twitch token lifecycle | The browser obtains current token through Extension Helper's `onAuthorized` callback. Refresh token in memory when notified. If channel/role changes, discard old configuration and preview state and ignore stale requests. No browser storage of secrets or raw tokens. | ADR 0001 |
— `sad.md §8, Twitch token lifecycle, verbatim` · full text: [sad.md](../sad.md)

> | Unknown mutation outcome | Disable competing local mutation while pending. On ambiguous transport or server response, reload current persisted state and preserve the unknown-operation indication with a state-check retry option, even after a successful read. Only explicit confirmed failure reports failure. Never automatically repeat a mutation. | Spec AC-10b, UX US-03 |
— `sad.md §8, Unknown mutation outcome, verbatim` · full text: [sad.md](../sad.md)

> **Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.
— `adr/0001-verify-twitch-extension-jwt.md §Decision outcome, ADR 0001, verbatim` · full text: [0001-verify-twitch-extension-jwt.md](../adr/0001-verify-twitch-extension-jwt.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | loading.authorization | Waiting for initial Twitch authorization context or a new channel context (SAD Flows 3/7). No private profile data or actions. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C |
> | error.authorization | 401 channel_links.invalid_token or 403 channel_links.access_denied from any operation, or known non-owner context (AC-16/18). Clear all protected content and transition to SCR-04; do not retry failed mutation. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-04-A / WF-04-B |
> | loading.reconciliation | Lost/ambiguous PUT or DELETE response (AC-10b). Show unknown operation, run GET once automatically; last known profile may appear with explicit Last known link label. Keep actions unavailable while checking. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
— `screens.md §Screens, SCR-01: loading.authorization, error.authorization, loading.reconciliation, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | loading.authorization_refresh | A fresh authorization context arrives from Twitch. Clear obsolete UI state, check current authorized configuration via GET; while waiting keep private content inaccessible (SAD Flow 3). | ExtensionView, NEW: StatusNotice | WF-04-C |
— `screens.md §Screens, SCR-04: loading.authorization_refresh, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | Viewer opens extension on a Twitch channel. Retain existing title-only overlay; no channel configuration data or actions. | ExtensionView | WF-05-A |
— `screens.md §Screens, SCR-05: default, abridged` · full text: [screens.md](../screens.md)

> - **Observed reusable component:** [ExtensionView](../../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
> - **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.
— `screens.md §Source, observed component and theme, abridged` · full text: [screens.md](../screens.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `POST /api/v1/channels/{channel_id}/faceit-link/preview` → 200 ProfilePreview. Request: path `channel_id`; BearerAuth; JSON `nickname`.
- Response: `ProfilePreview`: `profile` (`faceit_player_id`, `faceit_nickname`, `faceit_profile_url`), `cs2_eligible`; eligible adds `preview_proof`, `preview_expires_at`, ineligible has neither.
- Errors: 400 channel_links.invalid_nickname · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 502 channel_links.provider_invalid_response · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId previewFaceitProfile, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `PUT /api/v1/channels/{channel_id}/faceit-link` → 200 LinkedState. Request: path `channel_id`; BearerAuth; JSON `faceit_player_id`, `preview_proof`.
- Response: `LinkedState`: non-null `link` with all four `ChannelLink` fields, committed.
- Errors: 400 channel_links.invalid_preview · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 409 channel_links.preview_expired/channel_links.cs2_required · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 500 channel_links.storage_write_failed · 502 channel_links.provider_invalid_response/channel_links.player_id_mismatch · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId confirmChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `DELETE /api/v1/channels/{channel_id}/faceit-link` → 200 UnconfiguredState. Request: path `channel_id`; BearerAuth; query `expected_player_id`.
- Response: `UnconfiguredState`: `link: null`; 409 `detail.details.current_link` includes all four `ChannelLink` fields.
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 409 channel_links.stale_unlink · 422 channel_links.invalid_request · 500 channel_links.storage_write_failed.
— `contracts/openapi.yaml §paths, operationId unlinkChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-10b — error

> **Given** a Broadcaster has confirmed a new link, a replacement, or an unlink
> **When** the response is lost and the final outcome cannot be confirmed
> **Then** the configuration indicates that the result is unknown and reloads the actual link state. A successful read displays the committed state as of that read, without asserting the final outcome of the earlier mutation. Retain the unknown-operation indication and allow another state check, including when the read fails.
— `spec.md §5, AC-10b, verbatim` · full text: [spec.md](../spec.md)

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

### AC-06b — domain invariant

> **Given** a Broadcaster has a successful profile preview
> **When** the Broadcaster changes the nickname input, starts a new search, cancels the selection, or its confirmation proof expires
> **Then** the configuration UI invalidates the previous preview and requires a new successful lookup before the player can be confirmed. The saved link remains effective. The server verifies a signed, channel-bound preview proof and revalidates the exact Player ID and CS2 eligibility on every confirmation. A proof retained outside the normal UI by the authorized owner can be reused within its ten-minute validity.
— `spec.md §5, AC-06b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Create typed concrete client for the four OpenAPI operations using the configured EBS origin and encoded channel/expected ID parameters. Send the current EBS JWT as Bearer; parse validated linked/unconfigured/preview variants and typed structured errors, including Retry-After and stale current link.
- [ ] Integrate the documented Twitch Extension Helper callback for configuration HTML; retain only in-memory auth context, distinguish subsequent channel/role context changes, and allow controlled test fixtures through the same client seam. Hosted config uses actual Helper token, never a local bypass.
- [ ] Classify known contract mutation failures separately from lost/malformed or ambiguous mutation responses. Implement no automatic retry of PUT/DELETE. Test fetch request shapes, error categories, URL encoding, token refresh/context change, and unknown mutation outcome.

## Edge cases

| Case | Behaviour |
|---|---|
| Raw Twitch token or proof | Use only request header/body as defined, never local storage, URL or diagnostics. |
| Known stale conflict | Expose typed current link to the UI. |
| Lost/malformed mutation response | Expose unknown outcome for later read-only reconciliation. |
| Authorization changes | Surface changed channel/role context to consumers; old result must be ignored. |

## Definition of Done

- [ ] Vitest client/auth tests pass for four contract request shapes, token lifecycle, structured codes, stale link and ambiguous mutation handling.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
