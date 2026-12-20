# Tracker — channel-faceit-link

> Status of every task in the epic. `implement` updates Status and Step after every subagent it runs and commits them with the task.
> Status: `todo` · `in_progress` · `blocked` · `review` · `done`.
> Step: `SELECT` · `RED` · `GREEN` · `REFACTOR` · `GATE` · `REVIEW` · `COMMIT`. A blocked row carries its exact reason.

| # | Task | Layer | Owner | Estimate | Blocked by | Status | Step |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | [Promote and verify the channel-link Alembic migration](t01-promote-channel-link-migration.md) | migration | Backend Lead | 4h | — | done | COMMIT |
| T2 | [Map the channel-link entity and persist atomic upserts](t02-map-and-upsert-channel-link.md) | infra | Backend Lead | 7h | T1 | done | COMMIT |
| T3 | [Implement identity-bound conditional unlink](t03-condition-channel-unlink.md) | infra | Backend Lead | 4h | T2 | done | COMMIT |
| T4 | [Verify Twitch extension owner JWT and derive channel scope](t04-verify-twitch-owner-token.md) | ports | Backend Lead | 6h | — | done | COMMIT |
| T5 | [Issue and verify expiring channel-bound profile proofs](t05-sign-and-verify-preview-proof.md) | app | Backend Lead | 4h | T4 | done | COMMIT |
| T6 | [Implement bounded async FACEIT profile verification](t06-bound-faceit-profile-adapter.md) | infra | Backend Lead | 8h | T4 | done | COMMIT |
| T7 | [Enforce rolling per-channel verification allowance](t07-enforce-channel-verification-quota.md) | app | Backend Lead | 4h | — | done | COMMIT |
| T8 | [Orchestrate nickname lookup and eligible preview issuance](t08-resolve-eligible-profile-preview.md) | app | Backend Lead | 5h | T5, T6, T7 | done | COMMIT |
| T9 | [Revalidate selected identity and commit channel association](t09-confirm-or-replace-link.md) | app | Backend Lead | 7h | T2, T8 | done | COMMIT |
| T10 | [Expose channel-scoped read and conditional unlink use cases](t10-load-and-unlink-channel-state.md) | app | Backend Lead | 4h | T3, T9 | done | COMMIT |
| T11 | [Wire channel configuration resources and protected service settings](t11-wire-config-service-lifecycle.md) | wiring | Backend Lead | 6h | T10 | done | COMMIT |
| T12 | [Serve authorized configuration read and preview API](t12-serve-read-and-preview-endpoints.md) | ports | Backend Lead | 8h | T11 | done | COMMIT |
| T13 | [Serve authorized confirmation and conditional unlink API](t13-serve-confirm-and-unlink-endpoints.md) | ports | Backend Lead | 7h | T12 | done | COMMIT |
| T14 | [Build typed extension API client and Twitch authorization lifecycle](t14-build-extension-api-and-auth-client.md) | ui | Frontend Lead | 7h | — | done | COMMIT |
| T15 | [Compose configuration shell, state reader and access-denied views](t15-render-config-read-and-denial.md) | ui | Frontend Lead | 8h | T14 | done | COMMIT |
| T16 | [Build nickname form and current eligible profile preview](t16-render-search-and-profile-preview.md) | ui | Frontend Lead | 7h | T15 | done | COMMIT |
| T17 | [Connect explicit confirmation, replacement and actual-state recovery](t17-confirm-and-reconcile-ui.md) | ui | Frontend Lead | 8h | T16 | done | COMMIT |
| T18 | [Implement identity-bound unlink dialog and stale-handling UI](t18-render-conditional-unlink-dialog.md) | ui | Frontend Lead | 6h | T17 | done | COMMIT |
| T19 | [Exercise backend authorization, concurrency and persistence acceptance](t19-verify-backend-integrated-acceptance.md) | tests | QA Lead | 8h | T13 | done | COMMIT |
| T20 | [Verify full configuration journey and record acceptance evidence](t20-verify-config-end-to-end-and-hosted-checks.md) | tests | QA Lead | 6h | T18, T19 | done | COMMIT |

**Total:** 20 tasks, approximately 124 person-hours / 15.5 person-days.
