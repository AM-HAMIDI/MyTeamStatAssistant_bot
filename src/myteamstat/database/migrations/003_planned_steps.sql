-- Steps Claude planned for its work, from its own task list
CREATE TABLE claude_steps (
    session_id TEXT,
    step_id TEXT,
    project TEXT,
    title TEXT,
    done INTEGER DEFAULT 0,
    created_at INTEGER,
    PRIMARY KEY (session_id, step_id)
)
