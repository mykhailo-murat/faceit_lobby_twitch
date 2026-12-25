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

- Authority for gameplay and roster is authenticated FACEIT match-details response for the discovered match ID, explicit `ONGOING` state, reliable positive `started_at`, supported CS2 matchmaking, two explicit team positions and ten distinct players with valid nonempty nicknames. The local probes show `faction1` and `faction2` as team ordering keys. A readiness notification or its roster payload cannot publish a match before confirmed gameplay. A matching authenticated terminal notification, or validated terminal details, invalidates that match immediately. If the current claim already has an eligible observation in the journal or scheduler memory, the same terminal transaction preserves its confirmed player precedence before retiring the claim; no terminal roster is published. Coordinate terminal intake with registration of provider results and recheck the generation inside the transaction, so a failed journal write cannot restore a displaced roster. Accepted terminal event names are finished, cancelled and aborted variants documented by FACEIT. Ignore non-lifecycle events and reject malformed supported-event payloads.
- Use the observed event envelope's ID/timestamp for deduplication where available; regardless of dedup identity, coalesce work by match ID and make terminal transitions idempotent. Ignore retry-count changes for dedup. A new relevant event may reopen bounded candidate verification after exhaustion, while duplicate events do not extend the observation/freshness window. For a candidate whose team payload is absent, do not attribute an unconfirmed roster to arbitrary linked players. Authenticated participant hints may inform channel-specific pending/unavailable status only; confirmed details remain the roster authority. If no participant can be established, retain the no-confirmed-roster presentation, with generic dependency-unavailable status when the provider itself is unavailable. Do not disclose an unrelated match ID or roster.
- Store match-wide terminal and valid-roster state, per-player selected match and last confirmed start high-water, and work/receipts with UTC due/failure timestamps. Apply independent player decisions in one short transaction per verification. A newer candidate only supersedes for a player with a strictly newer confirmed start; indeterminate ordering preserves the existing eligible selection. With no remaining selected players, an unfenced equal-start candidate can reopen bounded verification on a genuinely later notification, while permanently fenced identities cannot reclaim their players. Terminal or structural invalidation never resets player high-water. A newer trusted response with invalid team structure instantly invalidates the match's affected roster; a missing member in a complete valid roster invalidates the removed player's eligibility only. An untrusted/mismatched detail response is a verification failure, distinct from an authenticated trustworthy contradiction. Full table/primary key/index design follows in `data-model`.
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

The following seed flows use the two owned C4 application containers and the shared store. The detailed runtime flows below cover all nineteen acceptance criteria and the UX SCR inventory.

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
### US-01 — Discover and verify a known match

