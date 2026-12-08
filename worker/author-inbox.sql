CREATE TABLE IF NOT EXISTS author_submissions (
    id TEXT PRIMARY KEY NOT NULL,
    tool_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    message TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'published', 'rejected')),
    record_kind TEXT NOT NULL DEFAULT 'public_unverified' CHECK (record_kind IN ('public_unverified', 'acceptance_test')),
    received_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS author_submission_images (
    token TEXT PRIMARY KEY NOT NULL,
    submission_id TEXT NOT NULL REFERENCES author_submissions(id) ON DELETE CASCADE,
    product_name TEXT NOT NULL,
    preview_url TEXT NOT NULL,
    jpeg BLOB NOT NULL
);
