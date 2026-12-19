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

### Flow 1 — Find a FACEIT profile (US-01)

SCR-01 and SCR-02. The external-system participant is the profile provider from §5. The current authorization context is obtained by the UI as described in §8.

```mermaid
sequenceDiagram
    actor U as user
    participant I as ui
    participant S as service
    participant X as external-system

    Note over U,I: Precondition - Broadcaster has entered configuration
    U->>I: Enter nickname and request search
    I->>I: Trim outer whitespace and invalidate previous selection
    alt Trimmed nickname is empty
        I-->>U: Explain required nickname and allow correction
    else Nickname is present
        I->>S: Request exact lookup with current authorization token
        S->>S: Verify owner and channel scope and validate input
        S->>S: Atomically check and reserve quota only for authorized valid input
        alt Authorization denied
            S-->>I: Deny protected lookup
            I-->>U: Display access denied
        else Input invalid
            S-->>I: Return input correction reason
            I-->>U: Explain how to correct nickname
        else Per-channel quota exhausted
            S-->>I: Return lookup restriction and retry guidance
            I-->>U: Explain when to retry
        else Authorized valid request with quota
            S->>X: Resolve exact nickname within verification deadline
            alt Provider rejects nickname
                X-->>S: Confirm invalid nickname
                S-->>I: Return input correction reason
            else Provider confirms absent profile
                X-->>S: Return confirmed absence
                S-->>I: Return profile not found
            else Provider throttles
                X-->>S: Report rate restriction
                S-->>I: Return restriction and retry guidance
            else Provider unavailable, malformed response or timeout
                S->>S: Classify temporary failure or expired deadline
                S-->>I: Return actionable temporary failure
            else Provider returns valid profile
                X-->>S: Return identity, canonical nickname, profile link and game information
                S->>S: Validate returned profile and check CS2 eligibility
                alt CS2 account absent
                    S-->>I: Return ineligible profile preview
                else CS2 account linked
                    S->>S: Sign channel-bound selection proof with expiry
                    S-->>I: Return eligible preview and proof
                end
            end
            alt Request superseded by edit, new search, cancel or context change
                I->>I: Discard late result and keep current selection state
            else Request is current
                alt Eligible preview received
                    I-->>U: Display canonical identity, public link and CS2 eligibility for confirmation
                else Ineligible preview received
                    I-->>U: Display profile and CS2 requirement with confirmation disabled
                else Lookup error received
                    I-->>U: Display applicable correction or retry guidance
                end
            end
        end
    end
    Note over U,S: Postcondition - search changes no persisted link and only current eligible preview is confirmable
```

The exact nickname lookup is request-response at the runtime boundary. The service enforces the deadline and rolling per-channel quota in ADRs 0004 and 0005. Only an eligible profile produces a proof. Lookup errors, cancellation and superseded responses cannot change the saved association.

### Flow 2 — Confirm a channel link (US-02)

SCR-02 to SCR-01. The external-system is the profile provider. Confirmation uses the selected Player ID and its signed proof rather than repeating nickname lookup.

