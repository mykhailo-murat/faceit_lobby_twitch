---
status: Draft
owner: "Tech Lead"
reviewers: ["Backend Lead", "Frontend Lead", "Security Lead"]
updated_at: "2026-12-21"
feature: match-roster-overlay
---

# Verification — match-roster-overlay

Local implementation evidence, supplementary to the [test plan](test-plan.md). The hosted acceptance gate remains open. All local tests used synthetic identities and credentials with disposable migrated SQLite databases and injected provider responses. Environment: Windows, Python 3.14.3, Node.js 24.14.0, FastAPI/Uvicorn, React/Vitest/jsdom. Timing samples use monotonic elapsed time; injected clocks control lifecycle and exact expiry assertions.

## Local correctness

| Area | Evidence | Result |
|---|---|---|
| Persistence and migration | `test_migrations.py`, `test_match_models.py`, intake/work/completion repositories | Upgrade 0002→0005, downgrade→0002, reapply, prior link retention, SQLite FK enforcement, metadata parity, durable deduplication, ambiguous-commit reconciliation, claim fencing and restart recovery passed. |
| Provider and callback | `test_match_details.py`, `test_match_notifications.py`, `test_match_webhook_api.py`, `test_match_verification_policy.py` | Known-ID bounded transport, complete ordered roster, trusted contradiction, terminal, optional hints, replay identity, authentication-before-body, size limit, source admission, retry/cooldown and observation window exercised. |
| Authorization and snapshot | `test_roster_authorization.py`, `test_match_roster_read.py`, `test_match_roster_api.py` | Signed viewer/moderator/owner channel scope, separate owner policy, all snapshot families, complete membership, exact grace expiry, provider-independent reads, failure closure and rate limit exercised. Runtime OpenAPI validated as 3.1. |
| Lifecycle | `test_match_acceptance.py`, `test_match_scheduler.py` | Real app, terminal race with delayed details, late and duplicate notifications, equal/newer ordering, consistent current links, replacement/unlink, contradictions, fixed first failure, recovery and durable restart. |
| Viewer controller and components | `useRosterController.test.tsx`, `DesktopRosterOverlay.test.tsx`, `MobileRosterView.test.tsx`, `RosterStatus.test.tsx` | One local read generation, hard three-second timeout with unresolved promise, obsolete response fencing, grace timer, same-current restoration and selection reset, desktop hover/focus/escape, mobile tap/switch/dismiss and independent host visibility. Status appears under native highlight on desktop and inline on mobile. |
| Integrated viewer journey | `Viewer.acceptance.test.tsx`, `match_viewer_fixture.py` | Ten independent mounted UI controllers connected to real loopback Uvicorn with 6/4 viewer distribution across two linked channels. Both desktop and mobile reached eligible state, displayed complete teams/own linked cues, kept independent lists, handled provider outage/expired grace/recovery, terminal clear, channel replacement, host close/reopen, and unlink. Cross-channel read was denied. |
| Build and regressions | Backend and frontend test suites, Ruff, ESLint, TypeScript/Vite, `uv build --offline --wheel backend` | Local gate green: 174 backend tests passed (7 opt-in tests skipped in the routine gate), 68 Vitest tests passed. Wheel built; all three production HTML entry points emitted. Existing configuration and owner authorization suites retained. Docker daemon was unavailable; Docker-dependent integration checks were non-red. SQLite and real loopback EBS integration ran directly. |

During integrated verification, additional regression tests first failed for a third faction in a match-detail response, a timestamp with invalid offset minutes, and polling after rejected authorization. The implementation was corrected and those tests passed. The integration-only T19 tests passed on their first run against the completed feature; T20 exercised the fixture after its initial missing-fixture failure.

## Measured local timing

