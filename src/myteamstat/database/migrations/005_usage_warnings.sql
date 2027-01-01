-- The highest warning level already announced in this window
ALTER TABLE claude_usage ADD COLUMN warned INTEGER DEFAULT 0
