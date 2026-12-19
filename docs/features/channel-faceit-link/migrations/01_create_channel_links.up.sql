-- Stage for the feature's Alembic upgrade. Assign the live revision at promotion.
CREATE TABLE IF NOT EXISTS channel_links (
    twitch_channel_id TEXT NOT NULL PRIMARY KEY,
    faceit_player_id TEXT NOT NULL,
    faceit_nickname TEXT NOT NULL,
    faceit_profile_url TEXT NOT NULL
);
