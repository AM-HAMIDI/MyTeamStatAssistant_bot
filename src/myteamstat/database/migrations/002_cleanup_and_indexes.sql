-- When each alert was sent, so old rows can be removed
ALTER TABLE sent ADD COLUMN sent_at INTEGER;
UPDATE sent SET sent_at = CAST(strftime('%s', 'now') AS INTEGER);

CREATE INDEX claude_tasks_by_status ON claude_tasks (status, finished_at);
CREATE INDEX claude_tasks_by_session ON claude_tasks (session_id, status);

-- The old wording was wrong for prompts queued while Claude was working
UPDATE claude_tasks SET detail = 'replaced by next prompt' WHERE detail = 'interrupted'
