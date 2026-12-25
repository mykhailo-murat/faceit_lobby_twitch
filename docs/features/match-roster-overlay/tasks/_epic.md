# Epic — match-roster-overlay

> **Spec:** [spec.md](../spec.md) · **Design:** [sad.md](../sad.md) · **Data model:** [data-model.md](../data-model.md) · **API:** [openapi.yaml](../contracts/openapi.yaml) · **Events:** [events.md](../contracts/events.md) · **ADRs:** [adr/](../adr/) · **Screens:** [screens.md](../screens.md)

## Goal

Automatically discover and continuously verify the pre-enrolled broadcaster's known regular CS2 match. Provide complete, current channel-scoped two-team rosters on desktop Twitch edge icons and mobile selectors, with independent local interaction and bounded freshness.

## Scope

- **In:** SQLite/Alembic, shared authorization, external FACEIT lifecycle intake/details, durable canonical state and single-process scheduling, protected roster read, desktop and mobile viewer surfaces, local and hosted acceptance evidence.
- **Out:** historical player stat cards and enriched approximately 40%-wide stats panels are roadmap step 5. Current match live stats, self-serve enrollment, broader modes, unknown missed-event recovery and public release remain separate. This increment displays plain ordered nicknames in compact approximately 20%-wide desktop panels.

## Task map

```mermaid
flowchart LR
    T1["T1 Promote staged match migrations and enable SQLite FK enforcement"]
    T2["T2 Map canonical match, selection and durable work ORM entities"]
    T3["T3 Share backend Twitch claim validation and keep action-specific policies"]
    T4["T4 Normalize bounded FACEIT match-detail verification outcomes"]
    T5["T5 Validate and normalize FACEIT lifecycle notification identity"]
    T6["T6 Atomically persist event receipt, candidate work and terminal disposition"]
    T7["T7 Claim due match work and recover abandoned generations"]
    T8["T8 Implement deterministic bounded verification and admission policy"]
    T9["T9 Commit eligible roster, player precedence and failure state atomically"]
    T10["T10 Wire lifespan scheduler and independently configured match capabilities"]
    T11["T11 Resolve current channel roster in one authorized consistent snapshot"]
    T12["T12 Serve authenticated FACEIT webhook intake contract"]
    T13["T13 Serve the authorized roster read and publish match API schemas"]
    T14["T14 Share Twitch frontend authorization and package desktop and mobile entries"]
    T15["T15 Implement typed roster HTTP client and defensive response decoding"]
    T16["T16 Implement one shared viewer polling and freshness controller"]
    T17["T17 Render desktop edge icons, five-player panels and requested status"]
    T18["T18 Render mobile selectors and one expanded five-player list"]
    T19["T19 Verify integrated backend match lifecycle and local load targets"]
    T20["T20 Verify end-to-end desktop/mobile journeys and document hosted evidence"]
    T1 --> T2
    T2 --> T6
    T5 --> T6
    T2 --> T7
    T4 --> T8
    T6 --> T9
    T7 --> T9
    T8 --> T9
    T3 --> T10
    T6 --> T10
    T7 --> T10
    T8 --> T10
    T9 --> T10
    T2 --> T11
    T6 --> T11
    T9 --> T11
    T5 --> T12
    T6 --> T12
    T10 --> T12
    T3 --> T13
    T10 --> T13
    T11 --> T13
    T12 --> T13
    T14 --> T15
    T14 --> T16
    T15 --> T16
    T16 --> T17
    T16 --> T18
    T17 --> T18
    T12 --> T19
    T13 --> T19
    T17 --> T20
    T18 --> T20
    T19 --> T20
    T21["T21 Report temporary unavailability for exhausted incomplete candidates"]
    T22["T22 Record sanitized webhook rejection reasons and admission counts"]
    T23["T23 Honor upstream Retry-After on failed match verification"]
    T24["T24 Fence disproven candidate hints against late notifications"]
    T25["T25 Limit desktop roster hit regions to actual controls"]
    T26["T26 Preserve roster panel width on constrained desktop video"]
    T27["T27 Reconcile distinct provider grace interruptions across viewer closure"]
    T28["T28 Complete planned local viewer integration and timing evidence"]
    T29["T29 Diagnose and restore concurrent channel configuration latency gate"]
    T29 --> T21
    T29 --> T22
    T29 --> T23
    T29 --> T24
    T29 --> T25
    T25 --> T26
    T29 --> T27
    T21 --> T28
    T22 --> T28
    T23 --> T28
    T24 --> T28
    T26 --> T28
    T27 --> T28
    T20 --> T29
    T30["T30 Prevent partially superseded matches from reclaiming players"]
    T28 --> T30
    T31["T31 Enforce roster freshness when verification completion writes fail"]
    T28 --> T31
    T32["T32 Fence reliably older matches discovered after the latest selection"]
    T30 --> T32
    T33["T33 Recover unpublished match supersession after restart"]
    T31 --> T33
    T32 --> T33
    T34["T34 Preserve confirmed player precedence during terminal journal races"]
    T33 --> T34
    T35["T35 Bound abandoned observation recovery without blocking unrelated channels"]
    T34 --> T35
    T36["T36 Resolve recovery uncertainty only with sufficient authoritative evidence"]
    T35 --> T36
    T37["T37 Keep equal-start full-overlap candidates eligible for later verification"]
    T32 --> T37
    T36 --> T37
    T38["T38 Preserve observed precedence when journal persistence fails before terminal intake"]
    T37 --> T38
    T39["T39 Preserve equal-start candidates during upgrade from 0006"]
    T38 --> T39
    T40["T40 Align viewer task metadata with screen states and acceptance tests"]
    T17 --> T40
    T18 --> T40
    T28 --> T40
    T41["T41 Preserve Retry-After across failed match verification responses"]
    T23 --> T41
    T38 --> T41
```

