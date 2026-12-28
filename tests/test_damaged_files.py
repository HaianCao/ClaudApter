"""Damaged, foreign or unreadable files end in one plain sentence, never in a traceback."""

import pytest

from claudapter.cli import main

SETTINGS = b"""schema_version = 1
[defaults]
provider = "demo"
model = "m"
[[providers]]
id = "demo"
display_name = "Demo"
base_url = "http://127.0.0.1:9/v1"
protocol = "messages"
execution_mode = "direct"
auth_mode = "bearer"
"""
FOREIGN = "# ghi chú\nDEMO_TOKEN=abc\n".encode("cp1252")


@pytest.fixture
def home(tmp_path, monkeypatch):
    """Empty user folders on every system, so that no real settings are read."""
    for name in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(name, str(tmp_path))
    for name in ("CLAUDE_CA_CONFIG", "CLAUDE_CA_ENV_FILE", "DEMO_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_CA_NO_UPDATE_CHECK", "1")
    folder = tmp_path / "claudapter"
    folder.mkdir()
    return folder


@pytest.mark.parametrize(
    ("content", "said"),
    [
        (SETTINGS + b"# \xe9", "is not UTF-8 text"),
        (SETTINGS.decode().encode("utf-16"), "is not UTF-8 text"),
        (b"\0" * 40, "Cannot read the settings"),
        (b"providers = 5", ""),
        (None, "config.toml"),
    ],
)
def test_settings_that_cannot_be_read(home, capsys, content, said):
    path = home / "config.toml"
    if content is None:
        path.mkdir()
    else:
        path.write_bytes(content)
    assert main(["validate"]) == 1
    printed = capsys.readouterr().err
    assert said in printed
    assert len(printed.strip().splitlines()) == 1


@pytest.mark.parametrize(("content", "said"), [(FOREIGN, "is not UTF-8 text"), (None, "Cannot read the API key file")])
def test_a_key_file_that_cannot_be_read(home, capsys, content, said):
    (home / "config.toml").write_bytes(SETTINGS)
    if content is None:
        (home / ".env").mkdir()
    else:
        (home / ".env").write_bytes(content)
    assert main(["doctor", "-p", "demo", "-m", "m"]) == 1
    printed = capsys.readouterr()
    assert said in printed.out + printed.err


def test_empty_settings_are_valid(home):
    (home / "config.toml").write_bytes(b"")
    assert main(["validate"]) == 0


def test_a_file_error_nobody_expected_is_reported(home, capsys, monkeypatch):
    def broken(*_args, **_options):
        raise PermissionError("the disk is locked")

    monkeypatch.setattr("claudapter.cli.load", broken)
    assert main(["validate"]) == 1
    assert "the disk is locked" in capsys.readouterr().err


def test_the_configured_providers_are_listed(home, capsys):
    (home / "config.toml").write_bytes(SETTINGS)
    assert main(["providers"]) == 0
    assert capsys.readouterr().out.split("\t")[:2] == ["demo", "Demo"]


@pytest.mark.parametrize("arguments", [[], ["run"]])
def test_the_first_run_opens_the_setup_page(home, capsys, monkeypatch, arguments):
    opened = []
    monkeypatch.setattr("claudapter.web.serve", lambda config: opened.append(config) or 0)
    assert main(arguments) == 0
    assert len(opened) == 1
    assert "No provider is set up yet" in capsys.readouterr().err
