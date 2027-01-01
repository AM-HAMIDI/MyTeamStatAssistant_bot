# MyTeamStatAssistant

[@MyTeamStatAssistant_bot](https://t.me/MyTeamStatAssistant_bot) is a personal developer assistant for Telegram, written in Python.
It sends you an alert when:

- someone opens a pull request to a repository you own
- you get a GitHub notification or a repository invitation
- your Claude usage limit resets
- a Claude Code task finishes, fails, or waits for you

It also keeps a table of your Claude Code tasks: running, done and failed.

## Current status

| Part | Status |
|---|---|
| `/start`, `/help`, `/add`, echo, menu buttons | Done |
| `.env` settings and proxy support | Done |
| Modular package structure | Done |
| Owner-only access | Done |
| View unread GitHub notifications | Done |
| Automatic GitHub alerts | Done |
| Pull request and invitation alerts | Done |
| SQLite database (no duplicate alerts) | Done |
| Claude Code task alerts | Done |
| Claude Code task table (`/tasks`) | Done |
| Claude usage reset alerts and countdown | Done |
| Service that starts with the computer | Done |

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

| Setting | Meaning |
|---|---|
| `HTTP_API` | Bot token (required) |
| `OWNER_ID` | Your Telegram user id, shown in the terminal when a blocked message arrives |
| `GITHUB_PAT` | Classic GitHub token, see the scopes below |
| `PROXY_URL` | Proxy for Telegram and GitHub, may be empty |
| `POLL_MINUTES` | How often GitHub is checked (default 5) |
| `CLAUDE_MIN_SECONDS` | Shorter Claude tasks send no alert (default 0, every task does) |
| `CLAUDE_SHOW_TITLES` | `1` also sends the first 60 characters of your prompts to Telegram (default 0) |

GitHub token scopes:

| Scope | Gives you |
|---|---|
| `notifications` | Notifications, and pull requests to your **public** repositories |
| `repo:invite` | Repository invitations |
| `repo` | All of the above, and pull requests to your **private** repositories. It also allows writing to your code, so keep the token safe |

## Run as a service

```bash
./deploy/install.sh
```

This installs a systemd user service that starts when the computer starts, even
before you log in, and restarts after a crash. If the network or proxy is not
ready yet, it tries again every 15 seconds. Run the script again after moving
the project.

```bash
systemctl --user status myteamstat      # is it running?
systemctl --user restart myteamstat     # after changing .env or the code
journalctl --user -u myteamstat -f      # logs
systemctl --user disable --now myteamstat   # stop and do not start again
```

No alerts are sent while the computer is off or asleep. GitHub alerts and usage
resets arrive when it is back; Claude task alerts older than an hour are dropped.

## Connect Claude Code

```bash
.venv/bin/myteamstat-claude-setup            # connect
.venv/bin/myteamstat-claude-setup --remove   # undo
```

This adds hooks and a status line to `~/.claude/settings.json`, after saving a
backup. Your other hooks are kept. Restart open Claude Code sessions afterwards.
Run it again after an update of the bot, in case it uses new hooks.

- Claude Code gives its usage limits only to the status line, for Claude
  subscribers, in a terminal session. The bot learns the reset time there and
  alerts you when it passes, even if Claude Code is closed by then.
- Usage from elsewhere, such as claude.ai, appears after your next terminal session.
- The start of each prompt is saved in `myteamstat.db` on this computer. It is sent
  to Telegram only with `CLAUDE_SHOW_TITLES=1`. Answers are never saved.

### Task table

```
   STATUS  TASK             TIME
🔄 running #12 my-app       4m
🔄 running ↳ Explore        1m
✅ done    #11 website      12m
❌ failed  #10 my-app       2m
   rate limit
```

One task is one prompt you send, until Claude finishes answering it. `↳` marks a
subagent; these are listed but send no alert. The table shows running tasks and the
10 that ended last.

| Status | When |
|---|---|
| running | Claude is working, or waiting for your permission |
| done | Claude finished its answer. This does not check that the answer is right |
| failed | An error, a closed session, a crash, or an interruption |

Claude Code does not report a press of Esc, so that task stays `running` until your
next prompt or the end of the session. It sends no alert.

## Commands

| Command | Description |
|---|---|
| `/start` | Show the menu |
| `/help` | List commands |
| `/add 2 3` | Add numbers |
| `/notifications` | Unread GitHub notifications |
| `/prs` | Open pull requests from others to your repositories |
| `/tasks` | Table of Claude Code tasks, with a Refresh button |
| `/claude` | Claude usage and time until reset |
| any text | The bot repeats it |

## Project structure

```
src/myteamstat/
├── bot.py               # builds and starts the app
├── config.py            # reads .env
├── authorization.py     # owner-only access
├── handlers/            # Telegram commands and buttons
│   ├── basic.py
│   ├── github.py
│   └── claude.py
├── github/
│   ├── client.py        # GitHub API requests
│   ├── notification.py  # unread notifications
│   ├── pr.py            # pull requests to your repositories
│   ├── invitation.py    # repository invitations
│   └── watcher.py       # timer that sends GitHub alerts
├── agent/claude/
│   ├── setup.py         # connects Claude Code to the bot
│   ├── recorder.py      # run by Claude Code, saves events
│   ├── process.py       # detects crashed sessions
│   ├── messages.py      # task table and alert texts
│   └── watcher.py       # timer that sends Claude alerts
└── database/
    ├── database.py      # the SQLite file
    ├── github.py        # alerts already sent
    └── claude.py        # Claude tasks and usage
deploy/
├── install.sh           # installs the service
└── myteamstat.service   # service template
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
- [x] **0.3** Pull request alerts without duplicates (SQLite)
- [x] **0.4** Invitations and other GitHub notifications
- [x] **0.5** Claude Code task alerts
- [x] **0.6** Usage reset countdown and alerts
- [x] **0.7** Claude Code task table

## Tests

```bash
pytest
```

## Troubleshooting

- `Unknown scheme for proxy URL 'socks://...'`: set `PROXY_URL` in `.env`.
- `pip` fails because of the proxy: run `unset ALL_PROXY all_proxy` in that terminal.
- `Conflict` error: another copy of the bot is running.
  Stop the service before you start the bot by hand.
- `Invitation alerts are off` in the logs: add the `repo:invite` scope to your token, then restart.
- `/claude` shows no data: run the Claude setup, then send a message in a terminal session.
