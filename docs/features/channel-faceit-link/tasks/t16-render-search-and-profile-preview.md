---
id: T16
title: "Build nickname form and current eligible profile preview"
layer: "ui"
deps: ["T15"]
blocks: ["T17"]
acs: ["AC-01","AC-02","AC-02b","AC-03","AC-06b","AC-12"]
files_hint: ["extension/src/config/ChannelConfiguration.tsx","extension/src/config/ChannelConfiguration.module.css","extension/src/config/ProfileSearchForm.tsx","extension/src/config/ProfileSearchForm.module.css","extension/src/config/ChannelConfiguration.test.tsx"]
owner: "Frontend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T16 — Build nickname form and current eligible profile preview

## Place in the sequence

- **Blocked by:** T15 — Compose configuration shell, state reader and access-denied views.
- **Blocks:** T17 — Connect explicit confirmation, replacement and actual-state recovery.
- **Wave:** 3.
- **Lane:** Shared files with T15, T17, T18; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to select and confirm a different FACEIT profile
> **So that** my channel can follow the intended player after a correction or change.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

The search form and inline preview keep the saved association separate from a transient candidate.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> config/                             existing entry, configuration view and local state
> shared/                            shared UI components, styles and API/auth support if reused
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Preview lifecycle | Component-local current selection and request generation prevent stale responses or obsolete proofs from becoming confirmable after input change, new search, cancel or proof expiry. A retained copy of a valid proof remains usable by that verified owner until expiry. Every use requires fresh provider verification. | ADR 0003, UX US-02 |
— `sad.md §8, Preview lifecycle, verbatim` · full text: [sad.md](../sad.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default.editing | Change profile selected (AC-11/12). Keep saved profile visible, show labelled search form and Cancel change. Cancel returns to saved view without mutation. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-B |
> | loading.lookup | Current POST preview request pending (AC-01/12). Keep the previous saved card when present. Show Checking FACEIT; allow edit/new search or cancel. Suppress repeated submissions for the same active lookup and ignore superseded responses. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: ProfileSummary, NEW: StatusNotice | WF-01-B / WF-01-E |
> | validation.lookup | Blank trimmed input or channel_links.invalid_nickname (400), channel_links.invalid_request (422). Show an associated input error and correction path; no saved state changes (AC-02). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
> | error.not_found | channel_links.profile_not_found (404) on preview. Explain confirmed absence and permit correction (AC-02/12). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
> | error.lookup_provider | channel_links.provider_invalid_response (502), channel_links.provider_unavailable (503), channel_links.provider_timeout (504), or lookup transport failure. Use distinct retryable copy; preserve saved card (AC-02b/12). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
> | error.lookup_limit | channel_links.rate_limit_exceeded / channel_links.provider_rate_limited (429). Display distinct local/provider guidance and server Retry-After seconds if supplied. Allow an explicit Search retry when the indicated interval ends (AC-02b). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
> | validation.selection_reset | Editing, new lookup, cancel, expired proof, or invalid selection removes preview (AC-06/06b). Keep or return to saved/empty context; expiry/invalid proof explains fresh lookup needed. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-B / WF-01-D / WF-01-E |
— `screens.md §Screens, SCR-01: default.editing, loading.lookup, validation.lookup, error.not_found, error.lookup_provider, error.lookup_limit, validation.selection_reset, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | POST preview returns 200 eligible, proof and expiry (AC-01/03/04). Show canonical nickname, public link, CS2 account linked and enabled Confirm profile/Cancel. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm | WF-02-A |
> | validation.ineligible | POST 200 ProfilePreview with cs2_eligible false, no proof (AC-03). Explain linked CS2 requirement, disable Confirm profile, allow changing nickname or cancel. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-B |
> | validation.expired_or_invalidated | Input edit, new search, Cancel, proof expired, channel context changed, or PUT 400 channel_links.invalid_preview / 409 channel_links.preview_expired / 422 channel_links.invalid_request (AC-06/06b). Drop preview and proof, require new eligible search before confirmation. For known authorization change follow SCR-04. | NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-02-D / WF-01-B / WF-01-D |
— `screens.md §Screens, SCR-02: default, validation.ineligible, validation.expired_or_invalidated, abridged` · full text: [screens.md](../screens.md)

> **Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.
— `adr/0003-sign-expiring-profile-previews.md §Decision outcome, ADR 0003, verbatim` · full text: [0003-sign-expiring-profile-previews.md](../adr/0003-sign-expiring-profile-previews.md)

> - **Observed reusable component:** [ExtensionView](../../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
> - **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.
— `screens.md §Source, observed component and theme, abridged` · full text: [screens.md](../screens.md)

> | ProfileSearchForm | The scaffold has no labelled input/search interaction with validation, pending state and cancellation. | pending |
— `screens.md §New components, reuse-first new components, verbatim` · full text: [screens.md](../screens.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `POST /api/v1/channels/{channel_id}/faceit-link/preview` → 200 ProfilePreview. Request: path `channel_id`; BearerAuth; JSON `nickname`.
- Response: `ProfilePreview`: `profile` (`faceit_player_id`, `faceit_nickname`, `faceit_profile_url`), `cs2_eligible`; eligible adds `preview_proof`, `preview_expires_at`, ineligible has neither.
- Errors: 400 channel_links.invalid_nickname · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 502 channel_links.provider_invalid_response · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId previewFaceitProfile, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — happy

> **Given** an authorized Broadcaster opens their channel's configuration
> **When** the Broadcaster searches by a FACEIT nickname, after removing leading and trailing whitespace
> **Then** the system performs an exact FACEIT nickname lookup and displays the resolved profile with the canonical nickname returned by FACEIT, a link to its public profile and its CS2 eligibility, ready for explicit confirmation.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-02 — error

> **Given** a Broadcaster is selecting a profile
> **When** the trimmed nickname is empty, FACEIT rejects its format, or FACEIT confirms that no matching profile exists
> **Then** the system identifies the applicable input or profile-not-found reason, permits correction and leaves the existing link state intact.
— `spec.md §5, AC-02, verbatim` · full text: [spec.md](../spec.md)

### AC-02b — error

> **Given** a Broadcaster searches for a FACEIT profile
> **When** the provider is temporarily unavailable, exceeds the verification timeout, or reports a lookup limit
> **Then** the system explains the applicable temporary failure or lookup restriction, offers retry guidance, and preserves the existing link state. A profile-not-found result is reserved for a confirmed absence.
— `spec.md §5, AC-02b, verbatim` · full text: [spec.md](../spec.md)

### AC-03 — domain invariant

> **Given** a FACEIT profile is found without a linked CS2 account
> **When** the Broadcaster attempts to select it for the channel
> **Then** the system prevents confirmation and explains that the selected FACEIT profile requires a linked CS2 account.
— `spec.md §5, AC-03, verbatim` · full text: [spec.md](../spec.md)

### AC-06b — domain invariant

> **Given** a Broadcaster has a successful profile preview
> **When** the Broadcaster changes the nickname input, starts a new search, cancels the selection, or its confirmation proof expires
> **Then** the configuration UI invalidates the previous preview and requires a new successful lookup before the player can be confirmed. The saved link remains effective. The server verifies a signed, channel-bound preview proof and revalidates the exact Player ID and CS2 eligibility on every confirmation. A proof retained outside the normal UI by the authorized owner can be reused within its ten-minute validity.
— `spec.md §5, AC-06b, verbatim` · full text: [spec.md](../spec.md)

### AC-12 — error

> **Given** a Broadcaster has a saved channel link
> **When** the new profile lookup fails, confirmation is canceled, or the replacement is confirmed to have failed
> **Then** the unsuccessful operation leaves the saved association intact. Independent successful changes from other sessions remain effective. For a confirmed failure, the system explains the reason and provides a way to retry.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Add ProfileSearchForm using semantic input, label, button and StatusNotice; render in confirmed unconfigured view or explicit change mode while keeping saved ProfileSummary above it. Reuse ExtensionView, shared tokens and existing CSS Modules.
- [ ] Trim input, show pending/validation/not-found/provider/quota guidance and ignore superseded responses. Render eligible or ineligible inline ProfileSummary with CS2 status. Keep only current eligible proof and expiration in memory, invalidating on edit, new search, cancel, expiry or authority change.
- [ ] Build preview presentation and test selection lifecycle including blocked ineligible confirmation, hidden/invalidated preview and late responses. T17 connects the explicit Confirm action to saving; avoid exposing an enabled action without an implementation.

## Edge cases

| Case | Behaviour |
|---|---|
| Blank or rejected nickname | Correction message; no request for blank. |
| 429 provider or local restriction | Distinct guidance and supplied retry interval; explicit retry only. |
| Ineligible/obsolete preview | No enabled confirmation for it. |
| Replace search fails/cancels | Existing saved card remains visible. |

## Definition of Done

- [ ] Vitest interaction tests pass for SCR-01 lookup states, eligible/ineligible SCR-02 preview, invalidation/expiry and late response handling.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
