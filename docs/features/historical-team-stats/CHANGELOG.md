# Changelog — historical-team-stats

## Historical team statistics on Twitch

**2026-12-26**

Viewers can compare five FACEIT CS2 players without leaving the stream. Hover over a team icon on desktop or tap a team on mobile. The panel highlights the linked player and shows recent results, account match totals, map activity and performance summaries.

The [specification](spec.md) separates the last 30 completed CS2 matches from the 30 days ending at gameplay start. The [calculation policy](adr/0006-weight-each-match-equally.md) gives every contributing match equal weight. When CS:GO totals are unavailable, the card labels a verified CS2 total as Matches (CS2). Rating and Swing display — when FACEIT supplies no verified values.

The EBS [freezes the lineup](adr/0008-publish-a-frozen-match-snapshot.md) so every viewer sees the same history. Both teams become selectable together. A room announcement leaves the last published match available. A new gameplay confirmation replaces it with a loading notice until all ten outcomes settle.

The extension uses [separate statistics reads](adr/0002-separate-team-statistics-reads.md). It polls `GET /api/v1/channels/{channel_id}/historical-team-stats` every three seconds. For a published match it requests `/teams/1` or `/teams/2` under that path with the returned match ID, generation and link token. See the [API contract](contracts/openapi.yaml).

## Operational notes

- Back up SQLite and run `python -m alembic -c backend/alembic.ini upgrade head` before starting the new EBS. Revisions 0010–0012 add snapshots, player work and channel publications.
- Keep the existing Twitch authorization, FACEIT credentials, webhook and CORS configuration. Build the extension with `VITE_EBS_ORIGIN` pointing to the deployed EBS. The EBS enables statistics when the publication table exists.
- The scheduler shares provider capacity with match verification. Collection may take several minutes. The two statistics routes share a separate limit of 300 reads per channel per minute.
- To roll back, stop the EBS, back up the current database and restore the previous EBS and extension versions. From the release checkout, run `python -m alembic -c backend/alembic.ini downgrade 0009` before restarting. This drops the three statistics tables and their data.

## Acceptance criteria delivered

- AC-01 — Desktop hover opens five cards in roster order after both teams are ready.
- AC-02 — The latest 30 distinct completed CS2 matches share the frozen start time.
- AC-03 — Only the linked FACEIT player ID receives the highlight.
- AC-04 — Mobile viewers can scroll through five cards and switch teams.
- AC-05 — Each viewer controls their own selection.
- AC-06 — Ended and cancelled matches remain available. A new confirmation clears the old selection and starts loading.
- AC-06b — The first complete lineup stays fixed through substitutions. Candidate history is rechecked at confirmation.
- AC-07 — A confirmed short history uses all available matches. The last five results appear oldest first.
- AC-08 — Missing values use —, measured zeros remain visible and aggregates show their contributing counts.
- AC-09 — Moving from a desktop icon to its panel keeps it open. Switching teams discards late responses.
- AC-10 — Access is channel-scoped. Expiry, denial and channel changes clear protected content.
- AC-11 — The map breakdown includes all eligible matches in the independent 30-day window.

## Local verification

The [verification record](verification.md) and [independent review](_review/review-2026-12-26.md) cover the local release. The EBS ran with temporary SQLite and controlled FACEIT responses. Hosted Twitch and live collection remain pending.