SCR-01, SCR-04 and SCR-06. The service accepts nonterminal lifecycle events independently of provider lookups. Terminal intake is shown in US-05. The viewer reads the resulting state through the authorized snapshot flow below.

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant X as External system
    participant S as Service
    participant D as Data store
    participant V as UI
    Note over X,S: Precondition: a pre-enrolled player starts a supported CS2 match and a nonterminal lifecycle event is delivered
    X->>S: Deliver nonterminal lifecycle event identifying the match
    S->>S: Authenticate source, validate bounded event and admit within source quota
    alt Invalid, unsupported or over quota
        S-->>X: Reject or ignore according to disposition
    else Valid supported event
        S->>D: Check normalized event identity and match lifecycle state
        alt Duplicate or terminal match with late nonterminal event
            D-->>S: Return existing disposition
            S-->>X: Acknowledge without extending observation or changing selection
        else New relevant nonterminal event
            S->>D: Atomically record receipt and coalesce due work
            Note over S,D: persists event receipt and per-match due work
            alt Commit succeeds
                D-->>S: Confirm durable disposition
                S-->>X: Acknowledge accepted event
            else Failed or unknown commit
                D-->>S: Report failure or unknown outcome
                S-->>X: Return retriable failure
            end
        end
    end
    par Due verification and observation
        loop Known candidate with due work and remaining observation budget
            S->>D: Check work generation and conditionally claim due item
            Note over S,D: persists claim and generation marker
            D-->>S: Return current claim or obsolete disposition
            opt Current claim and provider budget available
                S->>X: Retrieve identified match details within provider deadline
                X-->>S: Return details or verification failure
                S->>D: Recheck claim, generation and terminal state before conditional commit
                alt Obsolete claim or terminal state
                    D-->>S: Discard stale completion
                else Ordinary preparation
                    S->>D: Schedule observation in five seconds within fifteen-minute window
                    Note over S,D: persists due time or quiet observation exhaustion
                else Confirmed ongoing eligible match
                    S->>D: Commit ordered complete roster and advance eligible player selections
                    Note over S,D: persists match, ordered teams, memberships and player selection high-water
                else Terminal details
                    S->>D: Invalidate match and stop due work
                    Note over S,D: persists terminal tombstone and invalidation while retaining high-water
                else Transient failure or incomplete required information
                    Note over S,X: Retry after five, ten and twenty seconds within the observation window and honor provider cooldown
                    alt Retry budget remains
                        S->>D: Schedule bounded retry of known match
                        Note over S,D: persists attempt, due time and unavailable state
                    else Candidate verification exhausted
                        S->>D: Retain exhausted work and stop automatic candidate retries
                        Note over S,D: persists exhausted disposition as the dead-letter equivalent for this candidate
                    end
                end
            end
        end
        Note over S,D: Limit verification to one in flight and thirty starts per rolling minute, leave work durably due during backpressure and recover abandoned claims on startup
        opt Later genuinely relevant lifecycle notification after exhaustion
            X->>S: Deliver a new event for the known match
            S->>D: Deduplicate and reopen bounded observation if still nonterminal
            Note over S,D: persists new receipt and fresh observation cycle
        end
    and Independent viewer snapshot refresh
        U->>V: Watch the currently authorized channel
        V->>S: Refresh authorized snapshot
        alt Confirmed eligible selection contains current linked player
            S-->>V: Return complete current roster
            V-->>U: Enable both team choices with lists closed
        else Quiet preparation or no eligible match
            S-->>V: Return no eligible roster
            V-->>U: Hide team choices and keep video clear
        else Required verification unavailable
            S-->>V: Return unavailable state without an unconfirmed roster
            V-->>U: Offer status through the supported surface
        end
    end
    Note over V,U: Postcondition: gameplay and eligible membership are both required before showing any team roster
```

The exhausted candidate record implements the existing bounded-work policy (ADR 0005). It remains available for a later distinct event and requires no new message bus. A known previously active match uses the separate recovery policy in US-07.

### US-02/04 — Inspect and dismiss desktop team panels

SCR-01, SCR-02 and SCR-03. Team position follows the provider's original ordering and persists across in-game side changes.

```mermaid
sequenceDiagram
    autonumber
    actor U1 as User 1
    actor U2 as User 2
    participant V1 as UI 1
    participant V2 as UI 2
    participant S as Service
    Note over V1,V2: Precondition: both viewers independently hold authorized snapshots of the same eligible match
    V1-->>U1: Show left and right icons with both panels closed
    V2-->>U2: Show independent team choices with lists closed
    alt Hover left icon
        U1->>V1: Enter first team icon
        V1-->>U1: Reveal first source team from left edge
    else Hover right icon
        U1->>V1: Enter second team icon
        V1-->>U1: Reveal second source team from right edge
    end
    Note over U1,V1: Show five names as plain text in a panel about one fifth of video width and highlight linked player where present
    U1->>V1: Move pointer from icon into corresponding panel
    V1-->>U1: Keep panel open
    U1->>V1: Leave both icon and panel
    V1-->>U1: Close panel and retain both icons
    opt Hover again and Twitch hides overlay
        U1->>V1: Enter icon
        V1-->>U1: Reveal panel
        V1->>V1: Receive hidden visibility and clear local selection
        V1-->>U1: Hide overlay
        V1->>V1: Receive restored visibility
        V1->>S: Refresh authorized snapshot
        S-->>V1: Return current state
        V1-->>U1: Show eligible choices closed or hide unavailable roster
    end
    Note over V1,V2: Postcondition: viewer 2 keeps their own interaction state and no viewer selection is written to the service
