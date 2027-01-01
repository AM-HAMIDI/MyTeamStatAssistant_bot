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
| Service that starts with the device (Linux, macOS, Windows, Android) | Done |
| Main buttons: Tasks, GitHub, Claude | Done |
| Database migrations | Done |
| Tests and executables built by GitHub Actions | Done |

## Where it runs

| Device | How | Starts |
|---|---|---|
| Linux | executable or Python | with the computer, before login |
| macOS (Apple silicon) | executable or Python | when you log in |
| Windows | executable or Python | when you log in |
| Android | Python in Termux | with the phone, using Termux:Boot |
| iPhone, iPad | cannot run the bot, but the Telegram app controls it | - |

iOS does not let an app keep a server running. Run the bot on another device and
use it from Telegram on the iPhone.

**Run only one copy at a time.** Two copies with the same token disturb each other.

**Claude Code alerts come only from the device that runs the bot.** If the bot is on
a server and Claude Code on your laptop, GitHub alerts work but Claude alerts do not.

## Setup

### With an executable (Linux, macOS, Windows)

No Python needed. Download the file for your system from the repository's Releases
page, or from the newest **Build executables** run on the Actions page, and unpack it
to a folder where it can stay. Then, in a terminal in that folder:

```bash
./myteamstat init              # creates ~/.myteamstat/.env, fill it in
./myteamstat run               # try it, stop with Ctrl+C
./myteamstat service install   # keep it running
```

On Windows, write `.\myteamstat.exe` instead of `./myteamstat`. The files are not
signed, so Windows and macOS warn about them. On macOS, run
`xattr -dr com.apple.quarantine .` in the folder first.

### With Python (3.10 or newer)

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
myteamstat init                # creates .env in this folder, fill it in
myteamstat run
```

### Android

Install **Termux** and **Termux:Boot** from F-Droid, and open Termux:Boot once. Get the
project into Termux, then in its folder:

```bash
pkg install python
pip install -e .
myteamstat init                # then: nano .env
myteamstat service install
```

Also turn off battery optimization for Termux, or Android will stop the bot.

### Settings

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
myteamstat service install     # start now and with the device
myteamstat service status      # active or inactive
myteamstat service restart     # after changing .env or the code
myteamstat service uninstall
```

After a crash the bot starts again within about 15 seconds (Windows: one minute). Run `install` again
after moving the program.

| System | What it uses | Logs |
|---|---|---|
| Linux | systemd user service | `journalctl --user -u myteamstat -f` |
| macOS | launchd agent | `myteamstat.log` next to `.env` |
| Windows | scheduled task | `myteamstat.log` next to `.env` |
| Android | Termux:Boot script | `myteamstat.log` next to `.env` |

No alerts are sent while the device is off or asleep. GitHub alerts and usage
resets arrive when it is back; Claude task alerts older than an hour are dropped.

## Connect Claude Code

```bash
myteamstat claude connect
myteamstat claude disconnect   # undo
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
next prompt or the end of the session. A prompt you queue while Claude is working
looks the same to the bot. In both cases the earlier task ends as `failed`, with the
note `replaced by next prompt`, and sends no alert.

Detecting crashed sessions needs Linux or Android. Elsewhere such a task stays
`running` until the next prompt in that session.

## Buttons and commands

`/start` shows the buttons. Each result has a **Refresh** button.

| Button | Command | Result |
|---|---|---|
| 📋 Tasks | `/tasks` | Table of Claude Code tasks |
| 🐙 GitHub | `/github` | Pull requests, notifications and invitations |
| 🤖 Claude | `/claude` | Claude usage, time until reset, running tasks |
| ❓ Help | `/help` | List of commands |
| | `/prs` | Up to 10 open pull requests from others |
| | `/notifications` | Up to 10 unread notifications |
| | `/add 2 3` | Add numbers |
| | any other text | The bot repeats it |

## Project structure

```
src/myteamstat/
├── cli.py               # the myteamstat command
├── bot.py               # builds and starts the app
├── config.py            # reads .env
├── paths.py             # where settings, database and logs live
├── env.example          # template for .env
├── authorization.py     # owner-only access
├── handlers/
│   ├── basic.py         # main buttons, start, help, add, echo
│   ├── view.py          # a result with a Refresh button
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
├── database/
│   ├── database.py      # opens and upgrades the SQLite file
│   ├── github.py        # alerts already sent
│   ├── claude.py        # Claude tasks and usage
│   └── migrations/      # SQL files that create and change the tables
└── service/manager.py   # background service for each system
packaging/               # builds and checks the executables
.github/workflows/       # tests.yml and build.yml
tests/
```

## Database

One SQLite file, `myteamstat.db`, next to `.env`. It is created and upgraded by itself.

| Table | Content |
|---|---|
| `sent` | GitHub alerts already sent, kept for 180 days |
| `claude_tasks` | The last 200 Claude Code tasks and subagents |
| `claude_usage` | Newest state of each usage limit |
| `claude_events` | Claude alerts waiting to be sent |

To change a table, add a file such as `migrations/003_name.sql`. Do not edit the old
files. Do not use `;` inside comments or text in them.

## Adding a feature

1. Put the logic in its own folder, such as `github/`.
2. Add a module in `handlers/` with a `register(app)` function. `add_view` gives you a
   command, a Refresh button and, if you want, a main button.
3. Call it in `bot.py` **before** `basic.register(app)`, and add the command to
   `COMMANDS` in `basic.py`.
4. Add a test, then update the status table.

## Roadmap

- [x] **0.1** Basic bot and project structure
- [x] **0.2** Owner-only access and GitHub connection
- [x] **0.3** Pull request alerts without duplicates (SQLite)
- [x] **0.4** Invitations and other GitHub notifications
- [x] **0.5** Claude Code task alerts
- [x] **0.6** Usage reset countdown and alerts
- [x] **0.7** Claude Code task table
- [x] **0.8** Main buttons, every system, migrations, GitHub workflows
- [ ] **0.9** Claude alerts from a laptop when the bot runs on a server

## Tests and releases

```bash
pytest
```

- **Tests** runs on every push, on Linux and Windows.
- **Build executables** runs when packaging or service code changes, or by hand from
  the Actions page. It also tests macOS, and installs the real service on Windows and
  macOS. Nothing in it tests Android.

To publish a release, change `__version__` in `src/myteamstat/__init__.py`, commit, then:

```bash
git tag v0.8.0 && git push origin v0.8.0
```

## Troubleshooting

- `Unknown scheme for proxy URL 'socks://...'`: set `PROXY_URL` in `.env`.
- `pip` fails because of the proxy: run `unset ALL_PROXY all_proxy` in that terminal.
- `Conflict` error: another copy of the bot is running.
  Run `myteamstat service uninstall` before you start the bot by hand.
- `Invitation alerts are off` in the logs: add the `repo:invite` scope to your token, then restart.
- `/claude` shows no data: run `myteamstat claude connect`, then send a message in a terminal session.
