---
status: PASS
owner: "Backend Lead"
updated_at: "2026-12-19"
feature_size: "M"
---

# Data-model audit — channel-faceit-link

## Scope and conventions

| Item | Evidence / decision |
|---|---|
| Database and persistence | SQLite, SQLAlchemy and short transactions, per [architecture map](../../../architecture-map.md), [project ADR 0003](../../../adr/0003-start-with-sqlite.md) and [feature ADR 0002](../adr/0002-store-one-current-link-per-channel.md). |
| Current application schema | The shared DeclarativeBase has no mapped entities. The only live migration is `backend/migrations/versions/0001_baseline.py` with revision `0001`, empty upgrade and downgrade bodies. |
| Migration mechanism | Alembic Python revisions in `backend/migrations/versions/`, using explicit upgrade/downgrade functions. The existing `backend/migrations/env.py` uses the shared Base metadata and supports offline and online migration execution. |
| IDs and fields | Opaque platform identifiers as strings, application UUID only for an independent identity. The feature ADR specifies the channel ID as the identity, with one current row and non-unique stable Player ID. |
| Table/column conventions | No existing application-table precedent. The owner approved one `channel_links` table with four required TEXT fields, channel primary key and no timestamps. Lowercase snake_case mirrors the baseline's naming style. |
| Audit/delete/constraints | No established audit, soft-delete, CHECK, trigger or default conventions. The owner approved a minimal current-state model, and feature ADR 0002 requires conditional hard deletion. PK and NOT NULL constraints enforce row identity and required presence. |
| Architecture map freshness | Map reflects `84e76ae` and predates the scaffold. A read-only explorer checked the actual domain and migration files at `8c285e0`; the live tool, module paths and storage conventions agree with the map. |

The [data model](../data-model.md) and its entity table are the authoritative artifact for the new schema.

## Staged migration inventory

| Feature-local ordinal | Forward | Rollback | Change |
|---|---|---|---|
| 01 | [01_create_channel_links.up.sql](../migrations/01_create_channel_links.up.sql) | [01_create_channel_links.down.sql](../migrations/01_create_channel_links.down.sql) | Create the channel-keyed association table and its implicit primary key index, or drop it. |

Both migrations are staged under `docs/features/channel-faceit-link/migrations/`. Implementation will promote their equivalent DDL into a new Alembic Python revision in the live `backend/migrations/versions/` tree. The current convention uses sequential revision IDs and filenames, with `0002_create_channel_links.py` and parent `0001` as a provisional hint if the baseline remains the head. The implementing stage must determine the real head at promotion time. Use the normal Python upgrade/downgrade operations and register the mapped entity with `Base.metadata` for future migration comparisons. The staged pair uses idempotent SQLite DDL. Verify that the table is absent in the target schema before the new Alembic upgrade so a pre-existing incompatible table cannot be silently accepted.

No existing application table is changed. There is no backfill, expand/contract sequence or seed required. No production database was accessed. Downgrade drops the feature table and removes its records.

## Query and integrity review

- Flow 3 loads by the verified channel key. Flows 2 and 4 upsert the full association using that key. Flows 5 and 6 use a conditional channel/Player ID delete and read the current row on no match.
- The primary key's implicit unique index serves the required access patterns. Player ID is deliberately non-unique, and current runtime flows contain no Player ID-only query. No FK exists.
- The model requires case-preserving public metadata and opaque identifiers. SQLite enforces non-null fields and the primary key. The application validates nonempty values, verified scope, identity, eligibility and the public URL.

## Drift detection

| Check | Result |
|---|---|
| Existing domain field without a column | None. The existing application domain has no mapped fields. |
| Existing column without a field | None. The baseline has no application columns. Alembic's version table is migration bookkeeping. |
| Existing type/nullability mismatch | None. There is no application schema to reconcile. |
| Planned entity | The approved four fields are represented in the staged DDL. The ORM model is planned for implementation and will need a metadata import and a schema/mapping consistency check at that time. |

No drift-fix migrations are indicated. There are no unresolved TBD markers or new architecture overrides.

## Verification

Executed using Python 3.14.3 and SQLite 3.50.4 on a disposable temporary database after applying the existing Alembic baseline.

| Test | Result |
|---|---|
| Forward, repeated forward, downgrade, repeated downgrade and reapply | PASS |
| Exact table fields, TEXT types, non-null constraint, single primary key and implicit unique index | PASS |
| Duplicate channel rejected and each NULL field rejected | PASS |
| Distinct channels can share a FACEIT Player ID | PASS |
| Channel-key read and conditional delete query plans use the primary key index | PASS |
| Same-ID reconfirmation refreshes metadata and replacement saves one complete current association | PASS |
| Stale conditional unlink preserves the replacement, rollback preserves the previously committed link | PASS |
| Two concurrent connections commit sequentially, last successful commit determines the saved link | PASS |
| Reopen preserves committed link and successful unlink, independent other-channel link remains | PASS |
| SQLite integrity check after rollback/reapply | PASS |
| Existing pytest migration baseline cycle (`backend/tests/test_migrations.py`) | PASS (1 test) |

The SQL checks executed the real staged migration pair and the data model's parameterized DML examples. The baseline remains the live Alembic head. During promotion, update the existing migration smoke test's two hardcoded head assertions and verify the new schema and ORM mapping on a disposable SQLite database. The full application latency, authorization and provider behaviors remain acceptance tests at implementation time.

## Structural self-check

| Mandatory check | Result |
|---|---|
| Naming matches detected repo conventions and staged ordinal policy | PASS |
| Downgrade reverses schema creation and automatically removes the PK index | PASS |
| Every FK indexed | PASS — no FK introduced |
| Convention adherence and drift review | PASS — one explicit channel-keyed aggregate, no deviations |
| ER diagram and entity/index coverage | PASS — structural validation, Mermaid renderer unavailable |
| Live migration files untouched | PASS |

Next stage: `/sdd:api channel-faceit-link`.
