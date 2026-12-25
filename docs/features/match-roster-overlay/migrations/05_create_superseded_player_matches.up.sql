CREATE TABLE superseded_player_matches (
    faceit_match_id TEXT NOT NULL REFERENCES matches(faceit_match_id),
    faceit_player_id TEXT NOT NULL,
    PRIMARY KEY (faceit_match_id, faceit_player_id)
);

INSERT INTO superseded_player_matches (faceit_match_id, faceit_player_id)
SELECT r.faceit_match_id, r.faceit_player_id
FROM match_roster_players AS r
JOIN matches AS m ON m.faceit_match_id = r.faceit_match_id
JOIN player_match_selections AS s ON s.faceit_player_id = r.faceit_player_id
WHERE r.faceit_match_id <> s.latest_faceit_match_id
  AND m.gameplay_started_at < s.latest_started_at;
