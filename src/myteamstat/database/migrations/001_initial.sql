-- Databases made before migrations existed may already have these tables

-- GitHub alerts already sent
CREATE TABLE IF NOT EXISTS sent (
    thread_id TEXT,
    updated_at TEXT,
    PRIMARY KEY (thread_id, updated_at)
);

-- The newest state of each Claude usage window
CREATE TABLE IF NOT EXISTS claude_usage (
    window TEXT PRIMARY KEY,
    used REAL,
    resets_at INTEGER,
    notified INTEGER DEFAULT 0
);

-- Alerts waiting to be sent, kind is reset or waiting
CREATE TABLE IF NOT EXISTS claude_events (
    id INTEGER PRIMARY KEY,
    kind TEXT,
    project TEXT,
    detail TEXT,
    created_at INTEGER
);

-- kind is task (one prompt you sent) or agent (a subagent)
-- status is running, done or failed
CREATE TABLE IF NOT EXISTS claude_tasks (
    id INTEGER PRIMARY KEY,
    kind TEXT,
    session_id TEXT,
    agent_id TEXT,
    project TEXT,
    title TEXT,
    process TEXT,
    status TEXT DEFAULT 'running',
    detail TEXT DEFAULT '',
    started_at INTEGER,
    finished_at INTEGER,
    announced INTEGER DEFAULT 0
);

DROP TABLE IF EXISTS claude_turns