## Tasks

See [tracker.md](tracker.md) for status. Machine contract: [tasks.json](../tasks.json).

| # | Task | Layer | Blocked by | DoD (short) |
|---|---|---|---|---|
| T1 | [Promote staged match migrations and enable SQLite FK enforcement](t01-promote-match-migrations.md) | migration | — | Disposable SQLite migration cycle tests prove exact staged schema, all FK/index constraints, per-connection enforcement and retained 0002 links. |
| T2 | [Map canonical match, selection and durable work ORM entities](t02-map-match-persistence-models.md) | infra | T1 | ORM-to-live-SQLite metadata parity tests pass for all seven tables and named/implicit constraints, while ChannelLink mapping remains compatible. |
| T3 | [Share backend Twitch claim validation and keep action-specific policies](t03-share-twitch-authorization.md) | domain | — | New read-policy and existing owner-policy tests pass for all signed/invalid roles and cross-channel boundaries without broadening configuration access. |
| T4 | [Normalize bounded FACEIT match-detail verification outcomes](t04-verify-faceit-match-details.md) | domain | — | Typed provider adapter tests cover eligibility, source order, terminal/preparation/contradiction and bounded failure classifications, with existing profile-provider tests green. |
| T5 | [Validate and normalize FACEIT lifecycle notification identity](t05-normalize-lifecycle-notifications.md) | domain | — | Pure notification tests prove supported/ignored/malformed distinction, deterministic replay-safe identity, optional metadata validation and safe hint extraction. |
| T6 | [Atomically persist event receipt, candidate work and terminal disposition](t06-persist-notification-intake.md) | infra | T2, T5 | Real SQLite intake integration tests prove durable deduplication, bounded candidate reopening, immediate terminal dominance and safe rollback/unknown commit. |
| T7 | [Claim due match work and recover abandoned generations](t07-claim-and-recover-verification-work.md) | infra | T2 | Disposable SQLite work tests pass for due index and CAS, stale-generation guards, abandoned recovery and persisted restart freshness gating. |
| T8 | [Implement deterministic bounded verification and admission policy](t08-bound-match-verification-policy.md) | app | T4 | Fake-clock policy tests prove all accepted observation, retry and admission bounds and the fixed first-failure rule. |
| T9 | [Commit eligible roster, player precedence and failure state atomically](t09-commit-match-verification.md) | infra | T6, T7, T8 | Guarded real-SQLite completion tests pass for atomic roster replacement, strictly newer precedence, terminal race, trust classification, membership, grace and rollback. |
| T10 | [Wire lifespan scheduler and independently configured match capabilities](t10-wire-match-scheduler-and-settings.md) | wiring | T3, T6, T7, T8, T9 | Lifespan and deterministic scheduler tests prove recoverable work, independent configuration, bounded I/O, cancellation and existing app health/config behavior. |
| T11 | [Resolve current channel roster in one authorized consistent snapshot](t11-resolve-channel-roster-snapshot.md) | app | T2, T6, T9 | Consistent real-SQLite snapshot tests pass for every state, channel isolation, current-link change, exact grace and no provider traffic. |
| T12 | [Serve authenticated FACEIT webhook intake contract](t12-serve-faceit-webhook.md) | ports | T5, T6, T10 | Webhook HTTP contract tests pass all 204 and 400/401/413/422/429/503 outcomes, durability, security order and no-store behavior. |
| T13 | [Serve the authorized roster read and publish match API schemas](t13-serve-channel-roster-api.md) | ports | T3, T10, T11, T12 | Live local FastAPI route/contract tests pass all roster snapshot and error variants, auth/quota/isolation, no provider I/O, and channel contract regressions. |
| T14 | [Share Twitch frontend authorization and package desktop and mobile entries](t14-share-viewer-auth-and-entries.md) | ui | — | Vitest auth/host lifecycle and config regressions pass. Production Vite build emits three correctly scoped HTML entries. |
| T15 | [Implement typed roster HTTP client and defensive response decoding](t15-build-roster-http-client.md) | ui | T14 | Vitest roster HTTP/decoder tests pass every typed state, negative contract/authorization case and origin/token safety. Frontend compile remains green. |
| T16 | [Implement one shared viewer polling and freshness controller](t16-control-viewer-roster-lifecycle.md) | ui | T14, T15 | Fake-timer/controller tests verify independent read and grace deadlines, backoff, visibility/generation race safety, one in-flight read and correct identity reset. |
| T17 | [Render desktop edge icons, five-player panels and requested status](t17-render-desktop-team-overlay.md) | ui | T16 | Desktop component tests pass SCR-01/02/03/06/08 states, order/highlight, contiguous hover/exit, independent viewers and host-gated status. Existing config UI remains compatible. |
| T18 | [Render mobile selectors and one expanded five-player list](t18-render-mobile-roster-view.md) | ui | T16, T17 | Mobile Vitest tests cover SCR-04/05/06/08, touch selection and collapse/reset, independent views, current eligibility and shared component regression. |
| T19 | [Verify integrated backend match lifecycle and local load targets](t19-verify-backend-match-acceptance.md) | tests | T12, T13 | Backend integration and paced load tests prove lifecycle, isolation, expiry, concurrency and p95 read target on migrated disposable SQLite with injected verification. |
| T20 | [Verify end-to-end desktop/mobile journeys and document hosted evidence](t20-verify-viewer-integration-and-hosted-checks.md) | tests | T17, T18, T19 | Integrated local EBS/viewer acceptance tests and repository gates pass, actual local latency results and real-player/hosted evidence or precise pending external verification are recorded. |
| T21 | [Report temporary unavailability for exhausted incomplete candidates](t21-initial-incomplete-candidate-exhaustion.md) | app | T29 | A real candidate with incomplete roster exhausts its bounded retries, persists temporary unavailability, shows the proper hidden/no-roster status on desktop highlight and mobile, and recovers after genuinely later evidence. Previously active contradictory details still invalidate immediately. |
| T22 | [Record sanitized webhook rejection reasons and admission counts](t22-record-webhook-dispositions.md) | ports | T29 | Forged, malformed, oversized and throttled webhook requests produce sanitized operational reason records; accepted/duplicate dispositions are recorded, overload counts are available, and no rejected request mutates verified state or leaks secrets. |
| T23 | [Honor upstream Retry-After on failed match verification](t23-honor-provider-retry-after.md) | domain | T29 | A 503 verification response with a valid Retry-After suppresses all new known-match provider starts until the minimum cooldown while retaining durable due work; malformed and absent values follow the bounded fallback policy. |
| T24 | [Fence disproven candidate hints against late notifications](t24-fence-disproven-candidate-hints.md) | infra | T29 | Once complete trusted details disprove a participant hint, a late receipt cannot cause unrelated channel candidate status. Genuine later trusted evidence can update membership and normal discovery still works. |
| T25 | [Limit desktop roster hit regions to actual controls](t25-correct-desktop-hover-hit-regions.md) | ui | T29 | Actual desktop browser pointer hit testing demonstrates uninterrupted icon-to-panel movement, closure from either element into transparent video, and no interception outside the visible controls. Existing keyboard/independence tests remain green. |
| T26 | [Preserve roster panel width on constrained desktop video](t26-preserve-desktop-panel-width.md) | ui | T25 | Browser geometry checks establish approximately one-fifth video width including panel padding at representative narrow and wide overlay dimensions, with names wrapped/scrollable and the opposite trigger visible. |
| T27 | [Reconcile distinct provider grace interruptions across viewer closure](t27-reconcile-distinct-grace-interruptions.md) | ui | T29 | A viewer reopening during a distinct second outage receives the new valid grace roster with selections closed. A continuous outage never extends its original deadline, including local failures and late responses. |
| T28 | [Complete planned local viewer integration and timing evidence](t28-complete-local-viewer-acceptance.md) | tests | T21, T22, T23, T24, T26, T27 | Both actual viewer surfaces exercise each enumerated local integration transition with correct identities, complete roster, closed stale lists, and authorization status. Run and record the remaining planned local NF workloads and gates, with precise hosted-only blockers retained. |
| T29 | [Diagnose and restore concurrent channel configuration latency gate](t29-restore-channel-concurrent-latency-gate.md) | infra | T20 | Diagnose and document baseline/current performance, preserve correct channel mutation semantics, and demonstrate the existing 500 ms p95 test passing for read, save, replace and unlink under the intended workload; full backend suite, including the previously red gate, is green. |
| T30 | [Prevent partially superseded matches from reclaiming players](t30-fence-partially-superseded-match.md) | infra | T28 | A recheck of a known older match cannot reclaim any already-superseded player even if its start timestamp is revised upward. Unaffected participants retain the old match, same-latest recovery works, and the fence survives restart. |
| T31 | [Enforce roster freshness when verification completion writes fail](t31-fence-unpublished-verification-results.md) | app | T28 | Readable storage with temporarily failing verification completion writes never exposes a roster beyond the first observed 60-second grace or after authoritative invalidation. Retrying completion preserves original time, unrelated channels remain correct, and recovery/restart behavior is safe. |
| T32 | [Fence reliably older matches discovered after the latest selection](t32-fence-late-discovered-older-match.md) | infra | T30 | Late discovery of a strictly older eligible match permanently fences its identity for affected players; equal-start candidates remain indeterminate, unaffected participants keep their roster, and legacy rows are reconciled. |
| T33 | [Recover unpublished match supersession after restart](t33-recover-unpublished-supersession.md) | infra | T31, T32 | A confirmed superseding outcome survives publication failure and restart, never re-exposes the displaced roster, preserves unrelated channels and original observation time, and obtains fresh eligibility on recovery. |
| T34 | [Preserve confirmed player precedence during terminal journal races](t34-preserve-precedence-terminal-journal.md) | infra | T33 | A real EBS regression proves that terminal intake during failed publication preserves all confirmed supersession, never publishes the terminal match, preserves unrelated channels and remains correct across duplicate delivery and restart. |
| T35 | [Bound abandoned observation recovery without blocking unrelated channels](t35-bound-isolated-abandoned-recovery.md) | infra | T34 | SQLite/EBS tests prove that an exhausted abandoned claim cannot indefinitely hide independent freshly confirmed channels, while uncertain displaced selections remain safe, provider budgets remain bounded, and recovery survives repeat restart without requiring another webhook to restore unrelated channels. |
| T36 | [Resolve recovery uncertainty only with sufficient authoritative evidence](t36-guard-recovery-evidence.md) | infra | T35 | Regression tests demonstrate that incomplete recovery responses cannot re-expose displaced rosters, enough authoritative evidence restores only appropriate eligible selections, and unrelated channels, restart safety and original grace remain correct. |
| T37 | [Keep equal-start full-overlap candidates eligible for later verification](t37-recheck-indeterminate-equal-start.md) | infra | T32, T36 | A full-overlap equal-start candidate remains unselected without permanent supersession and can be reverified on a later relevant event; strictly newer trusted evidence can advance it, while duplicate, terminal and genuinely older identities remain fenced across restart. |
| T38 | [Preserve observed precedence when journal persistence fails before terminal intake](t38-preserve-prejournal-terminal-precedence.md) | infra | T37 | Signed EBS API regression proves an authoritative newer observation survives terminal intake after a failed journal write, preserving displaced-player high-water, unrelated channels and terminal fencing across duplicate callbacks and restart. |
| T39 | [Preserve equal-start candidates during upgrade from 0006](t39-preserve-equal-start-upgrade.md) | migration | T38 | Equal starts remain eligible for rechecking after upgrade from 0006. A verified later start advances selection and existing permanent fences survive. |
| T40 | [Align viewer task metadata with screen states and acceptance tests](t40-sync-viewer-criteria.md) | ui | T17, T18, T28 | UI task metadata traces each applicable criterion to its screen state and a viewer test. Task files and the index agree. |
| T41 | [Preserve Retry-After across failed match verification responses](t41-preserve-match-retry-after.md) | domain | T23, T38 | Failed match verification retains valid upstream Retry-After through body processing and parsing. The scheduler keeps due work pending until the provider cooldown expires. |

