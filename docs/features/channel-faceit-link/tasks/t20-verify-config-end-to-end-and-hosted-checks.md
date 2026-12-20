---
id: T20
title: "Verify full configuration journey and record acceptance evidence"
layer: "tests"
deps: ["T18","T19"]
blocks: []
acs: ["AC-01","AC-05","AC-08","AC-10b","AC-14b","AC-16","AC-18"]
files_hint: ["extension/src/config/ChannelConfiguration.acceptance.test.tsx","docs/features/channel-faceit-link/verification.md","CLAUDE.md"]
owner: "QA Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T20 — Verify full configuration journey and record acceptance evidence

## Place in the sequence

- **Blocked by:** T18 — Implement identity-bound unlink dialog and stale-handling UI, T19 — Exercise backend authorization, concurrency and persistence acceptance.
- **Blocks:** —.
- **Wave:** 10.
- **Lane:** Own lane; can run in parallel with independent tasks.

## Why (user story)

> **As a** Broadcaster
> **I want** to enter a FACEIT nickname and see the resolved profile
> **So that** I can identify the intended player before linking the channel.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
> **I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged
> **So that** the broadcaster's configuration stays consistent for everyone watching that channel.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

The acceptance journey and recorded evidence connect the built screens to the real configuration contract and hosted verification requirements.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> Use the existing modular monorepo. The EBS HTTP boundary handles authorization and maps errors, the channels module orchestrates configuration, the repository owns transactional persistence, and the FACEIT adapter encapsulates external requests and provider data mapping. The extension's configuration view owns transient selection state. Proposed file boundaries below are architectural responsibilities. The detailed interfaces and schema follow in the API and data-model stages.
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Association integrity | 100% of successful saves survive service restart, with one effective link per channel | Persistence, duplicate confirmation, concurrent selection and restart tests |
> | Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |
— `spec.md §6, Association integrity, Failure preservation, verbatim` · full text: [spec.md](../spec.md)

> - **Security review** — Required, because the feature introduces a channel-owner authorization and isolation boundary.
— `spec.md §6.1, Security review, verbatim` · full text: [spec.md](../spec.md)

