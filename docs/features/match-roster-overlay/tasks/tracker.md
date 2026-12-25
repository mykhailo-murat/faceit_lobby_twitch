# Tracker — match-roster-overlay

> Status of every task in the epic. `implement` updates Status and Step after each task execution.
> Status: `todo` · `in_progress` · `blocked` · `review` · `done`.
> Step: `SELECT` · `RED` · `GREEN` · `REFACTOR` · `GATE` · `REVIEW` · `COMMIT` (— before work starts).

| # | Task | Layer | Owner | Estimate | Blocked by | Status | Step |
|---|---|---|---|---|---|---|---|
| T1 | [Promote staged match migrations and enable SQLite FK enforcement](t01-promote-match-migrations.md) | migration | Backend Lead | 8h | — | done | COMMIT |
| T2 | [Map canonical match, selection and durable work ORM entities](t02-map-match-persistence-models.md) | infra | Backend Lead | 5h | T1 | done | COMMIT |
| T3 | [Share backend Twitch claim validation and keep action-specific policies](t03-share-twitch-authorization.md) | domain | Security Lead | 5h | — | done | COMMIT |
| T4 | [Normalize bounded FACEIT match-detail verification outcomes](t04-verify-faceit-match-details.md) | domain | Backend Lead | 7h | — | done | COMMIT |
| T5 | [Validate and normalize FACEIT lifecycle notification identity](t05-normalize-lifecycle-notifications.md) | domain | Backend Lead | 5h | — | done | COMMIT |
| T6 | [Atomically persist event receipt, candidate work and terminal disposition](t06-persist-notification-intake.md) | infra | Backend Lead | 7h | T2, T5 | done | COMMIT |
| T7 | [Claim due match work and recover abandoned generations](t07-claim-and-recover-verification-work.md) | infra | Backend Lead | 6h | T2 | done | COMMIT |
| T8 | [Implement deterministic bounded verification and admission policy](t08-bound-match-verification-policy.md) | app | Backend Lead | 5h | T4 | done | COMMIT |
| T9 | [Commit eligible roster, player precedence and failure state atomically](t09-commit-match-verification.md) | infra | Backend Lead | 8h | T6, T7, T8 | done | COMMIT |
| T10 | [Wire lifespan scheduler and independently configured match capabilities](t10-wire-match-scheduler-and-settings.md) | wiring | Backend Lead | 7h | T3, T6, T7, T8, T9 | done | COMMIT |
| T11 | [Resolve current channel roster in one authorized consistent snapshot](t11-resolve-channel-roster-snapshot.md) | app | Backend Lead | 7h | T2, T6, T9 | done | COMMIT |
| T12 | [Serve authenticated FACEIT webhook intake contract](t12-serve-faceit-webhook.md) | ports | Backend Lead | 6h | T5, T6, T10 | done | COMMIT |
| T13 | [Serve the authorized roster read and publish match API schemas](t13-serve-channel-roster-api.md) | ports | Backend Lead | 6h | T3, T10, T11, T12 | done | COMMIT |
| T14 | [Share Twitch frontend authorization and package desktop and mobile entries](t14-share-viewer-auth-and-entries.md) | ui | Frontend Lead | 6h | — | done | COMMIT |
| T15 | [Implement typed roster HTTP client and defensive response decoding](t15-build-roster-http-client.md) | ui | Frontend Lead | 5h | T14 | done | COMMIT |
| T16 | [Implement one shared viewer polling and freshness controller](t16-control-viewer-roster-lifecycle.md) | ui | Frontend Lead | 8h | T14, T15 | done | COMMIT |
| T17 | [Render desktop edge icons, five-player panels and requested status](t17-render-desktop-team-overlay.md) | ui | Frontend Lead | 8h | T16 | done | COMMIT |
| T18 | [Render mobile selectors and one expanded five-player list](t18-render-mobile-roster-view.md) | ui | Frontend Lead | 6h | T16, T17 | done | COMMIT |
| T19 | [Verify integrated backend match lifecycle and local load targets](t19-verify-backend-match-acceptance.md) | tests | Backend Lead | 8h | T12, T13 | done | COMMIT |
| T20 | [Verify end-to-end desktop/mobile journeys and document hosted evidence](t20-verify-viewer-integration-and-hosted-checks.md) | tests | Tech Lead | 8h | T17, T18, T19 | done | COMMIT |
| T21 | [Report temporary unavailability for exhausted incomplete candidates](t21-initial-incomplete-candidate-exhaustion.md) | app | Backend Lead | 4h | T29 | done | COMMIT |
| T22 | [Record sanitized webhook rejection reasons and admission counts](t22-record-webhook-dispositions.md) | ports | Backend Lead | 3h | T29 | done | COMMIT |
| T23 | [Honor upstream Retry-After on failed match verification](t23-honor-provider-retry-after.md) | domain | Backend Lead | 3h | T29 | done | COMMIT |
| T24 | [Fence disproven candidate hints against late notifications](t24-fence-disproven-candidate-hints.md) | infra | Backend Lead | 5h | T29 | done | COMMIT |
| T25 | [Limit desktop roster hit regions to actual controls](t25-correct-desktop-hover-hit-regions.md) | ui | Frontend Lead | 4h | T29 | done | COMMIT |
| T26 | [Preserve roster panel width on constrained desktop video](t26-preserve-desktop-panel-width.md) | ui | Frontend Lead | 2h | T25 | done | COMMIT |
| T27 | [Reconcile distinct provider grace interruptions across viewer closure](t27-reconcile-distinct-grace-interruptions.md) | ui | Frontend Lead | 5h | T29 | done | COMMIT |
| T28 | [Complete planned local viewer integration and timing evidence](t28-complete-local-viewer-acceptance.md) | tests | Tech Lead | 8h | T21, T22, T23, T24, T26, T27 | done | COMMIT |
| T29 | [Diagnose and restore concurrent channel configuration latency gate](t29-restore-channel-concurrent-latency-gate.md) | infra | Backend Lead | 5h | T20 | done | COMMIT |
| T30 | [Prevent partially superseded matches from reclaiming players](t30-fence-partially-superseded-match.md) | infra | Backend Lead | 6h | T28 | done | COMMIT |
| T31 | [Enforce roster freshness when verification completion writes fail](t31-fence-unpublished-verification-results.md) | app | Backend Lead | 7h | T28 | done | COMMIT |
| T32 | [Fence reliably older matches discovered after the latest selection](t32-fence-late-discovered-older-match.md) | infra | Backend Lead | 6h | T30 | done | COMMIT |
| T33 | [Recover unpublished match supersession after restart](t33-recover-unpublished-supersession.md) | infra | Backend Lead | 6h | T31, T32 | done | COMMIT |
| T34 | [Preserve confirmed player precedence during terminal journal races](t34-preserve-precedence-terminal-journal.md) | infra | Backend Lead | 6h | T33 | done | COMMIT |
| T35 | [Bound abandoned observation recovery without blocking unrelated channels](t35-bound-isolated-abandoned-recovery.md) | infra | Backend Lead | 8h | T34 | done | COMMIT |
| T36 | [Resolve recovery uncertainty only with sufficient authoritative evidence](t36-guard-recovery-evidence.md) | infra | Backend Lead | 5h | T35 | done | COMMIT |
| T37 | [Keep equal-start full-overlap candidates eligible for later verification](t37-recheck-indeterminate-equal-start.md) | infra | Backend Lead | 5h | T32, T36 | done | COMMIT |
| T38 | [Preserve observed precedence when journal persistence fails before terminal intake](t38-preserve-prejournal-terminal-precedence.md) | infra | Backend Lead | 6h | T37 | done | COMMIT |
| T39 | [Preserve equal-start candidates during upgrade from 0006](t39-preserve-equal-start-upgrade.md) | migration | Backend Lead | 6h | T38 | done | COMMIT |
| T40 | [Align viewer task metadata with screen states and acceptance tests](t40-sync-viewer-criteria.md) | ui | Frontend Lead | 2h | T17, T18, T28 | done | COMMIT |
| T41 | [Preserve Retry-After across failed match verification responses](t41-preserve-match-retry-after.md) | domain | Backend Lead | 3h | T23, T38 | done | COMMIT |

**Total:** 41 tasks, 236 person-hours (~29.5 person-days), including 105 hours of review follow-up estimates.