```mermaid
sequenceDiagram
    actor U as user
    participant I as ui
    participant S as service
    participant X as external-system
    participant D as data-store

    Note over U,I: Precondition - Broadcaster has selected a profile or is preparing a selection
    alt Nickname edited, new search started, choice canceled or proof expired
        U->>I: Change or cancel selection, or return after expiry
        I->>I: Invalidate previously displayed profile proof
        I-->>U: Require successful new lookup before confirmation
    else No current eligible selection
        U->>I: Attempt to confirm
        I-->>U: Explain requirement for eligible current preview
    else Current eligible preview
        U->>I: Explicitly confirm displayed profile
        I->>I: Disable competing local mutation while pending
        I->>S: Confirm selected Player ID with proof and current authorization
        S->>S: Verify owner, channel scope, proof signature, purpose, expiry and Player ID
        alt Invalid owner or selection proof
            S-->>I: Deny access or require a valid new preview
        else Valid proof with verified channel
            S->>S: Atomically check and reserve channel quota
            alt Quota exhausted
                S-->>I: Return restriction and retry guidance
            else Verification allowed
                S->>X: Fetch exact selected Player ID within verification deadline
                alt Profile absent, wrong identity or CS2 no longer eligible
                    X-->>S: Return absence or current profile information
                    S-->>I: Return applicable identity or eligibility failure
                else Provider timeout, unavailable, throttled or malformed response
                    S->>S: Classify temporary or restriction reason
                    S-->>I: Return actionable verification failure
                else Profile remains eligible and Player ID matches
                    X-->>S: Return verified identity and current canonical display metadata
                    S->>D: Atomically upsert channel link by verified channel ID
                    Note over S,D: persists one Channel link with selected Player ID and last confirmed public metadata
                    alt Commit confirmed
                        D-->>S: Return committed link
                        S-->>I: Return saved link
                    else Confirmed storage failure
                        D-->>S: Confirm unsuccessful transaction
                        S-->>I: Return save failure without mutation
                    end
                end
            end
        end
        alt Confirmed successful save response received
            I->>I: Replace displayed saved state with committed link
            I-->>U: Display saved link and general manual enrollment prerequisite
        else Confirmed failure received
            I-->>U: Explain denial, selection correction or retry path
        else Response lost or ambiguous
            I-->>U: Display unknown operation result
            I->>I: Enter state reconciliation in Flow 3
        end
        I->>I: Release pending UI operation state
    end
    Note over U,D: Postcondition - only verified successful commit changes this channel link and same-ID confirmation refreshes one row
```

An eligible proof retained outside the UI can be submitted by the same authorized channel within its ten-minute validity. The service verifies it and revalidates the exact Player ID and eligibility on every use (ADR 0003). The UI requires a new lookup after any normal invalidation or expiry. Save uses a single channel-keyed upsert for first link, replacement or reconfirmation. A confirmed failure preserves the saved link as far as the failed operation is concerned. The enrollment prerequisite is identical for all saved profiles and no provider enrollment call is performed. Ambiguous outcomes enter Flow 3; no mutation is automatically repeated.

### Flow 3 — Load and reconcile saved configuration (US-03)

SCR-01 and SCR-04. The external-system participant supplies the current authorization context. The profile provider is not needed for a configuration read.

```mermaid
sequenceDiagram
    actor U as user
    participant I as ui
    participant T as external-system
    participant S as service
    participant D as data-store

    Note over U,D: Precondition - persistent channel link store is available to the service across sessions and restarts
    alt Open or reopen configuration
        U->>I: Open settings
        T-->>I: Provide current signed authorization context
        I->>I: Display loading state
    else Mutation result previously lost or ambiguous
        I-->>U: Indicate prior operation outcome is unknown
        I->>I: Start state check without repeating mutation
    end
    Note over I,S: UI renders a response only when it belongs to the current authorization context
    loop Initial check or user-requested retry
        I->>S: Request current channel link with latest authorization context
        S->>S: Verify owner role, expiry, signature and channel scope
        alt Authorization denied
            S-->>I: Deny access without returning private state
            I->>I: Clear protected configuration and selection
            I-->>U: Display access denied
        else Authorized owner
            S->>D: Read current association by verified channel ID
            alt Link record exists
                D-->>S: Return committed Player ID and last confirmed display metadata
                S-->>I: Return saved link
                I-->>U: Display saved profile and general enrollment prerequisite
                Note over I,D: A later provider nickname change leaves Player ID and stored display metadata intact until reconfirmation
            else Confirmed absence
                D-->>S: Return no row for channel
                S-->>I: Return confirmed unconfigured state
                I-->>U: Display unconfigured channel
            else Storage read fails
                D-->>S: Return load failure
                S-->>I: Return actionable read error
                I-->>U: Explain load failure and offer retry
            end
            opt Prior operation outcome is unknown
                I-->>U: Keep unknown-operation indication and offer another state check
                Note over I,D: Any successful read is the committed state at that read and the previous mutation may still complete later
            end
        end
        opt Authorization context changes
            I->>I: Clear old state and discard any obsolete response
        end
    end
    Note over I,D: Postcondition - successful read displays actual committed state at read and a failed read cannot establish absence
```

