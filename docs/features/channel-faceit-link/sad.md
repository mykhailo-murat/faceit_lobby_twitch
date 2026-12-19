---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-19"
feature_size: "M"
target_surfaces: [backend-service, web-frontend]
---

# Software Architecture Document — channel-faceit-link


## 1. Introduction and goals

**Intent.** Provide the Broadcaster with a configuration view that resolves a public FACEIT profile by nickname, confirms its CS2 eligibility and saves one durable Channel link for their Twitch channel. The selected FACEIT Player ID will enable later match tracking for pre-enrolled test players.

**Top-3 quality goals**

1. Channel-owner authorization and isolation at the backend trust boundary.
2. Durable association and predictable recovery from failed or ambiguous operations.
3. Responsive configuration under concurrent use and bounded dependency latency.

**Stakeholders**

| Role | Interest | Sign-off responsibility |
|---|---|---|
| Broadcaster | Choose, inspect, replace and unlink their own channel's FACEIT profile | Product acceptance represented by Project owner |
| Viewer | Retain a stable viewer context independently of private configuration | Product acceptance represented by Project owner |
| Tech Lead | Architectural correctness and operational feasibility | SAD approval |
| Security Lead | Review authorization and confidentiality | Security design review |

**Review resolutions approved by Project owner.**

- AC-06b preview invalidation applies to the normal configuration UI, with proof expiration requiring a new lookup. Server-side replay by the verified owner within the ten-minute validity is an accepted MVP trade-off. Each confirmation revalidates the exact FACEIT Player ID and CS2 eligibility.
- AC-10b reconciliation displays actual committed state at the moment of read. The previous mutation remains unknown after an ambiguous response and the UI offers another state check.

## 2. Constraints

**Technical**
- Python 3.14, FastAPI >=0.128,<1, SQLAlchemy >=2.0,<3, Alembic >=1.18,<2 and Uvicorn >=0.40,<1 are the established backend ranges.
- Node.js 24, TypeScript 5.9, React 19.2 and Vite 8 are the established extension toolchain.
- SQLite is the first durable store under [project ADR 0003](../../adr/0003-start-with-sqlite.md). The runtime SQLite version comes from the deployed Python environment.
- The modular monorepo and static Twitch extension views follow [project ADR 0001](../../adr/0001-use-fastapi-and-react.md) and [project ADR 0002](../../adr/0002-organize-a-modular-monorepo.md).

**Organisational**
- Size M, standard route. This is roadmap step 3 and precedes roster delivery.
- Development is approved with manually pre-enrolled test players. The effort budget and release date are unset.

**Conventions**
- Follow [CLAUDE.md](../../../CLAUDE.md). Own Channel link behavior in the channels module and isolate FACEIT integration in its adapter.
- Keep platform identifiers as opaque strings, use the application SQLAlchemy session factory, group writes in transactions and evolve schema via Alembic.
- API errors use FastAPI's `detail` field. React views use CSS Modules and shared tokens.