41 tasks (2 migration, 14 infra, 5 domain, 4 app, 1 wiring, 3 ports, 9 ui, 3 tests), approximately 236 person-hours / 29.5 person-days, including review follow-ups R1–R21. Each estimate is at most one working day. Allocation and hosted environment readiness determine calendar time.

## Risks / Hard rules

- Use protected viewer reads with signed channel scope and separate read-only role policy. Callback header authentication is independent; reject malformed/unauthenticated before state mutation and never expose secrets or raw notification bodies. Existing owner-only channel-link behavior remains compatible.
- Promote staged SQLite DDL only during migration task, enable per-connection FK enforcement, preserve channel rows and test reverse/reapply. One EBS process and durable file in this increment.
- Receipt identity, durable acknowledgment, immediate terminal evidence, guarded work generations, latest reliable player start high-water and complete canonical ordered membership must survive duplicates, races, link changes and restart. No viewer-triggered provider calls. No restoration of ended/superseded history.
- Architecturally approved local provider scheduling: five-second quiet candidate checks within fifteen minutes, fifteen-second active checks, five/ten/twenty-second failure retries, active recovery no more frequently than every thirty seconds after series exhaustion, one verification in flight and thirty starts/minute. Respect cooldown. Existing configuration limit independent.
- Viewer polls every three seconds with one in-flight read, independent three-second end-to-end deadline and fixed maximum 60-second provider grace from first failed verification. Read quota 300/min/channel; webhook valid source quota 120/min/source. A valid early authoritative invalidation always wins.
- Spec quality targets: eligible-roster availability and accepted terminal/link transition p95 <= 10 s, team panel interaction and viewer-state read p95 <= 500 ms, provider attempt <= 10 s, >=10 concurrent local viewers across >=2 channels, 100% planned roster/authorization/lifecycle correctness.
- Use the screen manifest's code-mode wireframes, existing tokens and components with justified additions. Actual Twitch native menu highlight, host visibility and desktop/mobile entry behavior require hosted testing. Preserve current config UI and API.
- Hosted acceptance includes two real pre-enrolled profile journeys and actual start-to-availability measurement. End-to-end gameplay start bound and aggregate provider quota remain open; record concrete evidence or external blockers. Do not claim hosted/public release from synthetic fixtures.

## Traceability

The DAG and tasks.json map all 19 existing acceptance criteria. The self-contained task files quote the latest clarified ACs, relevant architecture/contract slices and screen states. Historical team statistics stay outside the current implementation scope. The approved follow-on concept is recorded in [the roadmap](../../../roadmap.md) and [the design image](../../../design-concepts/historical-team-stats.png).
