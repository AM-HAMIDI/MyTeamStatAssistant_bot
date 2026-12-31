# MyTeamStatAssistant

[@MyTeamStatAssistant_bot](https://t.me/MyTeamStatAssistant_bot) is a personal developer assistant for Telegram, written in Python.
It currently offers basic commands. GitHub and coding agent alerts are planned.

## Current status

| Part | Status |
|---|---|
| `/start`, `/help`, `/add`, echo, menu buttons | Done |
| `.env` settings and proxy support | Done |
| Modular package structure | Done |
| Owner-only access | Next |
| GitHub alerts | Planned |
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

Get a token from [@BotFather](https://t.me/BotFather). Never commit `.env`.

## Commands

| Command | Description |
|---|---|
| `/start` | Show the menu |
| `/help` | List commands |
| `/add 2 3` | Add numbers |
| any text | The bot repeats it |

## Project structure

```
src/myteamstat/
├── bot.py             # builds and starts the app
├── config.py          # reads .env
├── authorization.py   # access control (planned)
├── handlers/          # Telegram commands and buttons
├── github/            # GitHub API features (planned)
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
- [ ] **0.2** Owner-only access and GitHub connection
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