```

### US-02/04 — Select and dismiss mobile player lists

SCR-04 and SCR-05. The mobile extension starts with two selectors and one list can be expanded at a time.

```mermaid
sequenceDiagram
    autonumber
    actor U1 as User 1
    actor U2 as User 2
    participant V1 as UI 1
    participant V2 as UI 2
    participant S as Service
    Note over V1,V2: Precondition: both viewers have authorized views of the same eligible match
    V1-->>U1: Show two source-ordered team selectors with lists closed
    V2-->>U2: Show independent team choices
    U1->>V1: Tap either team selector
    V1-->>U1: Show selected team's five names and linked-player highlight
    alt Tap other team
        U1->>V1: Select the other source-order team
        V1-->>U1: Replace current list with other team's list
    else Retap selected team or dismiss list
        U1->>V1: Retap or dismiss
        V1-->>U1: Close list and retain both selectors
    end
    Note over U1,V1: Render names as plain text in the extension area and retain source order when gameplay sides change
    U1->>V1: Close extension
    V1->>V1: Clear selection and stop polling
    V1-->>U1: End mobile roster presentation
    U1->>V1: Reopen extension
    V1->>S: Read current authorized snapshot immediately
    S-->>V1: Return current state
    alt Eligible roster
        V1-->>U1: Show both selectors with no expanded list
    else No eligible roster or unavailable state
        V1-->>U1: Show appropriate empty or failure status without team choices
    end
    Note over V1,V2: Postcondition: viewer 2 keeps their local state and viewer 1 reopens with both lists collapsed
```


### US-03/07 — Read the authorized current snapshot

SCR-01, SCR-04 and SCR-08. Joining mid-match, reloading, reopening, visibility restoration and authorization-context changes all cause an immediate read, then polling while visible.

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant V as UI
    participant X as External system
    participant S as Service
    participant D as Data store
    Note over U,V: Precondition: user opens or reloads a viewer surface in a channel context
    U->>V: Enter or reopen desktop or mobile view
    X->>V: Supply current signed channel authorization and visibility
    V->>V: Reset selection and establish read generation
    loop Immediate read and every three seconds while visible with one request in flight
        V->>S: Request current roster for authorized channel
        S->>S: Verify token signature, expiry, role and channel scope
        alt Missing, invalid, expired or mismatched authorization
            S-->>V: Deny without protected data
            V->>V: Cancel invalid context and clear previous roster
            V-->>U: Hide roster and indicate denied access as appropriate
        else Valid authorized roster-read role
            S->>S: Admit current channel within 300 reads per rolling minute
            alt Channel read quota exceeded
                S-->>V: Return retry guidance without protected data
                V->>V: Hide roster and back off polls
            else Authorized and admitted
                S->>D: Read channel link, player selection, canonical match, membership and freshness in one snapshot
                D-->>S: Return scoped effective state
                alt Eligible roster with linked player membership
                    S-->>V: Return source-ordered teams, own linked-player highlight and freshness
                    V->>V: Accept current generation and reset lists on player or match identity change
                    V-->>U: Show desktop icons or mobile selectors and reveal requested team locally
                else No eligible roster
                    S-->>V: Return scoped ordinary or unavailable state
                    V-->>U: Clear choices and any open list
                end
            end
        end
        opt Three-second read deadline expires or context changes while a read is in flight
            V->>V: Abort outstanding request, discard obsolete completion and hide old data
            V-->>U: Hide roster until a successful authorized current read
        end
    end
    Note over S,D: Read each channel through its own current link, including multiple links to one player. Channels of unrelated players remain unaffected and viewer reads never initiate provider verification
    Note over U,V: Postcondition: known gameplay is available without another lifecycle event and unauthorized or obsolete responses cannot publish
```

