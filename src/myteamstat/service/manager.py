"""Keeps the bot running in the background, in the way each system prefers.

Linux: systemd user service. macOS: launchd agent. Windows: scheduled task.
Android: Termux:Boot script.
"""
import os
import plistlib
import shlex
import signal
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from myteamstat.paths import FROZEN, HOME, LOG_FILE, program

NAME = "myteamstat"
RESTART_SECONDS = 15


def call(*command: str, check: bool = True) -> str:
    result = subprocess.run(command, capture_output=True, text=True, errors="replace")
    output = (result.stdout + result.stderr).strip()
    if check and result.returncode:
        raise SystemExit(f"{command[0]} failed: {output}")
    return output


class Systemd:
    path = Path.home() / ".config/systemd/user" / f"{NAME}.service"

    def text(self) -> str:
        def quote(value) -> str:
            value = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
            return f'"{value}"'

        command = " ".join(quote(part).replace("$", "$$") for part in [*program(), "run"])
        return f"""\
[Unit]
Description=MyTeamStatAssistant Telegram bot
# Never give up, for example while the network or proxy is still starting
StartLimitIntervalSec=0

[Service]
Environment={quote(f"MYTEAMSTAT_HOME={HOME}")}
ExecStart={command}
Restart=always
RestartSec={RESTART_SECONDS}
NoNewPrivileges=true

[Install]
WantedBy=default.target
"""

    def install(self) -> str:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.text(), encoding="utf-8")
        # Without lingering, user services only run while you are logged in
        call("loginctl", "enable-linger")
        call("systemctl", "--user", "daemon-reload")
        call("systemctl", "--user", "enable", NAME)
        call("systemctl", "--user", "restart", NAME)
        return f"Installed. Logs: journalctl --user -u {NAME} -f"

    def uninstall(self) -> str:
        call("systemctl", "--user", "disable", "--now", NAME, check=False)
        self.path.unlink(missing_ok=True)
        call("systemctl", "--user", "daemon-reload")
        return "Removed."

    def restart(self) -> str:
        call("systemctl", "--user", "restart", NAME)
        return "Restarted."

    def status(self) -> str:
        return call("systemctl", "--user", "is-active", NAME, check=False)


