"""Claude Code reads one ``--settings`` value, which the launcher needs as well."""

import json

import pytest

from claudapter.launcher import _with_user_settings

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
