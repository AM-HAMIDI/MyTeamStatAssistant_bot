<div align="center">

![MyTeamStatAssistant: Claude Code and GitHub in your Telegram](docs/images/banner.png)

[![Tests](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/tests.yml)
[![Feature tests](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/features.yml/badge.svg?branch=main)](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/features.yml)
[![Build executables](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/actions/workflows/build.yml)

[Download](#download) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Themes](#themes) · [Guides](#guides)

</div>

A personal assistant bot for developers. It runs on your own device with your own tokens,
and only answers you.

| | |
|---|---|
| 📋 **Claude tasks** | What is running, remaining, done and failed, as one picture |
| ⚠️ **Claude limits** | A warning at 80% and 95%, and a message when the limit resets |
| 🐙 **GitHub** | New pull requests, notifications and invitations |
| 🔀 **Pull requests** | Comment, approve and merge from Telegram. Conflicts are explained, not hidden |
| ❌ **Your refused pull requests** | Who asked for changes, and what they wrote |
| 📊 **Daily summary** | Your day in one picture, on request or every evening |
| 🎨 **Themes** | Six looks for pictures, buttons and alerts, or your own |

<p align="center">
  <img src="docs/images/tasks.png" width="48%" alt="Task table with sections for running, remaining, done and failed tasks">
  <img src="docs/images/summary.png" width="48%" alt="Daily summary with projects, Claude usage and GitHub numbers">
</p>

## Download

Everything is on the [releases page](https://github.com/AM-HAMIDI/MyTeamStatAssistant_bot/releases/latest).

| Device | File | Starts |
|---|---|---|
| Windows | `myteamstat-windows-x64.zip` | when you log in |
| Linux | `myteamstat-linux-x64.tar.gz` | with the computer, before login |
| macOS, Apple silicon | `myteamstat-macos-arm64.tar.gz` | when you log in |
| Android, with Termux | `myteamstat-android.tar.gz` | with the phone |
| Anything with Python 3.10 | the `.whl` file | depends on the system |
| iPhone, iPad | not possible, see below | - |

iOS does not let an app keep a server running. Run the bot on another device, and use it
from Telegram on your iPhone.

## Quick start

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Create a [classic GitHub token](https://github.com/settings/tokens). See [which scopes](docs/github.md#token) you need.
3. Unpack the download to a folder where it can stay, and open a terminal there:

```bash
./myteamstat init              # asks for your tokens and settings
./myteamstat service install   # starts now, and with the device
./myteamstat claude connect    # optional: Claude Code on this device
```

4. Send `/start` to your bot.

On Windows, write `.\myteamstat.exe`. On Android, run `bash install.sh` instead.
The [installation guide](docs/installation.md) has the details for each system.

Instead of answering questions, you can hand over a finished file, or single values:

```bash
./myteamstat init --env my.env
./myteamstat init --http-api 123:ABC --owner-id 42 --github-pat ghp_xxx --poll-minutes 5
```

## How it works

```mermaid
flowchart TB
    you(["📱 You, in Telegram"])
    claude["🤖 Claude Code<br/>on the same device"]
    github["🐙 GitHub"]

    subgraph device["Your device: one background service"]
        direction TB
        lock{{"🔒 Owner check<br/>everyone else is ignored"}}

        subgraph views["Buttons and commands"]
            direction LR
            v1["📋 Tasks"]
            v2["🤖 Claude"]
            v3["📊 Summary"]
            v4["🐙 GitHub"]
            v5["🔀 Pull request<br/>comment, approve, merge"]
            v6["🎨 Theme"]
        end

        subgraph timers["Timers"]
            direction LR
            t1["Claude watcher<br/>every 10 seconds"]
            t2["GitHub watcher<br/>every POLL_MINUTES"]
            t3["Daily summary<br/>at SUMMARY_TIME"]
        end

        recorder["Recorder<br/>hooks and status line"]
        db[("SQLite<br/>tasks, limits, sent alerts")]
        api["GitHub client<br/>retries reading, never repeats a change"]
        draw["Pictures and icons<br/>in your theme"]
    end

    you -->|message or button| lock --> views
    claude -->|events| recorder --> db
    db --> views
    db <--> timers
    views <--> api
    timers <--> api
    api <--> github
    views --> draw
    timers --> draw
    draw -->|answers and alerts| you
```

| What happens | Who handles it | What you get |
|---|---|---|
| Claude starts, finishes, fails or waits | recorder → database → Claude watcher | an alert, and a row in the table |
| A Claude limit reaches 80% or 95%, or resets | status line → database → Claude watcher | one alert for each |
| Someone opens a pull request to your repository | GitHub watcher | an alert with a button to review it |
| A reviewer refuses your pull request | GitHub watcher | the review and its comments |
| You press **Merge** | pull request view | a question first, then the merge. With a conflict: the files and commands for your editor |
| You press **Summary**, or the day ends | summary | your day as a picture |

## Commands

The main buttons do the same as the commands. Each result has a **Refresh** button.

| Command | Result |
|---|---|
| `/tasks` | Claude tasks: running, remaining, done, failed |
| `/claude` | Claude limits and when they reset |
| `/github` | Pull requests, notifications and invitations |
| `/prs` | Pull requests to you and from you, each with its actions |
| `/notifications` | Unread GitHub notifications |
| `/summary` | Your day |
| `/theme` | Change the look |
| `/help`, `/start` | List of commands, main buttons |

`/add 2 3` adds numbers, and any other text is repeated.

## Themes

Press **Theme** and choose. To make your own, see [the theme guide](src/myteamstat/assets/themes/README.md).

![Six themes: Midnight, Ocean, Forest, Sunset, Daylight and Paper](docs/images/themes.png)

## Settings

`myteamstat init` creates a file named `.env`. After changing it, run `myteamstat service restart`.

| Setting | Meaning | Default |
|---|---|---|
| `HTTP_API` | Bot token | required |
| `OWNER_ID` | Your Telegram user id. Without it nobody gets an answer, and the log shows the id of whoever writes | |
| `GITHUB_PAT` | GitHub token | no GitHub |
| `PROXY_URL` | Proxy for Telegram and GitHub | none |
| `POLL_MINUTES` | How often GitHub is checked | 5 |
| `CLAUDE_MIN_SECONDS` | Claude tasks shorter than this send no alert | 0 |
| `CLAUDE_SHOW_TITLES` | `1` sends the start of your prompts and the names of steps to Telegram | 0 |
| `CLAUDE_WARN_PERCENT` | When to warn about a limit | 80,95 |
| `SUMMARY_TIME` | Send the summary every day at this time, such as `21:00` | off |

## Good to know

- **Run one copy per bot token.** Two copies disturb each other.
- **Claude alerts come only from the device that runs the bot.** With the bot on a server,
  Claude Code on your laptop is not seen.
- **Your tokens stay on your device**, in a file only you can read. Never share `.env`.
- **No alerts while the device sleeps.** Most of them arrive when it wakes up.

## Guides

- [Installation on each system](docs/installation.md)
- [Claude Code: tasks, limits and privacy](docs/claude-code.md)
- [GitHub: token, pull requests and conflicts](docs/github.md)
- [Development: structure, database, tests and releases](docs/development.md)

## Status

| Version | Content | |
|---|---|---|
| 0.1 to 0.8 | Bot, GitHub alerts, Claude alerts, database, services for each system | ✅ |
| 1.0 | Task table as a picture, first release | ✅ |
| 1.1 | Themes, limit warnings, pull request actions, daily summary, easy setup, Android package | ✅ |
| Next | Claude alerts from several devices | planned |
