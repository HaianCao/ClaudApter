"""A system proxy must not capture the CLI's connection to the loopback relay."""

import pytest

from claudapter import launcher
from claudapter.config import Config, Provider


@pytest.mark.parametrize("relay", [None, "http://127.0.0.1:8765"])
def test_relay_is_reached_without_the_proxy(monkeypatch, tmp_path, relay):
    monkeypatch.setattr("claudapter.command.shutil.which", lambda _: "claude.exe")
    monkeypatch.setattr(launcher, "get_token", lambda *_: "synthetic")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.test:8080")
    monkeypatch.setenv("NO_PROXY", "internal.test")
    provider = Provider("p", "P", "https://p.invalid")
    config = Config({"p": provider}, path=tmp_path / "config.toml")
    _, env = launcher.build_invocation(config, provider, "m", "default", [], relay_url=relay)
    assert ("127.0.0.1" in env["NO_PROXY"].split(",")) is (relay is not None)
    assert "internal.test" in env["NO_PROXY"] and env["HTTPS_PROXY"] == "http://proxy.test:8080"
