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