### US-05 — Apply terminal outcomes and newer-match precedence

SCR-01, SCR-02, SCR-03, SCR-04 and SCR-05. A terminal outcome applies match-wide. Precedence between eligible matches applies independently per player and uses verified gameplay start.

```mermaid
sequenceDiagram
    autonumber
    participant X as External system
    participant S as Service
    participant D as Data store
    participant V as UI
    actor U as User
    Note over S,D: Precondition: an earlier match is selected and may have work in flight
    S->>D: Check current work generation and claim earlier known match
    Note over S,D: persists verification claim
    S->>X: Retrieve earlier match details outside transaction
    alt Authenticated valid terminal event arrives for identified match
        X->>S: Deliver terminal notification
        S->>S: Authenticate, validate and admit event
        S->>D: Check event identity and terminal disposition
        alt Already terminal duplicate
            D-->>S: Return committed disposition without changing another match
            S-->>X: Acknowledge duplicate
        else New valid terminal event
            S->>D: Atomically record receipt, terminal tombstone and cancel due work
            Note over S,D: persists receipt, terminal lifecycle and affected selection invalidation retaining high-water
            alt Commit succeeds
                D-->>S: Confirm terminal disposition
                S-->>X: Acknowledge terminal event
            else Failed or unknown commit
                S-->>X: Return retriable failure without acknowledging acceptance
            end
        end
        X-->>S: Return delayed earlier details or provider failure
        S->>D: Reject obsolete completion when terminal mutation committed
    else Verification returns trusted terminal details
        X-->>S: Return terminal state
        S->>D: Conditionally invalidate identified match and stop due work
        Note over S,D: persists terminal tombstone and affected selection invalidation
    else Distinct eligible candidate becomes known
        X-->>S: Return earlier verification outcome
        S->>D: Apply earlier result only under current generation and domain predicates
        Note over S,D: persists earlier verification outcome when current
        S->>D: Check generation and claim due work of distinct candidate
        Note over S,D: persists candidate verification claim
        S->>X: Verify distinct match after earlier request completes
        X-->>S: Return match details with confirmed start and complete roster
        S->>D: Compare start against each player's durable high-water and current selection
        alt Strictly newer confirmed start for affected player
            S->>D: Advance only affected player's selection and high-water
            Note over S,D: persists canonical roster and per-player selection
        else Equal, older or indeterminate ordering
            S->>D: Preserve latest eligible player selection
        end
    end
    opt Late or duplicate notification for older match
        X->>S: Deliver older event
        S->>S: Authenticate, validate and admit
        S->>D: Check event identity and preserve terminal and player high-water rules
        Note over S,D: persists distinct accepted receipt and permitted coalesced work only
        S-->>X: Acknowledge after durable disposition
    end
    Note over S,X: Retry failed provider verification under the five, ten and twenty second policy
    Note over S,D: Candidate exhaustion retains inactive due-work disposition as dead-letter equivalent and active work follows the separate recovery policy
    V->>S: Refresh authorized snapshot
    S->>D: Read effective current link and selection
    D-->>S: Return current eligible roster or absence
    S-->>V: Return scoped state
    alt Current match ended
        V-->>U: Hide both choices and clear open lists
    else Newer eligible match selected
        V-->>U: Replace choices and start lists closed
    else Only older match affected
        V-->>U: Keep current eligible roster and existing local selection
    end
    Note over V,U: Postcondition: terminal and superseded rosters cannot reappear for existing or joining viewers
```

### US-06/07 — Follow the effective channel link

SCR-07, SCR-01 and SCR-04. Existing owner-authorized configuration determines the effective association. Each viewer read is scoped independently to the channel from its signed authorization.