The service reads by the verified Twitch channel ID and returns only the last confirmed profile or a confirmed absence. A successful reconfirmation in Flow 2 refreshes public metadata. Lookup and canceled selections never save metadata. After a lost create, replace or unlink response, state reconciliation reads current persisted configuration and keeps the earlier operation unknown, even when the read succeeds. The Broadcaster can explicitly request a fresh state check. Local test fixtures and hosted authorization use the same server verification in ADR 0001.

### Flow 4 — Replace a linked profile (US-04)

SCR-01 and SCR-02. Two UI participants represent independent configuration sessions for the same authorized channel. The external-system participant is the profile provider.

```mermaid
sequenceDiagram
    actor U as user
    participant A as ui A
    participant B as ui B
    participant S as service
    participant X as external-system
    participant D as data-store

    Note over U,D: Precondition - channel has an existing link and Broadcaster can open independent sessions
    U->>A: Start change without removing current link
    A->>S: Request replacement preview using current authorized context
    S->>X: Resolve exact nickname after owner, input and quota checks
    X-->>S: Return lookup result
    S-->>A: Return preview or applicable lookup error
    alt Lookup fails or replacement profile is ineligible
        A-->>U: Explain reason and offer correction or retry
    else Broadcaster edits, cancels or lets preview expire
        U->>A: Invalidate current selection
        A->>A: Clear proof and keep saved link display
    else Eligible replacement is explicitly confirmed
        U->>A: Confirm selection using signed preview
        A->>S: Request replacement with current authorization and proof
        S->>S: Verify owner, proof and quota
        alt Authorization, proof or quota check fails
            S-->>A: Return applicable confirmed rejection
            A-->>U: Explain correction or retry
        else Verification allowed
            S->>X: Revalidate exact replacement Player ID and CS2 eligibility
            alt Verification fails
                S-->>A: Return applicable confirmed failure
                A-->>U: Explain reason and offer correction or retry
            else Eligible replacement verified
                X-->>S: Return matching identity and current metadata
                S->>D: Upsert one current link by verified channel ID
                Note over S,D: persists replacement Channel link atomically with full verified metadata
                alt Confirmed commit
                    D-->>S: Return committed replacement
                    S-->>A: Return saved association
                    A-->>U: Display selected profile and general prerequisite
                else Confirmed storage failure
                    D-->>S: Report unsuccessful transaction
                    S-->>A: Return confirmed failure
                    A-->>U: Explain retry path and preserve existing association
                end
            end
        end
        opt Mutation response is lost or ambiguous
            A-->>U: Enter unknown result and state reconciliation in Flow 3
        end
    end
    Note over A,B: Concurrent case - both sessions already hold valid eligible previews for distinct Player IDs
    par Session A confirms
        A->>S: Submit confirmed Player ID A with proof and token
        S->>S: Verify A owner, proof and channel quota
        S->>X: Revalidate Player ID A within deadline
        X-->>S: Return verified profile A
    and Session B confirms
        B->>S: Submit confirmed Player ID B with proof and token
        S->>S: Verify B owner, proof and channel quota
        S->>X: Revalidate Player ID B within deadline
        X-->>S: Return verified profile B
    end
    Note over S,D: Example commit order - A records first and B records last
    S->>D: Atomically upsert verified profile A for channel
    Note over S,D: persists Channel link A as the current association
    D-->>S: Confirm commit A
    S-->>A: Return committed link A
    S->>D: Atomically upsert verified profile B for same channel
    Note over S,D: persists Channel link B as the sole current association
    D-->>S: Confirm commit B
    S-->>B: Return committed link B
    U->>A: Reopen configuration or check current state
    A->>S: Load link after owner verification
    S->>D: Read by verified channel ID
    D-->>S: Return link B
    S-->>A: Return current committed link
    A-->>U: Display profile B
    Note over U,D: Postcondition - one effective link remains and the last successful commit determines its identity
```

Replacement uses Flow 1 for lookup and Flow 2 for confirmation, so the existing link remains effective throughout the candidate selection. A canceled or confirmed failed operation makes no change of its own while independent successful operations may still update the channel. The concurrent case illustrates A-then-B commits. Reversing the commit order makes A current. A response from either session represents that operation's commit and does not establish that it remains the latest association. Reopening uses Flow 3 to read the current link. The saved Player ID is the input for the later match feature.

