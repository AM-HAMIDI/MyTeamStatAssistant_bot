# Claude Code

[← Back to the README](../README.md)

```bash
myteamstat claude connect
myteamstat claude disconnect   # undo
```

`connect` adds hooks and a status line to `~/.claude/settings.json`, after saving a backup.
Your other hooks are kept. Restart open Claude Code sessions afterwards, and run it again
after each update of the bot. If you already have a status line, nothing is changed.

## The task table

| Section | Content |
|---|---|
| Running | Prompts Claude is working on, with a progress bar when it has a plan. `↳` is a subagent |
| Remaining | Planned steps that are not finished |
| Done | Claude finished its answer. This does not check that the answer is right |
| Failed | An error, a closed session, a crash, or you pressed Esc |

The numbers at the top count today. The lists show the newest tasks, also from before.

- **Remaining is often empty.** Newer models do not write a plan by default. To ask for
  one, start Claude Code with `CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude`.
- When you queue a prompt while Claude works, both tasks end together with one alert.
- A task with subagents in the background stays running until they are finished.
- You get no alert for a task you stopped yourself, or for subagents.
- Seeing that you pressed Esc needs Claude Code 2.1.335 or newer.
- Crashed sessions are found only on Linux and Android. Elsewhere such a task stays running.

## Limits

Claude Code tells its limits only to the status line, for Claude subscribers, in a terminal
session. The bot learns the reset time there, and tells you when it passes, even if Claude
Code is closed by then. Use in other places, such as claude.ai, appears after your next
terminal session.

## Privacy

The first 60 characters of each prompt and the names of planned steps are saved in the
database on your device. They go to Telegram only with `CLAUDE_SHOW_TITLES=1`. Claude's
answers are never saved.