```mermaid
sequenceDiagram
    autonumber
    actor B as User 1
    actor U as User 2
    participant C as UI 1
    participant V as UI 2
    participant S as Service
    participant D as Data store
    Note over B,C: Precondition: existing channel link identifies a player with an eligible roster
    B->>C: Open existing broadcaster configuration
    alt Cancel replacement or unlink
        C-->>B: Retain current effective association
    else Confirm replacement or unlink
        C->>S: Submit existing owner-authorized association change
        S->>S: Verify owner action, channel context and replacement proof if required
        alt Unauthorized or invalid change
            S-->>C: Reject and preserve association
        else Authorized valid change
            S->>D: Commit replacement or unlink in existing channel transaction
            Note over S,D: persists channel link replacement or removal
            alt Known successful outcome
                D-->>S: Confirm effective association
                S-->>C: Confirm configuration
            else Known failed mutation
                D-->>S: Report failure
                S-->>C: Report failure with no association change
            else Unknown outcome
                C->>S: Reconcile actual association through existing authorized read
                S->>D: Read effective saved link
                D-->>S: Return actual association
                S-->>C: Confirm reconciled association
            end
        end
    end
    V->>S: Refresh current authorized channel roster
    S->>D: Read effective link and eligible selection together
    D-->>S: Return current association and applicable match state
    alt Link removed
        S-->>V: Return unconfigured state
        V-->>U: Clear old team choices and lists
    else Replacement with known eligible match
        S-->>V: Return new player's applicable roster
        V-->>U: Replace old choices with new choices closed
    else Replacement without eligible match
        S-->>V: Return no eligible roster
        V-->>U: Clear old choices and lists
    else Effective association unchanged
        S-->>V: Return still applicable state
        V-->>U: Preserve eligible roster and local interaction
    end
    Note over S,D: Later notifications update canonical player and match state but current channel linkage controls visibility
    Note over V,S: Postcondition: every other channel continues to derive its own association, applicable roster and linked-player highlight
```


### US-07 — Reject untrusted input and invalidate contradictory rosters

SCR-08, SCR-01 and SCR-04. The service validates notification source, viewer authorization and trustworthy provider evidence at separate boundaries.

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant V as UI
    participant X as External system
    participant S as Service
    participant D as Data store
    Note over S,D: Precondition: there may already be a confirmed eligible roster
    X->>S: Deliver purported lifecycle notification
    S->>S: Authenticate configured source before parsing and validate bounded supported event
    alt Unauthenticated or malformed notification
        S->>S: Record safe operational rejection reason without raw payload or credentials
        S-->>X: Reject notification
        Note over S,D: Preserve all verified match and link state
    else Valid supported notification
        S->>S: Check independent source admission limit
        alt Source over limit
            S-->>X: Return retry guidance without accepting or mutating
        else Admitted event
            S->>D: Check normalized idempotency identity and existing terminal state
            S->>D: Commit distinct receipt and appropriate coalesced work or terminal disposition
            Note over S,D: persists accepted receipt and allowed lifecycle work
            alt Durable disposition confirmed
                S-->>X: Acknowledge accepted disposition
            else Failed or unknown commit
                S-->>X: Return retriable failure
            end
        end
    end
    opt Scheduled verification of a known candidate or active match
        S->>D: Check work generation and conditionally claim due work
        Note over S,D: persists claim
        S->>X: Retrieve match details within bounded deadline
        X-->>S: Return identified match evidence or verification failure
        alt Untrusted or mismatched details identity
            S->>D: Record verification failure and schedule bounded retry
            Note over S,D: persists failure timing and due work under active or candidate policy
        else Trusted later details with invalid team sizes, duplicate identity or missing required values
            S->>D: Conditionally invalidate roster for affected participants
            Note over S,D: persists structural invalidity without erasing player high-water
        else Trusted complete roster missing a previously selected member
            S->>D: Invalidate removed player's eligibility and retain valid membership for others
            Note over S,D: persists ordered membership and affected selection state retaining high-water
        else Trusted complete eligible roster
            S->>D: Conditionally confirm roster and member eligibility using current generation and precedence
            Note over S,D: persists canonical match, membership and player selection state
        end
        Note over S,X: Retry failures after five, ten and twenty seconds and honor provider cooldown
        alt Candidate exhausted
            S->>D: Retain exhausted candidate work as dead-letter equivalent
            Note over S,D: persists exhausted candidate disposition
        else Previously active match retry series exhausted
            S->>D: Schedule limited recovery no faster than thirty seconds
            Note over S,D: persists due time and original failure deadline
        end
    end
    U->>V: Attempt cross-channel roster read or unauthorized mutation
    V->>S: Submit request with signed channel context
    S->>S: Verify scope and action-specific role policy
    S-->>V: Deny without protected data or saved-state mutation
    V-->>U: Show denied action as appropriate
    U->>V: Return to authorized viewer surface
    V->>S: Refresh valid authorized roster
    S->>D: Read own channel's current link, membership, selection and validity
    D-->>S: Return eligible or invalidated state
    alt Still eligible confirmed roster
        S-->>V: Return complete own-channel roster only
        V-->>U: Show applicable team choices
    else Contradictory details or absent membership
        S-->>V: Return hidden roster state
        V-->>U: Clear icons, selectors and any open list
    end
    Note over V,U: Postcondition: no partial roster or another channel's data is shown
