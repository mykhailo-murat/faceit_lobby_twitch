---
status: PASS
owner: "Backend Lead"
updated_at: "2026-12-20"
feature_size: "M"
---

# Data-model audit — match-roster-overlay

## Scope and conventions

| Item | Evidence / decision |
|---|---|
| Database and persistence | SQLite, SQLAlchemy shared session and application-owned short transactions, per [architecture map](../../../architecture-map.md), [project ADR 0003](../../../adr/0003-start-with-sqlite.md) and [feature SAD §4/5/6/8](../sad.md). |
| Existing application schema | Live Alembic head `0002_channel_links.py` with revision ID `0002` and parent `0001`. Only mapped application entity is `ChannelLink`; the matches package currently provides an empty router. |
| Migration mechanism | Sequential Alembic Python revisions under `backend/migrations/versions/`, explicit upgrade/downgrade, SQL executed through `op.execute`. Staged SQLite DDL follows the previous feature's paired SQL convention. |
| IDs and types | Opaque platform IDs as TEXT/natural keys; composite keys for parent-scoped membership; deterministic receipt key. SQLite INTEGER for source epoch seconds, UTC epoch milliseconds, counters and flags. No artificial application identity needed. |
| Names and constraints | Lower snake_case, explicit NOT NULL on TEXT PKs and composite PK parts; relational PK, UNIQUE and FK integrity. Existing repo has no generic audit timestamps, CHECK, DEFAULT or trigger convention. Domain validation stays in service. |
| Lifecycle and transactions | Canonical terminal tombstones remain durable, match roster replacement is atomic, per-player high-water persists after removal/terminal/invalidity, due work and normalized receipts commit before acknowledgment. No viewer-specific materialization. |
| Architecture map freshness | Map reflects the initial scaffold (`84e76ae`); explorer inspected the actual current domain, engine initialization and migrations at `2d7f365`. Live tool, module layout, store and persistence conventions agree with the map and feature architecture. |

The [data model](../data-model.md) is the authoritative schema design. It retains the existing channel-link data contract and introduces seven match-related tables. Aggregate boundaries and source ordering follow accepted [ADR 0003](../adr/0003-persist-notifications-before-acknowledging-delivery.md), [ADR 0004](../adr/0004-store-canonical-match-and-player-selection-state.md) and [ADR 0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md).

## Staged migration inventory

| Feature-local ordinal | Forward | Rollback | Change |
|---|---|---|---|
| 01 | [01_create_canonical_matches.up.sql](../migrations/01_create_canonical_matches.up.sql) | [01_create_canonical_matches.down.sql](../migrations/01_create_canonical_matches.down.sql) | Create canonical match, ordered teams, unique players and ordered membership constraints. |
| 02 | [02_create_player_match_selections.up.sql](../migrations/02_create_player_match_selections.up.sql) | [02_create_player_match_selections.down.sql](../migrations/02_create_player_match_selections.down.sql) | Create per-player latest selection and durable start high-water, indexed by referenced match. |
| 03 | [03_create_match_intake_work.up.sql](../migrations/03_create_match_intake_work.up.sql) | [03_create_match_intake_work.down.sql](../migrations/03_create_match_intake_work.down.sql) | Create normalized receipts, coalesced durable work and candidate-participant hints, with source-time, due-work and hint lookup indexes. |

Migrations are staged under `docs/features/match-roster-overlay/migrations/` for the implementation stage. Promote their equivalent DDL into live Alembic Python revisions in ordinal order, assigning the real revision IDs and parent relationship at promotion. Based on the current sequential head `0002`, provisional next IDs are `0003`–`0005` if no other revisions intervene. Downgrade in reverse dependency order. Each pair uses idempotent create/drop syntax; before promotion verify that unexpected pre-existing tables are absent or exactly match the intended schema so IF NOT EXISTS cannot conceal incompatible drift.

No existing application table changes, breaking-change decomposition, backfill or seed are needed. The feature rollback deletes its canonical, receipt, scheduler and selection data while preserving existing channel-link rows. Resetting match history by rolling back clears the feature's high-water and terminal protections until match data is rediscovered; retention policy for production remains a later decision under the accepted ADRs.

### Promotion requirements and convention review

The schema follows existing naming, ID, string, audit and application-owned validation practice. Relational FKs and UNIQUE composite keys are new because match entities are the application's first relational aggregate. This is the intended integrity mechanism, with no new database engine or shared player identity registry.

