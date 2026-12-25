CREATE TABLE IF NOT EXISTS player_match_selections (
    faceit_player_id TEXT NOT NULL PRIMARY KEY,
    latest_faceit_match_id TEXT NOT NULL,
    latest_started_at INTEGER NOT NULL,
    FOREIGN KEY (latest_faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_player_match_selections_latest_match
    ON player_match_selections (latest_faceit_match_id);
