---
id: T17
title: "Connect explicit confirmation, replacement and actual-state recovery"
layer: "ui"
deps: ["T16"]
blocks: ["T18"]
acs: ["AC-04","AC-04b","AC-05","AC-06","AC-07","AC-10b","AC-11","AC-12"]
files_hint: ["extension/src/config/ChannelConfiguration.tsx","extension/src/config/ChannelConfiguration.module.css","extension/src/config/ChannelConfiguration.test.tsx"]
owner: "Frontend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T17 — Connect explicit confirmation, replacement and actual-state recovery

## Place in the sequence

- **Blocked by:** T16 — Build nickname form and current eligible profile preview.
- **Blocks:** T18 — Implement identity-bound unlink dialog and stale-handling UI.
- **Wave:** 4.
- **Lane:** Shared files with T15, T16, T18; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to select and confirm a different FACEIT profile
> **So that** my channel can follow the intended player after a correction or change.
— `spec.md §4, US-04, verbatim` · full text: [spec.md](../spec.md)

Confirm and reconciliation behavior connects explicit selection to durable success and read-only recovery.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> config/                             existing entry, configuration view and local state
> shared/                            shared UI components, styles and API/auth support if reused
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Preview lifecycle | Component-local current selection and request generation prevent stale responses or obsolete proofs from becoming confirmable after input change, new search, cancel or proof expiry. A retained copy of a valid proof remains usable by that verified owner until expiry. Every use requires fresh provider verification. | ADR 0003, UX US-02 |
— `sad.md §8, Preview lifecycle, verbatim` · full text: [sad.md](../sad.md)

