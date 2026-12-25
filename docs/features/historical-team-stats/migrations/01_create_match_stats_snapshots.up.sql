CREATE TABLE IF NOT EXISTS match_stats_snapshots (
    faceit_match_id TEXT NOT NULL PRIMARY KEY,
    generation INTEGER NOT NULL,
    gameplay_started_at INTEGER,
    map_pool_version TEXT,
    map_pool TEXT,
    team_names TEXT,
    published_at_ms INTEGER,
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);
