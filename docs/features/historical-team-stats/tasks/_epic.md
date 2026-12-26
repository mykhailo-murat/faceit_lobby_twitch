# Epic — historical-team-stats

[Spec](../spec.md) · [Design](../sad.md) · [Data model](../data-model.md) · [API](../contracts/openapi.yaml) · [ADRs](../adr/) · [Screens](../screens.md) · [FACEIT reference](../../../design-concepts/faceit-room-player-card.png)

## Goal

Show five historical player cards in one interaction on Twitch. Preserve the last confirmed lineup and all verified fields across missing history, restarts and match completion.

## Scope

- **In:** SQLite snapshots, bounded collection, channel reads, desktop and mobile cards, integration and visual checks.
- **Out:** Live metrics, manual selection, enrollment, match recovery and extra player hover details.

## Task map

```mermaid
flowchart LR
    T1[T1 docs]
    T2[T2 migration]
    T3[T3 domain]
    T4[T4 domain]
    T5[T5 infra]
    T6[T6 infra]
    T7[T7 infra]
    T8[T8 infra]
    T9[T9 app]
    T10[T10 wiring]
    T11[T11 ports]
    T12[T12 ui]
    T13[T13 ui]
    T14[T14 ui]
    T15[T15 ui]
    T16[T16 ui]
    T17[T17 tests]
    T18[T18 tests]
    T1 --> T4
    T2 --> T5
    T1 --> T6
    T4 --> T7
    T5 --> T7
    T5 --> T8
    T3 --> T9
    T4 --> T9
    T6 --> T9
    T7 --> T9
    T8 --> T9
    T9 --> T10
    T10 --> T11
    T12 --> T13
    T12 --> T14
    T13 --> T15
    T14 --> T15
    T13 --> T16
    T14 --> T16
    T11 --> T17
    T15 --> T18
    T16 --> T18
    T17 --> T18
```

## Tasks

[Tracker](tracker.md) · [Machine contract](../tasks.json)

| # | Task | Layer | Blocked by | DoD |
|---|---|---|---|---|
| T1 | [Verify FACEIT evidence and settle read policies](./t01-verify-faceit-evidence-and-settle-read-policies.md) | docs | — | A fixture audit verifies pool IDs and aliases, both game totals and metric provenance, with explicit owner decisions on all three read policies. |
| T2 | [Promote statistics migrations](./t02-promote-statistics-migrations.md) | migration | — | SQLite upgrade and downgrade tests verify all three tables, indexes and foreign keys and preserve existing rows. |
| T3 | [Compute recent history and contributor counts](./t03-compute-recent-history-and-contributor-counts.md) | domain | — | Unit tests cover 31 matches, duplicates, an ongoing match, a complete 12-match history, interrupted pagination and unequal durations. |
| T4 | [Aggregate map activity and lifetime totals](./t04-aggregate-map-activity-and-lifetime-totals.md) | domain | T1 | Unit tests cover both boundaries, 42 matches, 16 Dust II games with 14 ratings, unplayed maps and CS2-only fallback. |
| T5 | [Map the three statistics entities](./t05-map-the-three-statistics-entities.md) | infra | T2 | Mapping tests verify metadata parity, candidate null positions, unique frozen slots and valid channel membership. |
| T6 | [Normalize bounded FACEIT history pages](./t06-normalize-bounded-faceit-history-pages.md) | infra | T1 | Adapter tests exercise duplicated pages, range splitting, missing fields, timeout, throttling and an incomplete history without real credentials. |
| T7 | [Freeze lineups and reconcile channel links](./t07-freeze-lineups-and-reconcile-channel-links.md) | infra | T4, T5 | Repository tests cover repeated events, substitutions, cancellation, relinking to the same player and two channels sharing a snapshot. |
| T8 | [Persist claims and publish both teams atomically](./t08-persist-claims-and-publish-both-teams-atomically.md) | infra | T5 | SQLite tests reject stale claims, recover expired leases and prove that nine outcomes stay hidden while the tenth publishes both teams. |
| T9 | [Collect player history with bounded retries](./t09-collect-player-history-with-bounded-retries.md) | app | T3, T4, T6, T7, T8 | Worker tests simulate restart, three failed attempts, a longer provider cooldown and successful completion after partial history. |
| T10 | [Integrate statistics with the EBS scheduler](./t10-integrate-statistics-with-the-ebs-scheduler.md) | wiring | T9 | Lifespan and scheduler tests demonstrate priority, bounded shutdown, shared throttling and reuse of published snapshots. |
| T11 | [Expose authorized publication and team reads](./t11-expose-authorized-publication-and-team-reads.md) | ports | T10 | API tests cover absent, loading, published, selected-team order, linked identity, all five error statuses and unchanged legacy roster responses. |
| T12 | [Decode publication and selected-team responses](./t12-decode-publication-and-selected-team-responses.md) | ui | — | Client tests reject malformed samples, duplicate players, stale context and foreign teams and preserve valid partial cards. |
| T13 | [Manage publication polling and selection races](./t13-manage-publication-polling-and-selection-races.md) | ui | T12 | Hook tests verify one in-flight read per selection, independent viewers, late responses, retry timing and immediate access clearing. |
| T14 | [Render the shared historical player card](./t14-render-the-shared-historical-player-card.md) | ui | T12 | Component tests verify field order, formatting, sample counts, linked identity, unknown values, measured zeros and the full map pool. |
| T15 | [Integrate desktop edge panels](./t15-integrate-desktop-edge-panels.md) | ui | T13, T14 | Desktop tests cover both edges, pointer transfer, Escape, stale selection, loading and denial. Screenshots verify 38–42% width. |
| T16 | [Integrate mobile team navigation](./t16-integrate-mobile-team-navigation.md) | ui | T13, T14 | Mobile tests reach the fifth card, switch during a pending read, dismiss the list and verify clearing on access loss. |
| T17 | [Verify the integrated statistics lifecycle](./t17-verify-the-integrated-statistics-lifecycle.md) | tests | T11 | Integration tests verify all ten outcomes, exact reference values, restart, post-match access, relink isolation, rate limits and no provider reads from viewers. |
| T18 | [Measure both viewer journeys and visual fidelity](./t18-measure-both-viewer-journeys-and-visual-fidelity.md) | tests | T15, T16, T17 | Browser tests and screenshots verify five cards per interaction, 38–42% desktop width, zero cross-channel exposure and the p95 targets across ten sessions. |

## Risks / Hard rules

- Confirm map IDs, aliases and account totals before provider integration. Keep unsupported metrics unknown. Resolve read policy questions before implementing the affected behavior.
- Prioritize match verification. Keep provider calls outside transactions and away from viewer reads. Reject stale claims and authorization contexts.
- Across ten sessions, target p95 ≤ 500 ms for opening and closing and ≤ 10 s for removing old cards after confirmation. Clear immediately on link or access changes. Verify desktop width at 38–42% of the video.