> | Unknown mutation outcome | Disable competing local mutation while pending. On ambiguous transport or server response, reload current persisted state and preserve the unknown-operation indication with a state-check retry option, even after a successful read. Only explicit confirmed failure reports failure. Never automatically repeat a mutation. | Spec AC-10b, UX US-03 |
— `sad.md §8, Unknown mutation outcome, verbatim` · full text: [sad.md](../sad.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | success.saved | PUT 200 after initial save, same-ID reconfirmation or replacement (AC-04/05/07/11). Show committed profile and general enrollment notice; explicit success feedback. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A / WF-01-G |
> | error.save_failed | PUT 500 channel_links.storage_write_failed, confirmed unsuccessful (AC-12). Keep last known saved state; show retry/correction. Keep a still-valid eligible preview available for explicit retry (SCR-02); otherwise re-search. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-B / WF-02-E |
> | loading.reconciliation | Lost/ambiguous PUT or DELETE response (AC-10b). Show unknown operation, run GET once automatically; last known profile may appear with explicit Last known link label. Keep actions unavailable while checking. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
> | default.reconciled | GET succeeds after unknown outcome (AC-10b). Show saved profile or confirmed absence as of the check, preserve unknown prior outcome and Check again. New deliberate action can proceed using the successfully read state. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-J / WF-01-K |
> | error.reconciliation | GET state check fails after ambiguous mutation. Keep unknown result and last-known label if available, offer Check again, and keep protected actions unavailable until successful current read (AC-10b). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
— `screens.md §Screens, SCR-01: success.saved, error.save_failed, loading.reconciliation, default.reconciled, error.reconciliation, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | loading.confirmation | Explicit Confirm profile submits PUT and revalidates eligible Player ID (AC-04/11). Keep current candidate and previous saved card visible, mark pending. Disable Confirm, Cancel, search/edit and unlink until the operation outcome is processed. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-C |
> | validation.eligibility_changed | PUT 409 channel_links.cs2_required (AC-04b). Show selected profile with CS2 requirement, discard proof, disable confirmation, require fresh search once corrected. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-B |
> | error.identity | PUT 404 channel_links.profile_not_found or 502 channel_links.player_id_mismatch (AC-04b). Explain absence or mismatched identity; remove proof and enable new lookup or Cancel. Keep saved association display. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-D |
> | error.verification | PUT 502 channel_links.provider_invalid_response, 503 channel_links.provider_unavailable, or 504 channel_links.provider_timeout, confirmed before save (AC-04b/12). Show actionable error. If the current proof is valid, allow explicit Confirm profile retry or Cancel; otherwise require fresh search. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
> | error.rate_limit | PUT 429 channel_links.rate_limit_exceeded / channel_links.provider_rate_limited (AC-04b). Explain local/provider restriction and supplied Retry-After. Permit explicit retry only after supplied interval and while proof remains current. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
> | error.save_failed | PUT 500 channel_links.storage_write_failed, confirmed rollback/no mutation (AC-12). Show error in configuration beside candidate. Retry explicitly only with current valid proof or search again. Preserve last known saved profile. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
> | success.confirmed | PUT 200 LinkedState (AC-04/05/07/11). Clear selection and render committed state with success and enrollment notice in SCR-01. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A / WF-01-G |
> | error.unknown | Lost/ambiguous PUT response (AC-10b). Clear confirmable preview, transition to SCR-01 unknown-result reconciliation; no automatic repeat of PUT. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-I / WF-01-J / WF-01-K |
> | error.authorization | 401 channel_links.invalid_token / 403 channel_links.access_denied (AC-16/18). Clear protected content and transition to SCR-04. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-04-A / WF-04-B |
— `screens.md §Screens, SCR-02: loading.confirmation, validation.eligibility_changed, error.identity, error.verification, error.rate_limit, error.save_failed, success.confirmed, error.unknown, error.authorization, abridged` · full text: [screens.md](../screens.md)

> - **Observed reusable component:** [ExtensionView](../../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
> - **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.
— `screens.md §Source, observed component and theme, abridged` · full text: [screens.md](../screens.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `PUT /api/v1/channels/{channel_id}/faceit-link` → 200 LinkedState. Request: path `channel_id`; BearerAuth; JSON `faceit_player_id`, `preview_proof`.
- Response: `LinkedState`: non-null `link` with all four `ChannelLink` fields, committed.
- Errors: 400 channel_links.invalid_preview · 401 channel_links.invalid_token · 403 channel_links.access_denied · 404 channel_links.profile_not_found · 409 channel_links.preview_expired/channel_links.cs2_required · 422 channel_links.invalid_request · 429 channel_links.rate_limit_exceeded/channel_links.provider_rate_limited · 500 channel_links.storage_write_failed · 502 channel_links.provider_invalid_response/channel_links.player_id_mismatch · 503 channel_links.provider_unavailable · 504 channel_links.provider_timeout.
— `contracts/openapi.yaml §paths, operationId confirmChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-04 — happy

> **Given** an authorized Broadcaster has selected a resolved and eligible FACEIT profile
> **When** the Broadcaster explicitly confirms the current verified profile selection
> **Then** the system revalidates that exact FACEIT Player ID and its CS2 eligibility and, on successful verification, saves the channel link and confirms success after the association is durably saved.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-04b — error

> **Given** a Broadcaster confirms a previously eligible profile selection
> **When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility
> **Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.
— `spec.md §5, AC-04b, verbatim` · full text: [spec.md](../spec.md)

### AC-05 — cross-context

> **Given** a resolved profile is eligible, regardless of whether match-event enrollment has been arranged
> **When** the Broadcaster confirms the profile during the test phase
> **Then** the system saves the channel link and displays a general explanation of the manual match-event enrollment prerequisite for live tracking. The explanation is identical for all profiles during the test phase.
— `spec.md §5, AC-05, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — domain invariant

> **Given** a Broadcaster has yet to confirm an eligible profile selection
> **When** the Broadcaster attempts to establish a channel link
> **Then** the system requires the resolved profile to be confirmed first and retains the current link state.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-07 — domain invariant

> **Given** a channel already links to the selected FACEIT Player ID
> **When** the Broadcaster confirms that same profile again
> **Then** the channel retains exactly one effective association, refreshes its saved profile display information using the successful confirmation, and confirms the operation without creating a duplicate.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-10b — error

> **Given** a Broadcaster has confirmed a new link, a replacement, or an unlink
> **When** the response is lost and the final outcome cannot be confirmed
> **Then** the configuration indicates that the result is unknown and reloads the actual link state. A successful read displays the committed state as of that read, without asserting the final outcome of the earlier mutation. Retain the unknown-operation indication and allow another state check, including when the read fails.
— `spec.md §5, AC-10b, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — happy

> **Given** a Broadcaster has an existing channel link and selects another eligible FACEIT profile
> **When** the Broadcaster confirms the replacement
> **Then** the new profile becomes the channel's sole effective association and future match lookups use that player identity.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-12 — error

> **Given** a Broadcaster has a saved channel link
> **When** the new profile lookup fails, confirmation is canceled, or the replacement is confirmed to have failed
> **Then** the unsuccessful operation leaves the saved association intact. Independent successful changes from other sessions remain effective. For a confirmed failure, the system explains the reason and provides a way to retry.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Connect eligible current preview's Confirm profile action to PUT with exact Player ID/proof. Enforce single pending mutation, block competing controls and keep prior link plus pending candidate visible. Use existing ProfileSummary/StatusNotice/SearchForm and tokens.
- [ ] On known success show committed linked state and identical general prerequisite. On known identity/eligibility/proof failure require correction/fresh lookup; offer explicit retry for recoverable provider/quota/storage failure only with current valid proof. Process submitted outcome even if proof expires while pending.
- [ ] Implement shared actual-state reconciliation: unknown mutation clears confirmable selection, performs GET once, shows snapshot and retains prior unknown indication plus Check again after success or failure. Keep mutation controls unavailable until a successful read; no automatic retry of PUT. Retain unknown notice across later deliberate actions in same context.
- [ ] Test initial save, repeat, replace, known failure, expired proof, pending duplicate suppression, lost success response, failed/retried state check, committed snapshot and independent auth-context change.

## Edge cases

| Case | Behaviour |
|---|---|
| Candidate differs or loses CS2 | Do not replace saved display; re-search. |
| Known confirmed save failure | Prior saved snapshot retained and explicit retry permitted only for valid proof. |
| Lost response then GET success | Show actual state at read and keep earlier operation outcome unknown. |
| Lost response then GET failure | Keep unknown indication and Check again; no new action before successful read. |

## Definition of Done

- [ ] Vitest tests pass for confirmation/replace UI, success/enrollment notice, known failure, pending/expiry, and ambiguous response reconciliation without mutation replay.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