### Flow 5 — Unlink a FACEIT profile (US-05)

SCR-01 and SCR-03. The unlink confirmation binds to the FACEIT Player ID displayed when the dialog opened.

```mermaid
sequenceDiagram
    actor U as user
    participant I as ui
    participant S as service
    participant D as data-store

    Note over U,D: Precondition - Broadcaster sees a saved profile and its Player ID
    U->>I: Initiate unlink
    I-->>U: Show confirmation dialog naming the selected profile
    alt Broadcaster cancels
        U->>I: Cancel confirmation
        I->>I: Close dialog without issuing mutation
        I-->>U: Keep displayed saved link
    else Broadcaster confirms removal
        U->>I: Confirm removal of displayed Player ID
        I->>I: Disable competing local mutation while pending
        I->>S: Request unlink with confirmed Player ID and current authorization
        S->>S: Verify owner, channel scope and confirmed identity input
        alt Authorization denied or input invalid
            S-->>I: Return confirmed rejection
            I-->>U: Explain denial or correction
        else Authorized valid unlink request
            S->>D: Conditionally delete by channel ID and confirmed Player ID
            Note over S,D: persists removal of Channel link only for the verified channel and expected identity
            alt Matching row removed and commit confirmed
                D-->>S: Return committed absence
                S-->>I: Return unconfigured state
                I-->>U: Display unconfigured channel
            else No matching row
                S->>D: Read current association by channel ID in same transaction
                alt Current profile differs
                    D-->>S: Return different committed Player ID and metadata
                    S-->>I: Return stale-unlink outcome and actual link
                    I->>I: Discard stale unlink confirmation
                    I-->>U: Display current profile and require new confirmation
                else Channel already unconfigured
                    D-->>S: Return confirmed absence
                    S-->>I: Return unconfigured state
                    I-->>U: Display unconfigured channel
                end
            else Confirmed transaction failure
                D-->>S: Confirm unsuccessful transaction
                S-->>I: Return unlink failure
                I-->>U: Explain failure and offer retry
            end
        end
        opt Response is lost or ambiguous
            I-->>U: Indicate unknown operation result
            I->>I: Enter state reconciliation in Flow 3
        end
        I->>I: Release pending UI operation state
    end
    Note over U,D: Postcondition - committed unlink survives restart and a different current Player ID remains effective
```

The row predicate combines channel ID and the explicitly confirmed Player ID. A conditional delete and its no-match classification use a short consistent database transaction. A stale confirmation for profile A cannot delete a different profile B. If the channel is already unconfigured, confirmed absence is a successful no-op. A canceled or confirmed failed removal changes no link through that operation, while independent successful changes remain effective. Reopening reads persisted state via Flow 3. Later match lookups will find no selected Player ID after committed removal.

### Flow 6 — Keep channel configuration isolated (US-06)

SCR-01 and SCR-04. User A owns channel A, and user B owns channel B. Separate sessions can independently select the same FACEIT Player ID.