```

### US-07 — Bound temporary unavailability and recover known matches

SCR-01 through SCR-06. Grace applies only to the previously confirmed, otherwise eligible current roster and expires from the first unsuccessful verification in one continuous interruption.

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant V as UI
    participant X as External system
    participant S as Service
    participant D as Data store
    Note over S,D: Precondition: a known active match is due for verification
    S->>D: Check generation and conditionally claim active due work
    Note over S,D: persists verification claim
    S->>X: Reverify known active match with bounded deadline
    X-->>S: Return temporary unavailability or verification failure
    S->>D: Conditionally set first failure time only if interruption is new
    Note over S,D: persists first failure time, fixed 60-second deadline basis and pending retry work
    par Viewer snapshot and local expiry
        loop While authorized viewer surface is visible
            V->>S: Request current channel snapshot
            S->>D: Read current link, selection, membership, validity and effective grace
            D-->>S: Return scoped state
            alt Within original grace and otherwise eligible
                S-->>V: Return last confirmed complete roster with remaining grace and temporary status
                V->>V: Maintain conservative local expiry and current eligible selection
                V-->>U: Keep team choices available during grace
            else Ordinary unconfigured, preparing or absent match
                S-->>V: Return ordinary no-roster state
                V-->>U: Hide choices without temporary failure status
            else No eligible roster due to temporary failure or expiry
                S-->>V: Return unavailable state without roster
                V-->>U: Clear choices and any open list
            else Terminal, superseding, link or contradictory state
                S-->>V: Return effective current state with old roster excluded
                V-->>U: Clear old roster and offer only newly eligible choices closed if applicable
            end
            opt Temporary status applies
                alt Desktop native extension-menu highlight begins
                    U->>X: Highlight extension in native menu
                    X->>V: Signal highlight active
                    V-->>U: Show compact temporary-unavailability status
                    X->>V: Signal highlight ended
                    V-->>U: Hide compact status
                else Opened mobile extension
                    V-->>U: Show temporary state in mobile extension
                    opt User closes mobile extension
                        U->>V: Close mobile view
                        V->>V: Stop polling and clear local lists
                    end
                end
            end
            opt Local grace or three-second authorized-read deadline expires
                V->>V: Cancel overdue read if applicable and clear stale roster
                V-->>U: Hide choices and open lists until eligible authorized recovery
            end
        end
    and Active provider retry and recovery
        Note over S,X: Retry after five, ten and twenty seconds with one concurrent provider call and honor cooldown
        loop Active match remains potentially selected
            S->>D: Claim current due retry generation
            Note over S,D: persists retry claim
            S->>X: Reverify active match
            X-->>S: Return verification outcome
            alt Same current eligible match confirmed
                S->>D: Conditionally confirm roster and reset interruption and retry state
                Note over S,D: persists verified roster, cleared failure and next regular due time
            else Further temporary failure within retry series
                S->>D: Record failure without moving original deadline
                Note over S,D: persists retry progression and existing first failure
            else Retry series exhausted for active match
                S->>D: Commit exhausted retry series and limited recovery due time
                Note over S,D: persists exhausted attempt state and thirty-second recovery cadence, keeping original deadline
            else Trusted terminal or contradictory result
                S->>D: Invalidate affected roster immediately and stop or reschedule as eligible
                Note over S,D: persists lifecycle or structural invalidation retaining high-water
            else Obsolete generation or fully superseded match
                S->>D: Preserve current selection and stop obsolete work when appropriate
            end
        end
    end
    V->>S: Read authorized current snapshot
    alt Eligible same match recovered before expiry
        S-->>V: Return normal eligible state
        V-->>U: Resume regular display with still-valid local selection
    else Eligible match confirmed after expiry or invalidation
        S-->>V: Return newly eligible state
        V-->>U: Restore team choices with lists closed
    else Still unavailable
        S-->>V: Return unavailable state with no expired roster
        V-->>U: Keep choices hidden
    end
    Note over V,U: Postcondition: repeated failures never extend visibility and only a valid current confirmation restores eligibility
```

