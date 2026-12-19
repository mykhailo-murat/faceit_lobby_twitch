---
status: Draft
owner: "Project owner"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-19"
feature_size: "M"
---

# Spec — channel-faceit-link

> **Glossary:** [Project CONTEXT](../../../CONTEXT.md), [feature CONTEXT](./CONTEXT.md).
> **Reference documents:** [Idea brief](../../idea-brief.md), [roadmap](../../roadmap.md), [architecture map](../../architecture-map.md), [FACEIT verification](../../faceit-verification.md).

## 1. Context

The broadcaster needs a persistent association between a Twitch channel and the FACEIT profile whose current match will drive the extension. The viewer experience depends on identifying the intended player whenever the broadcaster starts a new match.

Real matchmaking tests have validated stable player identification, match discovery through Webhooks for pre-enrolled players, and roster lookup. The owner approved development with manually enrolled test players while automatic enrollment remains a public-release prerequisite. This feature establishes the channel association that the later roster feature will consume.

The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.

The FACEITSync investigation and our own webhook evidence support separating channel association from match-event enrollment. The independent failure-mode review identified cross-channel configuration and selection of an unintended profile as the highest risks. Authorization and confirmation are therefore part of the configuration experience.

## 2. Goals

- Give an authorized broadcaster a clear way to associate the intended FACEIT profile with their Twitch channel.
- Keep the selected player identity consistent across later configuration sessions and service restarts.
- Provide a reliable channel association for the future match and roster experience, with clear status during the pre-enrolled testing phase.

## 3. Non-goals

- Automatic registration and removal of players from FACEIT match-event subscriptions, and per-profile enrollment status verification, are deferred to roadmap step 7 because the supported enrollment mechanism remains unknown.
- FACEIT account sign-in and proof of FACEIT account ownership are deferred. This increment associates a selected public profile with a Twitch channel through the agreed nickname flow.
- Match discovery, current roster presentation and historical player cards belong to the later viewer features.
- Club and tournament coverage and automatic player enrollment remain separate release prerequisites.

## 4. User stories

### US-01: Find a FACEIT profile

**As a** Broadcaster

**I want** to enter a FACEIT nickname and see the resolved profile

**So that** I can identify the intended player before linking the channel.

### US-02: Confirm a channel link

**As a** Broadcaster

**I want** to explicitly confirm the resolved FACEIT profile

**So that** my Twitch channel has a saved player association for future match tracking.

### US-03: View my saved configuration

**As a** Broadcaster

**I want** to see the current link state whenever I return to the configuration view

**So that** I can tell which profile is associated with my channel and understand its testing prerequisites.

### US-04: Replace a linked profile

**As a** Broadcaster

**I want** to select and confirm a different FACEIT profile

**So that** my channel can follow the intended player after a correction or change.

### US-05: Unlink a FACEIT profile

**As a** Broadcaster

**I want** to remove the saved link from my channel

**So that** the channel stops being associated with that player until I configure another profile.

### US-06: Keep channel configuration isolated

**As a** Broadcaster

**I want** the extension to protect my channel's configuration from changes originating in other channels or from viewers

**So that** my selected FACEIT profile remains under my control.

### US-07: Maintain a trustworthy viewer context

**As a** Viewer

**I want** my interaction with an extension in a Twitch channel to leave the channel link unchanged

**So that** the broadcaster's configuration stays consistent for everyone watching that channel.

## 5. Acceptance criteria

### AC-01 (US-01) — happy

**Given** an authorized Broadcaster opens their channel's configuration

**When** the Broadcaster searches by a FACEIT nickname, after removing leading and trailing whitespace

**Then** the system performs an exact FACEIT nickname lookup and displays the resolved profile with the canonical nickname returned by FACEIT, a link to its public profile and its CS2 eligibility, ready for explicit confirmation.

### AC-02 (US-01) — error

**Given** a Broadcaster is selecting a profile

**When** the trimmed nickname is empty, FACEIT rejects its format, or FACEIT confirms that no matching profile exists

**Then** the system identifies the applicable input or profile-not-found reason, permits correction and leaves the existing link state intact.

### AC-02b (US-01) — error

**Given** a Broadcaster searches for a FACEIT profile

**When** the provider is temporarily unavailable, exceeds the verification timeout, or reports a lookup limit

**Then** the system explains the applicable temporary failure or lookup restriction, offers retry guidance, and preserves the existing link state. A profile-not-found result is reserved for a confirmed absence.

### AC-03 (US-01) — domain invariant

**Given** a FACEIT profile is found without a linked CS2 account

**When** the Broadcaster attempts to select it for the channel