| Scenario | Cohort and workload | Target | Observed |
|---|---|---|---|
| NF-04 / NF-07 authorized reads | 10 concurrent readers, 2 channels (6/4), 60 waves at 3-second cadence, 600 measured reads over 177.1 s; controlled match clock held stable to isolate viewer traffic | p95 ≤ 500 ms; no viewer-induced reference calls | Median 32.1 ms; p95 42.2 ms; max 58.6 ms; zero failed responses; zero additional FACEIT requests. |
| NF-05 known-match transport deadline | 6 delayed injected responses; one request every 12 s, real elapsed 72.97 s | Each attempt ≤ 10 s, one in flight | Min 9.902 s, max 9.912 s; 6/6 classified timeout; peak 1; no lingering injected provider work. |
| NF-01 eligible presentation | 10 independent local UI sessions, 5 per surface; one controlled candidate-to-eligible transition | p95 ≤ 10 s per surface | Desktop p95/max 3,020.8 ms; mobile p95/max 3,010.7 ms. |
| NF-02 desktop hover | 30 immediate interaction cycles targeting real rendered lists in jsdom | p95 ≤ 500 ms | p95 11.5 ms, max 14.7 ms. |
| NF-02 desktop exit | 30 interaction cycles | p95 ≤ 500 ms | p95 1.6 ms, max 2.3 ms. |
| NF-02 mobile tap | 30 interaction cycles | p95 ≤ 500 ms | p95 10.9 ms, max 20.4 ms. |
| NF-02 mobile dismissal | 30 interaction cycles | p95 ≤ 500 ms | p95 3.8 ms, max 4.8 ms. |
| NF-03 accepted terminal clearing | 10 independent UI sessions, 5 per surface | p95 ≤ 10 s per surface | Desktop p95/max 3,008.4 ms; mobile p95/max 3,005.0 ms. |
| NF-03 effective link replacement | 6 affected UI sessions, 3 per surface; other channel remains eligible | p95 ≤ 10 s per surface | Desktop p95/max 2,995.9 ms; mobile p95/max 2,989.7 ms. |
| NF-06 freshness | Exact injected-clock first failure +60,000 ms and browser deadline tests, integrated provider interruption and recovery | No extension beyond original deadline | Positive grace at 60,000 and 1 ms, hidden at zero; repeated failure does not extend grace. Browser's unresolved EBS read clears at three seconds; local deadline hides without waiting for another read. |
| NF-08 roster accuracy | Deterministic acceptance and boundary coverage exercised across the backend/frontend integration suites | All executed assertions pass | Passed for executed assertions, including scoped identity, team sizes/order, high-water, terminal and link changes. |

The integrated UI timing samples measure DOM state through actual local HTTP and poll intervals. Host rendering and touch behavior still require a real Twitch client. The initial implementation measurements above established representative local scenarios. The review follow-up T28 below records the extended paced viewer workloads separately.

### Reproduce local timing evidence

From the repository root in PowerShell, with the documented backend environment installed:

```powershell
$env:MATCH_LOAD_CYCLE_SECONDS = "3"
$env:MATCH_LOAD_WAVES = "60"
python -m pytest backend/tests/test_match_performance.py::test_ten_paced_roster_sessions_have_no_provider_amplification -s -q
Remove-Item Env:MATCH_LOAD_CYCLE_SECONDS, Env:MATCH_LOAD_WAVES
$env:MATCH_FULL_PROVIDER_DEADLINE = "1"
python -m pytest backend/tests/test_match_performance.py::test_six_real_provider_deadlines -s -q
Remove-Item Env:MATCH_FULL_PROVIDER_DEADLINE
npm --prefix extension run test -- src/viewer/Viewer.acceptance.test.tsx --disableConsoleIntercept
```

## Hosted acceptance and pending evidence

No hosted or live credentials were used for implementation verification. The following checks are pending before feature acceptance and release.

| Check | Evidence required | Owner |
|---|---|---|
| Hosted configuration | Approved HTTPS EBS, exact allowed origins and connection sources; independent webhook credential configured in FACEIT App Studio; three Twitch HTML entries assigned to the correct surfaces; durable migrated database and one worker. | Tech Lead |
| Live lifecycle | Two pre-enrolled linked real profiles play supported CS2 matchmaking. Capture authenticated lifecycle deliveries and actual preparation/ongoing/terminal detail states without exposing credentials. Confirm correct ordered complete player rosters and terminal clearing. | Backend Lead |
| Desktop host | Actual video overlay transparency, edge hit zones, contiguous hover, width relative to the video, independent viewers, native highlight and hide/reopen callbacks. | Frontend Lead |
| Mobile host | Hosted Twitch mobile chat/extension area, both selectors, touch targets, one expanded list, dismiss/switch, independent contexts, host close/reopen and accessibility. | Frontend Lead |
| Gameplay-start latency | Measure real gameplay-start-to-visibility and eligible-evidence-to-display timestamps. Agree the first bound with the owner and capture hosted evidence. | Tech Lead / Product Owner |
| Security and capacity | Independent security review of webhook authentication, request limits, token scopes, logging, quota and roster privacy; confirm upstream quota with approved enrollment and deployment. | Security Lead / Tech Lead |