class Launchd:
    label = "io.github.myteamstat"
    path = Path.home() / "Library/LaunchAgents" / f"{label}.plist"

    def __init__(self) -> None:
        self.domain = f"gui/{os.getuid()}"
        self.target = f"{self.domain}/{self.label}"

    def text(self) -> bytes:
        return plistlib.dumps({
            "Label": self.label,
            "ProgramArguments": [*program(), "run", "--log-file"],
            "EnvironmentVariables": {"MYTEAMSTAT_HOME": str(HOME)},
            "RunAtLoad": True,
            "KeepAlive": True,
            "ThrottleInterval": RESTART_SECONDS,
        })

    def install(self) -> str:
        call("launchctl", "bootout", self.target, check=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_bytes(self.text())
        call("launchctl", "bootstrap", self.domain, str(self.path))
        return f"Installed. It starts when you log in. Logs: {LOG_FILE}"

    def uninstall(self) -> str:
        call("launchctl", "bootout", self.target, check=False)
        self.path.unlink(missing_ok=True)
        return "Removed."

    def restart(self) -> str:
        call("launchctl", "kickstart", "-k", self.target)
        return "Restarted."

    def status(self) -> str:
        return "active" if "pid = " in call("launchctl", "print", self.target, check=False) \
            else "inactive"


class WindowsTask:
    def text(self) -> str:
        user = escape(f"{os.environ.get('USERDOMAIN', '.')}\\{os.environ.get('USERNAME', '')}")
        command, *arguments = program()
        # The variants that do not open a console window
        folder = Path(command).parent
        quiet = folder / ("myteamstatw.exe" if FROZEN else "pythonw.exe")
        command = quiet if quiet.exists() else Path(command)
        arguments = subprocess.list2cmdline(
            [*arguments, "--home", str(HOME), "run", "--log-file"])
        return f"""\
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{user}</UserId></LogonTrigger></Triggers>
  <Principals><Principal id="Author">
    <UserId>{user}</UserId><LogonType>InteractiveToken</LogonType>
    <RunLevel>LeastPrivilege</RunLevel>
  </Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <RestartOnFailure><Interval>PT1M</Interval><Count>999</Count></RestartOnFailure>
  </Settings>
  <Actions Context="Author"><Exec>
    <Command>{escape(str(command))}</Command>
    <Arguments>{escape(arguments)}</Arguments>
    <WorkingDirectory>{escape(str(HOME))}</WorkingDirectory>
  </Exec></Actions>
</Task>
"""

    def install(self) -> str:
        file = HOME / "service.xml"
        file.write_text(self.text(), encoding="utf-16")
        try:
            call("schtasks", "/End", "/TN", NAME, check=False)
            call("schtasks", "/Create", "/F", "/TN", NAME, "/XML", str(file))
        except SystemExit as error:
            raise SystemExit(f"{error}\nIf access was denied, run this in a terminal opened "
                             "with 'Run as administrator'.") from None
        finally:
            file.unlink()
        call("schtasks", "/Run", "/TN", NAME)
        return f"Installed. It starts when you log in. Logs: {LOG_FILE}"

    def uninstall(self) -> str:
        call("schtasks", "/End", "/TN", NAME, check=False)
        call("schtasks", "/Delete", "/F", "/TN", NAME)
        return "Removed."

    def restart(self) -> str:
        call("schtasks", "/End", "/TN", NAME, check=False)
        call("schtasks", "/Run", "/TN", NAME)
        return "Restarted."

    def status(self) -> str:
        # schtasks translates its words, PowerShell does not
        state = call("powershell", "-NoProfile", "-Command",
                     f"(Get-ScheduledTask -TaskName {NAME}).State", check=False)
        return "active" if state == "Running" else "inactive"


class Termux:
    """A script that Termux:Boot starts with the phone. It restarts the bot itself."""
    path = Path.home() / ".termux/boot" / NAME
    pid_file = HOME / "service.pid"

    def text(self) -> str:
        shell = Path(os.environ.get("PREFIX", "/usr")) / "bin/sh"
        return f"""\
#!{shell}
termux-wake-lock
export MYTEAMSTAT_HOME={shlex.quote(str(HOME))}
echo $$ > {shlex.quote(str(self.pid_file))}
trap 'kill "$child"; exit 0' TERM
while true; do
    {shlex.join([*program(), "run", "--log-file"])} >/dev/null 2>&1 &
    child=$!
    wait "$child"
    sleep {RESTART_SECONDS} &
    child=$!
    wait "$child"
done
"""

    def _pid(self) -> int | None:
        """The running script, if its id was not taken over by another program."""
        try:
            pid = int(self.pid_file.read_text())
            command = Path(f"/proc/{pid}/cmdline").read_bytes()
        except (OSError, ValueError):
            return None
        return pid if str(self.path).encode() in command else None

    def _start(self) -> None:
        subprocess.Popen([str(self.path)], start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _stop(self) -> None:
        pid = self._pid()
        if pid:
            os.kill(pid, signal.SIGTERM)
        self.pid_file.unlink(missing_ok=True)

    def install(self) -> str:
        self._stop()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.text(), encoding="utf-8")
        self.path.chmod(0o700)
        self._start()
        return ("Installed. To start with the phone, install the Termux:Boot app and open it once."
                f"\nLogs: {LOG_FILE}")

    def uninstall(self) -> str:
        self._stop()
        self.path.unlink(missing_ok=True)
        return "Removed."

    def restart(self) -> str:
        if not self.path.exists():
            raise SystemExit("Not installed. Run: myteamstat service install")
        self._stop()
        self._start()
        return "Restarted."

    def status(self) -> str:
        return "active" if self._pid() else "inactive"


def current():
    if "com.termux" in os.environ.get("PREFIX", ""):
        return Termux()
    if sys.platform == "win32":
        return WindowsTask()
    if sys.platform == "darwin":
        return Launchd()
    if sys.platform.startswith("linux"):
        return Systemd()
    raise SystemExit(f"Services are not supported on {sys.platform}. Use: myteamstat run")
