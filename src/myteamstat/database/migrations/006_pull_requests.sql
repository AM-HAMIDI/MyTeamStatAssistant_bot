-- Short numbers for pull requests, because Telegram buttons hold only 64 bytes
CREATE TABLE github_prs (
    id INTEGER PRIMARY KEY,
    repo TEXT,
    number INTEGER,
    UNIQUE (repo, number)
)