Historical team statistics are planned under roadmap step 5. This implementation follows the approved roster-only scope of step 4. Review the committed implementation through the independent review skill before further release work.

## Review follow-up T29 — concurrent configuration latency

The unchanged ten-channel latency test reproduced the review failure against the current implementation and passed against the pre-feature baseline `0724f3a` in an isolated checkout. Baseline read/save/replace/unlink p95 was 37.5/205.0/195.0/210.4 ms; current before the correction was 29.3/42.0/50.6/1,544.7 ms. Disabling the scheduler in a diagnostic-only process measured 30.3/42.7/41.1/40.8 ms; removing only the repository lock still failed (save p95 794.5 ms). The scheduler acquired `BEGIN IMMEDIATE` even when there was no due verification work. A deterministic regression test pins the idle poll's read-only behavior; the correction probes due work before acquiring the writer lock and reselects inside the existing guarded claim transaction. WAL and durable commit semantics are preserved.

After correction the focused channel test measured read/save/replace/unlink p95 of 31.7/47.2/42.8/49.5 ms. One subsequent full suite still observed a save p95 of 1,134.4 ms. A diagnostic full-suite rerun recorded independent SQLite DDL stalls of approximately 895–1,133 ms and a 232.8 ms commit; the channel timing passed with 30.0/43.4/52.4/42.9 ms and 175 backend tests passed. These intermittent host I/O stalls remain a measurement limitation; the existing 500 ms threshold and workload are retained.

## Review follow-up T25 — real Chromium hit testing

Run `node extension/tests/desktop-geometry.mjs` using the installed Chrome/Edge or a Chromium path via the CHROME_PATH environment variable. The test launches an isolated headless profile and loopback Vite server with synthetic host/roster data, then drives the actual viewer entry with mouse movement and browser hit testing. The original code failed when the transparent strip above the icon received pointer input. After moving hit regions onto the visible trigger and panel, both source teams passed contiguous hover, transparent video pass-through and exit closure checks at an 800 × 600 viewport.

T26 extended the same Chromium test to four viewport widths. At 320, 480, 800 and 1,280 CSS px, measured outer panel widths were respectively 64, 96, 160 and 256 CSS px (20% each); the opposite trigger remained visible. Before removing the minimum, the narrowest case failed at 160 CSS px.

## Review follow-up T28 — expanded local acceptance

The expanded deterministic real-EBS journey passed in 44.6 seconds. Both mounted surfaces exercised ordinary preparation, four unsuccessful incomplete-candidate verifications and temporary status, relevant-notification recovery, fresh mid-match entry, mounted cross-channel denial and fresh authorization recovery, viewer mutation denial, active-to-preparation and active-to-contradictory invalidation, bounded grace, actual stalled HTTP response and later authorized recovery, active-to-active supersession, late and terminal old-match events, canceled preview and ambiguous committed configuration reconciliation, same-player channels, nonparticipant isolation, and fresh terminal entry. Existing focused tests pin deterministic boundaries, including durable candidate membership across migration 0006 and interruption identity across viewer closure.

The timed loads use independent disposable EBS processes and databases, synthetic credentials with a fixture-only extended expiry, real three-second browser controller polling and actual monotonic elapsed time. Reproduce the extended loads individually from the repository root:

```powershell
$env:MATCH_FULL_UI_TIMING = "1"
npm --prefix extension run test -- src/viewer/Viewer.acceptance.test.tsx -t "paced lifecycle" --disableConsoleIntercept
npm --prefix extension run test -- src/viewer/Viewer.acceptance.test.tsx -t "paced interactive" --disableConsoleIntercept
npm --prefix extension run test -- src/viewer/Viewer.acceptance.test.tsx -t "paced freshness" --disableConsoleIntercept
Remove-Item Env:MATCH_FULL_UI_TIMING
```