> | Hosted authorization integration differs from the local fixture | High | Verify real Twitch Extension Helper tokens for owner and viewer in Twitch hosted testing before feature acceptance. Architecture source and shared verifier selected in ADR 0001. | Tech Lead |
> | Manual webhook enrollment blocks self-serve tracking | High | Preserve the general test prerequisite and verify automatic enrollment under roadmap step 7 before public-release verification. | Tech Lead |
> | Aggregate FACEIT provider quota | Open question | The Project owner confirmed the local MVP policy of ten verification requests per channel per minute at API review. The provider documents throttling but supplies no numeric quota for the relevant calls. Verify aggregate provider quota and production suitability before public-release verification. See [API sync report](../contracts/api-sync-report.md). | Tech Lead |
— `sad.md §11, Hosted authorization integration, Manual webhook enrollment, Aggregate FACEIT provider quota, abridged` · full text: [sad.md](../sad.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | GET 200 linked, including reopen/restart (AC-08/09/13/17). Display last confirmed nickname and public link, Change profile and Unlink, plus the enrollment notice. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-A |
> | empty | GET 200 with link null (AC-08/14). Explain absence and show the nickname input and Search. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSearchForm | WF-01-D |
> | default.reconciled | GET succeeds after unknown outcome (AC-10b). Show saved profile or confirmed absence as of the check, preserve unknown prior outcome and Check again. New deliberate action can proceed using the successfully read state. | ExtensionView, NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: ProfileSearchForm, NEW: StatusNotice | WF-01-J / WF-01-K |
— `screens.md §Screens, SCR-01: default, empty, default.reconciled, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | error.stale | DELETE 409 channel_links.stale_unlink (AC-14b). Close dialog, discard expected ID, show details.current_link in SCR-01 with fresh confirmation required. | NEW: ChannelConfiguration, NEW: ProfileSummary, NEW: StatusNotice | WF-01-H |
— `screens.md §Screens, SCR-03: error.stale, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | error.access_denied | 403 channel_links.access_denied, Viewer/non-owner role or channel mismatch (AC-16/18). Display the generic owner-only explanation. Avoid exposing a requested channel ID or its state. | ExtensionView, NEW: StatusNotice | WF-04-A |
— `screens.md §Screens, SCR-04: error.access_denied, abridged` · full text: [screens.md](../screens.md)

> | State | Trigger / condition and visible behavior | Components | Source-ref |
> |---|---|---|---|
> | default | Viewer opens extension on a Twitch channel. Retain existing title-only overlay; no channel configuration data or actions. | ExtensionView | WF-05-A |
— `screens.md §Screens, SCR-05: default, abridged` · full text: [screens.md](../screens.md)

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

### AC-01 — happy

> **Given** an authorized Broadcaster opens their channel's configuration
> **When** the Broadcaster searches by a FACEIT nickname, after removing leading and trailing whitespace
> **Then** the system performs an exact FACEIT nickname lookup and displays the resolved profile with the canonical nickname returned by FACEIT, a link to its public profile and its CS2 eligibility, ready for explicit confirmation.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-05 — cross-context

> **Given** a resolved profile is eligible, regardless of whether match-event enrollment has been arranged
> **When** the Broadcaster confirms the profile during the test phase
> **Then** the system saves the channel link and displays a general explanation of the manual match-event enrollment prerequisite for live tracking. The explanation is identical for all profiles during the test phase.
— `spec.md §5, AC-05, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-10b — error

> **Given** a Broadcaster has confirmed a new link, a replacement, or an unlink
> **When** the response is lost and the final outcome cannot be confirmed
> **Then** the configuration indicates that the result is unknown and reloads the actual link state. A successful read displays the committed state as of that read, without asserting the final outcome of the earlier mutation. Retain the unknown-operation indication and allow another state check, including when the read fails.
— `spec.md §5, AC-10b, verbatim` · full text: [spec.md](../spec.md)

### AC-14b — domain invariant

> **Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel
> **When** the Broadcaster confirms the removal of the former profile
> **Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.
— `spec.md §5, AC-14b, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Exercise integrated configuration journey through the actual UI/client boundary using deterministic fixture responses: load, empty, search/eligible or ineligible, confirm, replace, reopen, stale unlink, ambiguous mutation read/recheck, explicit error/denial and viewer isolation. Cover all SCRs with prior focused tests and acceptance regression.
- [ ] Run repository backend/frontend build, tests and lint commands from CLAUDE.md, including existing viewer entry. Record actual results and evidence in feature verification notes.
- [ ] Document required local/hosted EBS settings and safe fixture workflow without secrets. Exercise real FACEIT lookup of both pre-enrolled test players and eligible profile outside subscription using existing authorized credentials when available, plus hosted Twitch owner and viewer tokens with actual extension setup. Record any unavailable hosted verification as a concrete open acceptance requirement; use no access bypass and do not claim it passed.
- [ ] Record feature security review handoff and remaining public-release prerequisites (automatic enrollment and aggregate provider quota) separately from local configuration acceptance.

## Edge cases

| Case | Behaviour |
|---|---|
| Hosted credentials/extension setup unavailable | Record exact missing dependency and leave hosted verification explicitly pending; fixture tests still use actual verifier. |
| Outside manually enrolled set | Eligible link can save, general prerequisite text identical. |
| Viewer and unauthorized configuration attempt | No protected view or mutation; existing viewer entry preserved. |
| Unknown or stale mutation | Actual read and fresh confirmation displayed as specified. |

## Definition of Done

- [ ] Integrated frontend and repository gates pass; local fixture acceptance evidence and real provider/hosted authorization checks are recorded with actual results or a specific pending external dependency.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
