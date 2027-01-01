import os
import stat

import pytest

from myteamstat import cli, paths, setup_env


@pytest.fixture(autouse=True)
def env_file(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "HOME", tmp_path / "new")
    monkeypatch.setattr(paths, "ENV_FILE", tmp_path / "new" / ".env")
    return paths.ENV_FILE


def test_arguments_fill_the_template(env_file):
    cli.main(["init", "--http-api", "123:AB-c_d", "--owner-id", "42", "--poll-minutes", "2"])
    lines = env_file.read_text().splitlines()
    assert {"HTTP_API=123:AB-c_d", "OWNER_ID=42", "POLL_MINUTES=2", "GITHUB_PAT="} <= set(lines)
    if os.name != "nt":
        assert stat.S_IMODE(env_file.stat().st_mode) == 0o600


def test_arguments_change_only_their_own_lines(env_file):
    env_file.parent.mkdir()
    env_file.write_text("# mine\nHTTP_API=1:old\nOTHER=keep")
    cli.main(["init", "--http-api", "2:new", "--github-pat", "ghp_x"])
    assert env_file.read_text() == "# mine\nHTTP_API=2:new\nOTHER=keep\nGITHUB_PAT=ghp_x\n"


def test_finished_file_is_used_but_never_replaces_one(env_file, tmp_path):
    (tmp_path / "given.env").write_text("HTTP_API=1:mine\n")
    cli.main(["init", "--env", str(tmp_path / "given.env")])
    assert env_file.read_text() == "HTTP_API=1:mine\n"
    with pytest.raises(SystemExit, match="already exists"):
        cli.main(["init", "--env", str(tmp_path / "given.env")])


def test_running_init_again_changes_nothing(env_file):
    cli.main(["init", "--http-api", "1:a"])
    before = env_file.read_text()
    cli.main(["init"])
    assert env_file.read_text() == before


@pytest.mark.parametrize("arguments", [
    ["--http-api", "nonsense"], ["--owner-id", "@sam"], ["--proxy-url", "http://x\nOWNER_ID=9"]])
def test_wrong_values_are_refused(env_file, arguments):
    with pytest.raises(SystemExit):
        cli.main(["init", *arguments])
    assert not env_file.exists()


def test_questions_repeat_until_the_answer_fits(monkeypatch):
    hidden, shown = iter(["bad", "1:good", "ghp_x"]), iter(["me", "42", "", ""])
    monkeypatch.setattr(setup_env.getpass, "getpass", lambda _: next(hidden))
    monkeypatch.setattr("builtins.input", lambda _: next(shown))
    assert setup_env.ask() == {"HTTP_API": "1:good", "OWNER_ID": "42", "GITHUB_PAT": "ghp_x"}
