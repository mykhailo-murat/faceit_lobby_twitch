# Historical team statistics verification

## T1 — Provider evidence and read policies

The FACEIT Data API sample on 2026-12-26 covered two configured test profiles and six completed CS2 matchmaking games. The [Data API](https://docs.faceit.com/docs/data-api/data/) returned the following evidence.

- Both CS2 accounts exposed integer strings in `lifetime.Matches`. The separate `Total Matches` field differed on both accounts. Use `Matches` for each game. One CS:GO response supplied `Matches` and the other returned 404. Use the CS2-only label for the latter. A missing count is unknown.
- Match statistics supplied Result, Kills, Deaths, Assists, K/D Ratio, K/R Ratio and ADR. Neither Rating nor Swing appeared. Keep them unavailable unless official values are verified. The samples confirm field availability only.
- Game metadata provided no full pool. Player segments included historical and non-matchmaking maps. Match voting exposed subsets, including de_cache, de_mirage, de_dust2, de_ancient and de_anubis. The owner approved the following versioned list from the [room reference](../../design-concepts/faceit-room-player-card.png) for this release. The list is a product decision. Provider evidence covers only a subset.

| Version | Ordered map IDs and short names |
|---|---|
| 2026-12-26 | de_dust2 DUS, de_inferno INF, de_ancient ANC, de_cache CAC, de_mirage MIR, de_nuke NUK, de_anubis ANU, de_vertigo VER |

Freeze the list at confirmation. Use the same start for both windows. A missing page cannot establish zero map activity or a complete short history.

## Read policies

The owner approved a separate rolling quota of 300 reads per channel per minute shared across both statistics GET routes. Honor Retry-After on 429. Clear protected content on 503 until authorization succeeds. Return 403 without cards for invalid or stale selections. The roster retains its own quota.

## T17 — Integrated lifecycle

A disposable SQLite database with Alembic revisions 0010–0012 and the EBS test client exercised confirmation, loading, publication, match completion, restart and relinking. Two channels shared the snapshot. A stale selection and a foreign channel received 403 without cards. Relinking one channel preserved the other channel's publication. The legacy roster cleared at match end. The integration test used controlled history results and an explicit work loop.

The shared provider admission budget reserves up to ten starts per minute for verification. At the default limit of 30 starts per minute, collecting 300 individual match results alone can take about 15 minutes without prior work. Actual preparation depends on cached evidence, history size and throttling. The browser timing below starts with a published snapshot.

## T18 — Browser checks

Run `node extension/tests/desktop-geometry.mjs` with a local Chromium browser. Set `STATS_SCREENSHOT_DIR` to an existing directory to capture desktop and mobile PNGs. The harness uses the actual extension entries, synthetic Twitch authorization and controlled statistics responses.

| Check | Result |
|---|---|
| Desktop panel widths at 320, 480, 800 and 1280 px | 128, 192, 320 and 512 px, respectively |
| Desktop pointer transfer and exit | Both edges passed, with transparent video outside the controls |
| Mobile at 390 × 844 px | Five cards, scrolling and team switching passed |
| Ten concurrent viewer frames, five per surface | Opening p95 59.4 ms, closing p95 12.4 ms, clearing on new confirmation p95 2733.7 ms |

Timings cover DOM updates in a single headless browser with local fixture responses. The test uses button activation for the concurrent run and separately exercises desktop hover. The screenshot comparison against the [FACEIT card](../../design-concepts/faceit-room-player-card.png) verified the profile header, map grid, separate lower-left Matches counter, metric order and linked marker. Mobile wraps the grid and strip. The Windows browser rendered country emoji as two-letter codes. Synthetic Rating and Swing values exercise formatting only.

Hosted Twitch and end-to-end collection for a live match remain unverified. Docker was unavailable. Local checks used SQLite, the HTTP test client, Vitest and Chromium.


## Review follow-up

The scheduler acceptance test uses the production history adapter and a controlled HTTP transport with an injected admission clock. It verifies 42 matches across two maps, the latest 30 for the summary, a broken page after 12 records, cancellation and replacement. The two viewer tests exercise independent selections, the displayed samples, delayed responses across match and channel changes and access expiry. The browser harness checks visible text bounds on all five cards at each desktop width.

An unidentified map leaves exact totals unknown. Verified rating samples remain available with their contributing counts. A missing map never establishes zero activity. Confirmation starts a new history traversal even when the candidate cutoff matches the gameplay start.

The follow-up Chromium run measured p95 opening at 132.1 ms, closure at 28.5 ms and clearing after confirmation at 2,386.8 ms across ten local viewer frames. The backend suite passed 267 tests with seven skipped. The extension passed 96 tests with three skipped. Ruff, ESLint, TypeScript and Python compilation passed. Docker Engine was unavailable.

The final viewer cases cover access denial during an outstanding publication read, shared backoff, a stalled publication and recovery, and confirmed short and empty histories. The legacy roster fixture waits for both independent sessions to recover before interacting with them. The final local Chromium run measured p95 opening at 135.8 ms, closure at 27.1 ms and clearing after confirmation at 2,428.7 ms.