The three-minute ten-viewer interactive cohort passed: 613 decoded reads, zero errors, p95 read 35.6 ms (max 104.0 ms), and zero viewer-induced provider calls. Thirty paced cycles per surface measured desktop hover p95/max 20.2/26.0 ms, desktop exit 4.6/5.9 ms, mobile tap 15.9/16.1 ms and dismissal 5.9/8.0 ms.

The first two real-time NF-06 expiry trials exposed DOM removal after 60,144 ms and 60,128 ms, even with correct server interruption timing. The controller now reserves the existing 500 ms UI response budget before its conservative local deadline; the server still enforces the original fixed 60 seconds. Deterministic controller tests pin the tighter cutoff and keep new-interval recovery and same-interval deadline fencing intact. The corrected controller passed all four real 90-second NF-06 outage cohorts in 377.9 seconds. With one real stalled read in the first cohort, the other views removed their rosters at 59,487–59,604 ms and the stalled viewer cleared at 8,743 ms. Recovery before expiry maintained eligible presentation. In the recovery-after-expiry cohort, all ten viewers cleared at 59,497–59,664 ms and restored collapsed choices after fresh confirmation. Terminal invalidation at approximately 20 seconds cleared every view by 21,284 ms from the original failure. No measured expiry exceeded 60,000 ms after the render-budget correction.

The ten-minute lifecycle cohort completed 20 candidate-to-eligible, 20 accepted terminal and 20 measured link changes across ten visible desktop/mobile sessions. It exercised known eligible replacement, unlink, unrelated replacement, shared-player and nonparticipant observation, source-order/linked-player assertions, and obsolete receipts. All assertions passed, with 2,000 reads over 600.0 seconds and zero read errors. The injected provider-response delay for 20 eligible confirmations had p95 11.0 ms.

| Measurement | n per surface | Desktop p50 / p95 / max | Mobile p50 / p95 / max | Target |
|---|---:|---|---|---|
| NF-01 eligible choices | 50 | 751.7 / 2,965.8 / 3,011.0 ms | 745.9 / 1,251.2 / 2,960.3 ms | p95 ≤ 10 s |
| NF-03 terminal clear | 50 | 2,935.9 / 2,965.3 / 2,966.4 ms | 2,942.8 / 2,977.1 / 2,981.1 ms | p95 ≤ 10 s |
| NF-03 effective link change | 50 | 2,880.0 / 3,028.2 / 3,038.8 ms | 2,881.8 / 3,030.9 / 3,053.1 ms | p95 ≤ 10 s |

The timed transition measurements begin immediately before the controlled provider/owner/terminal request, providing conservative end-to-end elapsed times including local HTTP acceptance. NF-08 correctness assertions passed at every lifecycle transition. NF-06 and the extended local cohorts have passed. Actual hosted Twitch acceptance and real-player FACEIT evidence remain open as listed above. The routine backend regression gate passed with 186 passed and 7 opt-in skipped. For the final backend gate, temporary SQLite files used a disposable directory on the repository drive because the Windows system temp volume had previously shown intermittent >1 s I/O stalls. The test workload and 500 ms threshold were unchanged.

Final routine regression gate after T28: 186 backend tests passed (7 opt-in skips), 72 frontend tests passed (3 opt-in timing cohorts excluded from the routine tier and run explicitly above), Ruff and ESLint passed, TypeScript/Vite emitted all three production HTML entries, and headless Chromium confirmed both hover regions and 20% panel width at all four viewport sizes. Docker daemon unavailable under the auto integration policy. Real loopback EBS/SQLite integration ran directly.

## Review follow-up T30 and T31 — persisted identity and pending verification

T30 reproduced the older match reclaiming a shared player through the authorized roster API after restart and a revised source start. Migration 0007 persists the displaced match identity per player. Disposable upgrade, downgrade and reapply tests verify older roster membership backfill and preserve independent latest selections. The API regression confirms that shared players keep the newer match, while unaffected players retain the older match. Membership history removed before migration cannot be inferred from existing canonical data. T30 focused tests passed (24), with 188 backend and 72 frontend routine tests passing. An earlier concurrent-suite run failed the existing unlink latency gate (p95 1,569.8 ms); the unchanged test passed in the isolated full backend rerun.

