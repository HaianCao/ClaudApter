"""Claude Code reads one ``--settings`` value, which the launcher needs as well."""

import json
import os

import pytest

from claudapter.launcher import _joined_settings, _with_user_settings

OURS = {"permissions": {"deny": ["WebSearch"]}, "maxEffortLevel": "high"}


@pytest.mark.parametrize("form", ["separate", "joined", "file"])
def test_the_users_settings_are_kept_beside_the_launchers(tmp_path, form):
    theirs = {"permissions": {"deny": ["Bash"], "allow": ["Read"]}, "maxEffortLevel": "max", "model": "x"}
    value = json.dumps(theirs)
    if form == "file":
        (tmp_path / "mine.json").write_text(value, encoding="utf-8")
        value = str(tmp_path / "mine.json")
    given = [f"--settings={value}"] if form == "joined" else ["--settings", value]
    settings, extra = _with_user_settings(OURS, ["--verbose", *given, "hello"])
    assert extra == ["--verbose", "hello"]
    assert settings == {
        "permissions": {"deny": ["Bash", "WebSearch"], "allow": ["Read"]},
        "maxEffortLevel": "high",
        "model": "x",
    }


@pytest.mark.parametrize(
    "extra",
    [
        [],
        ["--settings"],
        ["--settings", "missing.json"],
        ["--settings", "{broken"],
        ["--settings={}[]"],
        ["--", "--settings", "{}"],
    ],
)
def test_anything_else_stays_for_claude_code(extra):
    assert _with_user_settings(OURS, extra) == (OURS, extra)


def test_without_launcher_settings_nothing_changes():
    assert _with_user_settings({}, ["--settings", "{}"]) == ({}, ["--settings", "{}"])


def test_the_joined_settings_stay_off_the_command_line():
    extra = ["--settings", '{"env":{"SECRET":"synthetic"}}', "hello"]
    own = ["claude", "--model", "m", "--settings", json.dumps(OURS), "--effort", "high"]
    with _joined_settings([*own, *extra], extra) as args:
        path = args[4]
        assert args == ["claude", "--model", "m", "--settings", path, "--effort", "high", "hello"]
        with open(path, encoding="utf-8") as stream:
            assert json.load(stream) == {**OURS, "env": {"SECRET": "synthetic"}}
    assert not os.path.exists(path)


@pytest.mark.parametrize("own", [["claude"], ["claude", "--settings", json.dumps(OURS)]])
def test_other_command_lines_stay_as_they_are(own):
    for extra in ([], ["hello"]):
        with _joined_settings([*own, *extra], extra) as args:
            assert args == [*own, *extra]