SQLite currently reports `PRAGMA foreign_keys = 0` on the existing default engine. Neither `backend/app/main.py` nor `backend/migrations/env.py` registers an FK-enabling connection hook. Enable `PRAGMA foreign_keys=ON` on every application and online Alembic SQLite connection during promotion using a shared connection setup before the first connection is opened; test the resulting pragma. Register new ORM models with the shared Base in Alembic env. Update the hardcoded head assertion in `backend/tests/test_migrations.py`; add upgrade from `0002` with retained link rows, downgrade-to-`0002` and re-upgrade checks at implementation.

The current authorized read can use the existing channel PK without new channel indexes. Use one joined SELECT or an explicitly begun read transaction for channel-link and roster state, and explicit short write transaction or guarded operations for compare-and-commit. The existing single-process SQLite topology permits local provider admission/cooldown and no new distributed lease. Recovery claim markers and grace deadlines are durable.

## Drift detection

| Check | Result |
|---|---|
| Existing field without column | None; all four ChannelLink mapped fields exist. |
| Existing column without field | None; all four application columns map to ChannelLink. Alembic bookkeeping is excluded. |
| Type mismatch | None; mapped and live columns are TEXT. |
| Nullability/PK mismatch | None; all four columns NOT NULL, `twitch_channel_id` sole PK in live schema and metadata. |
| Planned match ORM | Not present at this design stage; staged tables and columns verified against the documented model. Implementation must register their exact mappings and re-check parity. |
| Drift fix migrations | None indicated. |
| Unresolved schema decisions | None; no TBD markers. API envelope and supported lifecycle parsing remain at their designated API stage. |

The read-only explorer confirmed these schema/mapping results on an actual in-memory Alembic `0002` upgrade/downgrade. The staged migration verification below independently checked the same mapping on a disposable SQLite file. No production database was accessed.

## Verification

Executed using Python 3.14.3, SQLite 3.50.4 and the repository's installed Alembic/SQLAlchemy environment. Applied the real Alembic revision `0002` to a disposable SQLite database, inserted four synthetic channel links, enabled FK checks, and executed all three staged SQL pairs. The SQL examples in the [data model](../data-model.md#transaction-and-query-semantics) for due selection, claim, player high-water upsert and authorized snapshot were exercised directly.

| Verification | Result |
|---|---|
| Actual Alembic 0002 migration and exact existing ChannelLink metadata comparison | PASS |
| All three forward pairs, repeated forward, exact new table inventory | PASS |
| Documented ER and entity field order, types, nullability and explicit PK constraints against SQLite schema | PASS |
| Every FK has a matching leading-column index, orphan inserts for all FK targets are rejected | PASS |
| Cross-team duplicate player, duplicate position, missing nickname and invalid team FK rejected | PASS |
| Ordered two-team snapshot; channels sharing a player receive same roster; independent link and unconfigured/nonparticipant contexts isolated | PASS |
| Last-valid roster visible just before 60-second deadline and excluded at exact deadline; repeated failure preserves original timestamp | PASS |
| Startup recheck guard hides roster until eligible state; contradictory validity, terminal and removed membership hide affected data | PASS |
| Newer match supersedes per player; older/equal starts cannot replace it; same-match upsert retains high-water; old terminal state does not clear newer match | PASS |
| Event-key deduplication, due selector, claim compare-and-set, obsolete completion fence | PASS |
| Query plans use due-work index, receipt match/source-time index, reverse selection index, candidate-player index and ordered-member unique index | PASS |
| Failed transaction rolls back earlier writes; foreign_key_check and integrity_check pass | PASS |
| Reverse rollback and repeated rollback, then reapply; all four original channel links and Alembic head 0002 preserved | PASS |
| Existing `backend/tests/test_migrations.py` | PASS (1 test) |
| ER Mermaid | PASS — structural validation of 8 entities and 6 physical relationships; graphical parser unavailable. |

The exercise validated the staged DDL and representative SQL rules, not a built match-service ORM or end-to-end provider behavior. Validating provider state, authentication, event ordering, retry timing, full atomic orchestration and realized workload targets remains implementation/acceptance work.

## Structural self-check

| Mandatory check | Result |
|---|---|
| Naming matches repo conventions and feature-local ordinal policy | PASS |
| All CREATE tables/indexes have reverse DROP paths; idempotent repeat and reapply verified | PASS |
| Every FK indexed by PK, UNIQUE or explicit index with matching prefix | PASS |
| Convention adherence and existing domain drift review | PASS — FK enforcement requirement documented for promotion |
| ER/entity/index consistency and concrete-query justifications | PASS — structural ER validation and SQLite query-plan verification |
| Live migration files and existing channel schema untouched | PASS |

Next stage: `/sdd:api match-roster-overlay` (new roster read and webhook contracts).