**Regulatory / external**
- Internal configuration consists of account-linked identifiers and confirmed public profile metadata. Protect that configuration from viewers and other channels.
- Keep FACEIT credentials server-side. Twitch extension hosting and outbound connection allowlisting constrain browser-to-backend communication.
- Automatic enrollment, FACEIT account ownership proof, match tracking, rosters and statistics are outside this increment. See [specification §3](spec.md#3-non-goals).

## 3. Context and scope

The Broadcaster configures the Twitch channel's FACEIT profile once and can later change or unlink it. The Viewer uses the existing viewer entry, with protected configuration available exclusively in the Broadcaster's verified channel context. FACEIT supplies public profile identity and CS2 information.

<!-- Brownfield scan at 86737c7: the app factory, channels router, shared SQLAlchemy Base/session factory and static React config/viewer entries exist. Configuration handlers, auth, storage and production FACEIT adapter are planned. The architecture map reflects an earlier commit. -->

| Actor or external system | Type | Interaction |
|---|---|---|
| Broadcaster | Person | Search, confirm, read, replace and unlink own Channel link |
| Viewer | Person | Existing extension viewer context and protected-configuration denial |
| Twitch Extensions | External system | Hosts extension assets and provides signed authorization tokens |
| FACEIT Data API | External system | Resolves public player identity and CS2 eligibility |

```mermaid
C4Context
    title Channel FACEIT link - System Context
    Person(broadcaster, "Broadcaster", "Configures the channel link")
    Person(viewer, "Viewer", "Uses the existing viewer entry")
    System(app, "FACEIT Lobby for Twitch", "Stores the confirmed player association")
    System_Ext(twitch, "Twitch Extensions", "Hosting and signed extension authorization")
    System_Ext(faceit, "FACEIT Data API", "Public player profiles and game eligibility")
    Rel(broadcaster, app, "Configures own channel", "HTTPS")
    Rel(viewer, app, "Uses viewer entry", "HTTPS")
    Rel(twitch, app, "Provides extension authorization", "JWT")
    Rel(app, faceit, "Resolves and revalidates public player profiles", "HTTPS")
```

The browser, token claims before verification, incoming request data and third-party response data cross trust boundaries. The EBS validates the identity and authorization before using channel-specific data, and validates provider data before storing it.



## 4. Solution strategy

1. **Target surfaces and UI architecture.** Extend the existing `backend-service` (FastAPI EBS) and `web-frontend` (static React Twitch extension). The configuration page remains a desktop-first, single client-rendered view with an inline preview and an unlink dialog, using component-local state and existing CSS Modules/shared tokens. The separate viewer entry provides the existing context for authorization testing. See [UX flows](ux-flows.md) and [project ADR 0001](../../adr/0001-use-fastapi-and-react.md).
2. **Verified channel ownership.** Pass the current Twitch Extension Helper JWT to the EBS and verify it for every private operation. Derive the channel scope from the verified claim and require the Broadcaster role. Exercise the same verifier with signed fixtures locally. See [ADR 0001](adr/0001-verify-twitch-extension-jwt.md).
3. **Atomic current-state persistence.** Store a single link per Twitch channel in SQLite and use atomic upsert and conditional delete. Keep the saved Player ID stable across nickname changes and refresh metadata on successful reconfirmation. The configuration renders authoritative state, including after an ambiguous mutation outcome. See [ADR 0002](adr/0002-store-one-current-link-per-channel.md).
4. **Bounded server-side profile verification.** The FACEIT adapter resolves nicknames and revalidates the exact Player ID on confirmation. Use a signed, channel-bound, short-lived preview proof, asynchronous provider calls with a total deadline, and per-channel rate limiting. Only a verified confirmation reaches persistence. See [ADR 0003](adr/0003-sign-expiring-profile-previews.md), [ADR 0004](adr/0004-bound-asynchronous-faceit-verification.md) and [ADR 0005](adr/0005-limit-verification-per-channel-in-memory.md).

## 5. Building block view

Use the existing modular monorepo. The EBS HTTP boundary handles authorization and maps errors, the channels module orchestrates configuration, the repository owns transactional persistence, and the FACEIT adapter encapsulates external requests and provider data mapping. The extension's configuration view owns transient selection state. Proposed file boundaries below are architectural responsibilities. The detailed interfaces and schema follow in the API and data-model stages.

```text
backend/
  app/
    main.py                             application assembly and resource lifetimes (existing)
    db.py                               shared Base and session factory conventions (existing)
    channels/
      __init__.py                       router registration (existing)
      routes.py                         protected configuration operations
      service.py                        selection, verification and mutation orchestration
      repository.py                     channel-scoped reads and atomic writes
      models.py                         Channel link mapping
      authorization.py                  Twitch JWT verification and channel scope
      selection.py                      signed profile preview proof
      rate_limit.py                     per-channel verification quota
    integrations/faceit/
      client.py                         production Data API adapter
      probe.py                          existing diagnostic probe
      webhook_probe.py                  existing standalone diagnostic receiver
  migrations/versions/                 Alembic schema revisions
extension/
  src/
    config/                             existing entry, configuration view and local state
    shared/                            shared UI components, styles and API/auth support if reused
    viewer/                            existing viewer entry
```

```mermaid
C4Container
    title Channel FACEIT link - Containers
    Person(broadcaster, "Broadcaster")
    Person(viewer, "Viewer")
    System_Ext(twitch, "Twitch Extensions", "Asset hosting and authorization")
    System_Ext(faceit, "FACEIT Data API", "Public profile resolution")
    Container_Boundary(app, "FACEIT Lobby for Twitch") {
        Container(web, "Twitch extension web frontend", "React 19 and Vite", "Configuration UI and existing viewer entry")
        Container(ebs, "Extension Backend Service (EBS)", "FastAPI and Python 3.14", "Authorization, profile verification and channel configuration")
        ContainerDb(db, "Channel link store", "SQLite and SQLAlchemy", "Durable current channel associations")
    }
    Rel(broadcaster, web, "Searches and confirms own channel link", "HTTPS")
    Rel(viewer, web, "Uses viewer entry", "HTTPS")
    Rel(twitch, web, "Hosts assets and supplies authorization JWT", "HTTPS")
    Rel(web, ebs, "Loads or changes own channel configuration", "HTTPS and JWT")
    Rel(ebs, faceit, "Looks up nickname and revalidates Player ID", "HTTPS")
    Rel(ebs, db, "Reads and atomically changes channel links", "SQLAlchemy")
```

The EBS is the only process that accesses SQLite and the FACEIT API. The configuration view is a browser client, and its saved-link display is obtained from the EBS. The existing probes remain development evidence. Future match lookup logic can consume the stable Player ID through the channels module's read interface.

## 6. Runtime view

**Critical flow 1 — Find and confirm an eligible profile (US-01, US-02, US-04)**

```mermaid
sequenceDiagram
    actor B as Broadcaster
    participant Web as Twitch extension web frontend
    participant EBS as Extension Backend Service
    participant FACEIT as FACEIT Data API
    participant DB as Channel link store
    B->>Web: Enter nickname and search
    Web->>EBS: Request exact profile lookup with current Twitch token
    EBS->>EBS: Verify owner and channel, validate input, reserve quota
    EBS->>FACEIT: Resolve trimmed nickname within deadline
    FACEIT-->>EBS: Public profile and game information
    EBS-->>Web: Canonical preview, eligibility and proof for eligible selection
    Web-->>B: Display preview
    B->>Web: Explicitly confirm current selection
    Web->>EBS: Submit selected Player ID and signed preview proof
    EBS->>EBS: Verify owner, proof, channel and quota
    EBS->>FACEIT: Revalidate selected Player ID within deadline
    FACEIT-->>EBS: Latest profile and CS2 information
    alt Matching eligible profile
        EBS->>DB: Atomically upsert confirmed link
        DB-->>EBS: Durable commit
        EBS-->>Web: Saved link
        Web-->>B: Display saved profile and enrollment prerequisite
    else Verification fails
        EBS-->>Web: Actionable verification error
        Web-->>B: Correct or retry
    end
```

Lookup and validation errors occur before any mutation. The web view discards previous preview proof immediately on edit, new search, cancellation or proof expiry and ignores late responses from superseded requests. The provider adapter verifies the returned ID and CS2 eligibility. A successful replacement or same-profile reconfirmation uses the same transactional save path. Database work starts after provider verification, with its own short-lived session in the database worker thread. The response reports success only after commit.

**Critical flow 2 — Unlink and reconcile unknown outcome (US-03, US-05)**

```mermaid
sequenceDiagram
    actor B as Broadcaster
    participant Web as Twitch extension web frontend
    participant EBS as Extension Backend Service
    participant DB as Channel link store
    B->>Web: Confirm removal of displayed Player ID
    Web->>EBS: Request unlink of confirmed Player ID
    EBS->>EBS: Verify owner and channel
    EBS->>DB: Delete only the matching channel and Player ID
    alt Same current profile or already absent
        DB-->>EBS: Committed unconfigured state
        EBS-->>Web: Unconfigured state, if response delivered
    else A different profile is current
        DB-->>EBS: Current profile preserved
        EBS-->>Web: Current state and fresh confirmation required, if response delivered
    end
    opt Response is lost or ambiguous
        Web-->>B: Outcome unknown
        Web->>EBS: Reload actual channel configuration
        EBS->>EBS: Verify owner and channel
        EBS->>DB: Read current committed state
        alt Successful read
            DB-->>EBS: Link or confirmed absence
            EBS-->>Web: Authoritative state at read
            Web-->>B: Display actual link state and keep prior outcome unknown
        else Read fails
            EBS-->>Web: Load error
            Web-->>B: Outcome unknown, retry state check
        end
    end
```

Reconciliation reports the current committed association as of the read. The prior mutation may still be executing, so configuration retains the unknown-operation indication and offers another state check after a successful or failed read. A failed or canceled action performs no mutation of its own. A stale unlink for a different current Player ID preserves that newer link and requires fresh confirmation. Profile lookup, private configuration load and every mutation use the same owner-verification boundary.

## 7. Deployment view

The local MVP runs one EBS process on the existing Uvicorn application factory, one SQLite database file on persistent storage, and the Vite configuration and viewer entries. Local automated tests use temporary databases, injected provider behavior and independently signed Twitch-shaped test JWTs. Local interactive testing uses controlled local-only fixtures. Twitch hosted testing serves the built static assets in the Twitch extension environment and directs HTTPS configuration requests to the EBS.

For hosted testing, configure the public HTTPS EBS address in Twitch's extension settings, register the permitted connection source and restrict API CORS to approved local or hosted extension origins. The deployed EBS needs its own runtime configuration for the extension secret, preview signing secret, FACEIT service key and database path. Local test configuration and credentials are isolated from hosted deployment. Use a persistent disk and apply Alembic migrations before serving the new feature.

**Monitoring**
- Measure local configuration operation durations excluding the external verification interval and provider verification duration separately.
- Observe provider timeouts, rate limiting, upstream errors, rejected authorization, SQLite busy or write failures and ambiguous outcomes. Redact secrets, raw authorization/proof tokens and unnecessary account identifiers.
- Check health and confirm that an actual configuration read works with a verified channel context during deployment verification.

**Scaling thresholds**
- Validate the specified ten independent channels locally before feature acceptance.
- One EBS worker and one writable database file form the MVP deployment limit. Any plan for more than one worker or writing replica requires review of the shared rate limiter and SQLite write topology before scaling.
- Reassess database and provider capacity using measured contention and latency in §10. Production availability and aggregate upstream quota remain pre-release questions (§11).

## 8. Crosscutting concepts

| Concept | Convention | Where defined |
|---|---|---|
| Authorization | Require valid HS256 Twitch extension JWT with signed role `broadcaster`, nonempty string `channel_id`, valid expiration and verified signature using the base64-decoded extension secret. The verified channel ID is the only persistence scope. Reject mismatched explicit channel identifiers, where a contract includes one. Viewer and other roles cannot access protected reads, lookup or mutations. | ADR 0001, spec §6.1 |
| Twitch token lifecycle | The browser obtains current token through Extension Helper's `onAuthorized` callback. Refresh token in memory when notified. If channel/role changes, discard old configuration and preview state and ignore stale requests. No browser storage of secrets or raw tokens. | ADR 0001 |
| Preview integrity | Issue signed, purpose-specific, channel-bound proof for an eligible Profile preview. Proof contains selected Player ID and expiry of ten minutes. Verify signature, purpose, expiry and scope, then revalidate exact ID and CS2 eligibility. Use a separate server-only preview secret. | ADR 0003 |
| Preview lifecycle | Component-local current selection and request generation prevent stale responses or obsolete proofs from becoming confirmable after input change, new search, cancel or proof expiry. A retained copy of a valid proof remains usable by that verified owner until expiry. Every use requires fresh provider verification. | ADR 0003, UX US-02 |
| Error handling | Preserve FastAPI `detail` convention. Distinguish malformed input, confirmed not found, ineligible or changed identity, upstream timeout/unavailability, local/provider quota, unauthorized/forbidden, stale unlink and storage failure. Map malformed or anomalous upstream responses to actionable temporary failure. | CLAUDE.md, spec AC-02 to AC-04b |
| FACEIT provider | Server-only authenticated requests, trimmed exact nickname search, canonical nickname, stable ID, validated public FACEIT link and game data containing linked CS2 account. Do not persist data until explicit successful confirmation by ID. | ADR 0003, ADR 0004 |
| Deadline and rate limits | Bound each provider verification to ten seconds end-to-end. Count outbound nickname and confirmation checks in a rolling per-channel window, ten checks per minute. Respect provider throttling and communicate retry guidance. | ADR 0004, ADR 0005 |
| Persistence and concurrency | Channel ID as unique key, no uniqueness on FACEIT Player ID. Atomic upsert, conditional unlink by channel and confirmed Player ID, current read after stale operation. Last successful commit determines current state. Use application session factory with a short transaction per write. | ADR 0002 |
| Unknown mutation outcome | Disable competing local mutation while pending. On ambiguous transport or server response, reload current persisted state and preserve the unknown-operation indication with a state-check retry option, even after a successful read. Only explicit confirmed failure reports failure. Never automatically repeat a mutation. | Spec AC-10b, UX US-03 |
| Logging and privacy | Log categories, duration and request correlation without raw tokens, confidential keys or sensitive payloads. Scope configuration responses to confirmed public display metadata and authorized channel state, and prevent inappropriate browser/intermediary caching of private responses. | Spec §6.1 |
| Enrollment | Show the same general test-phase prerequisite for all links. Enrollment status, management and match-event state are outside the configuration contract. | Spec AC-05 |
| Events | No new event bus or match-event behavior in this feature. | Spec §3 |
| Internationalisation | Configuration copy follows existing extension conventions, with screen copy finalized in the screens stage. | UX flows |

## 9. Architecture decisions

| # | Title | Status | Section |
|---|---|---|---|
| 0001 | [Verify Twitch extension JWT on each protected request](adr/0001-verify-twitch-extension-jwt.md) | Accepted | §4, §8 |
| 0002 | [Store one current link per Twitch channel](adr/0002-store-one-current-link-per-channel.md) | Accepted | §4, §5, §8 |
| 0003 | [Sign expiring profile previews](adr/0003-sign-expiring-profile-previews.md) | Accepted | §4, §6, §8 |
| 0004 | [Bound asynchronous FACEIT verification](adr/0004-bound-asynchronous-faceit-verification.md) | Accepted | §4, §7, §8 |
| 0005 | [Limit verification per channel in memory](adr/0005-limit-verification-per-channel-in-memory.md) | Accepted | §4, §7, §8 |

See the project ADRs for the existing technology, repository and datastore decisions.

## 10. Quality requirements

All numeric acceptance targets below come from [specification §6](spec.md#6-non-functional-requirements).

**QG-1 — Authorization and isolation**
- **When:** Requests originate from a verified Broadcaster or a Viewer, another channel, a tampered token, a missing token or an expired token.
- **Then:** Verified owners can act only on their own channel. Unauthorized requests cannot read private configuration, consume its lookup allowance or change either association. The same Player ID may be linked to independent channels. Confidential service credentials remain server-side.
- **How verify:** Automated positive and negative authorization tests using signed fixtures, cross-channel tests, Twitch-hosted owner and viewer exercises, and the required security review (spec §6.1). Verify the cross-channel KPI in spec §7.

**QG-2 — Integrity and recovery**
- **When:** Save, replace, reconfirm, unlink, cancel, fail, lose a response, or restart during configuration, including concurrent operations.
- **Then:** 100% of successful saves survive service restart, with one effective link per channel. 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action. Last successful recorded save wins, stale unlink preserves the newer profile and an unknown result triggers a state check.
- **How verify:** Persistence, duplicate confirmation, concurrent selection and restart tests. Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response.

**QG-3 — Local response latency and dependency timeout**
- **When:** Concurrent local configuration across independent channels, including delayed or unavailable FACEIT responses.
- **Then:** p95 ≤ 500 ms per operation, excluding the external FACEIT verification interval. FACEIT verification timeout ≤ 10 s. Support ≥ 10 concurrent channel operations in the local test environment.
- **How verify:** Parallel configuration exercise across ten independent test channels. Measure load, save, replacement and unlink separately, excluding provider verification via instrumentation. Simulate delayed and unavailable provider responses and measure time to a terminal success or actionable error. Check latency and association isolation.

## 11. Risks and technical debt

| Risk / debt | Severity | Mitigation / resolution and due | Owner |
|---|---|---|---|
| Hosted authorization integration differs from the local fixture | High | Verify real Twitch Extension Helper tokens for owner and viewer in Twitch hosted testing before feature acceptance. Architecture source and shared verifier selected in ADR 0001. | Tech Lead |
| Manual webhook enrollment blocks self-serve tracking | High | Preserve the general test prerequisite and verify automatic enrollment under roadmap step 7 before public-release verification. | Tech Lead |
| SQLite concurrent writes or persistent-disk failure | Medium | Exercise concurrent saves and restart using real temporary-file SQLite. Review backups and durable volume before hosted testing and revisit SQLite if measurements fail or scaling topology changes. | Tech Lead |
| Provider outage, unexpected schema or throttling | Medium | Enforce the deadline, validate responses, expose actionable errors and exercise fault scenarios before feature acceptance. | Tech Lead |
| A signed preview can be copied and replayed until expiry by the same authorized channel | Medium | Prevent normal UI reuse through selection invalidation, bind proof to channel and exact Player ID, revalidate each use and cover token abuse and leakage during security review before feature acceptance. | Security Lead |
| Provider quota suitability and aggregate rate | Open question | Resolve provider quota suitability before sdd:api. Provisional local policy is ten verification requests per channel per minute. Reassess aggregate provider quota before public release. | Tech Lead |
| Production availability target and measurement window | Open question | Resolve before public-release verification. Use local latency and integrity targets in spec §6 for MVP acceptance. | Tech Lead |

**Accepted debt**
- Per-channel lookup quotas are in-process and reset on restart. Review shared coordination before multi-worker deployment.
- Automatic enrollment, status verification and coverage of clubs and tournaments remain roadmap work for public release.

## 12. Glossary

The [project glossary](../../../CONTEXT.md) and [feature glossary](CONTEXT.md) are canonical.

| Term | Meaning |
|---|---|
| Broadcaster | Twitch channel owner who configures the extension |
| Viewer | Person watching a Twitch channel who can independently interact with the extension |
| Twitch channel | Broadcast channel where configuration and viewer experience belong |
| FACEIT profile | Public player identity and associated game information returned by FACEIT |
| FACEIT Player ID | Stable opaque identity used even when the player's nickname changes |
| FACEIT nickname | Human-readable name used to search for the intended profile |
| Channel link | Currently saved association between a Twitch channel and one chosen FACEIT profile |
| Pre-enrolled test player | Player included in the manual match-event subscription during development |
| CS2 eligibility | Confirmation of a linked CS2 game account |
| Profile preview | Public profile information and CS2 eligibility shown before confirmation |
| Profile selection | Particular FACEIT profile chosen before saving a channel link |
| Link state | Saved profile association or unconfigured channel |
| Match tracking availability | Whether the selected profile can currently deliver FACEIT match events to the application |
| EBS | Extension Backend Service, the FastAPI backend |
| JWT | Signed JSON Web Token, used by the Twitch Extension Helper to convey verified channel authorization |

### References

- [Twitch Extension JavaScript helper and JWT reference](https://dev.twitch.tv/docs/extensions/reference/)
- [Twitch extension development](https://dev.twitch.tv/docs/extensions/building/)
- [Twitch extension lifecycle](https://dev.twitch.tv/docs/extensions/life-cycle/)
- [FACEIT Data API](https://docs.faceit.com/api/data/)
- [SQLAlchemy SQLite dialect](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html)
