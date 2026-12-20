---
status: Local verification passed
updated_at: "2026-12-20"
feature_size: "M"
---

# Verification — channel-faceit-link

The local implementation and automated acceptance checks passed against the real EBS and migrated SQLite storage. The external FACEIT profile checks also passed, including reruns after the review corrections. Hosted Twitch acceptance remains pending.

## Repository gates

| Gate | Result |
|---|---|
| Backend unit and SQLite integration suite | 73 passed; six full-duration verification scenarios are opt-in and passed separately (180 signed requests). |
| Frontend component, client and integrated acceptance suite | 40 passed across five test files. |
| Backend lint and frontend lint | Passed. |
| Backend wheel and frontend production build | Passed; both Twitch entry points emitted. |
| Migration | Upgrade from baseline, constraint enforcement, downgrade, reapply and startup passed on disposable SQLite. |

The dedicated rendered-UI acceptance test starts a loopback EBS with the actual authorization verifier and a migrated temporary database, using synthetic signed Twitch-shaped tokens and controlled provider responses. It exercises the actual configuration component, typed HTTP client, EBS routes, repository and selection-proof mechanism. It covers initial absence, ineligible preview, eligible save, session reopen, replacement, independent shared-player link, stale removal, ambiguous deletion before and after delivery, delayed confirmation with recheck, and persistent unknown-result notice after a later deliberate action, and viewer/cross-channel denial. The UI is rendered in a DOM harness. Hosted Twitch iframe rendering and real Helper tokens are still required for hosted acceptance.

## Local NFR evidence

The paced runs used a real disposable SQLite database, ten distinct authorized channels and controlled provider responses. Provider verification intervals were measured separately from save and replacement latency. All thresholds in [specification §6](spec.md#6-non-functional-requirements) passed.

| Requirement | Measured result | Verdict |
|---|---|---|
| p95 configuration load ≤ 500 ms | 30.7 ms across 50 reads | Pass |
| p95 initial save ≤ 500 ms | 196.9 ms across 50 saves | Pass |
| p95 replacement ≤ 500 ms | 207.1 ms across 50 replacements | Pass |
| p95 unlink ≤ 500 ms | 279.8 ms across 50 unlinks | Pass |
| Verification timeout ≤ 10 s | 9.914 s worst case across 180 authorized requests, with three ten-channel waves per lookup/confirmation and near-deadline, timeout and unavailable variants | Pass |
| Concurrent channel operations ≥ 10 | Ten simultaneous provider verifications observed in the five-minute workload | Pass |
| Association integrity 100% | 30/30 current associations persisted across three service restart rounds; both competing-commit orders and channel isolation passed | Pass |
| Failure preservation 100% | 50/50 channel cases across five paced failure/cancellation waves, including real storage failures; additional UI cancellation and reconciliation tests passed | Pass |

The first full-duration timeout test measured 10.004 s. The adapter now reserves 100 ms within the ten-second ceiling for cancellation/error handling, and the reruns passed. The short controlled timeout and provider-unavailable cases also passed. The independent review expanded the full-duration matrix to six authorized EBS/SQLite scenarios (lookup and confirmation with near-deadline success, timeout and unavailable provider), each with three waves of ten distinct channels and quota reset between waves. All 180 verifications passed their expected classification; reads proved the prior association was preserved for failed confirmation and all lookups. The matrix completed in 123.82 s after the final review corrections. The final corrected five-minute latency run finished in 301.08 s, the three-minute integrity run in 181.01 s, and the five-minute failure-preservation run in 301.21 s. The Docker-backed gate is unavailable on this host. This feature's native SQLite integration checks ran against a real database engine.

Reproduce the paced checks from the repository root with the backend virtual environment active:

```powershell
$env:CHANNEL_LOAD_CYCLE_SECONDS = '60'
$env:CHANNEL_FULL_DEADLINE = '1'
python -m pytest backend/tests/test_channel_performance.py -q -s
Remove-Item Env:CHANNEL_LOAD_CYCLE_SECONDS, Env:CHANNEL_FULL_DEADLINE

$env:CHANNEL_INTEGRITY_CYCLE_SECONDS = '60'
python -m pytest backend/tests/test_channel_acceptance.py -k three_restarts -q -s
Remove-Item Env:CHANNEL_INTEGRITY_CYCLE_SECONDS

$env:CHANNEL_FAILURE_CYCLE_SECONDS = '60'
python -m pytest backend/tests/test_channel_acceptance.py -k failure_waves -q -s
Remove-Item Env:CHANNEL_FAILURE_CYCLE_SECONDS
```

## Real FACEIT provider verification

Read-only Data API lookup and exact Player ID revalidation succeeded using the already-authorized local service key. Each eligible profile was confirmed, read and unlinked in an ephemeral local database. No webhook enrollment or hosted channel state was modified.

| Profile | Enrollment context | Result |
|---|---|---|
| aIaska- | Pre-enrolled test player | Eligible lookup, exact ID revalidation, local commit/read/unlink passed |
| -Thunder- | Pre-enrolled test player | Eligible lookup, exact ID revalidation, local commit/read/unlink passed |
| MsL-ZenTrix- | Roster participant outside the two-profile static test subscription | Eligible lookup, exact ID revalidation, local commit/read/unlink passed |

The UI's general manual-enrollment notice is identical for every linked fixture, irrespective of enrollment. The planned feature does not query per-profile enrollment or change subscriptions.

## Hosted acceptance and release dependencies

- **Pending:** Real Twitch Extension Helper owner and viewer tokens in a configured hosted extension; the workspace had no configured Twitch extension secret, preview signing secret, permitted extension origin or hosted EBS origin. Configure the approved test extension, HTTPS EBS, persistent migrated database and runtime credentials, then verify the owner and viewer paths and actual hosted iframe rendering. See [local and hosted configuration instructions](../../../CLAUDE.md).
- **Pending:** Independent [security design review](sad.md#8-crosscutting-concepts) of the implemented trust boundaries and configuration, followed by the SDD review stage.
- **Public release prerequisites:** Supported automatic FACEIT player enrollment/removal (roadmap step 7), aggregate provider quota adequacy, and production availability targets/measurement window. These remain tracked in [specification §8](spec.md#8-open-questions) and [roadmap](../../roadmap.md).

Local acceptance is verified. Hosted acceptance and public release are outstanding.
