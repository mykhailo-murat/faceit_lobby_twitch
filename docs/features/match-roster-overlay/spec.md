---
status: Draft
owner: "Project owner"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
---

# Spec — match-roster-overlay

> **Glossary:** [Project CONTEXT](../../../CONTEXT.md), [feature CONTEXT](./CONTEXT.md).
> **Reference documents:** [Idea brief](../../idea-brief.md), [roadmap](../../roadmap.md), [architecture map](../../architecture-map.md), [FACEIT verification](../../faceit-verification.md), [channel link specification](../channel-faceit-link/spec.md).

## 1. Context

Viewers of FACEIT CS2 streams need to recognize who is playing with and against the broadcaster during a match without leaving Twitch. The broadcaster has already linked the intended FACEIT profile to their Twitch channel through the preceding increment.

The development sequence approved by the project owner calls for delivering the roster overlay using pre-enrolled test players. Real matchmaking verification observed creation and ready notifications before gameplay and complete 5×5 rosters from match details. It also observed a finish notification and found that player history omitted matches in progress. The evidence supports developing baseline matchmaking while coverage of other match types and missed-event recovery remains open.

The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and present the two complete teams in the Twitch player's interactive overlay from game start until match completion or cancellation. Viewers share the match data for a channel and interact with the overlay independently.