T31 reproduced five stale-roster responses while the scheduler's completion write failed and SQLite remained readable. The generation-checked pending observation now supplies the original grace timestamp and immediately fences authoritative terminal, contradictory, preparation and membership-removal results. The API tests confirm unchanged unrelated channels, exact 1 ms and zero grace boundaries, original timestamp persisted after retries, recovery, stale observation rejection, deferred newer selection, and safe abandoned-claim restart. Both real viewer surfaces retained open lists during bounded grace, hid all roster controls at expiry and after an unpublished contradiction, restored closed choices after recovery, and kept new viewers hidden until fresh confirmation. The focused real-EBS frontend test passed in 17.1 seconds.

Final routine gates after T31: 196 backend tests passed (7 opt-in skips), 73 frontend tests passed (3 opt-in paced skips), Ruff and ESLint passed, and the backend wheel and all three production frontend entries built successfully. Direct real SQLite/EBS integration passed. Docker daemon unavailable under auto integration policy. The existing hosted Twitch and real-player FACEIT evidence remains pending; the prior extended local timed results are recorded in T28 above.

## Review follow-up T32 and T33 — late match ordering and restart recovery

T32 reproduced the reverse discovery order through the signed roster API: start 43 selected first, start 42 discovered later for a shared player, then the older match revised to start 44. RED returned `old` rather than `new`; the legacy backfill regression also returned no fence. Strictly older confirmed memberships now record their identity fence even when discovered late. An equal start remains indeterminate until a current trusted response establishes a strictly newer start. Migration 0008 backfills strictly older persisted canonical memberships and retains valid historical fences on downgrade. The focused 24-test gate and full 199-test backend gate passed.

T33 reproduced unpublished supersession on restart in two API scenarios (publication failure and unavailable journal write). The selected player's old roster was visible before recovery. The normalized observation now commits to the claimed work row before publication; startup replays a matching generation with its original time, durably establishes precedence and keeps the recovered eligible match hidden until fresh verification. Unaffected participants keep their old eligible match. Tests cover a second response confirming the new match, a terminal result immediately on restart, and a terminal result journaled or lost before restart. If no observation could be durably recorded, membership is unknowable; reads conservatively hide eligible rosters pending authoritative recovery evidence. Such a total recording failure can temporarily affect unrelated channels until the uncertain claim is resolved. A permanently lost observation cannot reconstruct its exact historical membership. Migration 0009 preserves existing claims and adds the observation and recovery marker with upgrade/downgrade/reapply checks.

Final routine gates after T33: backend pytest 204 passed, 7 opt-in skipped (39.17 s); frontend Vitest 73 passed, 3 opt-in skipped, 12 files (90.88 s); Ruff, ESLint, TypeScript/Vite production build and all three entry pages passed. Backend wheel built with `uv build --offline --wheel backend` (the initial no-isolation attempt lacked setuptools in the venv). `git diff --check` passed. Docker daemon unavailable under auto integration policy; real SQLite/EBS integration passed. Hosted Twitch and live enrolled FACEIT player acceptance remain pending as recorded above.

## Review follow-up T34 — terminal journal race

The signed API regression first returned the old match after a terminal callback discarded a journaled newer eligible result. Terminal intake now applies the durable observation's player precedence within the terminal receipt and fencing transaction; no roster is published for the terminal match. The regression covers duplicate callback, unaffected channel, restart and a revised old start. Focused tests: 29 passed. Backend gate: 205 passed, 7 opt-in skipped (54.16 s); Ruff and diff check passed. Docker unavailable; local SQLite/EBS integration passed.

## Review follow-up T35 — isolated emergency recovery

The owner selected fail-closed recovery when an observation is entirely lost and membership cannot be proven. A permanent per-player candidate fence now establishes independence, so an otherwise eligible unrelated channel remains available. Unresolved emergency work continues at the thirty-second recovery cadence after ordinary candidate exhaustion, respects provider admission, and resumes previously exhausted recovery on startup. Repository and signed API regressions cover four failures, no new webhook, later eligible recovery, independent players and repeated restart. Backend gate: 209 passed, 7 opt-in skipped (46.93 s); Ruff and diff check passed. Docker unavailable; real SQLite/EBS integration passed.

## Review follow-up T36 — sufficient recovery evidence

