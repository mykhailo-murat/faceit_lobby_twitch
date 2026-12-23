ALTER TABLE match_verification_work ADD COLUMN pending_observation TEXT;
ALTER TABLE match_verification_work ADD COLUMN recovery_pending INTEGER NOT NULL DEFAULT 0;
CREATE INDEX ix_match_verification_work_recovery_pending ON match_verification_work(recovery_pending);