The exhausted active retry series transitions to durable limited recovery, as specified in ADR 0005. A permanent dead-letter termination for previously active work would contradict the accepted recovery strategy.

### User story and acceptance criterion coverage

| Requirement | Detailed runtime flow | Covered outcome or branch |
|---|---|---|
| US-01 | Discover and verify a known match | Discover via delivered event and verify through eligible gameplay or bounded exhaustion. |
| US-02 | Inspect and dismiss desktop team panels / Select and dismiss mobile player lists | Inspect either complete source-ordered team and highlight linked player. |
| US-03 | Read the authorized current snapshot | Join, reload or reopen during known gameplay without another event. |
| US-04 | Inspect and dismiss desktop team panels / Select and dismiss mobile player lists | Independent local hover, tap, dismissal and reset. |
| US-05 | Apply terminal outcomes and newer-match precedence | Clear terminal roster, prefer strictly newer confirmed match, resist old events. |
| US-06 | Follow the effective channel link | Current saved association controls roster and old-player events cannot restore it. |
| US-07 | Read the authorized current snapshot / Follow the effective channel link / Reject untrusted input and invalidate contradictory rosters / Bound temporary unavailability and recover known matches | Authorize channel reads and actions, reject input, enforce completeness and freshness. |
| AC-01 | Discover and verify a known match | Eligible ongoing confirmation automatically exposes team choices. |
| AC-01b | Discover and verify a known match | Preparation, temporary failure, retries, exhaustion, terminal outcome and later relevant event. |
| AC-02 | Discover and verify a known match | Ordinary preparation and pre-game roster stay hidden without failure status. |
| AC-03 | Inspect and dismiss desktop team panels | Initial left/right icons, lists closed. |
| AC-03b | Inspect and dismiss desktop team panels | Matching edge, source order, five plain-text nicknames, linked-player highlight and panel width. |
| AC-03c | Select and dismiss mobile player lists | Source-ordered selectors, five names, highlight and switch. |
| AC-04 | Read the authorized current snapshot | Immediate entry, reload and reopen read through known match. |
| AC-05 | Inspect and dismiss desktop team panels | Hover, move to panel, exit both, independent second viewer. |
| AC-05b | Select and dismiss mobile player lists | Tap, switch, retap, dismiss, close and reopen independently. |
| AC-06 | Apply terminal outcomes and newer-match precedence | Valid terminal event or details clears current roster including if later verification fails. |
| AC-07 | Apply terminal outcomes and newer-match precedence | Duplicate, late or obsolete delivery and terminal guard. |
| AC-07b | Apply terminal outcomes and newer-match precedence | Strictly newer gameplay start wins per player, otherwise preserve eligible selection. |
| AC-08 | Follow the effective channel link | Unlink, replacement, failure, unknown-outcome reconciliation and isolation. |
| AC-09 | Read the authorized current snapshot / Reject untrusted input and invalidate contradictory rosters | Deny unauthorized reads and mutations without exposing another channel's data. |
| AC-10 | Reject untrusted input and invalidate contradictory rosters | Reject unauthenticated or malformed input, record safe reason and preserve state. |
| AC-11 | Reject untrusted input and invalidate contradictory rosters | Reject partial or duplicate rosters, invalidate affected missing membership, restore only on eligibility. |
| AC-12 | Bound temporary unavailability and recover known matches | Quiet empty state, compact desktop highlight status and opened mobile status. |
| AC-12b | Bound temporary unavailability and recover known matches | Fixed grace, early invalidation, repeated failures and successful recovery. |
| AC-13 | Read the authorized current snapshot / Follow the effective channel link | Independent link and player membership resolution, shared source order, per-channel highlight. |

