# Tracker — historical-team-stats

The implement stage updates Status and Step after each task. A blocked row records the reason in Step.

| # | Task | Layer | Owner | Estimate | Blocked by | Status | Step |
|---|---|---|---|---|---|---|---|
| T1 | [Verify FACEIT evidence and settle read policies](./t01-verify-faceit-evidence-and-settle-read-policies.md) | docs | Tech Lead | 4h | — | done | COMMIT |
| T2 | [Promote statistics migrations](./t02-promote-statistics-migrations.md) | migration | Backend Lead | 4h | — | done | COMMIT |
| T3 | [Compute recent history and contributor counts](./t03-compute-recent-history-and-contributor-counts.md) | domain | Backend Lead | 6h | — | done | COMMIT |
| T4 | [Aggregate map activity and lifetime totals](./t04-aggregate-map-activity-and-lifetime-totals.md) | domain | Backend Lead | 5h | T1 | done | COMMIT |
| T5 | [Map the three statistics entities](./t05-map-the-three-statistics-entities.md) | infra | Backend Lead | 4h | T2 | done | COMMIT |
| T6 | [Normalize bounded FACEIT history pages](./t06-normalize-bounded-faceit-history-pages.md) | infra | Backend Lead | 8h | T1 | done | COMMIT |
| T7 | [Freeze lineups and reconcile channel links](./t07-freeze-lineups-and-reconcile-channel-links.md) | infra | Backend Lead | 8h | T4, T5 | done | COMMIT |
| T8 | [Persist claims and publish both teams atomically](./t08-persist-claims-and-publish-both-teams-atomically.md) | infra | Backend Lead | 7h | T5 | done | COMMIT |
| T9 | [Collect player history with bounded retries](./t09-collect-player-history-with-bounded-retries.md) | app | Backend Lead | 8h | T3, T4, T6, T7, T8 | done | COMMIT |
| T10 | [Integrate statistics with the EBS scheduler](./t10-integrate-statistics-with-the-ebs-scheduler.md) | wiring | Backend Lead | 5h | T9 | done | COMMIT |
| T11 | [Expose authorized publication and team reads](./t11-expose-authorized-publication-and-team-reads.md) | ports | Backend Lead | 8h | T10 | done | COMMIT |
| T12 | [Decode publication and selected-team responses](./t12-decode-publication-and-selected-team-responses.md) | ui | Frontend Lead | 6h | — | in_progress | GATE |
| T13 | [Manage publication polling and selection races](./t13-manage-publication-polling-and-selection-races.md) | ui | Frontend Lead | 7h | T12 | in_progress | GATE |
| T14 | [Render the shared historical player card](./t14-render-the-shared-historical-player-card.md) | ui | Frontend Lead | 8h | T12 | in_progress | GATE |
| T15 | [Integrate desktop edge panels](./t15-integrate-desktop-edge-panels.md) | ui | Frontend Lead | 6h | T13, T14 | in_progress | GATE |
| T16 | [Integrate mobile team navigation](./t16-integrate-mobile-team-navigation.md) | ui | Frontend Lead | 5h | T13, T14 | in_progress | GATE |
| T17 | [Verify the integrated statistics lifecycle](./t17-verify-the-integrated-statistics-lifecycle.md) | tests | Backend Lead | 8h | T11 | done | COMMIT |
| T18 | [Measure both viewer journeys and visual fidelity](./t18-measure-both-viewer-journeys-and-visual-fidelity.md) | tests | QA Lead | 8h | T15, T16, T17 | in_progress | GATE |

**Total:** 18 tasks, 115 hours.
