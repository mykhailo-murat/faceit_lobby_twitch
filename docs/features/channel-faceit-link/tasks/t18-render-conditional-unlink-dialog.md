---
id: T18
title: "Implement identity-bound unlink dialog and stale-handling UI"
layer: "ui"
deps: ["T17"]
blocks: ["T20"]
acs: ["AC-14","AC-14b","AC-15","AC-10b"]
files_hint: ["extension/src/config/UnlinkConfirmationDialog.tsx","extension/src/config/UnlinkConfirmationDialog.module.css","extension/src/config/ChannelConfiguration.tsx","extension/src/config/ChannelConfiguration.module.css","extension/src/config/ChannelConfiguration.test.tsx"]
owner: "Frontend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T18 — Implement identity-bound unlink dialog and stale-handling UI

## Place in the sequence

- **Blocked by:** T17 — Connect explicit confirmation, replacement and actual-state recovery.
- **Blocks:** T20 — Verify full configuration journey and record acceptance evidence.
- **Wave:** 5.
- **Lane:** Shared files with T15, T16, T17; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to remove the saved link from my channel
> **So that** the channel stops being associated with that player until I configure another profile.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

The dialog binds removal to the displayed profile and restores an actionable configuration state after each outcome.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> config/                             existing entry, configuration view and local state
> shared/                            shared UI components, styles and API/auth support if reused
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> U->>I: Confirm removal of displayed Player ID
> alt Current profile differs
> I->>I: Discard stale unlink confirmation
> opt Response is lost or ambiguous
— `sad.md §6, Flow 5 — Unlink a FACEIT profile (US-05) selected branches, abridged` · full text: [sad.md](../sad.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | Broadcaster opens Unlink for saved profile (AC-14). Show the exact profile name, consequence, Cancel and Unlink profile. | NEW: UnlinkConfirmationDialog, NEW: ProfileSummary | WF-03-A |
> | loading | Confirmed unlink submitted (AC-14/15). Show Removing link, disable both actions and background controls. | NEW: UnlinkConfirmationDialog, NEW: StatusNotice | WF-03-B |
> | default.canceled | Cancel or dismiss idle dialog (AC-15). Close, restore focus, issue no mutation. | NEW: UnlinkConfirmationDialog, NEW: ChannelConfiguration | WF-01-A |
> | success | DELETE 200 link null, including already absent (AC-14). Close dialog, return to unconfigured SCR-01 with success. | NEW: ChannelConfiguration, NEW: StatusNotice, NEW: ProfileSearchForm | WF-01-D / WF-01-G |
> | error.stale | DELETE 409 channel_links.stale_unlink (AC-14b). Close dialog, discard expected ID, show details.current_link in SCR-01 with fresh confirmation required. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
> | error.confirmed_failure | DELETE 422 channel_links.invalid_request or 500 channel_links.storage_write_failed known failure (AC-15). Close dialog, retain last known saved display, show reason and reopen named confirmation for explicit retry. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
> | error.unknown | Lost or ambiguous DELETE response (AC-10b). Close dialog and go to unknown-result state/read flow on SCR-01. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-I / WF-01-J / WF-01-K |
> | error.authorization | 401 channel_links.invalid_token / 403 channel_links.access_denied, or channel/role context changes (AC-16/18). Discard dialog and protected state; display authorization recovery or denial appropriate to current context. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C / WF-04-A / WF-04-B |
— `screens.md §Screens, SCR-03: default, loading, default.canceled, success, error.stale, error.confirmed_failure, error.unknown, error.authorization, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | success.unlinked | DELETE 200 with link null (AC-14). Return to confirmed unconfigured layout and show Profile unlinked. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-D / WF-01-G |
> | error.unlink_failed | DELETE 422 channel_links.invalid_request or 500 channel_links.storage_write_failed with known failure (AC-15). Close dialog, keep displayed saved state, show error, and offer a fresh unlink confirmation. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
> | error.stale_unlink | DELETE 409 channel_links.stale_unlink (AC-14b). Use details.current_link; show newer profile with fresh confirmation needed. Clear old dialog and expected ID. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
> | loading.reconciliation | Lost/ambiguous PUT or DELETE response (AC-10b). Show unknown operation, run GET once automatically; last known profile may appear with explicit Last known link label. Keep actions unavailable while checking. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
— `screens.md §Screens, SCR-01: success.unlinked, error.unlink_failed, error.stale_unlink, loading.reconciliation, abridged` · full text: [screens.md](../screens.md)

> - **Observed reusable component:** [ExtensionView](../../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
> - **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.
— `screens.md §Source, observed component and theme, abridged` · full text: [screens.md](../screens.md)

> | UnlinkConfirmationDialog | The existing scaffold has no modal/confirmation primitive for explicit identity-bound removal, pending controls and focus restoration. | pending |
— `screens.md §New components, reuse-first new components, verbatim` · full text: [screens.md](../screens.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

- `DELETE /api/v1/channels/{channel_id}/faceit-link` → 200 UnconfiguredState. Request: path `channel_id`; BearerAuth; query `expected_player_id`.
- Response: `UnconfiguredState`: `link: null`; 409 `detail.details.current_link` includes all four `ChannelLink` fields.
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 409 channel_links.stale_unlink · 422 channel_links.invalid_request · 500 channel_links.storage_write_failed.
— `contracts/openapi.yaml §paths, operationId unlinkChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-14 — happy

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster confirms that the profile should be unlinked
> **Then** the channel becomes unconfigured, subsequent match lookups have no selected profile, and the unconfigured state persists after restart.
— `spec.md §5, AC-14, verbatim` · full text: [spec.md](../spec.md)

### AC-14b — domain invariant

> **Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel
> **When** the Broadcaster confirms the removal of the former profile
> **Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.
— `spec.md §5, AC-14b, verbatim` · full text: [spec.md](../spec.md)

### AC-15 — error

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster cancels the unlink action or the operation is confirmed to have failed
> **Then** the canceled or unsuccessful action leaves the saved association intact, with a clear retry option for a confirmed failure that is not a stale removal. Independent successful changes from other sessions remain effective.
— `spec.md §5, AC-15, verbatim` · full text: [spec.md](../spec.md)

### AC-10b — error

> **Given** a Broadcaster has confirmed a new link, a replacement, or an unlink
> **When** the response is lost and the final outcome cannot be confirmed
> **Then** the configuration indicates that the result is unknown and reloads the actual link state. A successful read displays the committed state as of that read, without asserting the final outcome of the earlier mutation. Retain the unknown-operation indication and allow another state check, including when the read fails.
— `spec.md §5, AC-10b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Create accessible UnlinkConfirmationDialog for the exact displayed nickname and stable Player ID, reusing ProfileSummary/StatusNotice, native buttons and shared CSS tokens. Set safe initial focus, keyboard containment/cancel and sensible focus restoration.
- [ ] On confirmed removal call DELETE with the expected Player ID captured at dialog open. Disable competing actions while pending. Close and show confirmed empty state on success; for 409 use current_link, clear stale selection and require fresh confirmation. Known failures retain saved display and offer explicit fresh dialog.
- [ ] Reuse T17 actual-state reconciliation for ambiguous DELETE; handle 401/403 via SCR-04, clear stale context, and issue no automatic delete retry.
- [ ] Test idle cancel, explicit unlink, already absent result, stale A→B, confirmed failure, unknown result/read retry, dialog focus behavior and channel context changes.

## Edge cases

| Case | Behaviour |
|---|---|
| Cancel or idle Escape | Close and issue no mutation. |
| Different current profile B | Retain B, close stale dialog, only fresh user confirmation can remove B. |
| Confirmed write failure | Show failure and offer new confirmation. |
| Ambiguous DELETE | Run read-only reconciliation and keep unknown prior result. |

## Definition of Done

- [ ] Dialog interaction tests pass for explicit identity-bound unlink, cancel/focus, stale and known failure, ambiguous recovery and unconfigured success.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
