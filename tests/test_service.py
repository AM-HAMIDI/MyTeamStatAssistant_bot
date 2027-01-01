import os
import plistlib
import subprocess
import sys
import time
from xml.etree import ElementTree

import pytest

from myteamstat import cli, paths
from myteamstat.service import manager


def test_systemd_unit_starts_the_bot(monkeypatch):
    monkeypatch.setattr(manager, "program", lambda: ["/my apps/100%/myteamstat"])
    text = manager.Systemd().text()
    assert 'ExecStart="/my apps/100%%/myteamstat" "run"' in text
    assert "Restart=always" in text


def test_launchd_file_starts_the_bot(monkeypatch):
    monkeypatch.setattr(manager.os, "getuid", lambda: 501, raising=False)
    data = plistlib.loads(manager.Launchd().text())
    assert data["ProgramArguments"] == [*manager.program(), "run", "--log-file"]
    assert data["RunAtLoad"] and data["KeepAlive"]


def test_windows_task_is_valid_xml(monkeypatch):
    monkeypatch.setattr(manager, "program", lambda: ["C:/a & b/myteamstat.exe"])
    root = ElementTree.fromstring(manager.WindowsTask().text().partition("?>")[2])
    values = {element.tag.rpartition("}")[2]: element.text for element in root.iter()}
    assert values["Command"].endswith("myteamstat.exe")
    assert values["Arguments"].endswith("run --log-file")
    assert str(manager.HOME) in values["Arguments"]


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="runs the Android script")
def test_termux_script_restarts_and_stops(monkeypatch, tmp_path):
    (tmp_path / "termux-wake-lock").symlink_to("/bin/true")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setenv("PREFIX", "/usr")
    monkeypatch.setattr(manager, "RESTART_SECONDS", 0.05)
    runs = tmp_path / "runs"
    monkeypatch.setattr(manager, "program", lambda: [
        sys.executable, "-c", f"open({str(runs)!r}, 'a').write('x')"])
    monkeypatch.setattr(manager.Termux, "path", tmp_path / "my boot" / "myteamstat")
    monkeypatch.setattr(manager.Termux, "pid_file", tmp_path / "service.pid")
    service = manager.Termux()

    def wait_for(condition):
        end = time.time() + 10
        while time.time() < end and not condition():
            time.sleep(0.05)
        assert condition()

    service.install()
    try:
        wait_for(lambda: runs.exists() and len(runs.read_text()) >= 2)
        assert service.status() == "active"
        script = str(service.path)
    finally:
        service.uninstall()
    assert service.status() == "inactive"
    wait_for(lambda: script not in subprocess.run(
        ["ps", "-eo", "args"], capture_output=True, text=True).stdout)


def test_init_keeps_existing_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "HOME", tmp_path / "new")
    monkeypatch.setattr(paths, "ENV_FILE", tmp_path / "new" / ".env")
    cli.main(["init"])
    assert "OWNER_ID=" in paths.ENV_FILE.read_text()
    paths.ENV_FILE.write_text("HTTP_API=mine")
    cli.main(["init"])
    assert paths.ENV_FILE.read_text() == "HTTP_API=mine"


def test_home_option_selects_the_folder(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "myteamstat", "--home", str(tmp_path), "run", "--log-file"],
        env={key: value for key, value in os.environ.items() if key != "HTTP_API"})
    assert result.returncode == 1
    log = (tmp_path / "myteamstat.log").read_text(encoding="utf-8")
    assert "Set HTTP_API" in log and str(tmp_path) in log
