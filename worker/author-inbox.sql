CREATE TABLE IF NOT EXISTS author_submissions (
    id TEXT PRIMARY KEY NOT NULL,
    tool_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    message TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'published', 'rejected')),
    received_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
