# Installation

[← Back to the README](../README.md)

`myteamstat` below means the program you unpacked: `./myteamstat` on Linux and macOS,
`.\myteamstat.exe` on Windows.

## Windows

Unpack the zip file to a folder such as `C:\myteamstat`, and open a terminal there. The
program is not signed, so Windows may warn you: choose **More info**, then **Run anyway**.

If `service install` says that access was denied, open the terminal with **Run as
administrator** and try again.

## macOS

The program is for Apple silicon and not signed by Apple. Allow it once:

```bash
xattr -dr com.apple.quarantine .
```

## Linux

Needs systemd, and a system about as new as Ubuntu 22.04. On other systems, or on ARM such
as a Raspberry Pi, use Python.

## Android

1. Install **Termux** and **Termux:Boot** from [F-Droid](https://f-droid.org), and open Termux:Boot once.
2. In Termux, unpack `myteamstat-android.tar.gz` and run `bash install.sh` in its folder.
3. Turn off battery optimization for Termux, or Android will stop the bot.

The start script is tested on Linux, but not yet on a real phone.

## Python

```bash
python3 -m venv ~/myteamstat-venv
~/myteamstat-venv/bin/pip install myteamstat_assistant-*.whl
~/myteamstat-venv/bin/myteamstat init
```

## The service

```bash
myteamstat service install     # start now and with the device
myteamstat service status      # active or inactive
myteamstat service restart     # after changing .env
myteamstat service uninstall
```

After a crash it starts again within about 15 seconds, on Windows after a minute. Run
`install` again after moving the program.

| System | What it uses | Log |
|---|---|---|
| Linux | systemd user service | `journalctl --user -u myteamstat -f` |
| macOS | launchd agent | `myteamstat.log` next to `.env` |
| Windows | scheduled task | `myteamstat.log` next to `.env` |
| Android | Termux:Boot script | `myteamstat.log` next to `.env` |

## Where the files are

`.env`, the database and your own themes are in `~/.myteamstat`, or in the project folder
when you run the source code. Choose another place with `myteamstat --home FOLDER`.

## Update

Stop the service, replace the program with the new one, and run `service install` again. If
you use Claude Code, also run `claude connect` again. Settings and history are kept.

## Problems

- **The bot does not answer.** Check `OWNER_ID`. The log shows `Blocked user id` with your id.
- **`Conflict` in the log.** Another copy uses the same token.
- **`Unknown scheme for proxy URL 'socks://...'`.** Set `PROXY_URL` in `.env`.
- **`pip` fails because of a proxy.** Run `unset ALL_PROXY all_proxy` first.
- **Text instead of pictures.** Pillow is missing. On Android: `pkg install python-pillow`.
