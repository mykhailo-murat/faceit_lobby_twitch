---
status: Accepted
owner: "Backend Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
---

# Data model — channel-faceit-link

The model implements the [specification](spec.md), [SAD §6 runtime flows](sad.md#6-runtime-view) and [ADR 0002](adr/0002-store-one-current-link-per-channel.md). The channels module in the EBS owns the persistent association. The frontend retains only transient selection and display state.

## ER diagram

```mermaid
erDiagram
    CHANNEL_LINKS {
        text twitch_channel_id PK
        text faceit_player_id
        text faceit_nickname
        text faceit_profile_url
    }
```

The Twitch channel and FACEIT player are externally managed identities. Their opaque identifiers are kept in the association itself. The same FACEIT Player ID can appear in multiple independent Channel links.

## Entities

### `channel_links`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | Exact opaque channel identity derived exclusively from verified Twitch authorization. One effective association per channel. |
| `faceit_player_id` | TEXT | NOT NULL | Stable opaque FACEIT identity verified by Player ID at confirmation. It can occur in multiple channel records. |
| `faceit_nickname` | TEXT | NOT NULL | Canonical nickname returned at the last successful confirmation. A rename or lookup alone does not change it. |
| `faceit_profile_url` | TEXT | NOT NULL | Validated public FACEIT profile URL captured at the same successful confirmation. |

**Aggregate root.** Channel link. It is an independent current-state aggregate identified by `twitch_channel_id`, with no child persistence entities in this feature. The existing scaffold convention uses an application-generated UUID only where an independent record identity is needed. Here the already stable channel key provides the identity.

**Constraints and lifecycle.**

- The database enforces one row per channel through a non-null primary key. SQLite requires explicit NOT NULL for this text primary key; see [SQLite CREATE TABLE](https://www.sqlite.org/lang_createtable.html#the_primary_key).
- All stored values are required. The service validates nonempty strings, verified scope, provider identity, CS2 eligibility and the public URL before writing. Opaque identifiers are stored and compared exactly, with no application case folding or numeric conversion.
- There is no uniqueness constraint on `faceit_player_id`. Public display metadata is retained independently per channel from its last successful confirmation.
- The verified channel ID is the scope of every repository operation. A save atomically inserts or replaces the entire record, including both display fields. Same-ID reconfirmation updates those fields on the existing row. The last recorded successful commit defines the current association.
- A conditional hard delete removes only the row matching the verified channel ID and the explicitly confirmed FACEIT Player ID. If a different profile is current, read its association in the same short transaction and report a stale confirmation. Confirmed absence represents the unconfigured state.
- The Project owner approved four required TEXT fields and no timestamps. The model requires no local Twitch or FACEIT parent tables, application record UUID, audit history, status flag, FK, DB default, trigger or additional CHECK constraint. The EBS enforces the domain validation.
- Profile previews, proof data, provider credentials, quota counters, CS2 revalidation and webhook enrollment status remain outside durable Channel link storage. A saved row signifies a previously verified association and does not represent live match tracking availability.

**Read/write patterns.** The following parameterized examples document repository behavior for the implementation stage. SQLAlchemy operations must preserve these semantics.

```sql
SELECT faceit_player_id, faceit_nickname, faceit_profile_url
FROM channel_links
WHERE twitch_channel_id = :twitch_channel_id;

INSERT INTO channel_links (
    twitch_channel_id, faceit_player_id, faceit_nickname, faceit_profile_url
) VALUES (
    :twitch_channel_id, :faceit_player_id, :faceit_nickname, :faceit_profile_url
)
ON CONFLICT(twitch_channel_id) DO UPDATE SET
    faceit_player_id = excluded.faceit_player_id,
    faceit_nickname = excluded.faceit_nickname,
    faceit_profile_url = excluded.faceit_profile_url;

DELETE FROM channel_links
WHERE twitch_channel_id = :twitch_channel_id
  AND faceit_player_id = :expected_player_id;
```

Run the upsert or delete with a short transaction. For conditional removal, inspect the affected row count and query the current association by channel ID in the same transaction when the delete matched no row. Respond with success only once the write commits. An unsuccessful or canceled selection makes no database mutation of its own. Unknown outcomes use a fresh authorized read (SAD Flow 3), which reports committed state at that read.

## Indexes

| Index | Columns | Query it serves |
|---|---|---|
| Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |

A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.

## Test fixtures

The existing backend tests use pytest and disposable SQLite databases created from `tmp_path`. During implementation, extend that pattern with the following deterministic, synthetic fixture cases.

- `channel_link` — one channel with a confirmed FACEIT Player ID and public display metadata, using identifiers such as `fixture-channel-a`, `fixture-player-shared`, `FixturePlayer`, and a database-only URL such as `https://example.test/players/fixture-player`.
- `two_channel_links` — separate test channels with the same Player ID for AC-17 and separate same-channel replacement and stale-unlink cases.
- `unconfigured_channel` — authorized channel with deliberately absent row.

No bootstrap or lookup seeds are part of the schema. Extend the existing temporary-database migration test during implementation to cover the table structure, non-null/unique-key enforcement, downgrade and re-upgrade. Exercise persistence after restart, same-ID refresh, competing successful saves, conditional unlink and channel isolation.

## Staged migrations

- [01_create_channel_links.up.sql](migrations/01_create_channel_links.up.sql)
- [01_create_channel_links.down.sql](migrations/01_create_channel_links.down.sql)

The SQL pair is staged in the feature folder. Implementation will promote the equivalent DDL to a newly numbered Alembic Python revision in `backend/migrations/versions/` and register the corresponding ORM mapping with the shared Base metadata. The actual revision number is assigned at promotion. Downgrading the feature removes the table and its links.
