---
status: approved
feature_size: "M"
tool: code
updated_at: "2026-12-19"
---

# Screens — channel-faceit-link

The canonical screen manifest records the agreed layouts, visible content, state transitions and component choices for implementation and review.

## Source

- **Tool:** code — inline text wireframes. `docs/design-system.md` is absent, so there is no registered Figma/Pencil source or component inventory. The code-mode fallback uses the observed extension scaffolding.
- **Inputs:** [UX flows and SCR inventory](ux-flows.md), [specification §5](spec.md#5-acceptance-criteria), [SAD runtime flows](sad.md#6-runtime-view), [API contract](contracts/openapi.yaml), [API sync report](contracts/api-sync-report.md), [data model](data-model.md).
- **Observed reusable component:** [ExtensionView](../../../extension/src/shared/ui/ExtensionView.tsx), the existing title-only main region. The [shared theme tokens](../../../extension/src/shared/styles/tokens.css) define the existing dark surface, foreground, system font, spacing and heading size. The configuration can extend the existing shell to compose its content, preserving title-only rendering for the viewer entry.
- **Design posture:** a desktop-first single Twitch configuration view with an inline preview and contextual unlink dialog. Constrain content to a comfortable readable column, allow it to shrink and scroll inside the Twitch iframe, and use existing dark surface/text tokens and CSS Modules. At narrow widths, stack form controls and actions while keeping labels and messages legible. Native labelled inputs, buttons and anchors supply semantic behavior. Interactive states have a visible focus indicator; disabled states, text status and action labels convey meaning independently of color.

**Shared behavior.** All protected UI state belongs to the current verified channel authorization context. Tokens and selection proofs stay in memory. If role or channel changes, clear the saved-display snapshot, preview, confirmation, notices and obsolete request results before the next authorized read. Treat a current authorized response as authoritative at its stated commit/read, and keep stale responses from earlier local requests out of the UI. No private data appears before verified configuration access. Announce status/errors via appropriate accessible status/alert semantics. Restore focus to a sensible control after a modal closes or a preview is removed.

**Shared copy.** The manual enrollment notice is identical for every saved association: "Live match tracking during testing requires manual enrollment." It appears with a confirmed saved profile and never claims per-profile tracking availability. Examples use synthetic nicknames and public profile links. The UI copy shown here is English, matching the existing extension entry titles.

## Screens

### SCR-01 — Channel configuration

**Placement:** `config.html`, single desktop-first settings view. Header uses the existing title. The search form appears directly when unconfigured and when the broadcaster selects Change profile. The saved profile remains the top-level association until a confirmed save or an authorized read establishes another state. SCR-02 appears inline below this form. SCR-03 is the contextual unlink dialog.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | GET 200 linked, including reopen/restart (AC-08/09/13/17). Display last confirmed nickname and public link, Change profile and Unlink, plus the enrollment notice. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A |
| default.editing | Change profile selected (AC-11/12). Keep saved profile visible, show labelled search form and Cancel change. Cancel returns to saved view without mutation. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-B |
| loading.authorization | Waiting for initial Twitch authorization context or a new channel context (SAD Flows 3/7). No private profile data or actions. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C |
| loading.configuration | Authorized initial GET, reload, or retry after failed load (AC-08/10). Show loading state without inferring absence. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C |
| empty | GET 200 with link null (AC-08/14). Explain absence and show the nickname input and Search. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm | WF-01-D |
| loading.lookup | Current POST preview request pending (AC-01/12). Keep the previous saved card when present. Show Checking FACEIT; allow edit/new search or cancel. Suppress repeated submissions for the same active lookup and ignore superseded responses. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: ProfileSummary, NEW: StatusNotice | WF-01-B / WF-01-E |
| validation.lookup | Blank trimmed input or channel_links.invalid_nickname (400), channel_links.invalid_request (422). Show an associated input error and correction path; no saved state changes (AC-02). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
| error.not_found | channel_links.profile_not_found (404) on preview. Explain confirmed absence and permit correction (AC-02/12). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
| error.lookup_provider | channel_links.provider_invalid_response (502), channel_links.provider_unavailable (503), channel_links.provider_timeout (504), or lookup transport failure. Use distinct retryable copy; preserve saved card (AC-02b/12). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
| error.lookup_limit | channel_links.rate_limit_exceeded / channel_links.provider_rate_limited (429). Display distinct local/provider guidance and server Retry-After seconds if supplied. Allow an explicit Search retry when the indicated interval ends (AC-02b). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-E |
| validation.selection_reset | Editing, new lookup, cancel, expired proof, or invalid selection removes preview (AC-06/06b). Keep or return to saved/empty context; expiry/invalid proof explains fresh lookup needed. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-B / WF-01-D / WF-01-E |
| error.load | channel_links.storage_read_failed (500) or GET transport failure. State remains unresolved. Display Retry, keep protected mutation and lookup controls unavailable pending a successful read (AC-10). | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-F |
| success.saved | PUT 200 after initial save, same-ID reconfirmation or replacement (AC-04/05/07/11). Show committed profile and general enrollment notice; explicit success feedback. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A / WF-01-G |
| success.unlinked | DELETE 200 with link null (AC-14). Return to confirmed unconfigured layout and show Profile unlinked. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-D / WF-01-G |
| error.save_failed | PUT 500 channel_links.storage_write_failed, confirmed unsuccessful (AC-12). Keep last known saved state; show retry/correction. Keep a still-valid eligible preview available for explicit retry (SCR-02); otherwise re-search. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-B / WF-02-E |
| error.unlink_failed | DELETE 422 channel_links.invalid_request or 500 channel_links.storage_write_failed with known failure (AC-15). Close dialog, keep displayed saved state, show error, and offer a fresh unlink confirmation. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
| error.stale_unlink | DELETE 409 channel_links.stale_unlink (AC-14b). Use details.current_link; show newer profile with fresh confirmation needed. Clear old dialog and expected ID. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
| loading.reconciliation | Lost/ambiguous PUT or DELETE response (AC-10b). Show unknown operation, run GET once automatically; last known profile may appear with explicit Last known link label. Keep actions unavailable while checking. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
| default.reconciled | GET succeeds after unknown outcome (AC-10b). Show saved profile or confirmed absence as of the check, preserve unknown prior outcome and Check again. New deliberate action can proceed using the successfully read state. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-J / WF-01-K |
| error.reconciliation | GET state check fails after ambiguous mutation. Keep unknown result and last-known label if available, offer Check again, and keep protected actions unavailable until successful current read (AC-10b). | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-I |
| error.authorization | 401 channel_links.invalid_token or 403 channel_links.access_denied from any operation, or known non-owner context (AC-16/18). Clear all protected content and transition to SCR-04; do not retry failed mutation. | ExtensionView, NEW: ChannelConfiguration, NEW: StatusNotice | WF-04-A / WF-04-B |

**Lookup copy and action matrix (WF-01-E).**

| Reason | Visible copy | Action |
|---|---|---|
| Empty or rejected nickname | Enter a valid FACEIT nickname. | Focus/edit nickname and Search. |
| Malformed request | Could not submit search. Check the nickname and try again. | Edit or Search. |
| Confirmed not found | No FACEIT profile found for this nickname. | Edit and Search. |
| Provider malformed response | FACEIT returned unusable profile data. Try again. | Explicit Search retry. |
| Provider unavailable / transport failure | FACEIT verification is temporarily unavailable. Try again. | Explicit Search retry. |
| Provider timeout | FACEIT check timed out. Try again. | Explicit Search retry. |
| Local allowance exhausted | Too many checks for this channel. Try again in [seconds]. | Retry after the server interval. |
| Provider throttled | FACEIT is limiting checks. Try again later. | Retry after the supplied interval, if available. |
| Selection expired or invalid | Search again to select a current profile. | Clear preview, return to Search. |

The local empty-field check trims input for validation. Keep a text label above the input and associate its error text with the field. Use the actual canonical nickname and validated public link from a successful API response. Only show the CS2 eligibility status for the preview in SCR-02. For stale unlink, display "The linked profile has changed. Review the current profile before unlinking again." For confirmed unlink failure, display "Unlink failed. Confirm removal again to retry." Confirmed mutation errors preserve the last known display without guaranteeing that an independent session has made no change.

**WF-01-A — Linked configuration**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
|                                                        |
| Linked FACEIT profile                                  |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| [Change profile]                         [Unlink]       |
|                                                        |
| Live match tracking during testing requires            |
| manual enrollment.                                     |
+--------------------------------------------------------+
```

**WF-01-B — Change profile while old link remains**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| Linked FACEIT profile                                  |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| Live match tracking during testing requires            |
| manual enrollment.                                     |
|                                                        |
| Change profile                                         |
| FACEIT nickname                                        |
| [ Enter nickname                         ] [ Search ]  |
| [Cancel change]                                        |
+--------------------------------------------------------+
```

**WF-01-C — Await authorization or load**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
|                                                        |
| Waiting for Twitch authorization…                     |
|   or Loading configuration…                            |
+--------------------------------------------------------+
```

**WF-01-D — Confirmed unconfigured**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| No FACEIT profile linked.                              |
|                                                        |
| FACEIT nickname                                        |
| [ Enter nickname                         ] [ Search ]  |
+--------------------------------------------------------+
```

**WF-01-E — Search pending, validation or error**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| (Saved profile and notice above when linked)            |
| FACEIT nickname                                        |
| [ entered nickname                       ] [ Search ]  |
| Checking FACEIT…  /  Inline validation or retry notice |
| (Cancel change when replacing)                         |
+--------------------------------------------------------+
```

**WF-01-F — Initial state load failure**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| Could not load saved configuration.                    |
| [Retry]                                                |
+--------------------------------------------------------+
```

**WF-01-G — Successful mutation banner**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| ✓ Profile linked.  /  Profile updated.                 |
|   or Profile unlinked.                                 |
| Linked state WF-01-A  /  unconfigured state WF-01-D     |
+--------------------------------------------------------+
```

**WF-01-H — Known unlink failure or stale confirmation**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| [Unlink failed / Linked profile changed]               |
| Linked FACEIT profile                                  |
| ExampleFixtureReplacement   View FACEIT profile ↗       |
| [Change profile]                         [Unlink]       |
| Live match tracking during testing requires            |
| manual enrollment.                                     |
+--------------------------------------------------------+
```

**WF-01-I — Unknown mutation result while checking or read failure**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| Previous operation outcome unknown.                    |
| Checking current configuration…                      |
|   or State check failed.  [Check again]                |
|                                                        |
| Last known link (only when previously loaded)          |
| ExampleFixturePlayer                                   |
| Actions unavailable until a successful read            |
+--------------------------------------------------------+
```

**WF-01-J — Unknown prior operation, actual saved link read**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| Previous operation outcome unknown.                    |
| Showing state from latest check.   [Check again]      |
| Linked FACEIT profile                                  |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| [Change profile]                         [Unlink]       |
| Live match tracking during testing requires            |
| manual enrollment.                                     |
+--------------------------------------------------------+
```

**WF-01-K — Unknown prior operation, actual unconfigured read**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
| Previous operation outcome unknown.                    |
| Showing state from latest check.   [Check again]      |
| No FACEIT profile linked.                              |
| FACEIT nickname                                        |
| [ Enter nickname                         ] [ Search ]  |
+--------------------------------------------------------+
```

### SCR-02 — Profile preview

**Placement:** inline directly below the search form in SCR-01; it is a candidate for explicit confirmation and uses the same public-profile component as the saved card. The currently saved association, when present, remains above the candidate to prevent confusion. Confirm profile submits the displayed Player ID and the current in-memory signed proof. Cancel clears the selection and returns to the linked or unconfigured context.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | POST preview returns 200 eligible, proof and expiry (AC-01/03/04). Show canonical nickname, public link, CS2 account linked and enabled Confirm profile/Cancel. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm | WF-02-A |
| validation.ineligible | POST 200 ProfilePreview with cs2_eligible false, no proof (AC-03). Explain linked CS2 requirement, disable Confirm profile, allow changing nickname or cancel. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-B |
| loading.confirmation | Explicit Confirm profile submits PUT and revalidates eligible Player ID (AC-04/11). Keep current candidate and previous saved card visible, mark pending. Disable Confirm, Cancel, search/edit and unlink until the operation outcome is processed. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-C |
| validation.expired_or_invalidated | Input edit, new search, Cancel, proof expired, channel context changed, or PUT 400 channel_links.invalid_preview / 409 channel_links.preview_expired / 422 channel_links.invalid_request (AC-06/06b). Drop preview and proof, require new eligible search before confirmation. For known authorization change follow SCR-04. | NEW: ChannelConfiguration, NEW: ProfileSearchForm, NEW: StatusNotice | WF-02-D / WF-01-B / WF-01-D |
| validation.eligibility_changed | PUT 409 channel_links.cs2_required (AC-04b). Show selected profile with CS2 requirement, discard proof, disable confirmation, require fresh search once corrected. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-B |
| error.identity | PUT 404 channel_links.profile_not_found or 502 channel_links.player_id_mismatch (AC-04b). Explain absence or mismatched identity; remove proof and enable new lookup or Cancel. Keep saved association display. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice, NEW: ProfileSearchForm | WF-02-D |
| error.verification | PUT 502 channel_links.provider_invalid_response, 503 channel_links.provider_unavailable, or 504 channel_links.provider_timeout, confirmed before save (AC-04b/12). Show actionable error. If the current proof is valid, allow explicit Confirm profile retry or Cancel; otherwise require fresh search. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
| error.rate_limit | PUT 429 channel_links.rate_limit_exceeded / channel_links.provider_rate_limited (AC-04b). Explain local/provider restriction and supplied Retry-After. Permit explicit retry only after supplied interval and while proof remains current. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
| error.save_failed | PUT 500 channel_links.storage_write_failed, confirmed rollback/no mutation (AC-12). Show error in configuration beside candidate. Retry explicitly only with current valid proof or search again. Preserve last known saved profile. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-02-E |
| success.confirmed | PUT 200 LinkedState (AC-04/05/07/11). Clear selection and render committed state with success and enrollment notice in SCR-01. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A / WF-01-G |
| error.unknown | Lost/ambiguous PUT response (AC-10b). Clear confirmable preview, transition to SCR-01 unknown-result reconciliation; no automatic repeat of PUT. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-I / WF-01-J / WF-01-K |
| error.authorization | 401 channel_links.invalid_token / 403 channel_links.access_denied (AC-16/18). Clear protected content and transition to SCR-04. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-04-A / WF-04-B |
| N/A: empty | No independent empty preview screen. Before any successful lookup or after cancellation the user is in SCR-01. | NEW: ChannelConfiguration, NEW: ProfileSearchForm | WF-01-B / WF-01-D |

**Confirmation and retry behavior.** A proof is usable in the normal UI only until its returned `preview_expires_at`, ten minutes after issue. Invalidate on edit, new search, cancel, expiry or channel/authority change. Ignore late lookup responses for obsolete selections. Once an explicit confirmation is pending, maintain the request's result handling even if the original expiry passes during that request. On a known failure, re-enable confirmation only if the candidate proof is still valid and the error permits retry. A lost response clears the confirmable candidate and reconciles actual state.

**Specific copy variants.** For provider-declared profile absence use "This FACEIT profile could not be found. Search again." For mismatched identity use "FACEIT returned a different player identity. Search again." For expiry/invalid proof use "Search again to select a current profile." Provider timeout/unavailable/malformed responses and local/provider throttling use the distinct guidance from SCR-01. A confirmed write failure uses "Could not save the profile. Try again." The current saved display is never replaced by the candidate until successful commit or a verified actual-state read.

**WF-02-A — Eligible candidate**

```text
+--------------------------------------------------------+
| Profile preview                                        |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| CS2 account linked                                     |
| [Confirm profile]                        [Cancel]      |
+--------------------------------------------------------+
```

**WF-02-B — Ineligible candidate or changed CS2 eligibility**

```text
+--------------------------------------------------------+
| Profile preview                                        |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| A linked CS2 account is required.                       |
| [Confirm profile — disabled]             [Cancel]      |
| Search again after linking CS2.                        |
+--------------------------------------------------------+
```

**WF-02-C — Confirmation pending**

```text
+--------------------------------------------------------+
| Profile preview                                        |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| CS2 account linked at preview                          |
| Verifying and saving…                                  |
| [Confirm profile — disabled]  [Cancel — disabled]      |
+--------------------------------------------------------+
```

**WF-02-D — Preview invalidated or cannot reverify identity**

```text
+--------------------------------------------------------+
| FACEIT nickname                                        |
| [ entered nickname                       ] [ Search ]  |
| Search again to select a current profile.              |
| (Previous saved profile remains above if linked.)     |
+--------------------------------------------------------+
```

**WF-02-E — Retryable verification or confirmed save error**

```text
+--------------------------------------------------------+
| Profile preview                                        |
| ExampleFixturePlayer       View FACEIT profile ↗        |
| FACEIT check timed out. Try again.                     |
| [Confirm profile]                        [Cancel]      |
| (If proof expires, remove preview and require search.) |
+--------------------------------------------------------+
```

### SCR-03 — Unlink confirmation

**Placement:** confirmation dialog over SCR-01's saved-profile view. It captures the exact currently displayed FACEIT Player ID at open. The dialog names the canonical nickname and asks for explicit removal, with Cancel as the safe initial focus. When idle, Cancel or an Escape dismissal closes it without any request. Restore focus to the initiating control on cancellation; after successful removal, move focus to the unconfigured state or nickname input. During a submitted mutation, keep the dialog pending and prevent duplicate, edit or cancel actions that could imply an already-submitted server request was canceled.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Broadcaster opens Unlink for saved profile (AC-14). Show the exact profile name, consequence, Cancel and Unlink profile. | NEW: UnlinkConfirmationDialog, NEW: ProfileSummary | WF-03-A |
| loading | Confirmed unlink submitted (AC-14/15). Show Removing link, disable both actions and background controls. | NEW: UnlinkConfirmationDialog, NEW: StatusNotice | WF-03-B |
| default.canceled | Cancel or dismiss idle dialog (AC-15). Close, restore focus, issue no mutation. | NEW: UnlinkConfirmationDialog, NEW: ChannelConfiguration | WF-01-A |
| success | DELETE 200 link null, including already absent (AC-14). Close dialog, return to unconfigured SCR-01 with success. | NEW: ChannelConfiguration, NEW: StatusNotice, NEW: ProfileSearchForm | WF-01-D / WF-01-G |
| error.stale | DELETE 409 channel_links.stale_unlink (AC-14b). Close dialog, discard expected ID, show details.current_link in SCR-01 with fresh confirmation required. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
| error.confirmed_failure | DELETE 422 channel_links.invalid_request or 500 channel_links.storage_write_failed known failure (AC-15). Close dialog, retain last known saved display, show reason and reopen named confirmation for explicit retry. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
| error.unknown | Lost or ambiguous DELETE response (AC-10b). Close dialog and go to unknown-result state/read flow on SCR-01. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-I / WF-01-J / WF-01-K |
| error.authorization | 401 channel_links.invalid_token / 403 channel_links.access_denied, or channel/role context changes (AC-16/18). Discard dialog and protected state; display authorization recovery or denial appropriate to current context. | NEW: ChannelConfiguration, NEW: StatusNotice | WF-01-C / WF-04-A / WF-04-B |
| N/A: empty / validation | Dialog only opens for a successfully loaded linked profile. It contains no editable input. Invalid request is handled as confirmed failure above. | NEW: UnlinkConfirmationDialog | WF-03-A |

Use a labelled modal dialog with keyboard focus containment, explicit accessible title and description, and the displayed nickname as the expected identity. The open dialog's selected Player ID is fixed. A stale response cannot issue a follow-up delete automatically. On fresh entry use the current displayed profile and a fresh explicit confirmation.

**WF-03-A — Confirmation dialog**

```text
+--------------------------------------------------------+
| Unlink FACEIT profile?                                 |
| ExampleFixturePlayer                                   |
|                                                        |
| This channel will have no selected FACEIT profile      |
| until you link one again.                              |
|                                                        |
| [Cancel]                             [Unlink profile]  |
+--------------------------------------------------------+
```

**WF-03-B — Pending removal**

```text
+--------------------------------------------------------+
| Unlink FACEIT profile?                                 |
| ExampleFixturePlayer                                   |
| Removing link…                                        |
|                                                        |
| [Cancel — disabled]       [Unlink profile — disabled]  |
+--------------------------------------------------------+
```

### SCR-04 — Configuration access denied

**Placement:** protected configuration entry or protected-action denial within the Twitch extension. Clear saved/preview content, pending confirmation and prior notices before showing this screen. The viewer's normal entry remains SCR-05.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Known non-owner or unavailable verified owner authority (AC-16/18). Show a concise configuration access message without profile data, search or mutation controls. | ExtensionView, NEW: StatusNotice | WF-04-A |
| error.invalid_token | 401 channel_links.invalid_token, missing/expired/invalid authorization (SAD Flows 3/7). Explain Twitch authorization recovery. Do not reveal token contents, identity or account-linked data. | ExtensionView, NEW: StatusNotice | WF-04-B |
| error.access_denied | 403 channel_links.access_denied, Viewer/non-owner role or channel mismatch (AC-16/18). Display the generic owner-only explanation. Avoid exposing a requested channel ID or its state. | ExtensionView, NEW: StatusNotice | WF-04-A |
| loading.authorization_refresh | A fresh authorization context arrives from Twitch. Clear obsolete UI state, check current authorized configuration via GET; while waiting keep private content inaccessible (SAD Flow 3). | ExtensionView, NEW: StatusNotice | WF-04-C |
| N/A: empty / validation / success | This screen exposes no configuration records or editable fields. A successfully authorized read enters SCR-01 and any further action requires its own explicit confirmation. | ExtensionView, NEW: StatusNotice | WF-04-A / WF-01-C |

Authorization recovery uses the current Twitch Extension Helper callback. A refreshed context may trigger the normal read flow. It never replays an earlier lookup, confirmation or unlink request. Provide clear instructions to reopen the configuration if authorization is unavailable. Browser navigation and closing the Twitch configuration view remain host controls.

**WF-04-A — Owner authority required**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
|                                                        |
| Configuration access denied                            |
| Only the Twitch channel owner can configure            |
| the FACEIT profile.                                    |
|                                                        |
+--------------------------------------------------------+
```

**WF-04-B — Authorization unavailable**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
|                                                        |
| Twitch authorization unavailable                       |
| Reopen the extension configuration to try again.       |
|                                                        |
+--------------------------------------------------------+
```

**WF-04-C — Checking refreshed context**

```text
+--------------------------------------------------------+
| FACEIT channel configuration                           |
|                                                        |
| Checking Twitch authorization…                       |
|                                                        |
+--------------------------------------------------------+
```

### SCR-05 — Viewer entry

**Placement:** existing `viewer.html` entry rendered by the observed `ExtensionView` component. This screen establishes the viewer authorization context for US-07, AC-18. The match roster feature and viewer stats belong to later roadmap steps.

| State | Trigger / condition and visible behavior | Components | Source-ref |
|---|---|---|---|
| default | Viewer opens extension on a Twitch channel. Retain existing title-only overlay; no channel configuration data or actions. | ExtensionView | WF-05-A |
| error.protected_configuration | Viewer or another unauthorized actor attempts protected configuration, including direct lookup/read/mutation (AC-18). A direct denied request leaves viewer entry unchanged; navigation to configuration shows SCR-04. | ExtensionView, NEW: StatusNotice (SCR-04 only) | WF-05-A / WF-04-A / WF-04-B |
| N/A: loading / empty / success / validation | This increment introduces no viewer content fetch, display, form or mutation. Authorization errors for protected actions belong to SCR-04, and a verified broadcaster entering configuration follows SCR-01. | ExtensionView | WF-05-A |

**WF-05-A — Existing viewer entry**

```text
+---------------------------+
| FACEIT match overlay      |
+---------------------------+
```

The existing viewer component keeps its current shared surface, padding and title. It contains no private nickname, Player ID, enrollment information or configuration link. Authorization is enforced on every protected EBS request even if a caller bypasses the visible UI.

## Acceptance coverage

The Project owner approved each of the five screen sections. Every accepted criterion has a visible state or an explicit backend-enforced behavior represented below. All four configuration API operations and their 17 machine-readable error codes have a corresponding state or transition.

| Acceptance criterion | Screen and state | Observable behavior |
|---|---|---|
| AC-01 | SCR-01 loading.lookup; SCR-02 default | Exact nickname search, canonical profile/link and CS2 preview. |
| AC-02 | SCR-01 validation.lookup, error.not_found | Separate malformed or empty input, rejected nickname and confirmed absence. |
| AC-02b | SCR-01 error.lookup_provider, error.lookup_limit | Distinct unavailable/timeout/malformed response and throttling guidance. |
| AC-03 | SCR-02 validation.ineligible | Display resolved profile, CS2 requirement and disabled confirmation. |
| AC-04 | SCR-02 default, loading.confirmation, success.confirmed; SCR-01 success.saved | Explicit confirmation, checked identity, durable success. |
| AC-04b | SCR-02 validation.eligibility_changed, error.identity, error.verification, error.rate_limit | Explain revalidation rejection or retry; preserve saved display. |
| AC-05 | SCR-01 default, success.saved | Same general enrollment prerequisite for all saved links. |
| AC-06 | SCR-01 validation.selection_reset; SCR-02 validation.expired_or_invalidated | Confirm control exists only with a current eligible selection. |
| AC-06b | SCR-01 default.editing, validation.selection_reset; SCR-02 validation.expired_or_invalidated | Input edit, new search, cancel, expiry and stale response invalidation. |
| AC-07 | SCR-02 success.confirmed; SCR-01 success.saved | Reconfirmed current Player ID refreshes the single saved profile display. |
| AC-08 | SCR-01 loading.configuration, default | Authorized read after reopening or restart displays saved profile and notice. |
| AC-09 | SCR-01 default, success.saved; SCR-02 default | Saved nickname only refreshes on verified confirmation. |
| AC-10 | SCR-01 error.load, empty | Failure with retry distinct from successfully checked absence. |
| AC-10b | SCR-01 loading.reconciliation, default.reconciled, error.reconciliation; SCR-02/SCR-03 error.unknown | Current read snapshot and persistent unknown prior result; recheck without replay. |
| AC-11 | SCR-01 default.editing, success.saved; SCR-02 success.confirmed | Successful replacement changes committed display only. |
| AC-12 | SCR-01 default.editing, error.lookup_provider, error.save_failed; SCR-02 validation/error states | Preserve existing display during search, cancellation or confirmed failure. |
| AC-13 | SCR-01 default, loading.configuration | Reopen and display last committed row; concurrency invariant tested in EBS. |
| AC-14 | SCR-03 success; SCR-01 success.unlinked, empty | Confirmed unlink shows durable absence. |
| AC-14b | SCR-03 error.stale; SCR-01 error.stale_unlink | Display preserved newer profile, require fresh removal confirmation. |
| AC-15 | SCR-03 default.canceled, error.confirmed_failure; SCR-01 error.unlink_failed | No mutation on cancel, known failure has explicit retry path. |
| AC-16 | SCR-04 error.access_denied; SCR-01 error.authorization | Wrong-channel access denied with no private state. |
| AC-17 | SCR-01 default, success.saved, success.unlinked; SCR-04 error.access_denied | Each authorized channel sees its independent link; integrity tested in EBS. |
| AC-18 | SCR-05 default, error.protected_configuration; SCR-04 default/error states | Viewer has no protected affordances; direct access denied. |

**Cross-state handling.** The unknown-operation notice is independent of the saved-link display. It remains available for the current authorization context after a successful state check and across any subsequent deliberate action. A later success describes only that later operation. A fresh authorized read provides a new snapshot without claiming the final outcome of the earlier request. The notice and protected state reset on context exit or authorization change.

For implementation, use the current shared theme tokens and update the reuse inventory when a design-system document is introduced. All five newly required components are listed below. The native button, input, anchor and modal semantics need no added component library.

## New components

| Component | Why no existing primitive fits | Registered in design-system |
|---|---|---|
| ChannelConfiguration | The existing title-only ExtensionView has no authorized configuration content, request/selection lifecycle or action orchestration. | pending |
| ProfileSummary | The scaffold has no reusable public-profile summary or public link. This composes saved, preview and unlink identity display. | pending |
| ProfileSearchForm | The scaffold has no labelled input/search interaction with validation, pending state and cancellation. | pending |
| StatusNotice | The scaffold has no shared accessible status, error, warning or retry presentation. Reuse for enrollment notice, success and failures. | pending |
| UnlinkConfirmationDialog | The existing scaffold has no modal/confirmation primitive for explicit identity-bound removal, pending controls and focus restoration. | pending |
