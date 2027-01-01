# GitHub

[← Back to the README](../README.md)

## Token

The bot needs a [classic token](https://github.com/settings/tokens). Give it only what you use:

| Scope | Allows |
|---|---|
| `notifications` | Notifications, and seeing pull requests in public repositories |
| `repo:invite` | Seeing invitations |
| `public_repo` | Comment, approve and merge in public repositories |
| `repo` | All of this, also in private repositories |

`public_repo` and `repo` also allow changing code, so keep the token safe.

## Pull requests

`/prs` lists pull requests to repositories you own, and your own. Press one to see its
branches, size, reviews and checks, and to act on it.

- **Comment**: the bot asks for the text. Reply to that message, and it is posted.
- **Approve** and **Merge** always ask first. They apply to the exact commit you were shown:
  if new commits arrive meanwhile, nothing happens and you see the new state.
- **Merge** is missing when merging is impossible, and the message says why. It uses the first
  method your repository allows: merge, squash, then rebase.
- GitHub does not let you approve your own pull request.

If the connection breaks at the wrong moment, the bot says that it does not know whether the
change worked. It never repeats a change by itself.

### Merge conflicts

A conflict needs a person who reads both sides, so the bot does not offer to solve it. It shows
the files that changed on both sides, which is where the conflict is, and the commands to solve
it in your code editor.

## Your pull requests

You get a message when:

- you open one, with a button to check, comment or merge it
- a reviewer requests changes, with the review and up to five comments on the code
- someone else closes your pull request without merging it, with the last comment

## How often

GitHub is checked every `POLL_MINUTES`. Each pull request, review, invitation and notification
is announced once, also after a restart.
