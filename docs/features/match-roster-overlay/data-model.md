---
status: Draft
owner: "Backend Lead"
reviewers: ["Project owner", "Tech Lead"]
updated_at: "2026-12-22"
feature_size: "M"
---

# Data model — match-roster-overlay

This model implements [spec §5](spec.md#5-acceptance-criteria), [SAD §6](sad.md#6-runtime-view) and accepted ADRs [0003](adr/0003-persist-notifications-before-acknowledging-delivery.md), [0004](adr/0004-store-canonical-match-and-player-selection-state.md) and [0005](adr/0005-schedule-bounded-match-verification-in-ebs.md). The EBS matches module owns canonical match data, current player selection and verification work. The channels module continues to own the saved link. Viewer state stays local to the browser.

## ER diagram

```mermaid
erDiagram
    CHANNEL_LINKS {
        text twitch_channel_id PK
        text faceit_player_id
        text faceit_nickname
        text faceit_profile_url
    }
    MATCHES {
        text faceit_match_id PK
        text lifecycle_state
        integer gameplay_started_at
        integer roster_valid
        integer last_eligible_verified_at_ms
        integer first_failure_at_ms
        integer terminal_observed_at_ms
        integer requires_recheck
    }
    MATCH_TEAMS {
        text faceit_match_id PK, FK
        integer team_position PK
        text team_name
    }
    MATCH_ROSTER_PLAYERS {
        text faceit_match_id PK, FK
        text faceit_player_id PK
        integer team_position FK
        integer player_position
        text nickname
    }
    PLAYER_MATCH_SELECTIONS {
        text faceit_player_id PK
        text latest_faceit_match_id FK
        integer latest_started_at
    }
    MATCH_EVENT_RECEIPTS {
        text event_key PK
        text faceit_match_id FK
        text event_type
        text source_event_id
        integer source_timestamp_ms
        integer received_at_ms
    }
    MATCH_VERIFICATION_WORK {
        text faceit_match_id PK, FK
        text work_state
        integer generation
        integer claimed_generation
        integer observation_started_at_ms
        integer next_due_at_ms
        integer consecutive_failures
        text last_outcome
        integer candidate_membership_verified_at_ms
    }
    MATCH_CANDIDATE_PLAYERS {
        text faceit_match_id PK, FK
        text faceit_player_id PK
    }
    MATCHES ||--o{ MATCH_TEAMS : contains
    MATCH_TEAMS ||--o{ MATCH_ROSTER_PLAYERS : contains
    MATCHES ||--o{ PLAYER_MATCH_SELECTIONS : referenced_by
    MATCHES ||--o{ MATCH_EVENT_RECEIPTS : receives
    MATCHES ||--o| MATCH_VERIFICATION_WORK : schedules
    MATCHES ||--o{ MATCH_CANDIDATE_PLAYERS : hints
```

Both the selected roster and the pending status are resolved through the current `channel_links.faceit_player_id`. This is a logical lookup on opaque external player identity. There is no FK from channel links to selections, roster members or candidate hints because linked profiles may have no known match at all, and several channels may link the same profile. Team membership is a composite FK to `match_teams(faceit_match_id, team_position)`. Player selections reference the canonical match rather than a specific roster member so the high-water survives membership removal.

## Entities

### Conventions and aggregate ownership

| Aggregate | Entities | Responsibility and lifecycle |
|---|---|---|
| Channel link (existing) | `channel_links` | Existing channel-scoped current association. Match processing neither updates nor deletes it. |
| Canonical match | `matches`, `match_teams`, `match_roster_players` | Match-wide terminal and roster validity, ordered complete membership, freshness. Terminal tombstones remain through the MVP. |
| Player selection | `player_match_selections` | Independent high-water per FACEIT Player ID, referencing the latest confirmed match, with no dependence on a current channel or member row. |
| Match intake and work | `match_event_receipts`, `match_verification_work`, `match_candidate_players` | Normalized deduplication evidence, coalesced scheduler state and unconfirmed participant hints keyed by match. Accepted terminal intake and roster invalidation are atomic with canonical/player state. |

Storage follows existing SQLite `TEXT` and snake_case conventions. Opaque FACEIT/Twitch identifiers are exact case-preserving strings. Use natural or composite keys for established provider identities and a deterministic normalized event key for receipts. No independent identity requires a generated UUID. Required `TEXT` and composite PK columns are explicitly `NOT NULL`. Use SQLite `INTEGER` for source `started_at` in epoch seconds, service/receipt/verification timestamps in UTC epoch milliseconds (suffix `_ms`), 0/1 flags and counters. Source start is retained at provider precision, and comparison never uses receive time. Application-owned times use one UTC clock convention and acquire the current time at the applicable observation or claim boundary.

The existing schema has no generic audit columns, DB defaults, CHECK constraints or triggers. This model introduces none. The required operational timestamps are domain fields and are supplied by the application. The database enforces PK, unique positions, required presence and FK references. The service validates enum values, boolean ranges, strictly positive confirmed start, nonnegative bounded counters, valid order/size and identity. Foreign keys require enabling SQLite enforcement on every connection during promotion.

### `channel_links` (existing, unchanged)

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PK, NOT NULL | Verified Twitch channel context. One effective link per channel. |
| `faceit_player_id` | TEXT | NOT NULL | Current linked FACEIT Player ID, may occur in multiple channels. |
| `faceit_nickname` | TEXT | NOT NULL | Existing confirmed configuration metadata. Not roster nickname authority. |
| `faceit_profile_url` | TEXT | NOT NULL | Existing confirmed configuration metadata. |

**Aggregate root:** channel link, owned by channels. See [existing model](../channel-faceit-link/data-model.md). A roster query starts from the indexed channel key. Link updates use the established owner-authorized transaction and conditional removal. No new index or table alteration is needed because the feature never enumerates channels for a player.

### `matches`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK, NOT NULL | Discovered opaque provider match ID. A valid terminal event can create the tombstone even if no candidate existed. |
| `lifecycle_state` | TEXT | NOT NULL | Normalized service states: `discovered`, `preparing`, `ongoing`, `finished`, `cancelled`, `aborted`. Terminal states dominate subsequent nonterminal evidence. |
| `gameplay_started_at` | INTEGER | nullable | Positive confirmed gameplay start in source epoch seconds when established. No arrival-time substitute. |
| `roster_valid` | INTEGER | NOT NULL | 0 or 1. Set to 1 only with a complete trusted eligible ongoing roster. Terminal and trustworthy structural contradictions set 0. Transient failure alone does not set 0. |
| `last_eligible_verified_at_ms` | INTEGER | nullable | UTC instant last eligible confirmation committed. Remains evidence of previous active verification if later invalidated. |
| `first_failure_at_ms` | INTEGER | nullable | First observed unsuccessful verification of a previously active match in the current continuous interruption. Grace deadline is this value plus 60,000 ms. Cleared on successful eligible verification, never extended by retry. |
| `terminal_observed_at_ms` | INTEGER | nullable | UTC service observation of first valid terminal outcome. Required by application for terminal rows. |
| `requires_recheck` | INTEGER | NOT NULL | 0 or 1. On startup, set for persisted eligible active match whose work was overdue or abandoned at startup, and hide until successful eligible re-verification. Persist across failures/restarts. |

**Aggregate root:** canonical match. Initialize discovered rows without confirmed gameplay or roster; initialize terminal-only rows already terminal and invalid. A valid terminal event or trusted terminal response invalidates the match immediately and fences out old work. No routine delete of terminal rows or high-water references during the MVP. A trustworthy contradiction invalidates the roster independently of the transient failure interval.

### `match_teams`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK part, NOT NULL, FK → `matches(faceit_match_id)` | Parent canonical match. |
| `team_position` | INTEGER | PK part, NOT NULL | Source position 1 or 2 (observed faction1/faction2), stable across gameplay side changes. |
| `team_name` | TEXT | nullable | Plain-text provider display name when available. Missing name can be represented by the source position in the UI; it does not fabricate player data. |

**Aggregate root:** canonical match. The primary key identifies each source team. Two rows form a complete eligible roster only after application validation.

### `match_roster_players`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK part, NOT NULL, composite FK part | Parent match via its team. |
| `faceit_player_id` | TEXT | PK part, NOT NULL | Unique player within the match, independent of team. |
| `team_position` | INTEGER | NOT NULL, composite FK part | FK with match ID to the ordered team. |
| `player_position` | INTEGER | NOT NULL | Source position 1 through 5 within the team. |
| `nickname` | TEXT | NOT NULL | Nonempty canonical nickname from trusted match details, treated as plain text. |

**Aggregate root:** canonical match. PRIMARY KEY `(faceit_match_id, faceit_player_id)` prevents duplicate player identities across both teams. UNIQUE `(faceit_match_id, team_position, player_position)` prevents duplicate positions and indexes roster retrieval in source order, including the composite FK. Validate exactly two source teams, five players per team and ten distinct valid player IDs/nicknames before replacing the canonical roster. The complete replacement and selection changes commit together. Never serialize a partial roster. A trustworthy structurally invalid response invalidates match-wide visibility without changing the last stored complete roster into a partial one. A trustworthy complete response with removed membership replaces the roster atomically, immediately making the removed player's selection ineligible.

### `player_match_selections`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_player_id` | TEXT | PK, NOT NULL | Independent player high-water; no requirement for a saved channel link. |
| `latest_faceit_match_id` | TEXT | NOT NULL, FK → `matches(faceit_match_id)` | Latest confirmed match, retained even if no longer visible. |
| `latest_started_at` | INTEGER | NOT NULL | Reliable gameplay start high-water in source epoch seconds, never moves backward. |

**Aggregate root:** player selection. A current selection is derived from the stored high-water and its match's terminal/validity/freshness state plus membership. Do not clear the row on terminal, removal of a player, link change or structural invalidation. A distinct candidate can replace the latest match only on a strictly newer reliably confirmed start. Equal or older starts cannot supersede it even if the old roster is currently hidden. For the same latest match, a trusted eligible re-verification can restore visibility and retain or advance the high-water without lowering it. Updating one player's latest match does not automatically supersede the old match for other participants. The reverse index on latest match serves the scheduler's remaining-selection check.

### `superseded_player_matches`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK (composite), NOT NULL, FK → `matches(faceit_match_id)` | Previously confirmed match identity. |
| `faceit_player_id` | TEXT | PK (composite), NOT NULL | Player whose latest selection advanced past this match. |

When selection advances, record the displaced match and player in the same transaction. This pair permanently excludes that match from future selection and candidate attribution for that player, even if a later response revises its source start. Verification continues normally for other participants. Even when a strictly older eligible match is discovered after the latest selection, record its obsolete identity per player. An equal start is indeterminate and does not create a new fence. A match with no latest selections and at least one unfenced canonical member retains an exhausted candidate disposition; a genuinely later event may reopen a bounded verification cycle, including legacy stopped work that still has unfenced members. Existing permanent fences remain authoritative. On upgrade from 0006, migration 0007 backfills only distinct memberships with a gameplay start strictly below the player’s latest confirmed start. Equal or unknown starts create no fence. Migration 0008 applies the same comparison to subsequently persisted memberships and retains existing fences. Membership history already removed before upgrade cannot be reconstructed.

### `match_event_receipts`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `event_key` | TEXT | PK, NOT NULL | Deterministic digest of normalized event identity and match/event semantics. |
| `faceit_match_id` | TEXT | NOT NULL, FK → `matches(faceit_match_id)` | Match identified by validated event. |
| `event_type` | TEXT | NOT NULL | Recognized normalized lifecycle event name, including terminal types. |
| `source_event_id` | TEXT | nullable | Validated provider event identity when supplied. |
| `source_timestamp_ms` | INTEGER | nullable | Source event UTC timestamp normalized to milliseconds when trustworthy and available; receipt time is not a substitute for source ordering. |
| `received_at_ms` | INTEGER | NOT NULL | Service arrival UTC milliseconds for the original accepted receipt. |

**Aggregate root:** match intake and work. Generate the key using an unambiguous canonical encoding of match ID, supported event type and provider event ID when available; otherwise use a normalized source timestamp when available; without either, use the stable match/type identity. Ignore changing retry counters, receipt arrival time and raw bodies. A transaction ID is not treated as a stable redelivery identity without evidence. The precise envelope mapping belongs to the API stage. Duplicate key cannot create new work, move observation deadlines or extend grace. A distinct event alone is insufficient to reopen exhausted work: require genuinely later source evidence (a strictly later trustworthy source time or a distinct supported forward lifecycle transition when ordering is otherwise provable). Without reliable advancement keep the existing exhausted disposition. Terminal events are immediately effective regardless of ordering and retain terminal dominance. Store only normalized accepted event information, never raw notification or secret.

### `match_verification_work`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK, NOT NULL, FK → `matches(faceit_match_id)` | At most one coalesced verification record per known match. |
| `work_state` | TEXT | NOT NULL | `scheduled`, `recovering`, `exhausted`, `stopped_terminal`, `stopped_superseded`. Ordinary exhausted candidates await later events. Active match verification uses scheduled work; emergency uncertainty reconciliation uses recovering after exhaustion or terminal invalidation. |
| `generation` | INTEGER | NOT NULL | Nonnegative, increasing fencing counter. Advance on each successful claim, authoritative invalidation, abandonment or replacement that makes prior completion obsolete. |
| `claimed_generation` | INTEGER | nullable | Current outstanding claim marker; equals generation while claimed. NULL represents no active claim. |
| `observation_started_at_ms` | INTEGER | nullable | Start of bounded candidate observation cycle, set once per cycle. NULL is permitted for a terminal-only match. |
| `next_due_at_ms` | INTEGER | nullable | Scheduled UTC due time. Required when work is scheduled or recovering, NULL on ordinary exhaustion or stop. Retain due time while claimed. |
| `consecutive_failures` | INTEGER | NOT NULL | 0 on creation and successful verification, increment for transient/incomplete failures, saturating after the initial failure plus three retries. |
| `last_outcome` | TEXT | NOT NULL | `pending`, `preparing`, `eligible`, `unavailable`, `invalid`, `terminal`. Distinguishes ordinary absence, temporary failure and authoritative invalidity for snapshot status. |
| `candidate_membership_verified_at_ms` | INTEGER | nullable | UTC instant of latest complete trusted candidate membership reconciliation before eligibility; retains precedence over notification hints across retries/restart. NULL means unverified or unknown legacy provenance. |
| `pending_observation` | TEXT | nullable | JSON of the normalized trusted outcome and original observation time for the current claimed generation, written before publishing canonical changes. Cleared atomically with completion or authoritative stop. |
| `recovery_pending` | INTEGER | NOT NULL, default 0 | Set for an abandoned claim without a recoverable observation. Until a sufficient authoritative recovery response resolves it, possible superseded memberships are unknown. Incomplete or merely preparing details and bare terminal evidence do not establish membership and precedence. |

**Aggregate root:** match intake and work. Record claim before provider I/O and release the transaction. Complete work only with matching generation and claimed marker and valid current domain predicates. Normal publication requires a nonterminal canonical state. Recovery-only work can reconcile a terminal match's precedence without ever publishing or reviving its roster. Atomically clear the claim and set next due or exhausted disposition with any canonical/player changes. Under provider admission backpressure keep work durably due. Candidate observation every five seconds is bounded by fifteen minutes. Failure retry delays are five, ten and twenty seconds, subject to remaining candidate budget and upstream cooldown. After four consecutive failed attempts, ordinary candidates exhaust; previously active matches and unresolved abandoned observations keep separate recovery scheduled no faster than thirty seconds. Active regular verification runs every fifteen seconds while at least one player's high-water still points to the match. Full supersession stops ordinary periodic work if every canonical member has a permanent fence. Equal-start work with no selections and an unfenced member instead exhausts until a later relevant event. A reopened unselected candidate uses candidate timing and failure budget. Neither disposition discards unresolved abandoned-observation evidence. The original grace clock for an otherwise eligible active match belongs to canonical state and is unchanged by work retries.

Replay still-current durable observations at their original observation time before releasing remaining abandoned claims and advancing their generations on process restart. Replayed eligible observations update player high-water, fence displaced identities and schedule immediate fresh confirmation while the recovered roster is hidden. Mark persisted overdue/abandoned eligible active rosters as requiring recheck before making them readable. Do not start a new grace period simply because of downtime. Successful eligible confirmation clears `requires_recheck`, prior interruption and consecutive failures. No distributed lease, message bus or permanent dead-letter table is needed for the accepted single-process scheduler. Ordinary exhausted candidate work is the retained disposition; active and abandoned-observation recovery use the existing work row. Startup resumes previously exhausted recovery rows from earlier versions.

### `match_candidate_players`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | PK part, NOT NULL, FK → `matches(faceit_match_id)` | Known candidate match. |
| `faceit_player_id` | TEXT | PK part, NOT NULL | Validated opaque participant hint from authenticated event or trusted noneligible details, never confirmed membership. |

**Aggregate root:** match intake and work. Retain minimal positive hints for known candidates so pending/unavailable status can be scoped through current Player ID. Never create rows based on arbitrary linked users when a notification has no participants. On trusted complete verification or terminal state discard/reconcile stale hints for that match, and do not use hints to attribute terminal or superseded rosters. If a later trusted response disproves a hint, remove it. Record complete trusted membership provenance in verification work; subsequent webhook hints cannot replace that membership. Later trusted details can reconcile it again. For legacy rows lacking provenance, obsolete notifications after recorded verification cannot add hints; genuinely later notifications still permit normal re-verification. Hints have no team, nickname, ordering or eligibility flags and never supply roster data. If no candidate participant is established, return ordinary absence unless the service can safely report generic provider-wide unavailability, with no unrelated match ID.


## Transaction and query semantics

The following parameterized SQL illustrates the predicates that the implementation must preserve with SQLAlchemy. Bind validated opaque identities and a single UTC time for the read or write boundary. All writes described as one operation must use one short transaction. For read-then-write decisions on SQLite, serialize the write decision with an explicit write transaction (or equivalent guarded DML) and check affected-row counts. Never wait for provider calls while holding the transaction.

**Event intake (US-01/05/07, AC-01b, AC-06/07/10).** Validate authentication, shape and source admission before touching persistence. Insert/obtain the canonical match row and insert the receipt by deterministic key with `ON CONFLICT(event_key) DO NOTHING`. If the receipt already exists, return the committed disposition without rescheduling or changing visibility. For new receipts, inspect the prior accepted event ordering, terminal state and current work together. Commit the receipt, candidate hints (when applicable) and allowed scheduling as a single unit. A terminal event records terminal outcome, clears roster validity, stops/fences work and discards hints in the same unit. If an eligible current-generation observation has already been journaled or is retained in scheduler memory after a failed journal write, apply its confirmed player precedence in that transaction before clearing the journal and fencing the terminal match. Validate match identity, generation, claim marker and work state against the same transaction. A durable journal entry takes precedence over the captured memory observation. Retain player selection high-water without publishing its terminal roster. Ack only after commit; on ambiguous commit a repeat checks the durable event key and cannot create another observation cycle or grace window.

**Claim and completion (US-01/05/07).** Select admitted due work deterministically by due time and match ID. The scheduler admission check and provider cooldown are independent, in-memory single-process mechanisms. Select the earliest eligible due item:

```sql
SELECT faceit_match_id, generation
FROM match_verification_work
WHERE work_state IN ('scheduled', 'recovering')
  AND claimed_generation IS NULL
  AND next_due_at_ms <= :now_ms
ORDER BY next_due_at_ms, faceit_match_id
LIMIT 1;
```

Claim by CAS (compare and set) in a short transaction:

```sql
UPDATE match_verification_work
SET generation = generation + 1,
    claimed_generation = generation + 1
WHERE faceit_match_id = :faceit_match_id
  AND generation = :expected_generation
  AND claimed_generation IS NULL
  AND work_state IN ('scheduled', 'recovering')
  AND next_due_at_ms <= :now_ms;
```

Proceed only when one row changed and the committed claim generation was obtained. The provider request occurs outside that transaction. On completion, re-enter a short write transaction and require current `generation = :claim_generation`, `claimed_generation = :claim_generation`, scheduled/recovering work and valid canonical lifecycle before applying details. A terminal recovering claim may reconcile authoritative membership and start only, keeping its tombstone. For any changed or abandoned claim, discard its result. On terminal mutation increment the work generation and clear the claim; stop ordinary work and clear due time unless abandoned-observation recovery remains unresolved. A newer event can coalesce current work without unnecessarily cancelling a valid claim; when the current claim is invalidated, advance generation before releasing it. On completion, update canonical state, roster, selections, work outcome and next due together. A failed transaction rolls all those changes back. If completion commit outcome is ambiguous, re-read work generation and claim marker before retrying the same completion.

**Eligible roster and selection (US-01/05/07).** Validate match identity, supported CS2 matchmaking, explicit ongoing status, reliable gameplay start, source team positions and complete membership before database replacement. Delete child players before replacing teams where necessary, then insert complete ordered teams and players. For each participant, advance or retain high-water as follows:

```sql
INSERT INTO player_match_selections (
    faceit_player_id, latest_faceit_match_id, latest_started_at
) VALUES (:player_id, :match_id, :started_at)
ON CONFLICT(faceit_player_id) DO UPDATE SET
    latest_faceit_match_id = excluded.latest_faceit_match_id,
    latest_started_at = MAX(
        player_match_selections.latest_started_at,
        excluded.latest_started_at
    )
WHERE excluded.latest_faceit_match_id = player_match_selections.latest_faceit_match_id
   OR (excluded.latest_started_at > player_match_selections.latest_started_at
       AND NOT EXISTS (
           SELECT 1 FROM superseded_player_matches AS f
           WHERE f.faceit_match_id = excluded.latest_faceit_match_id
             AND f.faceit_player_id = excluded.faceit_player_id
       ));
```

This statement is valid within an eligible matched-generation completion, terminal intake of a current-generation eligible result held in the journal or scheduler memory, or terminal recovery with complete trusted membership and a reliable positive gameplay start. Terminal recovery applies precedence without publishing a roster or clearing the tombstone. Other obsolete, terminal or structurally invalid results cannot enter it. Same-match recovery does not lower high-water. A different match with an equal/older start leaves the player's previous selection unchanged. Other players can still select the eligible older match independently. On complete roster membership replacement, leave removed players' high-water rows in place so their reads fail membership and obsolete matches cannot restore them.

**Current-link snapshot (US-03/06/07, AC-04/08/09/11/12b/13).** Derive the key solely from verified Twitch claims. Read current link, latest selection, canonical state, linked membership and ordered roster in one consistent database snapshot. One joined SELECT (or an explicit read transaction begun before the first SELECT) is required. Do not rely on implicit SQLite legacy-transaction behavior across multiple SELECTs. The following joined query returns selection and roster state only for the authorized channel. A missing link means unconfigured; an absent latest selection or member means no eligible roster. Even though rows may contain retained canonical data, the service must expose players only after the eligibility predicates are satisfied.

```sql
SELECT c.faceit_player_id,
       s.latest_faceit_match_id, s.latest_started_at,
       m.lifecycle_state, m.gameplay_started_at, m.roster_valid,
       m.first_failure_at_ms, m.requires_recheck,
       m.last_eligible_verified_at_ms, linked.faceit_player_id AS member_id,
       w.last_outcome, w.work_state,
       t.team_position, t.team_name, r.player_position,
       r.faceit_player_id AS roster_player_id, r.nickname
FROM channel_links AS c
LEFT JOIN player_match_selections AS s ON s.faceit_player_id = c.faceit_player_id
LEFT JOIN matches AS m ON m.faceit_match_id = s.latest_faceit_match_id
LEFT JOIN match_verification_work AS w ON w.faceit_match_id = m.faceit_match_id
LEFT JOIN match_roster_players AS linked
       ON linked.faceit_match_id = m.faceit_match_id
      AND linked.faceit_player_id = c.faceit_player_id
LEFT JOIN match_teams AS t
       ON t.faceit_match_id = m.faceit_match_id
      AND linked.faceit_player_id IS NOT NULL
      AND m.lifecycle_state = 'ongoing' AND m.roster_valid = 1
      AND m.gameplay_started_at > 0 AND m.requires_recheck = 0
      AND (m.first_failure_at_ms IS NULL
           OR :now_ms < m.first_failure_at_ms + 60000)
LEFT JOIN match_roster_players AS r
       ON r.faceit_match_id = t.faceit_match_id
      AND r.team_position = t.team_position
WHERE c.twitch_channel_id = :verified_channel_id
ORDER BY t.team_position, r.player_position;
```

Recheck that the snapshot contains exactly two teams and five distinct valid players per team if returning roster rows. Select warning/ordinary state from the effective verified channel context without exposing an invalid, unrelated or expired match ID. The left join gates the member roster directly on lifecycle, membership, validity, restart freshness and original grace expiry. A provider outage may still yield last eligible rows within grace with a temporary status and remaining time. At exactly the deadline rows are excluded. A same-match recovery clears the original first failure and startup recheck flag; a later independent interruption starts a new deadline. A terminal, newer selected match, link change or authoritative invalidity hides the old roster immediately without waiting for grace.

When no eligible selection exists, use the current link's player ID and `match_candidate_players` reverse lookup to find only relevant candidates and their last outcome. This lookup must share the same consistent database snapshot as the link/selection query. Distinguish ordinary preparation from failed verification and candidate exhaustion. A hint cannot select or disclose a match roster. Exclude terminal, superseded or disproven hints and ignore an older pending candidate when it cannot affect present selection. Without a reliable hint use generic provider availability only.

**Failure and restart (US-07, AC-12/12b).** For a previously active otherwise eligible match, atomically set `first_failure_at_ms = COALESCE(first_failure_at_ms, :observed_failure_at_ms)` inside the conditional completion transaction. Higher failure counts never reset this timestamp. Retain the eligible canonical roster across transient provider failures; server-side read grace and browser deadline limit visibility. Trusted contradictory evidence sets `roster_valid = 0` immediately. On process startup, release durable abandoned claims, fence them and mark previously eligible overdue/abandoned matches as `requires_recheck = 1` before serving roster reads. That flag persists until eligible confirmation. The scheduler retains an immutable observation (claim generation, outcome and observation time) in memory and records the normalized outcome and original timestamp on the claimed work row in a separate durable transaction before publication. Retrying publication preserves the observation; completion or terminal fencing clears the durable journal atomically. The scheduler orders terminal intake against registration of newly observed provider results. If terminal intake precedes registration, the later result fails its claim-generation check. If registration precedes terminal intake, the intake transaction can use the captured result even when journal persistence fails. On startup replay only current generations before making reads available, including superseding selection changes. Replayed eligible results remain hidden pending an immediate fresh verification while known unaffected channels retain their own rosters. While that completion is pending, roster reads check its generation against their SQLite snapshot. An unsuccessful observation applies the earlier durable first-failure time or its original observation time. Authoritative invalidation hides the affected roster immediately, including removed membership or an eligible superseding match awaiting publication. A pending eligible response cannot publish new roster data or reset grace before durable completion. Other channels remain governed by their own current selection. If the process lost the observation before any durable recording, membership cannot be inferred from untrusted candidate hints. Startup marks that abandoned claim as `recovery_pending` and suppresses potentially displaced roster rows until authoritative recovery resolves the uncertainty. A permanent per-player fence for that candidate proves independence and excludes the candidate from the player's recovery gate. The flag survives retries and further restarts; after ordinary candidate exhaustion unresolved emergency recovery continues no more frequently than every thirty seconds, subject to global admission and provider cooldown. A preparing or contradictory response is insufficient to resolve unknown historical precedence; a terminal callback immediately invalidates that match but emergency reconciliation remains due until a trusted terminal details response supplies complete participant identities and reliable gameplay start, or a fresh eligible nonterminal response establishes ordering. A terminal resulting high-water remains terminal and hidden. Current authoritative details reconcile current uncertainty, rather than reconstructing lost historical membership. When no authoritative evidence of independence exists, the owner selected fail-closed behavior for potentially affected rosters, including permanent provider unavailability. A first recovery attempt is permitted even if the candidate observation window elapsed during downtime. If matches have no remaining selection, permanently stop ordinary work only when all canonical members are fenced; indeterminate unfenced members remain reopenable after exhaustion. Unresolved emergency recovery remains due. Ordinary current player or channel lookups never scan unrelated channel associations or call FACEIT.

## Indexes

| Index | Columns | Query it serves |
|---|---|---|
| `channel_links` PK (existing) | `twitch_channel_id` | US-03/06/07 authorized current snapshot and unchanged channel configuration. |
| `matches` PK | `faceit_match_id` | US-01/05/07 match lookup on notification/terminal, completion and selected roster snapshot. |
| `match_teams` PK | `faceit_match_id, team_position` | US-02/03 roster in source order, team lookup and FK parent index; match cleanup / replacement. |
| `match_roster_players` PK | `faceit_match_id, faceit_player_id` | US-03/07 linked player membership check and distinct players within match; AC-11/13. |
| `match_roster_players` UNIQUE | `faceit_match_id, team_position, player_position` | US-02/03 ordered team members, unique positions, team composite FK indexed. |
| `player_match_selections` PK | `faceit_player_id` | US-01/03/05/07 lookup and conditional high-water upsert for each player. |
| `ix_player_match_selections_latest_match` | `latest_faceit_match_id` | US-05/07 check whether any player still references a match for active verification and FK index. |
| `match_event_receipts` PK | `event_key` | US-01/05/07 deterministic deduplication and retry after ambiguous commit. |
| `ix_match_event_receipts_match_source_time` | `faceit_match_id, source_timestamp_ms` | US-01/05 check prior source timestamp for distinct later event and scan receipts of the identified match; FK index. |
| `match_verification_work` PK | `faceit_match_id` | US-01/05/07 coalesce per match, lookup claim, conditionally complete, fence or stop; match FK. |
| `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled or recovering work due by current time in deterministic order. |
| `ix_match_verification_work_recovery_pending` | `recovery_pending` | US-05/07 detect unknown abandoned observations without scanning channel associations. |
| `match_candidate_players` PK | `faceit_match_id, faceit_player_id` | US-01/07 unique hints, clear/reconcile all hints for a match; match FK. |
| `ix_match_candidate_players_player` | `faceit_player_id, faceit_match_id` | US-03/07 lookup relevant pending or failed candidates by current linked player. |

SQLite creates the PK/UNIQUE indexes automatically. Every child FK is served by an index with the full FK columns as its leading prefix. No new index on `channel_links.faceit_player_id` is necessary because delivery derives state per authorized channel key rather than enumerating linked channels. No work table index is added for rare whole-process startup reconciliation; that operation can scan scheduled/claimed records without affecting per-viewer queries. Use query plans on disposable data and reassess using SAD NFR measurements before public release.

## Test fixtures

The implementation stage should extend the existing pytest temporary-file SQLite and injected clock/provider test patterns. The fixture datasets are synthetic, generated by test setup, with no migration seed data.

- `known_candidate`: one discovered fixture match, no team rows, optional candidate hints, receipt and scheduled work. Include missing event IDs/timestamps, duplicate event and newly relevant event after exhaustion.
- `eligible_roster`: two source-order teams and ten unique fixture player IDs and synthetic nicknames, confirmed positive start, latest selections and active work. Include several channel links to independent members, two channels to one player and a nonparticipant.
- `terminal_race`: claimed generation and valid terminal notification, delayed provider success, duplicate terminal event and subsequent restart.
- `overlapping_matches`: older and newer matches sharing a player, distinct players on the older match, equal/unknown starts, invalid latest membership and stale results. Confirm high-water persists.
- `verification_interruption`: initial failure, repeated errors before and at the 60-second deadline, recovery before/after expiry and abandoned startup claim with overdue work.
- `contradictory_details`: incomplete teams, duplicate player IDs, missing nicknames, wrong linked participant, mismatched provider match identity and valid complete membership replacement.

Exercise schema FK enforcement, non-null columns, unique players and ordered positions, upgrade from `0002` preserving existing link rows, downgrade to `0002`, reapply, stale completion, rollback on any failed atomic write, and consistency of the authorized snapshot across link/roster changes. Verify schema/mapping consistency and use the existing local integration/hosted acceptance tests planned by later stages.

## Staged migrations

- [01_create_canonical_matches.up.sql](migrations/01_create_canonical_matches.up.sql) and [rollback](migrations/01_create_canonical_matches.down.sql)
- [02_create_player_match_selections.up.sql](migrations/02_create_player_match_selections.up.sql) and [rollback](migrations/02_create_player_match_selections.down.sql)
- [03_create_match_intake_work.up.sql](migrations/03_create_match_intake_work.up.sql) and [rollback](migrations/03_create_match_intake_work.down.sql)
- [04_add_candidate_membership_provenance.up.sql](migrations/04_add_candidate_membership_provenance.up.sql) and [rollback](migrations/04_add_candidate_membership_provenance.down.sql) (T24 review follow-up).

- [05_create_superseded_player_matches.up.sql](migrations/05_create_superseded_player_matches.up.sql) and [rollback](migrations/05_create_superseded_player_matches.down.sql) (T30 review follow-up).
- [06_backfill_late_older_match_fences.up.sql](migrations/06_backfill_late_older_match_fences.up.sql) and [rollback](migrations/06_backfill_late_older_match_fences.down.sql) (T32 review follow-up; preserve confirmed identity fences on downgrade).
- [07_record_pending_match_observation.up.sql](migrations/07_record_pending_match_observation.up.sql) and [rollback](migrations/07_record_pending_match_observation.down.sql) (T33 review follow-up; a downgrade discards pending observations and recovery markers).

Promote these feature-local ordinal pairs in order into equivalent Alembic Python revisions under `backend/migrations/versions/`; assign actual revision IDs at implementation based on then-current head. Roll back in reverse order. The follow-up adds a nullable provenance column to the match verification work table; existing channel data and unknown earlier provenance are retained. Downgrade removes new match data including high-water and terminal tombstones while retaining existing channel links. Before applying the new revisions, arrange a shared SQLite connect hook enabling `PRAGMA foreign_keys=ON` for every application and online Alembic connection, and register the matches ORM mappings with the existing shared Base metadata. Verify the resulting FK pragma and schema/mapping parity in the migration cycle. This enforcement requirement is a consequence of the new declared relational FKs; it does not alter the channel-link schema.