```mermaid
sequenceDiagram
    actor A as user A
    actor B as user B
    participant IA as ui A
    participant IB as ui B
    participant S as service
    participant D as data-store

    Note over A,D: Precondition - each Broadcaster has a valid signed owner token for their own channel
    loop Attempt each protected action against the other channel
        A->>IA: Attempt lookup, private read, create, replace or unlink for channel B
        IA->>S: Submit channel B target with channel A authorization
        S->>S: Verify signature, role, expiry and signed channel scope
        S->>S: Detect target mismatch
        S-->>IA: Deny cross-channel action without private state
        IA-->>A: Display access denied
        Note over S,D: Channel B is never read or changed and neither channel consumes provider verification quota for the denied action
    end
    A->>IA: Confirm eligible shared Player ID for channel A
    IA->>S: Request save with channel A authorization and preview proof
    S->>S: Authorize and complete successful verification as in Flow 2
    S->>D: Upsert shared Player ID under channel A key
    Note over S,D: persists Channel link for channel A
    D-->>S: Return committed link A
    S-->>IA: Return saved link A
    B->>IB: Confirm the same eligible Player ID for channel B
    IB->>S: Request save with channel B authorization and preview proof
    S->>S: Authorize and complete successful verification as in Flow 2
    S->>D: Upsert shared Player ID under channel B key
    Note over S,D: persists independent Channel link for channel B
    D-->>S: Return committed link B
    S-->>IB: Return saved link B
    alt User A successfully confirms different Player ID
        A->>IA: Replace own link
        IA->>S: Request verified replacement as in Flow 4
        S->>D: Upsert replacement under verified channel A key
        Note over S,D: persists replacement of channel A only
        D-->>S: Return committed replacement A
        S-->>IA: Return current confirmed link A
    else User A confirms unlink of own current profile
        A->>IA: Confirm own unlink
        IA->>S: Request authorized conditional unlink as in Flow 5
        S->>D: Delete expected Player ID under verified channel A key
        Note over S,D: persists removal of channel A only
        D-->>S: Return committed absence for A
        S-->>IA: Return unconfigured state for A
    end
    B->>IB: Reopen own configuration
    IB->>S: Load with channel B authorization
    S->>S: Verify owner and derive channel B scope
    S->>D: Read by verified channel B key
    D-->>S: Return unchanged shared Player ID for channel B
    S-->>IB: Return channel B configuration
    IB-->>B: Display unchanged saved association
    Note over A,D: Postcondition - every successful operation is scoped to its verified channel and shared Player ID does not create shared ownership
```

Cross-channel denial occurs before private configuration access, quota reservation or outbound verification. Any explicit requested channel scope must match the signed channel claim; where the contract has an implicit scope, the service derives it solely from that claim and cannot act on another channel through request data. The two saves use distinct channel-keyed records. Subsequent replacement or unlink of channel A cannot alter channel B even when both links originally referenced the same Player ID.

### Flow 7 — Deny unauthorized configuration access (US-07)

SCR-05 and SCR-04. The external-system participant represents the platform's signed authorization context, and the service enforces the protected configuration boundary independently of UI navigation.

```mermaid
sequenceDiagram
    actor U as user
    participant I as ui
    participant T as external-system
    participant S as service

    Note over U,I: Precondition - Viewer or other actor enters Twitch extension context
    U->>I: Open existing viewer entry
    T-->>I: Provide current authorization context if available
    I-->>U: Display existing viewer surface
    opt Actor attempts protected configuration
        U->>I: Attempt to open configuration or invoke protected action
        alt UI context lacks owner authority
            I->>I: Clear any obsolete protected state and selection
            I-->>U: Display configuration access denied
        else UI has apparent owner context
            I->>S: Request protected configuration with current token
            S->>S: Verify owner role, signature, expiry and channel scope
            alt Verification fails
                S-->>I: Deny access without configuration data
                I-->>U: Display access denied
            else Verified channel owner
                S-->>I: Continue authorized configuration read in Flow 3
                I-->>U: Open own-channel configuration
            end
        end
    end
    loop Direct protected requests by unauthorized actor
        U->>S: Attempt profile lookup, private read, create, replace or unlink
        S->>S: Verify signature, expiry, owner role and target scope
        alt Token missing, invalid or expired
            S-->>U: Deny unauthenticated action
        else Viewer or other non-owner role
            S-->>U: Deny unauthorized action
        else Owner claim belongs to a different target channel
            S-->>U: Deny cross-channel action
        end
        Note over I,S: Reject before reaching provider quota, private configuration access or mutation
    end
    Note over U,S: Postcondition - viewer interactions and every denied configuration request leave the saved link unchanged
```

The UI's viewer context is only navigation and presentation. A direct request to the service must pass the same signed owner verification for lookup, read, create, replace and unlink. The service rejects missing or invalid tokens, non-owner roles and mismatched target scopes before accessing protected data or making a provider call. A verified Broadcaster in their own channel follows the normal private configuration path. The existing viewer experience remains passive in this feature.

### Runtime coverage

The two critical-flow diagrams preceding these detailed sequences remain the design-stage overview. The detailed flows above use the generic participant vocabulary: user is the specified Broadcaster or Viewer, ui is the extension web frontend, service is the EBS, data-store is the Channel link store, and external-system denotes either the profile provider or the authorization context provider identified in the flow introduction. All new flows are request-response operations. The asynchronous implementation of outbound verification does not introduce a webhook, queue, scheduled job or background event handler in this feature.

