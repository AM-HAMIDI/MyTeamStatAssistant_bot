# MyTeamStatAssistant

[@MyTeamStatAssistant_bot](https://t.me/MyTeamStatAssistant_bot) is a personal developer assistant for Telegram, written in Python.
It can list your unread GitHub notifications. It also sends new ones automatically. Coding agent alerts are planned.

## Current status

| Part | Status |
|---|---|
| `/start`, `/help`, `/add`, echo, menu buttons | Done |
| `.env` settings and proxy support | Done |
| Modular package structure | Done |
| Owner-only access | Done |
| View unread GitHub notifications | Done |
| Automatic GitHub alerts | Done |
| Database | Planned |
| Claude Code alerts | Planned |

## Setup

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp -n .env.example .env   # then put your token in .env
myteamstat                # or: python -m myteamstat
```

Also set `OWNER_ID` (your Telegram user id, shown in the terminal when a blocked
message arrives) and `GITHUB_PAT` (classic token with the `notifications` scope).

Get a token from [@BotFather](https://t.me/BotFather). Never commit `.env`.

## Run as a service

Check the paths in `deploy/myteamstat.service`, then:

```bash
mkdir -p ~/.config/systemd/user
cp deploy/myteamstat.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now myteamstat
journalctl --user -u myteamstat -f   # logs
```

`POLL_MINUTES` in `.env` sets how often GitHub is checked (default 5).

## Commands

| Command | Description |
|---|---|
| `/start` | Show the menu |
| `/help` | List commands |
| `/add 2 3` | Add numbers |
| `/notifications` | Unread GitHub notifications |
| any text | The bot repeats it |

## Project structure

```
src/myteamstat/
├── bot.py             # builds and starts the app
├── config.py          # reads .env
├── authorization.py   # owner-only access
├── handlers/          # Telegram commands and buttons
├── github/            # GitHub API features
├── database/          # SQLite storage (planned)
└── agent/claude/      # Claude Code integration (planned)
tests/
```

## Adding a feature

1. Put the logic in its own folder, such as `github/`.
2. Add a module in `handlers/` with a `register(app)` function.
3. Call it in `bot.py` **before** `basic.register(app)`.
4. Add a test, then update the status table.

## Roadmap

- [x] **0.1** Basic bot and project structure
- [x] **0.2** Owner-only access and GitHub connection
- [ ] **0.3** Pull request alerts without duplicates (SQLite)
- [ ] **0.4** Invitations and other GitHub notifications
- [ ] **0.5** Claude Code task alerts
- [ ] **0.6** Usage reset countdown and alerts

## Tests

```bash
pytest
```

## Troubleshooting

- `Unknown scheme for proxy URL 'socks://...'`: set `PROXY_URL` in `.env`.
- `pip` fails because of the proxy: run `unset ALL_PROXY all_proxy` in that terminal.
- `Conflict` error: another copy of the bot is running.