**Data-model handoff.** The runtime flows require lookup of normalized event identity, coalesced work by match and due/claim state, canonical match lifecycle and roster by match, ordered team membership, player selection and retained gameplay-start high-water by player, and current channel link by channel. Reads also need effective roster validity and freshness. Existing ADRs 0003–0005 govern transaction boundaries, retry/exhaustion and recovery. The exact schema and index selection follow in data-model. The generic participants map to the actors, extension frontend, EBS, shared store and external systems of §3 and §5.


## 7. Deployment view

Run the existing EBS as one Uvicorn process with one writing worker and one persistent SQLite database file. The asynchronous match verification loop shares the EBS lifespan, its existing HTTPX client and SQLAlchemy session factory. Apply Alembic migrations before starting the process; register new metadata, preserve the existing channel table and prove upgrade/downgrade on a copy or temporary database before hosted use. Back up the state file and preserve terminal/high-water state across restarts. The web frontend builds three static entries from one Vite package: existing broadcaster configuration, desktop video overlay and mobile viewer. Twitch hosts the two viewer paths in their corresponding surfaces.

Local acceptance uses the existing development/test entry points with synthetic signed channel tokens, a configured test webhook secret, simulated FACEIT data/clock and temporary SQLite data. Live integration uses approved HTTPS EBS address and exact allowed Twitch origins, independent server environment variables for the Twitch signing secret, existing preview secret, FACEIT API key and dedicated webhook secret. Register the authenticated callback in FACEIT App Studio for the pre-enrolled test players and match lifecycle subscription. Do not reuse the diagnostic file receiver or load its local token automatically. Hosted Twitch testing verifies both viewer paths, native highlight/visibility behavior, anonymous and identified viewer contexts, and mobile touch interaction. Real pre-enrolled matches verify provider timing and both display/clear journeys. Keep credential provisioning and deployment configuration outside frontend builds.

During shutdown stop scheduling and cancel outstanding provider I/O, leaving committed due work recoverable. At startup, replay the normalized observation journal for matching claim generations before resetting abandoned work claims, only after the single old worker has stopped. Replayed supersession records the newer high-water and fences the previous identity while the recovered match awaits fresh verification. If the observation itself was lost before durable recording, suppress potentially displaced rosters until authoritative recovery evidence resolves uncertainty. A permanent player-specific candidate fence proves independence. Emergency recovery continues no more frequently than every thirty seconds after regular candidate exhaustion, within the shared provider budget; unknown players remain hidden if the provider never supplies evidence. Incomplete or preparing details do not establish prior precedence, and a bare terminal event leaves the match terminal while recovery-only checks continue. Complete authoritative terminal membership and reliable gameplay start can reconcile affected player high-water, without publishing a roster or reviving the terminal match. Reschedule committed known matches; never discover an unknown match merely from history. A persisted active roster overdue for its scheduled verification after downtime is considered unconfirmed until rechecked, avoiding presentation of stale data during restart. Do not grant a new grace interval merely because the process restarted. Previously persisted failure deadlines remain unchanged, and valid terminal tombstones/player high-water prevent revival. A fresh previously committed current state can continue until its scheduled recheck if other eligibility still holds. Fail closed on missing feature-specific configuration.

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
