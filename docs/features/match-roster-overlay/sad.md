---
status: Draft
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
target_surfaces: [backend-service, web-frontend]
---

# Software Architecture Document — match-roster-overlay


## 1. Introduction and goals

**Intent.** Extend the existing FACEIT Lobby for Twitch application so that a Broadcaster's linked FACEIT profile automatically determines the correct current CS2 match. Viewers can inspect either complete team from the Twitch desktop overlay or mobile extension view throughout confirmed gameplay, with independent interaction state and no manual match entry. Delivered lifecycle notifications and validated match details drive selection and removal. The feature uses pre-enrolled test players for this development increment.

**Top-3 quality goals.**

1. Match correctness, channel isolation and lifecycle integrity — expose only eligible complete rosters and never restore an ended or superseded match.
2. Timely roster availability and independent viewer interaction on desktop and mobile — update from confirmed match transitions while preserving the Twitch viewing experience.
3. Predictable behavior during external dependency or delivery failures — bound verification, retry known candidates and enforce the owner-approved 60-second temporary-failure window.

**Stakeholders.**

| Role | Interest | Sign-off owner? |
|---|---|---|
| Broadcaster | Correct automatic association with the saved FACEIT profile and no manual match configuration. | Product acceptance |
| Viewer | Accurate roster, independent controls and unobtrusive desktop/mobile inspection. | Product acceptance |
| Tech Lead | Architectural integrity, provider interaction, testability and deployment. | Technical approval |
| Security Lead | Authenticated event ingestion, protected channel reads and credential isolation. | Security review |

Inputs — [specification](spec.md), [UX flows](ux-flows.md), [feature glossary](CONTEXT.md), [project glossary](../../../CONTEXT.md) and [verified FACEIT evidence](../../faceit-verification.md). The owner selected responsive-both and mobile team selection in UX flows.

## 2. Constraints

**Technical.**

- Python 3.14, FastAPI 0.168.1, SQLAlchemy 2.1.10, Alembic 1.20.1, HTTPX 0.29.0, PyJWT 2.15.1 and Uvicorn 0.57.0 are the current backend lockfile versions (`backend/uv.lock`). Node 24, React 19.3.1, TypeScript 5.9.3 and Vite 8.4.4 are the existing frontend lockfile generation (`extension/package.json` and package lock).
- Existing project ADRs establish the modular monorepo, FastAPI/React and SQLite. Reuse the EBS application factory, SQLAlchemy session factory and Alembic migrations. SQLite is the writable durable store for the MVP. The previous channel feature assumes one EBS process/worker and a persistent database file.
- The existing configuration contract, owner-only permissions, profile verification proof and channel-link persistence remain compatible. The match feature uses the currently saved link rather than requiring reconfiguration.
- FACEIT user-scoped test subscriptions have a static list of pre-enrolled players. Local evidence shows creation without teams, ready before gameplay, ongoing details with complete rosters and authenticated finish delivery. The history lookup did not discover live matches. Use match details for a discovered match ID.
- Twitch hosts a browser-delivered desktop overlay and mobile extension view, each authorized by Extension Helper. The app retains the React/CSS Modules/shared-token conventions. Mobile hosting and menu-highlight/status behavior require hosted verification.

**Organisational.**

- Size M and standard delivery route. Development is limited to baseline CS2 5×5 matchmaking with pre-enrolled test players, with desktop and Twitch mobile viewing in this increment.
- Product deadline and staffing allocation are unspecified; see §11. Wider match-mode coverage, automatic enrollment, player statistics, video-delay alignment and public release remain roadmap work.

**Conventions.**

- [CLAUDE.md](../../../CLAUDE.md) and [project ADRs](../../adr/) govern module layout, opaque platform IDs, FastAPI `detail` error responses, application-owned transactions and migration tests, CSS Modules and shared tokens.
- [Channel-link architecture](../channel-faceit-link/sad.md) is the precedent for verified channel context, server-only credentials, HTTP provider deadlines, single-process configuration quotas and thread-offloaded synchronous SQLAlchemy work. Reuse compatible mechanisms and preserve the existing owner-only contract.
- Tests follow pytest/Ruff/backend build and Vitest/ESLint/frontend build. Local verification uses isolated databases, synthetic signed Twitch claims and injected provider behavior.

**Regulatory / external.**

