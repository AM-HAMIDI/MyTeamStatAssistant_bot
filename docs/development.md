# Development

[← Back to the README](../README.md)

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
myteamstat init
myteamstat run
pytest
```

## Structure

```
src/myteamstat/
├── cli.py               # the myteamstat command
├── bot.py               # builds and starts the app
├── config.py            # reads .env
├── setup_env.py         # creates .env
├── paths.py             # where files live
├── authorization.py     # owner-only access
├── themes.py            # loads themes
├── summary.py           # collects the daily summary
├── example.py           # invented data for previews
├── handlers/            # what you see in Telegram
│   ├── basic.py         # main buttons, start, help, add, echo
│   ├── view.py          # a result with a Refresh button
│   ├── claude.py        # tasks and limits
│   ├── github.py        # lists from GitHub
│   ├── pull_request.py  # comment, approve, merge
│   ├── summary.py
│   └── theme.py
├── github/              # what GitHub knows
│   ├── client.py        # requests and their errors
│   ├── notification.py, invitation.py
│   ├── pr.py            # lists of pull requests
│   ├── pull_request.py  # one pull request in detail
│   ├── refusal.py       # why yours was not accepted
│   └── watcher.py       # timer that sends alerts
├── agent/claude/        # what Claude Code does
│   ├── setup.py         # connects Claude Code
│   ├── recorder.py      # run by Claude Code, saves events
│   ├── process.py       # detects crashed sessions
│   ├── board.py         # sorts tasks for the table
│   ├── messages.py      # texts
│   └── watcher.py       # timer that sends alerts
├── images/              # draws the pictures
├── database/            # SQLite, with migrations/
├── service/manager.py   # background service for each system
└── assets/              # themes and fonts
packaging/               # executables and the Android installer
tests/
```

## Add a feature

1. Create a branch such as `feature/name`.
2. Put the logic in its own module, and what you see in `handlers/`, with a `register(app)`
   function. `add_view` gives you a command, a Refresh button and a main button.
3. Call it in `bot.py` before `basic.register(app)`, and add it to `COMMANDS` in `basic.py`.
4. Write a test, and add it as a step to `.github/workflows/features.yml`.

`recorder.py` and everything it imports must use only the standard library, because Claude
Code runs it on every event.

## Database

One file, `myteamstat.db`. It upgrades itself when the program starts.

| Table | Content |
|---|---|
| `claude_tasks` | The last 500 tasks and subagents |
| `claude_steps` | Steps Claude planned |
| `claude_usage` | State of each limit |
| `claude_events` | Alerts waiting to be sent |
| `sent` | GitHub alerts already sent, kept for 180 days |
| `github_prs` | Pull requests behind buttons |
| `settings` | Choices made in Telegram |

To change a table, add a file such as `migrations/007_name.sql`. Do not edit released files,
and do not use `;` inside comments or text in them.

## Checks on GitHub

| Workflow | When | What |
|---|---|---|
| Tests | every push | all tests, on Linux and Windows |
| Feature tests | `main` and `feature/` branches | one step per feature |
| Build executables | changes to packaging or services, and version tags | builds, tries and packs each program, and installs the real service on Windows and macOS |

## Release

Change `__version__` in `src/myteamstat/__init__.py`, commit, then:

```bash
git tag v1.1.0 && git push origin v1.1.0
```

GitHub builds every package, adds checksums and publishes the release.