SQLite regressions reproduced stale old selection after incomplete contradictory details and after a bare terminal callback following abandonment. Unknown recovery now persists through incomplete or preparing responses and transitions to explicit recovering work once ordinary retries exhaust. A terminal event invalidates the match immediately; unresolved membership keeps recovery-only work due at thirty-second intervals, without reopening visibility. Complete trusted terminal membership and reliable start can establish player high-water, leaving the terminal match hidden and independent channel eligibility restored. Focused tests 51 passed; backend gate 212 passed, 7 opt-in skipped (51.30 s); Ruff and diff check passed. Docker unavailable; real SQLite/EBS integration passed.

## Review follow-up T37 — indeterminate full-overlap candidate

The API regression confirmed that an equal-start candidate with all ten participants matching the incumbent could never be checked again after a later event. Unselected candidates with unfenced canonical members now exhaust without permanent supersession, reopen on a genuinely later relevant notification, and observe ordinary candidate retry limits. The controls verify legacy unfenced stopped rows, permanent older-match fences, duplicates, terminal disposition, restart and corrected newer start. Existing historical fences from previous migration/backfill are retained because their original ordering cannot be reconstructed safely.

Final routine gates for T34–T37: backend pytest 216 passed, 7 opt-in skipped (57.42 s); frontend Vitest 73 passed, 3 opt-in skipped, 12 files (90.41 s); Ruff, ESLint, TypeScript/Vite production build and offline backend wheel passed. Real loopback SQLite/EBS integration passed. Docker unavailable under auto integration policy. Hosted Twitch and real enrolled FACEIT-player acceptance remain pending.

## Review follow-up T38 — terminal intake after a failed journal write

The signed API regression reproduced R18. After the scheduler observed `new` at start 43 and the journal write failed, the terminal callback restored `m` at start 42 for player A. The assertion `fixture.roster(client)["roster"] is None` failed. The journaled control passed.

Terminal intake now checks the captured observation against the current claim in the same transaction as the receipt and terminal state. The durable journal takes priority. The scheduler orders registration of provider results against terminal intake. The regression passed with and without a journal, including rollback, ambiguous commit, duplicate delivery, restart and a revised start of 44 for `m`. Player B retained `m`. Separate tests rejected stale generations and observations for another match.

Backend pytest passed 222 tests with 7 skipped in 49.06 s. Frontend Vitest passed 73 tests with 3 skipped in 94.49 s. Ruff, ESLint, TypeScript, Vite, the offline backend wheel and the Git diff check passed. Local FastAPI and SQLite integration ran directly. Docker was unavailable under the automatic integration policy. Hosted Twitch and live FACEIT acceptance remain pending.

## Review follow-up T39 — upgrade precedence

The 0006 regression returned equal and unknown memberships alongside the strictly older pair. Migration 0007 and its staged SQL now compare each candidate start with the player's confirmed high-water. Upgrade, downgrade and reapply from 0006 and 0007 preserved the older pair, the independent selection and a pre-existing equal-start fence. The signed roster API retained the incumbent across the upgrade and restart, then selected the ten-player candidate after a later notification and confirmation of a strictly newer start.

Backend pytest passed 225 tests with 7 skipped. Ruff and the diff check passed. Local FastAPI and SQLite integration ran directly. Docker was unavailable under the automatic integration policy.

## Review follow-up T40 — viewer acceptance trace

The metadata check initially reported missing AC-01, AC-01b, AC-02 and AC-07 on T17. Both T17 and T18 now list 11 criteria each in their frontmatter and tasks.json. The four added excerpts match the specification. The screen references and Viewer.acceptance.test.tsx cover both surfaces through discovery, preparation, incomplete verification and late events after replacement.

Vitest passed 73 tests with 3 skipped across 12 files. ESLint, TypeScript, Vite build and the diff check passed.

## Review follow-up T41 — Retry-After on failed match verification

Before the fix, ten regression cases failed. Invalid JSON, oversized bodies, invalid shapes, unsuccessful normalization and interrupted streams lost the 60-second interval. The scheduler started a second call at 5100 ms. The client now retains the validated interval on failures after receiving headers, including unsuccessful outcomes with membership hints.

With completion at 100 ms, the scheduler kept work due at 5100 ms, rejected starts at 5100 and 60099 ms and admitted the next start at 60100 ms. The controls covered HTTP 503, absent or invalid headers, eligible matches and configuration calls.

All 71 focused tests passed. Backend pytest passed 244 tests with 7 skipped. Ruff and the diff check passed. Local FastAPI and SQLite integration ran directly. Docker was unavailable under the automatic integration policy.
