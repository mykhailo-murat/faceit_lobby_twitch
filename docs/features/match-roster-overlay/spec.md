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

The development sequence approved by the project owner calls for delivering the roster overlay using pre-enrolled test players. Real matchmaking verification observed creation and ready notifications before gameplay and complete 5×5 rosters from match details. Match details reported ongoing gameplay and a start time. A ready notification was observed several minutes before game start, so creation or readiness alone does not establish gameplay. It also observed a finish notification and found that player history omitted matches in progress. The evidence supports developing baseline matchmaking while coverage of other match types and missed-event recovery remains open.

The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.

This increment follows the [development sequencing decision](../../faceit-verification.md#development-sequencing-decision) and roadmap step 4. Existing channel configuration and channel-scoped authorization remain prerequisites. The architecture map places match state and FACEIT integration in dedicated modules and the roster presentation in the existing viewer surface.

## 2. Goals

- Automatically associate a confirmed current match with its linked Twitch channel using the stable FACEIT profile identity.
- Make both five-player teams available through on-demand desktop side panels and mobile team selections, leaving the video unobstructed outside the requested desktop panel and clearing both experiences when no roster is confirmed.
- Keep roster visibility aligned with match lifecycle and channel-link changes, with independent viewer interactions.

## 3. Non-goals

- Historical player statistics remain the separate roadmap step 5. The owner-approved follow-on interaction displays compact historic statistic cards for all five players directly when their team is opened on desktop or selected on mobile, without a separate player-level hover, click or tap. Its enriched desktop panel targets approximately 40% of video width, and mobile uses a vertical list with scrolling when needed. The [approved historical statistics concept](../../design-concepts/historical-team-stats.png) records that future presentation. This roster-only increment retains its nickname lists and compact approximately one-fifth desktop panel under AC-03b. Current-match per-player statistics remain a separate later increment.
- Manual match entry, FACEIT account enrollment management and public self-serve activation are outside the agreed step 4 workflow, which uses pre-enrolled test players.
- Verification of club and tournament coverage, recovery from missed notifications or startup mid-match without known match state, and comprehensive consecutive-match evidence belong to roadmap step 6.
- Twitch public release and full verification of video-delay alignment remain later release work.

## 4. User stories

### US-01: Discover my current match

**As a** Broadcaster

**I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match

**So that** my viewers get the correct roster without manual match entry.

### US-02: See both match teams

**As a** Viewer

**I want** to inspect either team by hovering its desktop icon or selecting the team in the mobile extension, and recognize the linked FACEIT profile during gameplay

**So that** I know who is playing in the match I am watching.

### US-03: Join while gameplay continues

**As a** Viewer

**I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface

**So that** I can identify players even if I missed the match start.

### US-04: Control my overlay visibility

**As a** Viewer

**I want** to reveal and dismiss a team independently using desktop hover or mobile tap interaction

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

**Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.

### AC-01b (US-01) — error

**Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete

**When** a subsequent verification can be attempted within the defined retry budget

**Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.

### AC-02 (US-01) — domain invariant

**Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay

**When** its match roster becomes available before game start

**Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.

### AC-03 (US-02) — happy

**Given** a match roster has been confirmed for the channel's current match

**When** a Viewer watches the channel on the desktop overlay without hovering over either team icon

**Then** the Viewer sees one team icon on the left edge and one on the right edge of the video. Both team panels are closed, and the remainder of the video is unobstructed by the roster.

### AC-03b (US-02) — happy

**Given** both team icons are available on the desktop overlay for the current match

**When** the Viewer hovers over either team icon

**Then** its team panel opens from the matching edge and occupies approximately one fifth of the video width. The panel identifies that team and displays its five FACEIT nicknames. The left team follows the first team in the FACEIT source order and the right team follows the second team, with the linked player's nickname highlighted wherever it occurs. These assignments remain consistent when gameplay sides change.

### AC-03c (US-02) — happy

**Given** a confirmed current match is available and a Viewer opens the Twitch mobile extension view

**When** the Viewer sees and taps one of the two team selectors

**Then** the mobile view initially offers both teams in FACEIT source order with neither player list expanded. Tapping one selector reveals its five player nicknames and highlights the linked player when present. Tapping the other selector displays its team instead. The selections use the available mobile extension area and the team assignment remains consistent when gameplay sides change.

### AC-04 (US-03) — happy

**Given** a current match and its complete match roster are already known to the extension

**When** a Viewer joins the stream or reloads the extension during gameplay

**Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.

### AC-05 (US-04) — happy

**Given** two Viewers are watching the same channel during a current match and the interacting Viewer uses the desktop overlay

**When** one Viewer hovers over either team icon, moves the pointer into the opened team panel, and then moves it outside the icon and panel

**Then** that Viewer's team panel opens from the corresponding edge, stays open while the pointer is over the icon or panel, and closes when the pointer leaves both. The other Viewer's panel state is unaffected and both viewers are associated with the same current match.

### AC-05b (US-04) — happy

**Given** a mobile Viewer has opened the extension for a current match and a second Viewer watches the same channel on either supported surface

**When** the mobile Viewer taps a team selector, taps that selector again or dismisses the team list, or switches to the other team

**Then** the selected five-player list opens, closes to the two-selector view, or switches as appropriate. The selection is local to that Viewer and the second Viewer's state is unaffected. Closing and reopening the mobile extension begins again with neither team list expanded.

### AC-06 (US-05) — happy

**Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed

**When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match

**Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.

### AC-07 (US-05) — domain invariant

**Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match

**When** a duplicate or late match lifecycle notification for the previous match arrives

**Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.

### AC-07b (US-05) — domain invariant

**Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time

**When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome

**Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.

### AC-08 (US-06) — cross-context

**Given** a Broadcaster's channel link refers to a profile with a current match

**When** the Broadcaster replaces or unlinks the saved profile

**Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.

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

**Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.

### AC-12 (US-07) — error

**Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained

**When** a Viewer accesses the roster overlay

**Then** the desktop team icons and panels are hidden if there is no eligible confirmed roster, leaving the video unobstructed. The desktop compact failure status is revealed when the Viewer highlights the extension in the Twitch player menu and disappears when the native highlight ends. In the opened mobile extension, team selectors and player lists are unavailable if there is no eligible roster, and the normal no-match state is distinguishable from temporary retrieval failure. Closing the mobile extension leaves the stream unobstructed. A confirmed terminal outcome or link change always removes the now-ineligible roster.

### AC-12b (US-07) — error

**Given** a current roster has already been confirmed and its channel association is still valid

**When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable

**Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.

### AC-13 (US-07) — cross-context

**Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels

**When** an eligible match is discovered or ends for a linked FACEIT Player ID

**Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.

## 6. Non-functional requirements

| Aspect | Target | Measurement |
|---|---|---|
| Roster availability latency | p95 ≤ 10 s after both gameplay and complete roster eligibility can be confirmed through FACEIT | Timestamp provider eligibility confirmation and both desktop team icons or both team selectors in an already opened mobile view during the local integration exercise. In both real test match journeys also measure actual gameplay start to icon availability, including match discovery delay. The acceptable end-to-end detection bound remains an open question. |
| Team panel interaction latency | p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed | Measure hover, tap, pointer-exit and dismissal latency in the local viewer interaction exercise with known eligible roster state. |
| Terminal and link-change visibility | p95 ≤ 10 s after the terminal outcome or link change has been accepted | Compare accepted transitions with removal of desktop icons and mobile selectors and closure of open lists in existing viewer sessions during paced lifecycle cases |
| Viewer-state read latency | p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known | Measure channel-authorized state reads in the local concurrent acceptance exercise |
| Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
| Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
| Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
| Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |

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

- **Automatic roster discovery** — baseline: independent FACEIT verification exists, but zero verified integrated roster overlay match journeys; target: both pre-enrolled test profiles complete at least one regular matchmaking discovery-to-finish journey before feature acceptance, recording actual gameplay start, both team icons becoming available, successful revelation of each desktop team panel and mobile team selection, terminal outcome, and roster clearance for each.
- **Roster completeness** — baseline: zero integrated viewer rosters verified; target: 100% of confirmed active-match acceptance journeys reveal the two correct five-player teams through corresponding desktop icons or mobile selectors, preserving FACEIT team order and the linked-player highlight, before feature acceptance.
- **Lifecycle correctness** — baseline: zero integrated viewer lifecycle scenarios verified; target: 100% of planned pre-start, retry, terminal, duplicate-notification, superseding-match, temporary-failure, link-change and invalid-roster acceptance cases pass before feature acceptance.
- **Independent viewing** — baseline: zero integrated independent-viewer roster journeys; target: two simultaneous viewers of one channel and two different channel contexts pass the planned isolation and desktop hover/exit and mobile tap/dismissal checks before feature acceptance.

## 8. Open questions

- [ ] What acceptable end-to-end bound from actual gameplay start to both team icons becoming available can be supported in the pre-enrolled matchmaking flow? Default now — require FACEIT to confirm ongoing gameplay through match details, measure actual start to icon availability in both real test journeys, and also measure the provisional eligibility-to-availability target. The owner agreed to choose the end-to-end bound after measurement. — owner: Tech Lead, due: before feature acceptance.
- [x] Desktop temporary-unavailability status — resolved in UX flows. The documented Twitch player extension-menu highlight signal supports video overlays, so the status appears while the native extension highlight is active and closes when it ends. The opened mobile extension displays failure status in its own chat-area view. Confirm both in hosted testing. — owner: Project owner, resolved during sdd:ux-flows. [Twitch Extensions Reference](https://dev.twitch.tv/docs/extensions/reference/#onhighlightchanged).
- [x] Local and hosted-test verification cadence and admission limits — resolved by [ADR 0005](adr/0005-schedule-bounded-match-verification-in-ebs.md) and [ADR 0007](adr/0007-limit-viewer-and-webhook-traffic-separately.md) during `sdd:design`. The owner approved the bounded observation/retry policy, one concurrent match request with 30 starts/minute, 300 roster reads/minute/channel and 120 webhook admissions/minute/source. Aggregate FACEIT quota and public-release capacity remain an open risk in [SAD §11](sad.md#11-risks-and-technical-debt). — owner: Tech Lead, resolved during sdd:design.

- [x] Follow-on historical statistics presentation — owner approved the team-level interaction and dense five-player cards in the [visual concept](../../design-concepts/historical-team-stats.png). Opening a team reveals every player's available statistics directly. Use an approximately 40%-wide enriched desktop panel and a vertical mobile list. The current roster-only scope and AC-03b compact panel remain applicable until roadmap step 5 is delivered. — owner: Project owner, resolved during sdd:clarify.
- [ ] Which candidate historical metrics, source and completed-match window can be supported in roadmap step 5? Default now: use the approved visual field set as a design target (ELO, level/rank badge, recent W/L, win rate, Rating, Swing, K/D, average kills, K/D/A, RWS and ADR). Treat visual values as illustrative. Verify availability and meaning, including whether derived calculations are feasible, and obtain approval of a precise lookback and final field set before they become acceptance criteria. — owner: Tech Lead, due: before specifying roadmap step 5.
- [ ] How should historical card loading, unavailable values, freshness and provider-work limits behave when the five players' statistics cannot all be obtained promptly? Default now: preserve the eligible team roster and explicitly indicate unavailable/loading statistics without fabricating numbers or requiring further player-level interaction. Define the measurable latency, freshness and bounded request policy for the historical statistics increment. — owner: Tech Lead, due: before finalizing the specification for roadmap step 5.

### Assumptions ledger (Easy depth)

- Size M and route standard follow roadmap step 4 and the cross-module event, match-state and viewer work.
- Owner-confirmed desktop viewer presentation — show one icon at each video edge during a confirmed current match. Reveal the corresponding team panel from that edge on hover, at approximately one fifth of video width. Keep it open while the pointer is within the icon or panel and close it when the pointer leaves both. Preserve FACEIT team order and highlight the linked player. New viewer sessions begin with both panels closed.
- Owner-confirmed mobile viewer presentation — the Twitch-hosted mobile extension is in scope as a chat-area view. Offer two team selectors with both lists closed by default, tap to reveal one team, tap again or dismiss to close, and tap the other selector to switch. The desktop hover behavior and one-fifth video-width panels apply to the desktop overlay. [Twitch mobile view](https://dev.twitch.tv/docs/extensions/building#mobile-support).
- Owner-confirmed idle and failure presentation — hide team icons and panels when there is no eligible confirmed roster. Expose temporary unavailability as a compact status while the desktop Twitch extension-menu highlight is active, and within the opened mobile extension. A temporarily unavailable provider cannot cause a partial or unverified new roster to appear. An otherwise eligible previously confirmed roster remains available for at most 60 seconds after the first failed verification in a continuous interruption.
- The provisional latency and local concurrency targets in §6, including the new 500 ms hover and pointer-exit target, are proposed acceptance targets for this development increment. Production-scale service objectives and video synchronization remain later release work.
- Existing idea-brief and verification evidence are reused. The owner requested no additional reference channels. The Easy-depth ideation suite is omitted.
- Independent review amendment — measure real end-to-end gameplay-start-to-icon-availability delay in addition to eligible-data availability latency. The end-to-end detection bound remains open.

### Clarification ledger (Easy depth)

- Resolved (under-specified-AC, AC-01b) — owner approved retrying unsuccessful or incomplete verification of an already discovered match within a bounded retry budget; never expose an unconfirmed roster. Preparations are an ordinary pre-game state. Observation and retry parameters remain in §8.
- Resolved (under-specified-AC, AC-06) — owner approved clearing on a valid authenticated terminal notification for the identified match, even if retrieving details fails. The observed finish notification supports this choice.
- Resolved (under-specified-AC, AC-11) — owner approved invalidating the old roster for the affected channel when a newer successfully retrieved roster is contradictory or structurally invalid. An unsuccessful retrieval is a separate temporary-failure case.
- Resolved (under-specified-AC, AC-01b/02) — owner confirmed ongoing gameplay and complete roster are both prerequisites; automatic re-verification follows a received match notification. Deferred the measured actual-gameplay-start latency bound to §8 before feature acceptance.
- Resolved (under-specified-AC, AC-07b) — owner selected the newer confirmed match on overlapping discoveries; reliable gameplay start time determines precedence and late older notifications/results cannot restore it.
- Resolved (under-specified-AC, AC-12b; §6; §8) — owner selected a maximum 60-second uninterrupted temporary-failure interval after the first failed verification; later failures do not extend it. Clear earlier when eligibility is disproven.
- Resolved during UX flows (under-specified-AC, AC-12; §8) — the desktop Twitch extension-menu highlight reveals temporary-unavailability status, while the mobile extension presents it when opened. Hosted interaction verification remains part of feature acceptance.
- Deferred (unmeasured-NFR, §6.1; §8) — concrete request limits, pre-game observation window and bounded retry parameters depend on provider quotas and the test deployment; retain the Tech Lead as owner and the due stage before tasks.

- Resolved (scope-creep, §3 and roadmap step 5) — user-approved design changes the future statistics reveal from per-player hover/tap to all five compact cards in an opened team panel. Current step 4 remains roster-only with its compact panel. Approved concept preserved with source reference.
- Resolved (under-specified-AC, AC-11) — a missing or empty nickname in trustworthy newer roster evidence immediately invalidates affected eligibility, consistent with SAD §6 and the data model's canonical roster invariant.
- Resolved (under-specified-AC, AC-02/12b) — trustworthy affirmative preparation reported for a previously visible match invalidates ongoing eligibility immediately; inconclusive/provider retrieval failure retains its separately bounded behavior.
- Resolved (under-specified-AC, AC-07b) — high-water precedence persists after the selected match becomes ineligible or terminal. Distinct equal, earlier or indeterminate starts cannot replace it, while the same still-latest nonterminal match may recover, consistent with ADR 0004 and the data model.
- Deferred (undefined historical field definitions and scope-dependent NFR, §8 and roadmap step 5) — verify actual supported historical source, calculation, lookback, unavailable-stat behavior, timing and provider limits before specifying the follow-on increment. The approved visual layout does not establish the availability or semantics of its illustrative metrics.
