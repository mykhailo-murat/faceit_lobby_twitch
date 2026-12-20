---
status: Accepted
owner: "Project owner"
reviewers: ["Implementing engineer", "Tech Lead", "Security Lead"]
updated_at: "2026-12-19"
feature_size: "M"
---

# Test plan — channel-faceit-link

Verify that a Twitch channel owner can select, confirm, read, replace and remove a durable FACEIT profile association, including isolated authorization, reliable failure recovery and the manual enrollment prerequisite.

Sources: [specification](spec.md) §5–6, [runtime flows](sad.md#6-runtime-view), [data model](data-model.md), [API contract](contracts/openapi.yaml), [ADRs](adr/), [UX flows](ux-flows.md) and [screen states](screens.md). The Project owner approved the test levels and integration/NFR strategy.

## Levels

| Level | Scope | Strategy |
|---|---|---|
| unit | Input, eligibility, identity, token/proof and quota rules. | Isolate pure rules with deterministic data and an injected clock. |
| integration | EBS, channel link repository, migrations and provider adapter. | Exercise the actual service and real ephemeral SQLite store; control external responses at the transport boundary. |
| contract | Frontend–EBS, Twitch–EBS and EBS–FACEIT boundaries. | Check actual request construction, response decoding and error shapes against the accepted contract and verified provider/authentication fixtures. |
| e2e-through-UI | Complete broadcaster and viewer journeys through the rendered extension. | Drive the actual configuration and viewer entry points through the real EBS and disposable store with controlled external authorities. |
| component | Configuration states, preview lifecycle, notices, unlink dialog and viewer entry. | Exercise isolated UI states, interactions, accessibility and request lifecycle using controlled boundary responses. |
| load | Numeric requirements in spec §6. | Use the existing generic load capability against the local EBS and disposable store; control provider delay and measure concurrency, latency and integrity. |

<!-- N/A: standalone e2e is covered by e2e-through-UI. -->
<!-- N/A: visual-regression; screens.md supplies behavior and wireframes, and the feature has no approved image baseline. -->

## AC coverage

| AC (spec.md §5) | Test name (intent-based) | Level | Expected outcome |
|---|---|---|---|
| AC-01 | Nickname is trimmed and resolved exactly to a canonical preview | unit + contract + e2e-through-UI | Search with outer whitespace sends the exact trimmed nickname; SCR-02 shows the provider's canonical nickname, public URL and CS2 eligibility, with an explicit confirmation action and no saved-state change. |
| AC-02 | Empty, rejected and absent nicknames permit correction | unit + contract + component | Empty or whitespace-only input never triggers lookup; provider-rejected format and confirmed absence have distinct messages, allow correction and keep the existing link. |
| AC-02b | Temporary lookup failure or restriction permits retry | contract + component | Unavailability, timeout, malformed response, provider throttling and local quota exhaustion each receive applicable retry guidance; confirmed absence alone displays profile-not-found. Saved state is preserved. |
| AC-03 | Ineligible profile cannot be confirmed | unit + contract + component | A resolved profile without linked CS2 is shown as ineligible, has no eligible proof and cannot be confirmed; the linked-account requirement is visible. |
| AC-04 | Explicit confirmation verifies the exact player and commits durably | integration + contract + e2e-through-UI | Confirmation queries the selected Player ID, validates matching identity and current CS2 eligibility, commits a complete record and displays success only after the commit. |
| AC-04b | Confirmation-time verification failure preserves the saved link | integration + contract + component | Missing profile, mismatched Player ID, changed eligibility, malformed provider data, timeout, temporary failure, throttling or invalid proof prevent a write. The specific correction or retry path is available and saved state remains effective. |
| AC-05 | Eligible enrolled and unenrolled profiles share the prerequisite notice | e2e-through-UI | Each eligible fixture is saved successfully and shows identical general manual enrollment guidance. The flow does not consult or modify enrollment. |
| AC-06 | A link cannot be established without an eligible confirmed selection | unit + integration + component | No mutation is emitted by default or ineligible UI states. Direct requests without eligible proof or with malformed proof are rejected; an existing row or confirmed absence is preserved. |
| AC-06b | Invalidated previews require a fresh lookup | unit + component | Editing, new search, cancellation, expiry or a changed authorization context clear the candidate. Late responses from superseded requests are ignored. Confirmation cannot be triggered by an invalidated UI preview; selection pending at expiry still handles its submitted result. |
| AC-06b | Proof is signed, scoped and revalidated on every confirmation | unit + integration + contract | Reject tampered, missing, expired, wrong-purpose, wrong-channel or mismatched-Player-ID proofs. A retained valid proof reused by the authorized owner before ten minutes succeeds only after fresh verification of exact identity and eligibility; expiry requires a new lookup. |
| AC-07 | Reconfirming the same player refreshes a single association | integration | Repeated confirmation of the same ID keeps one complete row with the new canonical display metadata and returns confirmed success. |
| AC-08 | Saved association survives reopening and service restart | integration + e2e-through-UI | Recreate the EBS against the same database, open a fresh authorized configuration session and display the persisted profile and enrollment prerequisite. |
| AC-09 | Player rename preserves identity until reconfirmed metadata refresh | integration | Changing the provider nickname does not change the saved ID or display fields on read, lookup or canceled selection. Successful reconfirmation refreshes the nickname and public URL for the same ID. |
| AC-10 | Failed configuration load is distinct from confirmed absence | integration + component | Real storage read failure raises a retryable load state rather than unconfigured. A later successful read shows the current link or confirmed absence. |
| AC-10b | Lost mutation response reconciles committed state without repeating the mutation | integration + component | For create, replace and unlink, ambiguous delivery triggers a fresh authorized read. Display the actual committed association or absence, keep the earlier result unknown and permit further checks on successful or failed reads. A delayed commit may change a later snapshot. No earlier mutation is automatically replayed. |
| AC-11 | Confirmed replacement becomes the sole effective association | integration + e2e-through-UI | The original remains current while a candidate is previewed. After verifying and committing a different eligible ID, only that complete association is returned to the channel's future match lookup consumer and rendered as saved. |
| AC-12 | Failed or canceled replacement makes no change of its own | integration + component | Lookup failure, ineligibility, cancellation, revalidation rejection or confirmed transaction failure leave the prior row effective unless an independent successful commit supersedes it. Confirmed failures explain the reason and offer correction or explicit retry. |
| AC-13 | Competing successful confirmations leave the last committed complete record | integration | Gate two concurrent sessions to complete in both commit orders. Each successful commit is complete; exactly one row remains and a fresh configuration read returns the last successful commit, regardless of response order. |
| AC-14 | Explicit unlink removes the selected association durably | integration + e2e-through-UI | After confirming the displayed Player ID, conditional removal commits and shows unconfigured. A fresh service and match lookup consumer see confirmed absence; repeated removal of an already absent row succeeds. |
| AC-14b | Stale unlink preserves a newer profile and requires fresh confirmation | integration + component | Open removal for A, independently commit B and submit removal of A. B remains effective and is displayed; a new confirmation for B is required before another removal. |
| AC-15 | Canceled or confirmed failed unlink preserves the association | integration + component | Cancel or dismiss the idle dialog without sending a mutation; a confirmed storage failure changes no row. A known non-stale failure offers an explicit retry; independently committed changes remain effective. |
| AC-16 | Owner token for another channel cannot access private configuration | unit + integration + contract | Attempt lookup, private read, create, replace and unlink against another channel. Every request is denied before protected access, quota consumption or provider call, leaks no private fields and leaves both channels intact. |
| AC-17 | Shared player identity remains independent across channels | integration | Two authorized channels save the same Player ID under separate keys. Replacing or unlinking either leaves the other's row and last confirmed display metadata intact. |
| AC-18 | Viewers and other unauthorized actors cannot configure a channel | unit + integration + contract + component + e2e-through-UI | Viewer entry exposes no private profile or mutation controls. Direct protected requests with missing, expired, invalid or non-owner authorization are denied before data access, quota use or provider calls. SCR-04 clears protected content; refreshing valid owner authority permits a fresh read without replaying prior actions. |

### UI flow scripts

Drive the real UI entry point for each critical story from [UX flows](ux-flows.md) and use the state assertions in [screens](screens.md).

| Story | Screen path | Assertions |
|---|---|---|
| US-01 | SCR-01 search → SCR-02 preview | AC-01; canonical identity, safe public link and eligibility. |
| US-02 | SCR-02 confirm → SCR-01 saved | AC-04/05; pending controls, committed result and uniform prerequisite. |
| US-03 | SCR-01 fresh session → saved state | AC-08; persisted display after restart. |
| US-04 | SCR-01 change → SCR-02 confirm → SCR-01 saved | AC-11; original effective until replacement commit. |
| US-05 | SCR-01 unlink → SCR-03 confirm → SCR-01 empty | AC-14; named confirmation, committed absence after restart. |
| US-06 / US-07 | SCR-05 viewer or unauthorized configuration → SCR-04 denial; authorized owner → SCR-01 | AC-16/18; protected data and actions absent; direct cross-channel access is separately exercised at the service boundary. |

For component coverage, exercise SCR-01 loading configuration/lookup/reconciliation, editing, confirmed empty, saved, lookup validation/error/limit, load error, confirmed mutation error, stale unlink and persistent unknown-result states. Exercise SCR-02 eligible, ineligible, expired/invalidated, confirmation pending, identity/eligibility/verification errors and known/unknown outcomes. Exercise SCR-03 idle, canceled, pending, success, stale, failed and unknown outcomes. Exercise SCR-04 missing/invalid authorization, denied access and authorization refresh, and SCR-05 passive viewer entry. Assert keyboard interaction, accessible status announcements and labels, focus restoration after dialog dismissal, and disabled competing controls while a mutation is pending. On context change discard obsolete responses and protected content; after a later successful action keep any earlier unknown-result indication for the same context.

## Edge cases / error paths

- Whitespace-only or malformed nickname, rejected nickname, confirmed absence and a malformed provider response have distinct outcomes. Retry/correction retains the current association (AC-02/02b).
- The rolling per-channel limit allows ten external verification reservations within a minute, shared by lookup and confirmation. The next is restricted with retry guidance; an expired reservation restores capacity. Concurrent reservation attempts cannot exceed the limit. Rejected authorization and invalid local input use no quota; independent channels have independent quotas (AC-02b/04b/16/18, ADR 0005).
- Timeout, connection failure, temporary provider error and provider throttling are classified distinctly during lookup and confirmation. A failed verification never creates or replaces the durable row (AC-02b/04b).
- Missing CS2, lost CS2 eligibility, mismatched identity and invalid or expired proof block saving. Malformed or unsafe public profile metadata is rejected with actionable verification guidance (AC-03/04b/06/06b).
- Check proof just before and at expiration with an injected clock; verify tampering and cross-channel replay rejection, and owner reuse within validity with fresh provider verification. Superseded previews never reappear after late responses (AC-06b).
- Use valid signed tokens for distinct channels and invalid signatures, malformed claims, missing/expired tokens, disallowed algorithms and non-owner roles. Check all four API operations, including first save and replacement variants, and no private data or credential disclosure in response/error payloads (AC-16/18).
- Apply the staged schema to a disposable database, check unique non-null channel key, required record fields, same-ID sharing and exact opaque-identifier comparison; downgrade and re-upgrade the migration in a separate disposable database (AC-07/13/17).
- Inject a confirmed read failure independently of a genuinely absent row. Inject write failure before commit for replacement and unlink; confirm rollback preserves existing data (AC-10/12/15).
- For ambiguous responses, test dropped response before and after commit, delayed completion, failed follow-up read, then successful reread. The unknown-result notice persists even after subsequent deliberate actions in the same context (AC-10b).
- Cancel an eligible candidate or an unlink dialog during an independent successful write; test failure of the older action without rolling back the independent change. Check both concurrent save commit orders and stale unlink after another session writes a different profile (AC-12/13/14b/15).

## Test data

- Build deterministic synthetic fixtures matching [data-model.md](data-model.md): a channel with a confirmed Player ID, last confirmed nickname and public URL; two independent channels sharing one Player ID; a deliberately unconfigured channel; two distinct eligible profiles, an ineligible profile and an eligible profile with updated display metadata. Include test-phase enrolled and unenrolled profiles with identical eligibility. Use ten distinct opaque channel IDs for concurrency and load.
- Use the actual SQLite database engine with a newly migrated temporary on-disk database per independent integration test or UI scenario. Reopen the same database across the service restart within a persistence case. Run migrations and real repository transactions; fault injection controls the failure timing without replacing the datastore. Use synchronization barriers and independent sessions to establish a known commit order and inspect the actual rows.
- At the external boundary use deterministic transport fixtures based on the verified FACEIT request/response contract, including delays and malformed/rejected responses. Sign independent Twitch-shaped tokens using a test secret and the same production verifier. Run the real proof signer/verifier with a controllable clock. Check both sides of the frontend–EBS contract against the accepted API specification, including all four operations and declared error variants.
- Use isolated real service instances and temporary files for UI and scheduled suites. Seed only the data each case needs; reset the per-channel quota, clock, provider fixture, token/proof state and UI sessions between cases. Dispose of service instances, temporary databases and all fixture state following each test; remove load-suite data when the suite finishes. No production credentials, actual channel records or enrollment changes are needed for automated suites.
- For feature acceptance, separately exercise both pre-enrolled test profiles and an eligible profile outside the static subscription using the supported hosted Twitch authorization and FACEIT setup (spec §7, ADR 0001). Use approved test channels, record the result and remove test links after verification.

## NFR validation (load)

Use the generic load capability available in the repository. These durations and repetition counts define a reproducible local workload; thresholds come directly from spec §6. Use ten independent authorized channels, a real disposable store, deterministic external verification and separate measurement of the external verification interval. Start each operation in parallel across the ten channels. Keep lookup and confirmation requests within the accepted rolling quota.

| Numeric NFR | Scenario (rate / duration) | Metric and threshold |
|---|---|---|
| Configuration load and save latency | For five minutes, run one synchronized cycle each minute across ten channels: initial read, verified save, verified replacement and confirmed unlink. Use ten simultaneous operations per phase, with lookup previews staged within each cycle. | Measure read, initial save, replacement and unlink separately across 50 samples per operation; p95 ≤ 500 ms for each operation excluding external FACEIT verification time. No unexpected failures. |
| FACEIT verification timeout | Run one simultaneous lookup verification per channel and one confirmation-time verification per channel in separate waves; inject provider response delays just below and beyond the deadline and unavailable connections. Allow up to ten seconds per verification wave plus collection time; repeat each variant three times with quota reset between runs. | Every verification attempt reaches terminal success or actionable error within ≤ 10 s, with applicable failure classification and unchanged link on failed confirmation. Measure from verification start through its terminal result. |
| Concurrent configuration | Ten distinct channel operations in each synchronized phase of the five-minute workload above, with verified owner identity per channel. | Observe ≥ 10 simultaneously in-flight channel operations, correct channel-scoped results and no association leakage; collect latency separately as above. |
| Association integrity | Run three rounds with ten parallel channel saves per round, same-ID reconfirmation and concurrent distinct-ID confirmations on one channel; include both commit orders. Restart each round's service against its original database after successful commits (target one round per minute for three minutes). | 100% of successful final associations survive restart, with one effective complete link per configured channel and the last successful commit winning. Validate all confirmed saves before any subsequent replacement/unlink and all current rows after restart. |
| Failure preservation | Over five minutes, run one ten-channel synchronized failure/cancellation wave per minute, covering lookup/revalidation failure, confirmed replacement write failure, unlink write failure, cancellation and authorization rejection. Repeat variants with an independent successful change and reconcile a deliberately ambiguous response. | 100% of confirmed failed or canceled replacements and unlinks leave the association unchanged by that unsuccessful action. Independent successful commits persist; reconciliation displays the actual snapshot and retains unknown-operation status. |

## CI placement

- Every PR: unit, contract, component and focused integration suites, including migration, proof, authorization, rollback, atomicity and isolation cases.
- Scheduled and pre-release: the complete integration suite, UI-driven end-to-end flows and local numeric NFR scenarios. Before feature acceptance, run all required suites and the hosted verification exercise. CI command selection and configuration are owned by implementation.