**Then** the system prevents confirmation and explains that the selected FACEIT profile requires a linked CS2 account.

### AC-04 (US-02) — happy

**Given** an authorized Broadcaster has selected a resolved and eligible FACEIT profile

**When** the Broadcaster explicitly confirms the current verified profile selection

**Then** the system revalidates that exact FACEIT Player ID and its CS2 eligibility and, on successful verification, saves the channel link and confirms success after the association is durably saved.

### AC-04b (US-02) — error

**Given** a Broadcaster confirms a previously eligible profile selection

**When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility

**Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.

### AC-05 (US-02) — cross-context

**Given** a resolved profile is eligible, regardless of whether match-event enrollment has been arranged

**When** the Broadcaster confirms the profile during the test phase

**Then** the system saves the channel link and displays a general explanation of the manual match-event enrollment prerequisite for live tracking. The explanation is identical for all profiles during the test phase.

### AC-06 (US-02) — domain invariant

**Given** a Broadcaster has yet to confirm an eligible profile selection

**When** the Broadcaster attempts to establish a channel link

**Then** the system requires the resolved profile to be confirmed first and retains the current link state.

### AC-06b (US-02) — domain invariant

**Given** a Broadcaster has a successful profile preview

**When** the Broadcaster changes the nickname input, starts a new search, cancels the selection, or its confirmation proof expires

**Then** the configuration UI invalidates the previous preview and requires a new successful lookup before the player can be confirmed. The saved link remains effective. The server verifies a signed, channel-bound preview proof and revalidates the exact Player ID and CS2 eligibility on every confirmation. A proof retained outside the normal UI by the authorized owner can be reused within its ten-minute validity.

### AC-07 (US-02) — domain invariant

**Given** a channel already links to the selected FACEIT Player ID

**When** the Broadcaster confirms that same profile again

**Then** the channel retains exactly one effective association, refreshes its saved profile display information using the successful confirmation, and confirms the operation without creating a duplicate.

### AC-08 (US-03) — happy

**Given** a Broadcaster has successfully saved a channel link

**When** the Broadcaster returns on another configuration session or after a service restart

**Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.

### AC-09 (US-03) — domain invariant

**Given** a saved FACEIT profile later changes its nickname

**When** the saved association is used or reopened

**Then** it still identifies the same FACEIT Player ID, and the configuration displays the last confirmed nickname until the Broadcaster successfully reconfirms that profile. A lookup or canceled selection alone leaves saved display information unchanged.

### AC-10 (US-03) — error

**Given** a Broadcaster opens the configuration

**When** the system cannot load the current channel link state

**Then** the configuration explains that loading failed and provides a way to retry. It reserves the unconfigured state for a channel whose association has been successfully checked.

### AC-10b (US-03) — error

**Given** a Broadcaster has confirmed a new link, a replacement, or an unlink

**When** the response is lost and the final outcome cannot be confirmed

**Then** the configuration indicates that the result is unknown and reloads the actual link state. A successful read displays the committed state as of that read, without asserting the final outcome of the earlier mutation. Retain the unknown-operation indication and allow another state check, including when the read fails.

### AC-11 (US-04) — happy

**Given** a Broadcaster has an existing channel link and selects another eligible FACEIT profile

**When** the Broadcaster confirms the replacement

**Then** the new profile becomes the channel's sole effective association and future match lookups use that player identity.

### AC-12 (US-04) — error

**Given** a Broadcaster has a saved channel link

**When** the new profile lookup fails, confirmation is canceled, or the replacement is confirmed to have failed

**Then** the unsuccessful operation leaves the saved association intact. Independent successful changes from other sessions remain effective. For a confirmed failure, the system explains the reason and provides a way to retry.

### AC-13 (US-04) — domain invariant

**Given** a Broadcaster configures the same channel from two sessions

**When** both sessions successfully confirm different eligible profiles concurrently

**Then** the channel retains exactly one complete link, and reopening configuration displays the association from the successful save recorded last.

### AC-14 (US-05) — happy

**Given** a Broadcaster has a saved channel link

**When** the Broadcaster confirms that the profile should be unlinked

**Then** the channel becomes unconfigured, subsequent match lookups have no selected profile, and the unconfigured state persists after restart.

### AC-14b (US-05) — domain invariant

**Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel

**When** the Broadcaster confirms the removal of the former profile

**Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.

### AC-15 (US-05) — error

**Given** a Broadcaster has a saved channel link

**When** the Broadcaster cancels the unlink action or the operation is confirmed to have failed

**Then** the canceled or unsuccessful action leaves the saved association intact, with a clear retry option for a confirmed failure that is not a stale removal. Independent successful changes from other sessions remain effective.

