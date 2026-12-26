---
status: Draft
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-26"
feature_size: "S"
target_surfaces: [backend-service, web-frontend]
---

# Software Architecture Document — historical-team-stats

## 1. Introduction and goals

Viewers compare five players on Twitch in one interaction. The [specification](spec.md), [UX flows](ux-flows.md) and [design system](../../design-system.md) define the product boundary. Live figures, extra player hover details, enrollment and match recovery are outside this increment.

1. Preserve immediate interaction with a published lineup even when FACEIT is slow.
2. Preserve verified statistics and all names through incomplete history.
3. Bind every result to the authorized channel, last confirmed match and correct player.

| Role | Interest | Sign-off owner |
|---|---|---|
| Viewer | Independent comparison | No |
| Broadcaster | Correct current team | No |
| Tech Lead | Architecture and source evidence | Yes |

**Decision override.** The product owner replaced the earlier live roster and progressive card rules. The enriched viewer holds a fixed lineup through completion or cancellation and publishes both teams together. The previous roster-only contract retains its original behavior.

## 2. Constraints

- **Technical.** Python 3.14, FastAPI, synchronous SQLAlchemy 2 and SQLite with Alembic in the existing extension backend service (EBS). React 19, TypeScript, Vite and CSS Modules serve both Twitch hosts. See [backend declarations](../../../backend/pyproject.toml) and [extension declarations](../../../extension/package.json).
- **Organisational.** S / quick. No release deadline specified. The product owner confirmed the surfaces, read boundary, persistence and minimum metric set.
- **Conventions.** Reuse the [roster architecture](../match-roster-overlay/sad.md), shared authorization and bounded provider transport. Use stable FACEIT player IDs and the stored gameplay start.
- **External.** [FACEIT history](https://docs.faceit.com/docs/data-api/data/) has bounded pagination and default time filters. Set explicit windows. Preserve Twitch authorization and public-data scope. The [verification record](../../faceit-verification.md) confirms completed match data and the absence of live stats in observed games.

## 3. Context and scope

The broadcaster's existing link determines the last confirmed snapshot. Viewers choose a team privately. The EBS obtains public historical data from FACEIT. The [architecture map](../../architecture-map.md) predates the roster implementation. Current [roster reads](../../../backend/app/matches/read_repository.py) and [viewer state](../../../extension/src/viewer/useRosterController.ts) establish the integration points.

| Actor or system | Type | Interaction |
|---|---|---|
| Broadcaster | Person | Links a profile through existing configuration |
| Viewer | Person | Selects a team and reads cards |
| Twitch | External system | Hosts views and supplies channel authorization |
| FACEIT | External system | Provides match lifecycle, profiles and history |

**C4 Context (L1)**

```mermaid
C4Context
    title Historical team statistics - System context
    Person(viewer, "Viewer", "Compares team members")
    Person(owner, "Broadcaster", "Links a FACEIT profile")
    System(app, "FACEIT Lobby Twitch", "Shows authorized rosters and historical statistics")
    System_Ext(twitch, "Twitch", "Hosts views and authorizes channels")
    System_Ext(faceit, "FACEIT", "Provides match and player data")
    Rel(viewer, app, "Selects a team")
    Rel(owner, app, "Configures the channel link")
    Rel(twitch, app, "Provides signed channel context")
    Rel(faceit, app, "Delivers match notifications")
    Rel(app, faceit, "Reads public history", "HTTPS")
```

## 4. Solution strategy

1. **Surfaces.** Extend the existing backend-service and web-frontend. Keep desktop hover and mobile team selection in their respective hosts. Share card rendering and data state. See [0001](adr/0001-extend-existing-twitch-surfaces.md).
2. **Read boundary.** Keep the roster contract intact. An authorized channel projection reports preparation or publication. A separate selected-team read returns the published cards. Never wait for FACEIT in a viewer request. See [0002](adr/0002-separate-team-statistics-reads.md).
3. **Acquisition.** Prepare both teams once per confirmed match in the existing EBS. Store work and snapshots in SQLite. Prioritize match verification over enrichment. See [0003](adr/0003-persist-match-scoped-statistics.md).
4. **Metric policy.** Require Wins, K/D/A, K/D, K/R and ADR in complete reference histories. Rating and Swing require verified source values. Preserve unavailable fields as —. See [0004](adr/0004-require-five-verified-metrics.md).

5. **Publication.** Prepare candidate data early. Freeze the first confirmed lineup and publish both teams together. Retain the snapshot until the next confirmed match or link change. See [0008](adr/0008-publish-a-frozen-match-snapshot.md).

## 5. Building block view

| Block | Responsibility | Allowed dependencies |
|---|---|---|
| Viewer | Existing roster controller plus selection-scoped team statistics state. Render shared cards inside TeamRosterList. | EBS |
| EBS | Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries. | Store, FACEIT |
| Store | Existing SQLite plus match-scoped jobs and snapshots. | None |

Within the EBS, the match module owns eligibility. A new statistics module consumes the authorized roster projection and a typed history port. Extend the FACEIT integration for provider-specific pagination and normalization. Keep the new read separate from the strict existing roster response. The viewer never supplies arbitrary player IDs. The EBS resolves frozen membership and returns only the requested team.

**C4 Container (L2)**

```mermaid
C4Container
    title Historical team statistics - Containers
    Person(viewer, "Viewer", "Compares players")
    Person(owner, "Broadcaster", "Links a profile")
    System_Ext(twitch, "Twitch", "Hosts and authorizes views")
    System_Ext(faceit, "FACEIT", "Supplies match and player data")
    Container_Boundary(app, "FACEIT Lobby Twitch") {
        Container(web, "Viewer", "React and TypeScript", "Hosts viewer and configuration entries")
        Container(ebs, "EBS", "FastAPI", "Authorizes reads and prepares statistics")
        ContainerDb(store, "Store", "SQLite", "Stores roster state and statistics work")
    }
    Rel(viewer, web, "Selects a team")
    Rel(owner, web, "Configures the link")
    Rel(twitch, web, "Provides channel context")
    Rel(web, ebs, "Reads publication state and team statistics", "HTTPS")
    Rel(ebs, store, "Reads and writes snapshots", "SQLAlchemy")
    Rel(ebs, faceit, "Reads history", "HTTPS")
    Rel(faceit, ebs, "Notifies match changes", "HTTPS")
```

## 6. Runtime view

**Critical flow 1 — open a published team**

```mermaid
sequenceDiagram
    actor Viewer
    participant Web as Viewer frontend
    participant EBS
    participant Store
    Viewer->>Web: Select a team
    Web->>Web: Show five names and reserve card positions
    Web->>EBS: Request current team statistics
    EBS->>Store: Resolve current link and read the published team
    Store-->>EBS: Frozen members and final values
    EBS-->>Web: Matching team and verified fields
    alt Selection and roster still match
        Web-->>Viewer: Display verified values and unavailable markers
    else Context changed
        Web->>Web: Discard obsolete result
    end
```

The enriched viewer polls the channel publication state using the existing roster cadence. It uses the legacy roster controller's authorization and scheduling conventions, but does not let the live roster response clear a published snapshot on match end. Cache selected-team results by authorized channel, link, snapshot and team. Allow one outstanding read per selection. Reject responses for a different selection or authorization generation. A transient statistics read failure may preserve already verified cards only while access and snapshot remain valid. Any access denial clears the panel and pending results immediately.

**Critical flow 2 — prepare the snapshot**

```mermaid
sequenceDiagram
    participant EBS
    participant Store
    participant FACEIT
    EBS->>Store: Stage candidate history when a roster is known
    EBS->>Store: Claim work after admitting due verification
    EBS->>FACEIT: Request bounded history pages and required statistics
    FACEIT-->>EBS: Return records or availability outcome
    alt Claim and snapshot still valid
        EBS->>Store: Persist verified fields and settle work
    else Work is obsolete
        EBS->>Store: Discard stale completion
    end
```

On first complete gameplay confirmation, atomically bind the frozen lineup, gameplay start and map version. Retire the previous publication and expose loading. Revalidate staged records against the confirmed identities and cutoffs. Never publish a candidate before confirmation. Settle bounded failures as unavailable. Publish both teams in one transaction when all ten outcomes are final. Deduplicate by match and player. Use the stored gameplay start for both windows. A confirmed short history can be summarized. Interrupted pagination cannot establish a short history or an unplayed map. Keep verified fields, distinguish pending work from terminal unavailability and never substitute older matches for missing values. Departures, returns, substitutions, cancellation and completion leave the frozen snapshot unchanged. New arrivals can read it. New confirmation or a changed link invalidates the old snapshot and outstanding work.

### US-01 — Compare recent player performance

```mermaid
sequenceDiagram
    autonumber
    actor U as <user>
    participant V as <ui>
    participant S as <service>
    participant D as <data-store>
    Note over U,V: Precondition - desktop overlay shows two published teams in SCR-01
    U->>V: Hover over a team icon
    V->>V: Open five cards in roster order in SCR-02 or SCR-03
    V->>S: Request the selected team for the published snapshot
    S->>D: Read authorized frozen membership and final player outcomes
    D-->>S: Return the selected team and verified values
    alt Complete history
        S-->>V: Return summaries for up to 30 distinct completed CS2 matches
    else Confirmed short history
        S-->>V: Return summaries for all available completed CS2 matches
    else Interrupted collection or missing fields
        S-->>V: Return independently verified values and unavailable markers
    end
    V->>V: Show equal-weight metrics and contributing counts
    V->>V: Show the five latest results from oldest to newest
    alt Verified lifetime counts for both games
        V->>V: Show combined Matches
    else Verified CS2 count only
        V->>V: Label Matches as CS2 only
    else No verified count
        V->>V: Show an unavailable marker
    end
    V->>V: Show all pool maps for the inclusive 30 days ending at match start
    alt Confirmed unplayed map
        V->>V: Display zero matches and unavailable Rating
    else Unverified map count
        V->>V: Display unavailable markers
    else Played map
        V->>V: Show count and average available Rating
    end
    V-->>U: Display five cards without further interaction
    Note over U,V: Postcondition - the same fixed match start governs both windows
```

### US-02 — Identify the linked player

```mermaid
sequenceDiagram
    autonumber
    actor U as <user>
    participant V as <ui>
    participant S as <service>
    participant D as <data-store>
    Note over U,V: Precondition - a team is selected in SCR-02, SCR-03 or SCR-05
    U->>V: Inspect the team
    V->>S: Request the selected snapshot and team
    S->>D: Resolve the current channel link and frozen player identities
    D-->>S: Return the linked identity and authorized team
    alt Linked player belongs to this team
        S-->>V: Identify the linked member by stable player identity
        V-->>U: Highlight exactly that card with a text label
    else Other team or matching nickname alone
        S-->>V: Return the team without a linked member
        V-->>U: Show all five cards without a highlight
    end
    Note over U,V: Postcondition - nickname changes cannot move the highlight
```

### US-03 — Inspect teams on mobile

```mermaid
sequenceDiagram
    autonumber
    actor U as <user>
    participant V as <ui>
    participant S as <service>
    participant D as <data-store>
    Note over U,V: Precondition - SCR-04 offers both teams together
    U->>V: Tap a team
    V->>S: Request the selected team
    S->>D: Read the authorized snapshot and team
    D-->>S: Return five ordered cards
    S-->>V: Deliver the selected team
    V-->>U: Show the scrollable list in SCR-05
    U->>V: Scroll to the fifth card
    alt Switch teams
        U->>V: Tap the other team
        V->>V: Invalidate the prior selection
        V->>S: Request the newly selected team
        S->>D: Read the other team from the same snapshot
        D-->>S: Return the other five cards
        S-->>V: Deliver the new selection
        V-->>U: Show only the selected team
    else Dismiss the list
        U->>V: Close the selection
        V-->>U: Return to SCR-04
    end
    alt Late response for an obsolete selection
        S-->>V: Deliver obsolete results
        V->>V: Discard the response
    else Selection remains valid
        V->>V: Preserve the current view
    end
    Note over U,V: Postcondition - the latest viewer choice controls the list
```

### US-04 — Control my own panel

```mermaid
sequenceDiagram
    autonumber
    actor U as <user>
    participant V as <ui>
    participant S as <service>
    participant D as <data-store>
    Note over U,V: Precondition - viewers have independent local selections
    U->>V: Open a team on desktop or mobile
    V->>S: Check channel access and request the team
    S->>D: Resolve the authorized link and publication
    D-->>S: Return the matching context
    alt Authorized selection
        S-->>V: Return the requested team
        V-->>U: Display the local panel
        alt Pointer moves from icon into panel
            V->>V: Keep the desktop panel open
        else Pointer leaves both or mobile viewer dismisses
            V->>V: Close only this viewer's panel
        end
    else Temporary statistics failure with verified access
        S-->>V: Report temporary unavailability
        V->>V: Preserve only verified cards for the same snapshot
    else Denied access or changed channel
        V->>V: Clear the panel and selection immediately in SCR-08
        V->>V: Reject late responses from the prior context
    end
    Note over U,V: Postcondition - no change to other viewers, the link or the shared lineup
```

### US-05 — Follow the last confirmed match

```mermaid
sequenceDiagram
    autonumber
    actor U as <user>
    participant V as <ui>
    participant S as <service>
    participant D as <data-store>
    participant X as <external-system>
    Note over X,S: Precondition - a linked profile has a candidate or confirmed match
    X->>S: Deliver a lifecycle event
    S->>S: Check the event idempotency key before processing
    alt Duplicate event
        S->>S: Ignore repeated delivery
    else Candidate roster known
        S->>D: Stage history work without replacing the published match
        Note over S,D: persists candidate work by match and player
    else First complete gameplay confirmation
        S->>D: Freeze the lineup, start time and map version and retire the prior publication
        Note over S,D: persists the confirmed generation and missing player work
        U->>V: Open or continue watching the channel
        V->>S: Read publication state
        S->>D: Check the current link and generation
        D-->>S: Return preparation state
        S-->>V: Report loading while collection is incomplete
        V-->>U: Clear the previous panel and show loading in SCR-01 or SCR-04
    else Substitution, return, completion or cancellation after confirmation
        S->>S: Preserve the frozen lineup and its statistics
    end
    Note over S,D: Trigger - due background work for a candidate or confirmed match
    S->>S: Check the work idempotency key and claim generation
    S->>D: Claim missing work after due match verification
    Note over S,D: persists the claim and attempt state
    S->>X: Retrieve bounded history and match statistics
    X-->>S: Return records or a failure
    Note over S,X: Retry temporary failures with backoff up to the configured ceiling
    alt Obsolete claim or superseded link
        S->>S: Discard late data
    else Retry budget exhausted
        S->>D: Settle the failed work and keep verified fields
        Note over S,D: persists dead-letter state and unavailable fields
    else Verified records
        S->>D: Store verified data and reconcile it against the confirmed cutoff
        Note over S,D: persists player outcomes and contributing counts
    else Retry still available
        S->>D: Schedule the next attempt
        Note over S,D: persists retry time and remaining work
    end
    alt Confirmed generation with all ten outcomes final
        S->>D: Publish both teams in one transaction
        Note over S,D: persists the immutable snapshot and publication pointer
    else Unconfirmed candidate or incomplete generation
        S->>S: Withhold the unfinished snapshot
    end
    U->>V: Watch the channel or join after the match
    V->>S: Refresh the authorized publication state
    S->>D: Read the last confirmed generation for the current link
    D-->>S: Return the current state
    alt Published snapshot
        S-->>V: Offer both teams together
        V-->>U: Allow a fresh team selection
    else Collection still pending
        S-->>V: Report preparation
        V-->>U: Show loading without team cards
    else Link changed or access lost
        V->>V: Clear previous data and reject pending responses
    end
    Note over U,V: Postcondition - only a new confirmation or context change replaces the snapshot
```

### Runtime coverage

| Story | Criterion | Sequence and branch |
|---|---|---|
| US-01 | AC-01 | US-01 desktop hover and five ordered cards, US-05 publication gate |
| US-01 | AC-02 | US-01 distinct completed matches, US-05 fixed generation |
| US-01 | AC-07 | US-01 confirmed short history versus interrupted collection |
| US-01 | AC-08 | US-01 unavailable fields and unknown map count, US-05 exhausted retries |
| US-01 | AC-11 | US-01 inclusive map window, played and unplayed maps |
| US-02 | AC-03 | US-02 stable identity match or no highlight |
| US-03 | AC-04 | US-03 select, scroll, switch and dismiss |
| US-04 | AC-05 | US-04 independent selection and dismissal |
| US-04 | AC-09 | US-03 obsolete mobile selection, US-04 pointer entry and exit |
| US-05 | AC-10 | US-04 authorization loss and US-05 link change and late response rejection |
| US-05 | AC-06 | US-05 candidate preparation, new confirmation, retained publication and access changes |
| US-05 | AC-06b | US-05 frozen lineup, idempotency and atomic publication |

**Handoff notes.** Use the existing persistent work store for exhausted attempts. The dead-letter state is a terminal work outcome, not a new transport. Define indexes for generation, match and player identity, due work and current publication in the data-model stage. Set the retry ceiling and backoff policy there. The five detailed sequences refine the two existing overview flows.

## 7. Deployment view

Deploy with the existing EBS and static Twitch viewer package. Apply additive Alembic migrations before enabling the statistics read. The existing EBS lifespan starts and stops bounded work. A restart recovers unfinished claims and reuses completed snapshots. Keep the previous viewer compatible through the unchanged roster response. Roll back the viewer first and disable enrichment without removing active roster state.

## 8. Crosscutting concepts

| Concept | Convention | Source |
|---|---|---|
| Authorization | Verify signed Twitch channel and viewer role. Resolve frozen membership and current link server-side in the same read as the statistics. Deny stale or foreign contexts. | [Shared authorization](../../../backend/app/shared/authorization.py) |
| Identity | Key work by match, gameplay start and player ID. Use a claim generation to reject obsolete work. Preserve the first confirmed lineup. | [Roster projection](../../../backend/app/matches/read_repository.py) |
| Provider budget | Share the existing provider admission limit and cooldown. Give verification priority. Bound every request and claim. Keep provider calls outside database transactions. | [Scheduler](../../../backend/app/matches/scheduler.py) |
| Pagination | Traverse explicit time ranges until both windows are covered or history is exhausted. Split ranges when necessary. Deduplicate match IDs and use completion time. A pagination ceiling or unproven coverage produces unknowns. | [FACEIT data](https://docs.faceit.com/docs/data-api/data/) |
| Map pool | Freeze the verified matchmaking list and aliases at match start. Count completed CS2 matches over the inclusive preceding 30 days. Include all pool maps. | [0005](adr/0005-freeze-the-verified-map-pool.md) |
| Aggregation | Use the latest 30 distinct completed CS2 matches or confirmed shorter history. Give each match equal weight. Show contributing counts. | [0006](adr/0006-weight-each-match-equally.md) |
| Lifetime counts | Use verified CS2 and CS:GO totals. When only CS2 is verified, label it Matches (CS2). Otherwise show —. | [0007](adr/0007-label-cs2-only-counts.md) |
| Privacy | Expose only public fields. Never log credentials, raw profile payloads or viewer identifiers. Retire obsolete work and snapshots when no authorized link can reference the last confirmed match. | [Spec §6.1](spec.md#61-security--privacy) |
| Observability | Measure pending work age, provider starts, throttling, stale completions, field coverage and roster latency. | [Spec §6](spec.md#6-non-functional-requirements) |

**Calculation policy.** Wins is the percentage of known outcomes won. Average kills, deaths and assists separately for K/D/A. Average the individual match ratios for K/D and K/R and individual match ADR. Use verified per-match values or compute from kills, deaths, rounds and damage. Exclude undefined ratios with zero denominators. Average available official Rating and Swing values independently. Never infer them from Elo or kills. Keep full precision until presentation. Use the example's decimal comma, integer K/D/A, two decimal places for ratios, Rating and signed Swing, one for ADR and whole percentages for Wins. Use the same Rating rule for each map. Mark empty samples with —.

**Evidence.** Four local completed-match captures contained 40 player records. All 40 results agreed with team winners. K/D, K/R and ADR agreed with kills per death, kills per round and damage per round within source precision. The captures included Ancient, Dust II and Mirage. They did not establish a full pool, lifetime totals, Rating or Swing. Use sanitized fixtures for reference tests. See [match evidence](../../faceit-verification.md).

## 9. Architecture decisions

| ID | Decision | Status | Section |
|---|---|---|---|
| 0001 | [Extend existing Twitch surfaces](adr/0001-extend-existing-twitch-surfaces.md) | Accepted | §4 |
| 0002 | [Separate team statistics reads](adr/0002-separate-team-statistics-reads.md) | Accepted | §4 |
| 0003 | [Persist match-scoped statistics](adr/0003-persist-match-scoped-statistics.md) | Accepted | §4 |
| 0004 | [Require five verified metrics](adr/0004-require-five-verified-metrics.md) | Accepted | §4 |
| 0005 | [Freeze the verified map pool](adr/0005-freeze-the-verified-map-pool.md) | Accepted | §8 |
| 0006 | [Weight each match equally](adr/0006-weight-each-match-equally.md) | Accepted | §8 |
| 0007 | [Label CS2-only counts](adr/0007-label-cs2-only-counts.md) | Accepted | §8 |
| 0008 | [Publish a frozen match snapshot](adr/0008-publish-a-frozen-match-snapshot.md) | Accepted | §4 |

## 10. Quality requirements

| Requirement | Target | Measurement |
|---|---|---|
| Panel response | p95 ≤ 500 ms | Time from hover or tap to visible five-card roster and from dismissal to closure with a published snapshot across 10 concurrent viewer sessions |
| Desktop width | 38–42% of video width | Compare panel and video widths in desktop acceptance screenshots |
| Match changes | p95 ≤ 10 s | Measure from confirmation of a new match to disappearance of old cards in open sessions. Clear on link or access change immediately. |

Verify zero cross-channel disclosures on access changes and delayed responses. Exercise both hosts with complete, short, interrupted and empty histories. Before acceptance, require 100% of complete-history journeys to show five cards in one interaction, 100% agreement with reference values and 100% roster continuity on missing history. Include fixtures for unequal match durations, duplicate records, missing outcomes, zero denominators, frozen lineups, post-match arrivals, cancellation, new confirmation, a 30-day boundary and more than 30 games inside it.

## 11. Risks and technical debt

| Risk | Severity | Mitigation | Owner |
|---|---|---|---|
| Provider capacity delays enrichment | High | Verify priority and recovery under concurrent viewers and throttling. Keep roster reads independent. | Backend |
| Incomplete map or lifetime evidence | High | Validate the current pool, aliases and per-game totals before implementation. Keep unverified counts unavailable. | Tech Lead |
| Optional Rating and Swing absent | Medium | Verify source semantics before enabling. Keep fields visible with —. | Tech Lead |
| Reused or stale work | High | Check current claim, snapshot and authorization on completion and delivery. | Backend and frontend |

**Accepted debt.** The current single EBS deployment shares SQLite and provider admission. Revisit coordination before multiple replicas. Detailed data retention, retry ceilings and request contracts belong to the data-model and API stages.

## 12. Glossary

Use the [project glossary](../../../CONTEXT.md) for Viewer, Broadcaster, channel link and FACEIT player identity, and the [feature glossary](CONTEXT.md) for match windows, metric names and contributing counts. EBS means extension backend service. A snapshot is the frozen ten-player lineup with one final outcome per card, published as a unit.