This increment follows the [development sequencing decision](../../faceit-verification.md#development-sequencing-decision) and roadmap step 4. Existing channel configuration and channel-scoped authorization remain prerequisites. The architecture map places match state and FACEIT integration in dedicated modules and the roster presentation in the existing viewer surface.

## 2. Goals

- Automatically associate a confirmed current match with its linked Twitch channel using the stable FACEIT profile identity.
- Make the complete two-team roster available to viewers during the match, with a clear and unobtrusive experience when no roster is confirmed.
- Keep roster visibility aligned with match lifecycle and channel-link changes, with independent viewer interactions.

## 3. Non-goals

- Historical player cards, expanded per-player statistics and current-match statistics are separate increments because their contents and data availability require additional decisions.
- Manual match entry, FACEIT account enrollment management and public self-serve activation are outside the agreed step 4 workflow, which uses pre-enrolled test players.
- Verification of club and tournament coverage, recovery from missed notifications or startup mid-match without known match state, and comprehensive consecutive-match evidence belong to roadmap step 6.
- Twitch public release, full verification of video-delay alignment and mobile support decisions remain later release work.

## 4. User stories

### US-01: Discover my current match

**As a** Broadcaster

**I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match

**So that** my viewers get the correct roster without manual match entry.

### US-02: See both match teams

**As a** Viewer

**I want** to see both teams and recognize the linked FACEIT profile during gameplay

**So that** I know who is playing in the match I am watching.

### US-03: Join while gameplay continues

**As a** Viewer

**I want** to open the stream during an already discovered current match and immediately see its roster

**So that** I can identify players even if I missed the match start.

### US-04: Control my overlay visibility

**As a** Viewer

**I want** to collapse and reopen the roster overlay independently

**So that** I can choose how much of the video is visible to me.

### US-05: Clear a finished roster

**As a** Viewer

**I want** the roster overlay to reflect match completion or cancellation

**So that** I do not mistake players from a previous match for live participants.

### US-06: Follow my channel link

**As a** Broadcaster

**I want** replacing or removing the channel link to prevent the old profile's matches from appearing in my channel

**So that** the roster always follows my saved profile selection.

### US-07: Trust my viewing context

**As a** Viewer

**I want** the overlay to present confirmed match data associated with the Twitch channel I am watching

**So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.

## 5. Acceptance criteria

### AC-01 (US-01) — happy

**Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered

**When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID

**Then** the channel's current match becomes available automatically to its viewers, without any match entry or additional broadcaster action.

### AC-02 (US-01) — domain invariant

**Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay

**When** its match roster becomes available before game start

**Then** the roster remains hidden from viewers until gameplay is confirmed. Only a confirmed current match is eligible for display.

### AC-03 (US-02) — happy

**Given** a match roster has been confirmed for the channel's current match

**When** a Viewer watches the channel with the roster overlay open

**Then** the Viewer sees two groups of five FACEIT nicknames, with the linked player's team on the left, the opposing team on the right, and the linked player's nickname visually identifiable. The team grouping remains consistent when gameplay sides change.

### AC-04 (US-03) — happy

**Given** a current match and its complete match roster are already known to the extension

**When** a Viewer joins the stream or reloads the extension during gameplay

**Then** the current roster is displayed without waiting for another match lifecycle notification or requiring a new match to start.

### AC-05 (US-04) — happy

**Given** two Viewers are watching the same channel during a current match

**When** one Viewer collapses or reopens the roster overlay

**Then** that Viewer alone sees the visibility change, while the other Viewer retains their own visibility choice and both are associated with the same current match. A newly opened viewer session starts with the roster open when a current match is available.

### AC-06 (US-05) — happy

**Given** a current match roster is visible or collapsed

**When** FACEIT confirms a terminal outcome for that match

**Then** the extension clears the match and the roster for existing and newly joining viewers. Viewers no longer see nicknames from the ended match.

### AC-07 (US-05) — domain invariant

**Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match

**When** a duplicate or late match lifecycle notification for the previous match arrives

**Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended match cannot become current again because of an older notification.

### AC-08 (US-06) — cross-context

**Given** a Broadcaster's channel link refers to a profile with a current match

**When** the Broadcaster replaces or unlinks the saved profile

**Then** viewers of that channel stop receiving the prior profile's roster, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its verified roster becomes available. Other channels linked to either profile retain their own associations.

### AC-09 (US-07) — authorization

**Given** a Viewer is authorized for one Twitch channel

**When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state

**Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.

### AC-10 (US-07) — error

**Given** a purported match lifecycle notification is malformed or its source cannot be authenticated

**When** it attempts to alter a linked profile's current match

**Then** the extension rejects the notification, records the reason for operational investigation and preserves the existing verified match state.

### AC-11 (US-07) — domain invariant

**Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID

**When** the match details are evaluated for display in the channel

**Then** no roster from that match is shown for that channel until the two teams and membership are confirmed. Viewers see no fabricated or partial player list.

### AC-12 (US-07) — error

**Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained

**When** a Viewer accesses the roster overlay

**Then** the player list is hidden if there is no eligible confirmed roster. A temporary retrieval failure is distinguishable from a confirmed absence of a match when the Viewer opens the extension's status. If a previously confirmed current roster is still eligible and only an unrelated refresh failed, the extension may preserve it while indicating temporary unavailability. A confirmed terminal outcome or link change always removes the now-ineligible roster.

### AC-13 (US-07) — cross-context

**Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels

**When** an eligible match is discovered or ends for a linked FACEIT Player ID

**Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Each channel's team presentation identifies its own linked player.

## 6. Non-functional requirements

| Aspect | Target | Measurement |
|---|---|---|
| Roster presentation latency | p95 ≤ 10 s after both gameplay and complete roster eligibility can be confirmed through FACEIT | Timestamp provider eligibility confirmation and first rendered roster during the local integration exercise. In both real test match journeys also measure actual gameplay start to first rendered roster, including match discovery delay. The acceptable end-to-end detection bound remains an open question. |
| Terminal and link-change visibility | p95 ≤ 10 s after the terminal outcome or link change has been accepted | Compare accepted transitions and roster removal in existing viewer sessions during paced lifecycle cases |
| Viewer-state read latency | p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known | Measure channel-authorized state reads in the local concurrent acceptance exercise |
| Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
| Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including two viewers of one channel | Exercise concurrent reads and independent visibility changes |
| Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, linked-player membership, correct channel, and no resurrection of ended matches |

## 6.1 Security / privacy

- **Data classification** — Internal. Match and player identities are publicly available FACEIT data. The channel association, operational event information and service credentials have restricted access.
- **Personal data touched** — Public FACEIT Player IDs and nicknames for ten participants, public match identifier and lifecycle times, plus the existing Twitch channel identifier used for routing the viewer experience. Viewer identity is unnecessary for roster presentation beyond Twitch authorization and channel scoping.
- **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
- **Abuse cases**
  - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
  - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
  - Unsafe nickname content — present names as text so player-supplied display values cannot execute actions or modify the overlay.
  - Repeated viewer reads or notification traffic — apply bounded work and abuse controls, with a concrete limit to be determined against provider and deployment capacity in design.
  - Credential exposure — restrict provider and notification authentication credentials to the service and exclude them from viewer-facing data.
- **Security review** — Required due to the new external event ingestion and channel-authorized viewer read boundaries.

## 7. Metrics / KPIs

- **Automatic roster discovery** — baseline: independent FACEIT verification exists, but zero verified integrated roster overlay match journeys; target: both pre-enrolled test profiles complete at least one regular matchmaking discovery-to-finish journey before feature acceptance, recording actual gameplay start, first rendered roster, terminal outcome, and roster clearance for each.
- **Roster completeness** — baseline: zero integrated viewer rosters verified; target: 100% of confirmed active-match acceptance journeys display the two correct five-player teams before feature acceptance.
- **Lifecycle correctness** — baseline: zero integrated viewer lifecycle scenarios verified; target: 100% of planned pre-start, terminal, duplicate-notification, link-change and invalid-roster acceptance cases pass before feature acceptance.
- **Independent viewing** — baseline: zero integrated independent-viewer roster journeys; target: two simultaneous viewers of one channel and two different channel contexts pass the planned isolation and visibility checks before feature acceptance.

## 8. Open questions

- [ ] What observable FACEIT indication confirms gameplay start, and what acceptable end-to-end bound from actual gameplay start to first rendered roster can be supported in the pre-enrolled matchmaking flow? Default now — require confirmed gameplay, measure actual start to presentation in both real test journeys, and also measure the provisional eligibility-to-presentation target. — owner: Tech Lead, due: before sdd:design.
- [ ] What transient-failure freshness limit should apply to a previously confirmed roster when FACEIT cannot confirm its current lifecycle state? Default now — preserve only an otherwise eligible confirmed roster, expose temporary unavailability, and clear on a confirmed terminal outcome or link change. — owner: Tech Lead, due: before sdd:design.
- [ ] What numeric viewer and FACEIT notification rate limits match the test deployment and provider quota? Default now — bounded work without a fixed production quota. — owner: Tech Lead, due: before sdd:tasks.

### Assumptions ledger (Easy depth)

- Size M and route standard follow roadmap step 4 and the cross-module event, match-state and viewer work.
- The initial viewer presentation opens automatically for a confirmed current match and can be collapsed independently. The linked profile's team appears on the left, with its nickname identifiable. A new viewer session begins in the default open state.
- Idle or unconfigured channels show no player list. Unavailability is available as a compact status when the extension is opened. A temporarily unavailable provider cannot cause a partial or unverified new roster to appear.
- The provisional latency and local concurrency targets in §6 are proposed acceptance targets for this development increment. Production-scale service objectives and video synchronization remain later release work.
- Existing idea-brief and verification evidence are reused. The Easy-depth ideation suite is omitted.
- Independent review amendment — measure real end-to-end gameplay-start-to-render delay in addition to eligible-data presentation latency. The end-to-end detection bound remains open.