| User story | Acceptance criterion | Runtime flow and branch |
|---|---|---|
| US-01 Find a FACEIT profile | AC-01 | Flow 1 — trim, authorized exact lookup, canonical eligible preview and public link |
| US-01 | AC-02 | Flow 1 — empty, invalid nickname and confirmed absent profile branches |
| US-01 | AC-02b | Flow 1 — local quota, provider throttle, temporary failure, malformed response and deadline branches |
| US-01 | AC-03 | Flow 1 — ineligible profile branch, confirmation disabled |
| US-02 Confirm a channel link | AC-04 | Flow 2 — verified current selection, provider revalidation by Player ID, committed upsert |
| US-02 | AC-04b | Flow 2 — identity, eligibility, quota, provider and proof failure branches |
| US-02 | AC-05 | Flow 2 — committed profile and general manual enrollment prerequisite |
| US-02 | AC-06 | Flow 2 — missing or invalid eligible selection or proof, no mutation |
| US-02 | AC-06b | Flows 1 and 2 — invalidate normal UI preview on edit, new search, cancellation or expiry, discard superseded response, verify signed proof and revalidate exact identity |
| US-02 | AC-07 | Flow 2 — channel-keyed upsert refreshes same-ID metadata without a duplicate |
| US-03 View my saved configuration | AC-08 | Flow 3 — reopen or restart, read saved link and general prerequisite |
| US-03 | AC-09 | Flows 3 and 2 — read stable Player ID and last confirmed nickname, refresh only after confirmed save |
| US-03 | AC-10 | Flow 3 — read failure and retry distinct from confirmed absence |
| US-03 | AC-10b | Flows 2, 4, 5 and 3 — ambiguous mutation response, actual state snapshot, prior unknown result and retry |
| US-04 Replace a linked profile | AC-11 | Flow 4 — verified replacement and atomic upsert, one current profile |
| US-04 | AC-12 | Flow 4 — lookup failure, ineligible selection, cancellation, failed verification or confirmed storage failure |
| US-04 | AC-13 | Flow 4 — parallel revalidation, serialized successful commits and read of the last committed link |
| US-05 Unlink a FACEIT profile | AC-14 | Flow 5 — confirmed conditional delete, persisted absence and restart read via Flow 3 |
| US-05 | AC-14b | Flow 5 — no-match branch finds different current profile and requires new confirmation |
| US-05 | AC-15 | Flow 5 — cancellation and confirmed failure, independent successful mutations preserved |
| US-06 Keep channel configuration isolated | AC-16 | Flow 6 — deny each cross-channel action before protected access or quota consumption |
| US-06 | AC-17 | Flow 6 — same Player ID under independent channel keys, replace or unlink A and read intact B |
| US-07 Maintain a trustworthy viewer context | AC-18 | Flow 7 — viewer context and direct unauthorized lookup, read or mutation denied |

Coverage result: 7 of 7 user stories and 23 of 23 acceptance criteria are represented. The user approved the flow list and each detailed runtime flow.

### Data-model handoff

- Read a Channel link by the verified Twitch channel ID (Flows 3, 4 and 6).
- Upsert one current Channel link keyed by Twitch channel ID, storing the selected opaque FACEIT Player ID and last confirmed display metadata atomically (Flows 2, 4 and 6).
- Conditionally remove by verified channel ID and expected Player ID, then read current state on a no-match result (Flows 5 and 6).
- Different channels may hold the same FACEIT Player ID. The channel key must enforce one effective association per channel.
- The selected profile proof and local quota state are transient, and profile lookup alone does not persist an association or alter saved metadata.
- No new participants, event transport or architecture decisions were needed; the detailed flows use the five accepted ADRs.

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
| Aggregate FACEIT provider quota | Open question | The Project owner confirmed the local MVP policy of ten verification requests per channel per minute at API review. The provider documents throttling but supplies no numeric quota for the relevant calls. Verify aggregate provider quota and production suitability before public-release verification. See [API sync report](contracts/api-sync-report.md). | Tech Lead |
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
