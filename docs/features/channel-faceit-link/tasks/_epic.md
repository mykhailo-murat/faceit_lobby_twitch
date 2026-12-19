# Epic — channel-faceit-link

> **Spec:** [spec.md](../spec.md) · **Design:** [sad.md](../sad.md) · **Data model:** [data-model.md](../data-model.md) · **API:** [openapi.yaml](../contracts/openapi.yaml) · **Screens:** [screens.md](../screens.md) · **ADRs:** [adr/](../adr/)

## Goal

An authorized Twitch channel owner can look up a public FACEIT profile by nickname, inspect the eligible CS2 profile, explicitly confirm it and reopen, replace or unlink the durable association. A single channel row supplies the stable Player ID for future match tracking. The configuration shows the same manual-enrollment prerequisite for every linked profile while viewers and other channels cannot read or mutate private configuration.

## Scope

- **In:** staged Alembic promotion, one channel-keyed SQLite record, authorized EBS lookup/confirmation/read/unlink, signed expiring preview proof, provider deadline and quota, desktop-first SCR-01–SCR-05 configuration/authorization states, targeted backend/frontend tests and acceptance evidence.
- **Out:** automatic match-event enrollment/status, FACEIT account sign-in and ownership proof, roster/match discovery and player stats, club/tournament coverage, public release. See [specification §3](../spec.md#3-non-goals).

## Task map

```mermaid
flowchart LR
    T1["T1 Migrate schema"]
    T2["T2 Map/upsert store"]
    T3["T3 Conditional unlink"]
    T4["T4 Twitch JWT verifier"]
    T5["T5 Preview proof"]
    T6["T6 FACEIT adapter"]
    T7["T7 Per-channel quota"]
    T8["T8 Preview service"]
    T9["T9 Confirm service"]
    T10["T10 Read/unlink service"]
    T11["T11 Wire EBS resources"]
    T12["T12 Read/preview API"]
    T13["T13 Confirm/unlink API"]
    T14["T14 Extension API/auth"]
    T15["T15 Configuration shell"]
    T16["T16 Search/preview UI"]
    T17["T17 Save/reconcile UI"]
    T18["T18 Unlink dialog"]
    T19["T19 Backend acceptance"]
    T20["T20 UI/hosted evidence"]
    T1 --> T2
    T2 --> T3
    T4 --> T5
    T4 --> T6
    T5 --> T8
    T6 --> T8
    T7 --> T8
    T2 --> T9
    T8 --> T9
    T3 --> T10
    T9 --> T10
    T10 --> T11
    T11 --> T12
    T12 --> T13
    T14 --> T15
    T15 --> T16
    T16 --> T17
    T17 --> T18
    T13 --> T19
    T18 --> T20
    T19 --> T20
```

The first wave contains T1 (migration), T4 (owner verification), T7 (local rate limit) and T14 (extension client). The provider and token-signing tasks follow the dependency update from T4, with shared dependency/lock-file edits serialized. The storage and service branch converges at T11, then the API routes are completed. UI shell, preview, confirmation and unlink tasks use the already locked API contract and form a parallel implementation lane. T19 validates the integrated backend and T20 closes the combined UI and backend acceptance lane.

## Tasks

See [tracker.md](tracker.md) for status and [tasks.json](../tasks.json) for the machine contract. All work items fit within eight working hours and have scoped automated test outcomes.

| # | Task | Layer | Blocked by | DoD (short) |
| --- | --- | --- | --- | --- |
| T1 | [Promote and verify the channel-link Alembic migration](t01-promote-channel-link-migration.md) | migration | — | Alembic migration integration tests pass on disposable SQLite for baseline upgrade, downgrade, reapply, mandatory TEXT fields and unique channel key. |
| T2 | [Map the channel-link entity and persist atomic upserts](t02-map-and-upsert-channel-link.md) | infra | T1 | Repository integration tests pass for mapped schema, atomic upsert, same-ID refresh, last-commit-wins, restart recovery and channel isolation. |
| T3 | [Implement identity-bound conditional unlink](t03-condition-channel-unlink.md) | infra | T2 | Real SQLite tests pass for conditional unlink, stale protection, already-absent result, confirmed failure and independent-channel preservation. |
| T4 | [Verify Twitch extension owner JWT and derive channel scope](t04-verify-twitch-owner-token.md) | ports | — | Authorization tests pass for valid broadcaster context, invalid JWT, wrong role and mismatched channel; all scope derives from the verified signed claim. |
| T5 | [Issue and verify expiring channel-bound profile proofs](t05-sign-and-verify-preview-proof.md) | app | T4 | Proof unit tests pass for valid ten-minute proof and every invalid, expired or mismatched case, using a separate key. |
| T6 | [Implement bounded async FACEIT profile verification](t06-bound-faceit-profile-adapter.md) | infra | T4 | Async adapter tests pass for exact lookup and revalidation, CS2 metadata, categorized provider errors, retry guidance and total verification deadline. |
| T7 | [Enforce rolling per-channel verification allowance](t07-enforce-channel-verification-quota.md) | app | — | Unit/concurrency tests pass for exactly ten attempts per rolling minute, retry interval, expiry and per-channel independence. |
| T8 | [Orchestrate nickname lookup and eligible preview issuance](t08-resolve-eligible-profile-preview.md) | app | T5, T6, T7 | Preview use-case tests pass for trimmed exact lookup, eligible proof issuance, ineligible preview, error categories and no database mutation. |
| T9 | [Revalidate selected identity and commit channel association](t09-confirm-or-replace-link.md) | app | T2, T8 | Confirmation use-case tests pass for exact-ID revalidation, atomic save/replacement/reconfirmation, and all proof/provider/commit failures leaving the saved state intact. |
| T10 | [Expose channel-scoped read and conditional unlink use cases](t10-load-and-unlink-channel-state.md) | app | T3, T9 | Read/unlink service tests pass for saved/missing/error states, committed deletion, stale conflict, and no FACEIT access. |
| T11 | [Wire channel configuration resources and protected service settings](t11-wire-config-service-lifecycle.md) | wiring | T10 | Wiring/health tests pass with isolated injected test configuration, lifecycle cleanup, fail-closed protected settings and CORS policy. |
| T12 | [Serve authorized configuration read and preview API](t12-serve-read-and-preview-endpoints.md) | ports | T11 | GET/POST contract entry-point tests pass for success, error envelope/status/headers, owner authorization, channel isolation and read/preview semantics. |
| T13 | [Serve authorized confirmation and conditional unlink API](t13-serve-confirm-and-unlink-endpoints.md) | ports | T12 | PUT/DELETE normal entry-point tests pass for all contracted outcomes, stale protection, same-ID refresh, confirmed failure and authorization boundary. |
| T14 | [Build typed extension API client and Twitch authorization lifecycle](t14-build-extension-api-and-auth-client.md) | ui | — | Vitest client/auth tests pass for four contract request shapes, token lifecycle, structured codes, stale link and ambiguous mutation handling. |
| T15 | [Compose configuration shell, state reader and access-denied views](t15-render-config-read-and-denial.md) | ui | T14 | React/Vitest interaction tests cover saved/empty/loading/read-error/auth-denied states and context changes; viewer smoke and frontend build remain green. |
| T16 | [Build nickname form and current eligible profile preview](t16-render-search-and-profile-preview.md) | ui | T15 | Vitest interaction tests pass for SCR-01 lookup states, eligible/ineligible SCR-02 preview, invalidation/expiry and late response handling. |
| T17 | [Connect explicit confirmation, replacement and actual-state recovery](t17-confirm-and-reconcile-ui.md) | ui | T16 | Vitest tests pass for confirmation/replace UI, success/enrollment notice, known failure, pending/expiry, and ambiguous response reconciliation without mutation replay. |
| T18 | [Implement identity-bound unlink dialog and stale-handling UI](t18-render-conditional-unlink-dialog.md) | ui | T17 | Dialog interaction tests pass for explicit identity-bound unlink, cancel/focus, stale and known failure, ambiguous recovery and unconfigured success. |
| T19 | [Exercise backend authorization, concurrency and persistence acceptance](t19-verify-backend-integrated-acceptance.md) | tests | T13 | Backend acceptance and performance tests pass with measured spec targets, signed negative auth cases, persistence/concurrency and no state changes from denied/failed actions. |
| T20 | [Verify full configuration journey and record acceptance evidence](t20-verify-config-end-to-end-and-hosted-checks.md) | tests | T18, T19 | Integrated frontend and repository gates pass; local fixture acceptance evidence and real provider/hosted authorization checks are recorded with actual results or a specific pending external dependency. |

20 tasks (1 migration, 3 infra, 3 ports, 5 app, 1 wiring, 5 ui, 2 tests), approximately 124 person-hours / 15.5 person-days at eight hours per day. Independent branches can proceed concurrently. Actual calendar time depends on review and environment readiness.

## Risks / Hard rules

- The verified signed Twitch channel and Broadcaster role determine every protected configuration scope, including profile lookup. Deny Viewer, invalid token and wrong-channel requests before provider quota or protected state. Confidential provider/preview secrets remain server-side and raw credentials/proofs are not logged. The required security review covers these boundaries.
- Persist at most one effective association per Twitch channel. The same stable FACEIT Player ID may be linked by multiple channels. Confirm only after exact Player ID/CS2 revalidation and durable commit. A stale unlink preserves a different current association; a confirmed failed or canceled action performs no mutation of its own.
- Per spec §6: p95 ≤ 500 ms per operation, excluding the external FACEIT verification interval, measured separately for load, save, replacement and unlink. FACEIT verification timeout ≤ 10 s. Support ≥ 10 concurrent channel operations in the local test environment. The integrity and failure preservation targets are 100%.
- The local quota is ten external verification attempts per channel per rolling minute, counting lookup and confirmation. Handle both local and provider 429; no automatic provider retries. Aggregate quota suitability and production availability are pre-release questions.
- Unknown mutation outcome requires a fresh read of committed state and preserves prior unknown-operation notice. Do not automatically repeat a mutation.
- Promote the staged migration in the migration task, using the actual live Alembic head and a disposable test database. No destructive operation against a live database is part of the test workflow.
- The screen manifest uses existing dark theme tokens and native semantic controls, and lists justified new components; no design-system document is required to start implementation. Preserve the existing viewer entry.
- The local automated fixtures use the same JWT verifier and a distinct test secret. Actual hosted owner/viewer authorization and real provider link verification must be recorded before feature acceptance. If the required hosted environment or credentials are unavailable, identify that as pending evidence. Manual FACEIT enrollment is the controlled MVP prerequisite; self-serve enrollment remains a public-release dependency.

## Traceability

Every acceptance criterion is assigned to at least one task in the machine-readable DAG. The task files carry exact AC wording, provenance-labelled upstream slices, relevant UI states, typed data/API context, scoped steps, edge cases and testable completion. Read the upstream source if it changes or contradicts an inlined slice.