### AC-16 (US-06) — authorization

**Given** a Broadcaster is authenticated for one Twitch channel

**When** that Broadcaster attempts to search profiles for, access or change another channel's private configuration

**Then** the system denies the action, protects the other channel's configuration, and leaves both associations unchanged.

### AC-17 (US-06) — domain invariant

**Given** two authorized Broadcasters independently link the same FACEIT Player ID to their respective channels

**When** one Broadcaster replaces or unlinks their profile

**Then** the other channel's association remains intact.

### AC-18 (US-07) — authorization

**Given** a Viewer or another actor lacks the channel owner's configuration authority

**When** that actor attempts to search for a profile in the channel configuration, read private configuration, create, change or unlink the channel's profile association

**Then** the system denies the action and leaves the broadcaster's configuration unchanged.

## 6. Non-functional requirements

| Aspect | Target | Measurement |
|---|---|---|
| Configuration load and save latency | p95 ≤ 500 ms per operation, excluding the external FACEIT verification interval | Measure load, save, replacement and unlink separately during the ten-channel concurrent test |
| FACEIT verification timeout | ≤ 10 s | Simulated delayed and unavailable provider responses, measuring time to a terminal success or actionable error |
| Concurrent configuration | ≥ 10 concurrent channel operations in the local test environment | Parallel configuration exercise across ten independent test channels; check latency and association isolation |
| Association integrity | 100% of successful saves survive service restart, with one effective link per channel | Persistence, duplicate confirmation, concurrent selection and restart tests |
| Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |

## 6.1 Security / privacy

- **Data classification** — Internal. Channel-to-profile associations are configuration data, while selected FACEIT profile display data is public.
- **Personal data touched** — Twitch channel identifier, FACEIT Player ID, current or last confirmed nickname, and the public profile link. These are account-linked identifiers. Optional display metadata comes from the public profile. FACEIT credentials remain confidential on the service side.
- **AuthZ/AuthN impact** — Profile lookup, creating, replacing, unlinking and reading private channel configuration require the authenticated owner of the target Twitch channel. The authorized channel identity determines which association the caller can configure.
- **Abuse cases**
  - Cross-channel configuration attempt — deny the action and protect the other channel's configuration.
  - Unintended FACEIT profile selection — display the resolved profile and require explicit confirmation of its identity.
  - Malformed or unresolvable nickname — validate the selection and explain correction without changing the saved association.
  - Repeated lookup traffic — enforce a per-channel lookup limit and provide retry guidance. The provisional limit and provider adequacy are tracked in the open questions.
  - Accidental disclosure of confidential credentials — keep credentials confined to the service and restrict configuration responses to the data required by the feature.
- **Security review** — Required, because the feature introduces a channel-owner authorization and isolation boundary.

## 7. Metrics / KPIs

- **Successful profile configuration** — baseline: zero verified channel-link flows; target: both pre-enrolled test profiles can be found, confirmed and reopened successfully before feature acceptance.
- **Association recovery and integrity** — baseline: zero verified channel-link persistence or lifecycle cases; target: 100% of planned save, replace, unlink, duplicate-confirmation and restart acceptance cases pass before feature acceptance.
- **Cross-channel protection** — baseline: zero verified channel-link authorization cases; target: 100% of unauthorized mutation and cross-channel isolation acceptance cases pass before feature acceptance.
- **Tracking prerequisite clarity** — baseline: zero configuration views communicating the test enrollment prerequisite; target: a valid profile outside the static test subscription can be saved and displays the prerequisite in the feature acceptance exercise.

## 8. Open questions

- [x] Verified broadcaster and channel identity — resolved by [ADR 0001](adr/0001-verify-twitch-extension-jwt.md). Require verified Twitch Extension JWTs in hosted operation and use independent signed Twitch-shaped fixtures with the same verifier for local tests. Hosted verification remains a feature acceptance activity. — owner: Tech Lead, resolved during sdd:design.
- [x] Local MVP verification quota — the Project owner confirmed ten external verification requests per channel per rolling minute, counting nickname lookup and confirmation, with actionable 429 handling. The official FACEIT reference documents throttling without a published numeric quota for these endpoints. See [API sync report](contracts/api-sync-report.md). — owner: Tech Lead, resolved during sdd:api.
- [ ] What aggregate FACEIT provider quota applies to the production key and multi-channel usage? Confirm suitability for the eventual hosted extension. — owner: Tech Lead, due: before public-release verification.
- [ ] What production availability target and measurement window are appropriate for the eventual hosted extension? Default now — local MVP latency and integrity targets in this specification. — owner: Tech Lead, due: before public-release verification.
