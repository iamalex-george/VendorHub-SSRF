-- VendorHub Database Schema
-- Project: Intermediate SSRF Security Lab
-- Supports isolated, persistent browser workspaces.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workspaces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_activity_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workspace_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workspace_id INTEGER NOT NULL UNIQUE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    workspace_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    fetched_content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lab_state (
    workspace_id INTEGER PRIMARY KEY,
    solved INTEGER NOT NULL DEFAULT 0
        CHECK (solved IN (0, 1)),
    solved_at TEXT,
    reset_count INTEGER NOT NULL DEFAULT 0
        CHECK (reset_count >= 0),
    last_reset_at TEXT,
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_workspace_tokens_hash
ON workspace_tokens(token_hash);
