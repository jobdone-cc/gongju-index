ALTER TABLE author_submissions ADD COLUMN record_kind TEXT NOT NULL DEFAULT 'public_unverified' CHECK (record_kind IN ('public_unverified', 'acceptance_test'));