- Public FACEIT player and match data, protected channel associations, restricted credentials and operational event records follow spec §6.1. No viewer identity-link request or player ownership proof is needed for roster reads. No viewer interaction state is stored by the service.
- Authenticate and validate every external notification, authorize each channel-scoped read, and constrain provider/reader work. Hosted secrets remain outside static assets and raw credentials/payloads are excluded from diagnostics. The spec requires a security review.
- Follow Twitch extension design, authorization and mobile-host requirements; hosted acceptance precedes release. See [Twitch Extension Helper](https://dev.twitch.tv/docs/extensions/reference/), [Twitch development](https://dev.twitch.tv/docs/extensions/building/), [FACEIT Webhooks](https://docs.faceit.com/docs/webhooks/) and [FACEIT Data API](https://docs.faceit.com/api/data/).

## 3. Context and scope

The match-roster feature connects the existing Channel link with FACEIT's confirmed current match state and delivers the appropriate roster to viewers of the linked Twitch channel. Twitch and FACEIT are external trust boundaries. Browser/mobile interactions stay local to the viewer, while channel authorization, match selection and provider credentials remain inside the application.

<!-- brownfield: explorer read the actual mounted routers, channel module, DB session/migrations, existing FACEIT client and diagnostic receiver, and frontend entry points. The architecture map reflects the original scaffold (84e76ae); actual code now includes the shipped channel feature and empty matches router. -->

| Actor or system | Type | Interaction |
|---|---|---|
| Broadcaster | Person | Configures the existing Channel link and plays FACEIT CS2. |
| Viewer | Person | Opens the desktop overlay or mobile extension and inspects a current team independently. |
| Twitch | External system | Hosts the extension views, supplies signed channel authorization and controls extension visibility. |
| FACEIT | External system | Sends configured lifecycle notifications and returns match details to the service. |
| FACEIT Lobby for Twitch | System in scope | Persists links and match lifecycle state, validates external inputs, and exposes the current channel roster. |

**C4 Context (L1)**

```mermaid
C4Context
    title Match roster overlay - System Context
    Person(broadcaster, "Broadcaster", "Links a FACEIT profile and plays CS2")
    Person(viewer, "Viewer", "Inspects the current match roster")
    System(lobby, "FACEIT Lobby for Twitch", "Discovers eligible matches and presents channel-scoped team rosters")
    System_Ext(twitch, "Twitch", "Hosts extension views and issues signed channel authorization")
    System_Ext(faceit, "FACEIT", "Provides lifecycle notifications and match details")
    Rel(broadcaster, lobby, "Configures channel link", "Twitch extension")
    Rel(broadcaster, faceit, "Plays CS2", "FACEIT")
    Rel(viewer, lobby, "Inspects a team", "Desktop overlay or mobile extension")
    Rel(twitch, lobby, "Provides hosting, authorization and visibility context", "Extension Helper")
    Rel(faceit, lobby, "Delivers match lifecycle notifications", "HTTPS")
    Rel(lobby, faceit, "Verifies match state and roster", "HTTPS Data API")
```

The system scope includes known-match discovery and re-verification after delivered notifications, currently linked participant selection, desktop/mobile roster reads and independent viewer interaction. Recovering an unknown live match after all notifications were missed, self-serve enrollment, historical cards and live player statistics remain later features.
## 4. Solution strategy

**Owner-approved strategic decisions**

1. **Target surfaces and UI architecture —** Own one `backend-service` (existing EBS) and one `web-frontend` (existing Vite/React SPA package). Add a mobile viewer entry sharing the desktop data/controller code and distinct interaction state. Twitch's native mobile app hosts the web view; the feature's deliverable is the web frontend across both hosts. The existing broadcaster configuration remains a separate entry in the same package. ADR [0001](adr/0001-share-react-viewer-core-across-twitch-surfaces.md) records the choice and separate entry, state and routing posture.
2. **Reader delivery —** Poll the EBS's authorized read-only channel roster every three seconds while the viewer surface is visible/open, with immediate entry/reopen/auth-context reads. No per-viewer FACEIT requests. Initial read and periodic reads share one contract, each re-derived from current saved channel linkage. Use a single in-flight request with a three-second end-to-end client read deadline, no-store responses, and stale-request cancellation/generation filtering. A stalled EBS request is aborted and the roster is hidden at that deadline until a successful authorized read. Apply a conservative local grace deadline on provider failure; losing the authorized EBS snapshot hides data until recovery. ADR [0002](adr/0002-poll-channel-roster-state-every-three-seconds.md).
3. **Match ingestion and work durability —** Accept only authenticated, structurally valid, supported FACEIT notifications, durably store minimal receipts and coalesced work before success, and apply terminal events immediately. The same EBS lifespan owns a single due-work loop backed by SQLite; there is no separate deployment of a worker. ADR [0003](adr/0003-persist-notifications-before-acknowledging-delivery.md), ADR [0005](adr/0005-schedule-bounded-match-verification-in-ebs.md).
4. **Canonical state and concurrency —** Store canonical match, ordered team membership and player-specific latest selection/high-water using existing SQLite and transactions. Match-wide terminal and per-player supersession rules are distinct. Select by confirmed gameplay start, conditionally commit verification results, and derive channel-visible state via the current Channel link at read time. Keep high-water and terminal tombstones after visibility clears. ADR [0004](adr/0004-store-canonical-match-and-player-selection-state.md).
5. **Provider verification —** For a known candidate, check every five seconds up to fifteen minutes, ordinary preparation remaining hidden. Recheck active known matches every fifteen seconds; apply failure retries after five, ten and twenty seconds, then thirty-second recovery cadence for a previously active match. Limit to one concurrent match verification and thirty starts/minute; honor upstream cooldown. Candidate retries/observation remain bounded, and no new unknown match is inferred from player history. The first observed failure fixes the 60-second grace deadline. ADR [0005](adr/0005-schedule-bounded-match-verification-in-ebs.md).
6. **Authorization and limits —** Share Twitch JWT checks while retaining explicit owner-only private configuration and read-only roster policies for signed viewer, moderator and broadcaster roles in their channel. Independent FACEIT webhook header secret, minimal normalized receipt and bounded body. Admit 300 authorized roster reads per channel per rolling minute and 120 authenticated valid webhook requests per configured source per rolling minute; preserve existing configuration quota and separate match-provider budget. ADR [0006](adr/0006-share-token-validation-and-separate-authorization-policies.md), ADR [0007](adr/0007-limit-viewer-and-webhook-traffic-separately.md).

**State and consistency details**

- Authority for gameplay and roster is authenticated FACEIT match-details response for the discovered match ID, explicit `ONGOING` state, reliable positive `started_at`, supported CS2 matchmaking, two explicit team positions and ten distinct players with valid nonempty nicknames. The local probes show `faction1` and `faction2` as team ordering keys. A readiness notification or its roster payload cannot publish a match before confirmed gameplay. A matching authenticated terminal notification, or validated terminal details, invalidates that match immediately. Accepted terminal event names are finished, cancelled and aborted variants documented by FACEIT. Ignore non-lifecycle events and reject malformed supported-event payloads.
- Use the observed event envelope's ID/timestamp for deduplication where available; regardless of dedup identity, coalesce work by match ID and make terminal transitions idempotent. Ignore retry-count changes for dedup. A new relevant event may reopen bounded candidate verification after exhaustion, while duplicate events do not extend the observation/freshness window. For a candidate whose team payload is absent, do not attribute an unconfirmed roster to arbitrary linked players. Authenticated participant hints may inform channel-specific pending/unavailable status only; confirmed details remain the roster authority. If no participant can be established, retain the no-confirmed-roster presentation, with generic dependency-unavailable status when the provider itself is unavailable. Do not disclose an unrelated match ID or roster.
- Store match-wide terminal and valid-roster state, per-player selected match and last confirmed start high-water, and work/receipts with UTC due/failure timestamps. Apply independent player decisions in one short transaction per verification. A newer candidate only supersedes for a player with a strictly newer confirmed start; indeterminate ordering preserves the existing eligible selection. Terminal or structural invalidation never resets player high-water. A newer trusted response with invalid team structure instantly invalidates the match's affected roster; a missing member in a complete valid roster invalidates the removed player's eligibility only. An untrusted/mismatched detail response is a verification failure, distinct from an authenticated trustworthy contradiction. Full table/primary key/index design follows in `data-model`.
- Viewer results are a single consistent snapshot: strictly scoped channel link, selected player state, match identity, roster membership/validity and effective grace deadline. A link change is observed on the next read. Do not materialize per-channel rosters or store viewer interaction choices. Use the local viewer's generation guard upon token/channel change and match/player identity revision, and close old lists upon terminal, no match, supersession or link invalidation. During a continuous provider dependency failure, expiry is evaluated in both the read boundary and a conservative viewer timer. Each authorized EBS read has an independent three-second client deadline; a hung read therefore cannot leave a previously healthy roster visible indefinitely. Successful same-match recovery can preserve the active local selection if still eligible; restoration after invalidation starts closed.
- A provider-controlled team name/nickname is plain text, never executable markup. Include only data needed for the authorized roster and its state, source-ordered teams, linked-player highlight and freshness. No per-player stats, private configuration proof, FACEIT service credentials, unneeded identity or notification metadata in the viewer contract. Exact contract envelopes and event payload mapping follow in `api`.

The seven ADRs are the owner-confirmed blast-radius decisions. Conventional defaults and tactical refinements in §5–§12 reuse the current codebase; the local provisional quotas are independent of the unverified aggregate FACEIT allowance.

## 5. Building block view

Extend the existing modular monolith. The HTTP boundary and lifespan assembly remain FastAPI. Match-specific rules, canonical state and conditional writes belong to `app/matches`; external FACEIT parsing and transport belong to the existing integration package. Channel-link persistence remains owned by `app/channels`. Shared database and authorization/versioned read-contract infrastructure are reused. SQLite persistence and the scheduled work loop live inside the EBS deployment; the loop is a module of the same runtime, not an independent surface. The web frontend package covers desktop and mobile viewer entries with shared auth and current-roster controller and distinct local interaction semantics.

**Internal decomposition (existing paths with planned extensions)**

```text
backend/
  app/main.py                         Existing factory, shared resources and lifecycle-managed match loop
  app/db.py                           Shared Base, session and SQLite configuration
  app/channels/                       Existing link, owner route and repository; retain schema and semantics
  app/matches/                        Router plus match intake, eligibility/selection service, read model and due work
    routes.py                         Planned production webhook and authorized roster read boundary
    models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
    service.py / scheduler.py         Planned validation orchestration, terminal/precedence rules and durable rechecks
  app/integrations/faceit/client.py    Reuse bounded HTTP transport; add typed match-detail verification path
  app/shared/authorization.py         Planned common JWT claims checks with role/action policies, retaining channel wrapper
  migrations/versions/                New migration after existing 0002_channel_links; env imports match metadata
  tests/                              Existing pytest, migrate both directions, local contract/service/integration coverage
extension/
  config.html                         Existing owner configuration entry
  viewer.html / mobile.html           Existing desktop entry gains Helper; mobile entry packaged with explicit mode
  src/viewer/                         Shared authorized roster controller plus desktop and mobile presentation
  src/config/                         Existing configuration behavior preserved
  src/shared/                        Promote compatible authorization and HTTP/origin utilities; existing UI primitives/tokens
  vite.config.ts                      Existing multi-entry Vite build includes mobile path
```

Planned names are responsibility boundaries, not final schema/contracts. Reuse `backend/app/main.py:create_app` and `app/channels/repository.py:ChannelLinkRepository`; keep channel reads via current `ChannelLink` data in the same session snapshot without modifying successful existing mutations. Import new models into `migrations/env.py`. Update migration cycle tests from head `0002` and exercise upgrade from/downgrade to `0002` preserving channel rows. Provider errors in the existing channel-specific global handlers need compatible match-specific mapping and clear boundary ownership. A SQLAlchemy synchronous session is used via existing thread-offload approach; no network waits in its transactions. Verify terminal/selection compare-and-commit across concurrent thread work and asynchronous cancellation. On the frontend use the existing shared `ExtensionView`, CSS Modules and `src/shared/styles/tokens.css` where appropriate, extending viewer-specific presentation only when needed. Follow all SCR inventory entries in [UX flows](ux-flows.md); no new UI framework, global state store or screen-level layout decision here.

**C4 Container (L2)**

```mermaid
C4Container
    title Match roster overlay - Container View
    Person(broadcaster, "Broadcaster", "Configures linked profile")
    Person(viewer, "Viewer", "Inspects team roster")
    System_Ext(twitch, "Twitch", "Extension host and signed authorization")
    System_Ext(faceit, "FACEIT", "Lifecycle notifications and Data API")
    Container_Boundary(lobby, "FACEIT Lobby for Twitch") {
        Container(web, "Twitch extension frontend", "React and Vite SPA", "Configuration plus desktop overlay and mobile viewer entries")
        Container(api, "FastAPI EBS", "Python FastAPI and HTTPX", "Channel-scoped read, link ownership, durable intake and in-process match scheduler")
        ContainerDb(db, "SQLite store", "SQLite and SQLAlchemy", "Channel link, canonical matches, selection high-water, receipts and due work")
    }
    Rel(broadcaster, web, "Configures own link", "Twitch web")
    Rel(viewer, web, "Inspects roster independently", "Desktop or mobile webview")
    Rel(twitch, web, "Hosts views and supplies channel context", "Extension Helper")
    Rel(web, api, "Reads channel roster and manages owner configuration", "HTTPS and signed Twitch JWT")
    Rel(faceit, api, "Sends authenticated lifecycle notifications", "HTTPS webhook")
    Rel(api, faceit, "Verifies known match and profile details", "HTTPS Data API")
    Rel(api, db, "Reads and commits state and due work", "SQLAlchemy transactions")
```

## 6. Runtime view

The following seed flows use the two owned C4 application containers and the shared store. Detailed sequence diagrams covering all nineteen acceptance criteria and the UX SCR inventory follow in `sequences`.

**Critical flow 1 — discover, verify and present an eligible match**

```mermaid
sequenceDiagram
    actor Viewer
    participant Web as Twitch extension frontend
    participant EBS as FastAPI EBS
    participant Store as SQLite store
    participant FACEIT
    FACEIT->>EBS: Authenticated lifecycle notification for known match ID
    EBS->>EBS: Authenticate validate and admit notification
    EBS->>Store: Commit normalized receipt and coalesced due work
    Store-->>EBS: Durable commit
    EBS-->>FACEIT: Acknowledge disposition
    loop Known candidate within budget
        EBS->>Store: Claim due verification generation
        Store-->>EBS: Candidate and claim
        EBS->>FACEIT: Retrieve match details with bounded deadline
        FACEIT-->>EBS: Status and roster or verification failure
        alt Ordinary preparation
            EBS->>Store: Commit next due observation
        else Eligible ongoing match
            EBS->>Store: Conditionally commit roster and player selection
        else Transient or incomplete verification
            EBS->>Store: Commit bounded retry and unavailable state
        else Terminal outcome or obsolete generation
            EBS->>Store: Preserve terminal or newer state
        end
    end
    Viewer->>Web: Open desktop or mobile extension
    Web->>EBS: Request authorized channel roster
    EBS->>Store: Read current link and eligible player match snapshot
    Store-->>EBS: Current authorized state
    EBS-->>Web: Roster or noneligible status and freshness
    Web-->>Viewer: Current choices or hidden roster
    loop While viewer surface is visible
        Web->>EBS: Refresh authorized snapshot every three seconds
        EBS->>Store: Read current snapshot only
        Store-->>EBS: Current state
        EBS-->>Web: Latest authorized state
    end
    Viewer->>Web: Hover or tap a team
    Web-->>Viewer: Present selected five players locally
```

**Critical flow 2 — terminal or superseding match and current-link transition**

```mermaid
sequenceDiagram
    actor Broadcaster
    actor Viewer
    participant Web as Twitch extension frontend
    participant EBS as FastAPI EBS
    participant Store as SQLite store
    participant FACEIT
    EBS->>Store: Claim earlier match verification
    EBS->>FACEIT: Verify match details asynchronously
    alt Authenticated terminal notification for that match
        FACEIT->>EBS: Deliver terminal outcome
        EBS->>Store: Commit terminal receipt and tombstone with invalidation
        Store-->>EBS: Committed terminal state
        EBS-->>FACEIT: Acknowledge terminal outcome
        FACEIT-->>EBS: Delayed earlier details
        EBS->>Store: Conditional completion rejects obsolete result
    else Earlier provider verification completes
        FACEIT-->>EBS: Earlier details
        EBS->>Store: Commit earlier result only if eligible and current generation
        EBS->>Store: Claim a distinct candidate
        EBS->>FACEIT: Verify newer candidate after earlier request completes
        FACEIT-->>EBS: Eligible match with later gameplay start
        EBS->>Store: Advance affected player high-water and selection
        FACEIT->>EBS: Deliver late nonterminal notification for older match
        EBS->>Store: Coalesce older work while preserving newer player selection
        opt Other participants still require older match verification
            EBS->>FACEIT: Reverify older match after prior verification completes
            FACEIT-->>EBS: Older match details
            EBS->>Store: Conditionally update older match without restoring superseded player
        end
    end
    opt Existing owner changes or removes effective link
        Broadcaster->>Web: Confirm replacement or unlink
        Web->>EBS: Existing authorized link mutation
        EBS->>Store: Commit current channel association
    end
    Viewer->>Web: Inspect or continue viewing current state
    Web->>EBS: Refresh authorized channel roster
    EBS->>Store: Read effective link and eligible selection together
    Store-->>EBS: No old roster or newer valid roster
    EBS-->>Web: Current state
    Web-->>Viewer: Clear older list and expose only eligible choices
```

**Critical flow 3 — provider outage and bounded visibility**

```mermaid
sequenceDiagram
    actor Viewer
    participant Web as Twitch extension frontend
    participant EBS as FastAPI EBS
    participant Store as SQLite store
    participant FACEIT
    EBS->>FACEIT: Reverify known active match
    FACEIT-->>EBS: Temporary unavailable or timeout
    EBS->>Store: Set first failure once and schedule retry
    loop Authorized refresh during interruption
        Web->>EBS: Request current channel state
        EBS->>Store: Read eligibility and effective grace deadline
        alt Within original deadline and otherwise eligible
            Store-->>EBS: Last confirmed roster and remaining grace
            EBS-->>Web: Temporary status with eligible roster
            Web-->>Viewer: Roster available within deadline
        else Expired or invalidated
            Store-->>EBS: No eligible roster
            EBS-->>Web: Noneligible status
            Web-->>Viewer: Hide choices and close lists
        end
    end
    EBS->>FACEIT: Perform next scheduled verification
    alt Eligible match confirmed
        FACEIT-->>EBS: Valid ongoing match and roster
        EBS->>Store: Conditionally restore eligibility and reset failure
    else Further temporary failure
        FACEIT-->>EBS: Verification failure
        EBS->>Store: Keep original failure time and schedule limited recovery
    else Terminal or trusted contradictory details
        FACEIT-->>EBS: Terminal result or invalid roster
        EBS->>Store: Invalidate roster without waiting for grace
    end
    Note over Web,EBS: Local grace deadline closes stale lists without waiting for another poll
    opt A later roster read hangs
        Web->>EBS: Request authorized snapshot
        Web->>Web: Bound read deadline expires and cancel request
        Web-->>Viewer: Hide roster until successful authorized read
    end
```
## 7. Deployment view

Run the existing EBS as one Uvicorn process with one writing worker and one persistent SQLite database file. The asynchronous match verification loop shares the EBS lifespan, its existing HTTPX client and SQLAlchemy session factory. Apply Alembic migrations before starting the process; register new metadata, preserve the existing channel table and prove upgrade/downgrade on a copy or temporary database before hosted use. Back up the state file and preserve terminal/high-water state across restarts. The web frontend builds three static entries from one Vite package: existing broadcaster configuration, desktop video overlay and mobile viewer. Twitch hosts the two viewer paths in their corresponding surfaces.

Local acceptance uses the existing development/test entry points with synthetic signed channel tokens, a configured test webhook secret, simulated FACEIT data/clock and temporary SQLite data. Live integration uses approved HTTPS EBS address and exact allowed Twitch origins, independent server environment variables for the Twitch signing secret, existing preview secret, FACEIT API key and dedicated webhook secret. Register the authenticated callback in FACEIT App Studio for the pre-enrolled test players and match lifecycle subscription. Do not reuse the diagnostic file receiver or load its local token automatically. Hosted Twitch testing verifies both viewer paths, native highlight/visibility behavior, anonymous and identified viewer contexts, and mobile touch interaction. Real pre-enrolled matches verify provider timing and both display/clear journeys. Keep credential provisioning and deployment configuration outside frontend builds.

During shutdown stop scheduling and cancel outstanding provider I/O, leaving committed due work recoverable. At startup, reset abandoned work claims only after the single old worker has stopped. Reschedule committed known matches; never discover an unknown match merely from history. A persisted active roster overdue for its scheduled verification after downtime is considered unconfirmed until rechecked, avoiding presentation of stale data during restart. Do not grant a new grace interval merely because the process restarted. Previously persisted failure deadlines remain unchanged, and valid terminal tombstones/player high-water prevent revival. A fresh previously committed current state can continue until its scheduled recheck if other eligibility still holds. Fail closed on missing feature-specific configuration.

**Monitoring**

- Record normalized webhook intake dispositions (accepted/duplicate/rejected/authentication failure/overload) and terminal receipt-to-commit durations with no raw payload or secrets. Track receipt and due-work age, overdue jobs, abandonment/reclaim, generation conflicts and durable transaction failures.
- Measure FACEIT request count, outcome, duration, cooldown and current known match verification lag, separately from configuration calls. Observe first authoritative gameplay start to desktop icons, already-open mobile selector availability, and server-accepted transition to cleared/updated viewer surface. Exercise the local p95 targets and track actual end-to-end bound from real test matches.
- Observe roster read rate/latency, quota rejections, channel authorization failures, provider freshness-expiry hide transitions, SQLite busy/errors and viewer display failure categories. Correlate by a bounded request correlation identifier and aggregate status, without exposing player identifiers outside protected operational necessity.
- Investigate any webhook admission rejection during the test phase, sustained due-work lag or local quality-target breach. An upstream retry is not guaranteed. Record hosted verification of Twitch menu highlight, host visibility and both mobile and desktop entry contexts.

**Scaling thresholds**

- Baseline deployment is one EBS worker and one writable SQLite file. The match verifier permits one in-flight request and thirty verification starts/minute; existing configuration has its independent ten-checks/minute/channel quota. Check aggregate quota before expanding enrollment or production traffic.
- Authorized roster read allowance is 300/minute/channel and valid webhook admission 120/minute/configured source. At the chosen three-second interval, ten simultaneously visible viewer sessions generate about 200 routine reads/minute before initial/reopen reads or backoff. This is a capacity example, not a production SLO. Confirm spec's local concurrency and latency exercise.
- If measured contention, due-work backlog or rate ceilings fail the specified local targets, revisit interval/quota and SQLite capacity using evidence. Multiple workers would require coordination of claims/cooldowns and shared admission counters before deployment. No public-scale or automatic-enrollment readiness is inferred from the development profile.

## 8. Crosscutting concepts

| Concept | Convention | Where defined |
|---|---|---|
| Twitch authorization | Shared verification of HS256, signature, expiry and nonempty channel claim. Existing owner-only channel configuration wrapper remains intact. Viewer read policy allows signed viewer/moderator/broadcaster within their verified channel and denies other claims or scope. No identity linking or durable viewer identity is required. | ADR 0006, previous channel authorization ADR |
| Twitch client lifecycle | Helper authorization uses current token in memory; abort/ignore requests on context or visibility change and immediately reconcile on entry/reopen. Desktop highlight reveals compact status when appropriate; opened mobile view exposes status. Keep local hover/tap selection independent and reset on changed match/player eligibility or reopened surface. | ADR 0001, ADR 0002, UX flows AC-03 to AC-05b and AC-12 |
| FACEIT callback | Dedicated independent configured header secret, constant-time comparison before body parsing, bounded body and recognized event shape; no raw payload or secrets in logs. Durable receipt before success; atomic terminal handling and idempotent duplicates/delayed transitions. | ADR 0003, ADR 0006 |
| FACEIT detail verification | Reuse fixed origin, bounded byte size, deadline, HTTPS service-key auth and redirect denial from the existing client. Validate match ID, game/competition, ongoing/terminal state, start time, two explicit source teams, distinct player IDs and nonempty nicknames. Map successful contradictory roster separately from unsuccessful/untrusted retrieval; no direct viewer provider requests. | ADR 0004, ADR 0005 |
| Data and IDs | Channel, match and player platform IDs are opaque strings. One canonical match/roster, per-player selection with durable high-water, normalized event receipts and due work; consistent current-link read. UTC timestamps for start, receipt, failure, due times and terminal. No per-channel copies or viewer interaction persistence. | ADR 0004, existing CLAUDE.md |
| Transactions and stale work | Short SQLAlchemy transactions, no upstream calls inside write locks. Claim durable verification by generation, commit under eligibility/ordering predicates, atomic match roster and player updates; terminal dominance and per-player supersession persist. Single-worker startup resumes due work without resurrecting old match. | ADR 0003–0005 |
| Error mapping | Follow existing FastAPI `detail` and sanitized diagnostics. Distinguish denied context, rate limit, no eligible match, temporary verification/unavailable, invalid authoritative roster and terminal/superseded. Keep existing channel configuration error contract stable while adding match-specific mapping; no raw third-party payload or auth record in client errors. Exact codes and payloads follow `api`. | ADR 0002, ADR 0006, CLAUDE.md |
| Freshness | A confirmed roster is visible only while its linked membership, latest selection and nonterminal status are valid. On first observed unsuccessful refresh of a valid roster persist fixed 60-second deadline. Repeated errors do not extend it. Server checks every snapshot, browser conservatively enforces remaining time even without polling; expiry or earlier authoritative invalidation clears viewer state. An EBS transport/auth failure or three-second client read timeout fails closed. | ADR 0002, ADR 0004, ADR 0005 |
| Admission and retry | Viewer polling three seconds with a three-second client deadline and at most one in-flight read per mounted viewer; independent 300/minute/channel viewer and 120/minute/source webhook windows after authentication. Provider check cap and backoff in ADR 0005; current configuration quota is unchanged. Honor Retry-After/cooldowns; no unbounded parallel tasks or retry budgets. | ADR 0002, ADR 0005, ADR 0007 |
| Logging and privacy | Minimal structured category, duration, correlation and counts. Keep signing secrets, bearer credentials, raw webhook content, private channel configuration and unnecessary persistent viewer identifiers excluded. Return only authorized roster metadata. Render user-provided nicknames as text. | Spec §6.1, ADR 0006 |
| UI and accessibility | Reuse React/CSS Modules/shared tokens and current owner configuration behavior. Desktop pointer and mobile touch are explicit modes. Respect Twitch host visibility, authorization and responsive chat-area constraints. Screen copy/state treatment and accessible control details belong to `screens`; verify desktop and mobile on actual host before acceptance. | ADR 0001, UX flows, shared tokens |

## 9. Architecture decisions

| # | Title | Status | Section |
|---|---|---|---|
| 0001 | [Share the React viewer core across Twitch surfaces](adr/0001-share-react-viewer-core-across-twitch-surfaces.md) | Accepted | §4, §5 |
| 0002 | [Poll channel roster state every three seconds](adr/0002-poll-channel-roster-state-every-three-seconds.md) | Accepted | §4, §6, §8 |
| 0003 | [Persist notifications before acknowledging delivery](adr/0003-persist-notifications-before-acknowledging-delivery.md) | Accepted | §4, §6, §8 |
| 0004 | [Store canonical match and player selection state](adr/0004-store-canonical-match-and-player-selection-state.md) | Accepted | §4, §5, §6, §8 |
| 0005 | [Schedule bounded match verification in the EBS](adr/0005-schedule-bounded-match-verification-in-ebs.md) | Accepted | §4, §6, §7, §8 |
| 0006 | [Share token validation and separate authorization policies](adr/0006-share-token-validation-and-separate-authorization-policies.md) | Accepted | §4, §8 |
| 0007 | [Limit viewer and webhook traffic separately](adr/0007-limit-viewer-and-webhook-traffic-separately.md) | Accepted | §4, §7, §8 |

Existing project and channel-link ADRs continue to constrain this feature. All seven new decisions were explicitly approved in the architecture questions; tactical refinements are recorded in §12's design assumptions ledger. No independent worker or native mobile application surface is introduced because the worker is a lifespan-managed EBS module, and both viewer entries are hosted web assets.

## 10. Quality requirements

The following verification scenarios trace to [specification §6](spec.md#6-non-functional-requirements) and use its numeric acceptance targets verbatim. The additional architecture timing and rate settings are decision inputs, not new product-quality targets.

**QG-1 — Roster correctness, isolation and lifecycle integrity**

- **When:** Receive valid and invalid lifecycle notifications, duplicate or out-of-order results, current-link changes, a newer confirmed match, terminal outcome, contradictory membership, and authorized/cross-channel viewer requests including overlapping sessions.
- **Then:** 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants. A roster is two correctly ordered groups of five distinct identities containing the linked player. Unauthorized reads and mutations are denied; no ended or superseded match can return and another channel's link or roster is unaffected. Terminal and link-change visibility is p95 ≤ 10 s after the terminal outcome or link change has been accepted.
- **How verify:** Real SQLite service/integration exercises using fixture events and match details (including in-flight stale completion, duplicate receipt and retry after restart), signed authorized/denied role and scope fixtures, and multi-channel reads joining current links. Compare committed transitions with removal of desktop icons and mobile selectors and closure of open lists across existing viewer sessions. Check security review items from spec §6.1 and lifecycle KPI cases from §7.

**QG-2 — Timely availability and independent desktop/mobile interaction**

- **When:** Two pre-enrolled test profiles enter gameplay with eligible roster details, viewers join or reopen, use desktop hover or mobile tap, and parallel viewers across channels read the eligible state.
- **Then:** Roster availability is p95 ≤ 10 s after both gameplay and complete roster eligibility can be confirmed through FACEIT. Team interaction is p95 ≤ 500 ms from desktop hover or mobile team tap until the selected team is visible, and from desktop pointer exit or mobile dismissal until it is closed. Viewer-state read latency is p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known. Support ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel.
- **How verify:** Timestamp provider eligibility and viewer-ready state on the desktop and an already opened mobile view; measure actual gameplay start to icons in both real test match journeys as the spec requests. Do not claim an end-to-end bound until measured. Run paced EBS reads with concurrent sessions and measure p95; in component and UI-through tests measure hover, pointer exit, tap, dismissal and independent state transitions. Hosted test verifies native visibility/menu actions and mobile hosting rather than relying on local fixtures alone.

**QG-3 — Dependency failure and bounded visibility**

- **When:** A known match's verification receives an unavailable, delayed, incomplete, malformed or throttled result; a previously confirmed roster enters a continuous interruption, possibly followed by repeated failure, terminal notification or recovered eligible data.
- **Then:** Provider verification timeout is ≤ 10 s per FACEIT verification attempt. Temporary-failure freshness is ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption. Repeat failures do not extend the deadline; earlier invalidation wins. Verification retries remain bounded by the owner-approved ADR 0005 settings, and old or unconfirmed snapshots do not leak across viewer contexts.
- **How verify:** Inject provider failures/timeouts/throttling into the existing transport test seam and use a controlled clock to check observation, due retry schedule, original failure timestamp, cooldown and conditional completion. Assert that EBS reads and the rendered UI hide all roster choices and close any selected lists by the original deadline on both modes, including a locally scheduled timer while no refresh succeeds. Inject a never-resolving EBS roster read, including from a previously healthy snapshot, and verify local cancellation, clearing and subsequent successful-read recovery according to ADR 0002. Assert recovery and earlier invalidation from link change, terminal, supersession or contradictory roster. Restart the single worker with committed due state and verify no new freshness interval appears.

## 11. Risks and technical debt

| Risk / debt | Severity | Mitigation / resolution and due | Owner |
|---|---|---|---|
| Live FACEIT gameplay detection lag and observation-window exhaustion | High | Use authenticated discovery plus ongoing detail verification; measure actual start-to-visible targets using pre-enrolled real matches, tune observation/cadence within provider budget when evidence warrants. Unknown missed-notification recovery remains roadmap step 6. | Tech Lead |
| Aggregate provider quota and public release traffic | Open question | Provisional local/hosted-test policy approved in ADR 0005 and ADR 0007. Confirm aggregate FACEIT request allowance including existing configuration calls, actual throttle behavior and production viewer/notification traffic before public-release verification. | Tech Lead |
| End-to-end gameplay-start-to-first-available bound | Open question | Retain spec §8 question. Measure both real test-match workflows and agree the bound before feature acceptance; the spec's eligibility-based target remains applicable. | Tech Lead |
| Twitch hosted desktop/menu highlight and mobile integration | High | Official documentation establishes the platform primitives; verify actual native desktop visibility/menu interaction, authorized read context and mobile hosting/selection/closure on supported Twitch clients before feature acceptance. | Tech Lead |
| Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
| Callback overload or provider delivery loss | High | Reject malformed/unauthenticated before state changes, enforce local admission limits, record every overload rejection and measure pre-enrolled event traffic. No provider retry guarantee; verify wider recovery in step 6 before release. | Tech Lead |
| Slow or contradictory in-flight results after terminal/newer match | High | Match terminal monotonicity, claim generation and per-player start high-water in atomic transactions; explicit tests for delayed, duplicate and terminal-first events, same-match recovery and different-player independence. | Tech Lead |
| Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
| Old provider state after longer process outage | Medium | Restore due records, check overdue active state before re-exposure, retain original grace time and terminal/selection history. Do not grant new freshness due to restart. | Tech Lead |
| Persistent receipt/tombstone growth and operational retention | Open question | MVP retains minimal receipts plus match terminal and player high-water state. Define pruning/retention and database backup policy that preserves anti-resurrection invariants before public-release verification. | Tech Lead |
| Draft UX document and absent canonical design-system inventory | Low | Core owner decisions were approved in prior UX/this design stage; verify hosted UI behavior and complete screen states with existing tokens/components in `screens`. | Tech Lead |
| Unspecified delivery deadline and allocation | Open question | Size M identifies the feature scope. Project owner confirms actual effort and allocation before committing the task delivery schedule. | Project owner |

**Accepted debt for this increment**

- Single EBS worker, SQLite file, in-memory admission windows resetting at restart. Durable match work and state are persisted. Shared coordination and redundancy are deferred until measured scale requires them.
- Two pre-enrolled profiles and verified regular matchmaking enable development. General automatic enrollment, broader match coverage and unknown-match recovery, historical/live statistics and video-delay release acceptance remain roadmap work.
- Native Twitch menu highlight and mobile host were documented, not yet exercised in the hosted feature. Actual host behavior and both viewer entries are feature acceptance work. The design stage does not substitute real hosted execution.
- End-to-end gameplay start latency and aggregate provider quota remain explicitly open; the eligibility-based targets and chosen local policies support implementation and measured verification.

## 12. Glossary

The [project glossary](../../../CONTEXT.md) and [feature glossary](CONTEXT.md) are canonical.

| Term | Meaning |
|---|---|
| Broadcaster | Twitch channel owner who configures the extension. |
| Viewer | Person watching a Twitch channel who can independently interact with the extension. |
| Twitch channel | Broadcast channel where the extension configuration and viewer experience belong. |
| FACEIT profile / FACEIT Player ID | Public player identity and its stable opaque FACEIT identifier. |
| FACEIT nickname | Human-readable name of the FACEIT player. |
| Channel link | Currently saved association of one Twitch channel with a selected FACEIT profile. |
| Pre-enrolled test player | Player in the application's manually configured match-event subscription. |
| FACEIT match | CS2 competition instance identified by stable FACEIT match identifier. |
| Match lifecycle notification | FACEIT message identifying a match or reporting a lifecycle change. |
| Candidate match | Match from a delivered notification, awaiting confirmed gameplay and eligible complete roster. |
| Current match | Confirmed gameplay match containing the linked FACEIT Player ID and with no confirmed terminal outcome. |
| Match roster | Two teams of five distinct FACEIT players and their IDs/nicknames. |
| Roster overlay / Team icon / Team panel | Desktop interactive view, its edge icons and corresponding one-team panels opened through hover. |
| Mobile roster view / Team selector | Twitch-hosted mobile extension view with team selections, opening/closing the selected five-player list on tap. |
| Superseded match | Formerly selected match for a FACEIT Player ID replaced by a newer confirmed current match. |
| Terminal outcome | Confirmed completion or cancellation/abortion of a match, after which it cannot be current. |
| EBS | Extension Backend Service, the existing FastAPI server. |
| Durable due work | Persisted verification obligation with due time and claim generation for an already discovered match. |
| Player start high-water | Latest reliably confirmed gameplay start and selection for a FACEIT player, retained even after visibility clears, preventing selection of older matches. |
| Terminal tombstone | Minimal durable match-wide terminal record defeating delayed notifications and verification completions. |
| Grace deadline | Fixed expiration instant based on the first unsuccessful verification in a continuous provider interruption. |

### Design decisions and assumptions ledger (Easy depth)

| Decision | Source / resolution | ADR |
|---|---|---|
| Owned surfaces and UI architecture | Owner approved one React frontend with desktop/mobile entries and existing FastAPI EBS. | 0001 |
| Roster delivery | Owner approved authorized EBS snapshot polling every three seconds without per-viewer FACEIT requests. | 0002 |
| Durable intake | Owner approved persisting notification before acknowledgement and processing in same FastAPI process. | 0003 |
| Persistence | Owner approved canonical match state and per-player current selection, resolving channel context dynamically. | 0004 |
| Provider cycle | Owner approved candidate five-second/fifteen-minute observation, active fifteen-second check, five/ten/twenty-second retry and thirty-second known-active recovery; one concurrent match request and thirty checks/minute. | 0005 |
| Authorization | Owner approved shared Twitch verification with separate read/owner policies and independent webhook header secret. | 0006 |
| Admission limits | Owner approved 300 channel reads/minute and 120 callback admissions/minute in initial test environment. | 0007 |

- **§1–§2:** Reuse accepted scope, quality targets, current constraints, single-process topology, dependencies and code conventions. No stack replacement or deadline claimed.
- **§3 C4 Context:** Broadcaster and Viewer interact with the extension, hosted and authorized by Twitch; FACEIT sends match notifications and responds to verification calls.
- **§5 C4 Container:** The one React SPA package contains desktop/mobile/configuration entries, EBS handles the match and link logic, SQLite persists normalized match/selection/work state; no additional deployable worker or database introduced.
- **§6:** Seed discovery/read, terminal/supersession/link change and temporary dependency failure flows; full AC trace is the next sequence stage.
- **§7–§8:** Reuse shared resources, single process and exact-origin configuration; choose separate failure-safe boundary initialization, conservative browser deadline, known-state startup re-verification, and phase-specific diagnostics. The hosted behavior and provider capacity remain to be tested, as disclosed in §11.
- **§10–§11:** Keep spec numeric targets unchanged, carry upstream unknowns and explicit development/public-release boundaries; no assumed production SLO or aggregate provider quota.
- **Owner-approved critic amendments:** bound each viewer read to three seconds and hide on timeout (ADR 0002), depict serial upstream match verification with terminal interleaving and late older-result suppression, replace the infeasible notification-only alternative with bounded pregame rechecks and no periodic active reconciliation (ADR 0005), and require distinct player IDs with nonempty nicknames without assuming nickname uniqueness.

### References

- [Existing architecture map](../../architecture-map.md) and [channel-link SAD](../channel-faceit-link/sad.md).
- [FACEIT Webhooks](https://docs.faceit.com/docs/webhooks/) and [FACEIT Data API](https://docs.faceit.com/api/data/).
- [Twitch Extensions Reference](https://dev.twitch.tv/docs/extensions/reference/) and [Twitch Extension development](https://dev.twitch.tv/docs/extensions/building/).
- [Verified FACEIT evidence](../../faceit-verification.md). Local diagnostic samples checked without emitting player identifiers: ongoing/finished results have `faction1` and `faction2` with five players each and nonempty start time; webhook envelope contains event ID, transaction ID, timestamp, retry count and `payload.id`.
