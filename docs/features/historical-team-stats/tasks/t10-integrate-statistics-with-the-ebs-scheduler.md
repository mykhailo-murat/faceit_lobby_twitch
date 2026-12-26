---
id: "T10"
title: "Integrate statistics with the EBS scheduler"
layer: "wiring"
deps: ["T9"]
blocks: ["T11"]
acs: ["AC-01","AC-06","AC-06b"]
files_hint: ["backend/app/main.py","backend/app/matches/scheduler.py","backend/tests/test_stats_wiring.py","backend/app/matches/verification_policy.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T10 — Integrate statistics with the EBS scheduler

## Place in the sequence

- **Blocked by:** T9 — Collect player history with bounded retries
- **Blocks:** T11 — Expose authorized publication and team reads
- **Wave:** 5 · Start after the required inputs are verified.
- **Lane:** Serialize overlapping edits with T11.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Connect the worker to the EBS lifespan and shared admission policy.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Share the existing provider admission limit and cooldown. Give verification priority. Bound every request and claim. Keep provider calls outside database transactions.
>
> — `sad.md §8, Provider budget, verbatim` · [Full text](../sad.md)

> S->>D: Claim missing work after due match verification
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Reuse both delivery surfaces and the existing EBS lifecycle.
>
> — `adr/0001-extend-existing-twitch-surfaces.md §Decision outcome, 0001, verbatim` · [Full text](../adr/0001-extend-existing-twitch-surfaces.md)

> Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.
>
> — `adr/0003-persist-match-scoped-statistics.md §Decision outcome, 0003, verbatim` · [Full text](../adr/0003-persist-match-scoped-statistics.md)

> Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.
>
> — `spec.md §6.1, privacy, verbatim` · [Full text](../spec.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-01 — Desktop team comparison

> Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.
>
> — `spec.md §5, AC-01, verbatim` · [Full text](../spec.md)

### AC-06 — Match changes

> After a confirmed match ends or is cancelled, all authorized viewers, including new arrivals, can still open either team from the last published snapshot. A room announcement alone does not replace it. When FACEIT confirms a new ongoing match with a complete roster, close the old panel, clear the selection and discard late data. Show loading until both new teams are ready, then offer both for a fresh selection. A link change clears the previous profile immediately.
>
> — `spec.md §5, AC-06, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_wiring.py`.
- [ ] Connect the worker to the EBS lifespan and shared admission policy. Give match verification priority and recover outstanding work after restart. `backend/app/main.py`, `backend/app/matches/scheduler.py`, `backend/app/matches/verification_policy.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Provider throttling | A throttled statistics request must not delay a roster read or bypass provider cooldown. |

## Definition of Done

- [ ] Lifespan and scheduler tests demonstrate priority, bounded shutdown, shared throttling and reuse of published snapshots.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
