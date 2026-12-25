"""Which model and effort a command line selects, and where the model list is read."""

import pytest

from claudapter import catalog, cli, launcher
from claudapter.config import Config, Provider


def config(b_model="model-b"):
    return Config(
        {
            "a": Provider("a", "A", "https://a.invalid"),
            "b": Provider("b", "B", "https://b.invalid/v1", default_model=b_model, protocol="chat"),
        },
        default_provider="a",
        default_model="model-a",
    )


@pytest.mark.parametrize(
    "argv,expected",
    [([], ("a", "model-a")), (["run", "-p", "b"], ("b", "model-b")), (["run", "-p", "b", "-m", "x"], ("b", "x"))],
)
def test_selection(monkeypatch, argv, expected):
    seen = []
    monkeypatch.setattr(cli, "load", config)
    monkeypatch.setattr(cli, "launch", lambda _config, provider, model, *_: seen.append((provider.id, model)) or 0)
    assert cli.main(argv) == 0
    assert seen == [expected]


def test_another_providers_model_is_never_guessed(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load", lambda: config(b_model=""))
    assert cli.main(["run", "-p", "b"]) == 1
    assert "No model selected for B" in capsys.readouterr().err


@pytest.mark.parametrize(
    "protocol,effort,used", [("chat", "max", "high"), ("chat", "low", "low"), ("messages", "max", "max")]
)
def test_translated_routes_use_the_highest_effort_they_can_carry(protocol, effort, used):
    assert launcher.session_effort(Provider("p", "P", "https://p.invalid", protocol=protocol), effort) == used


@pytest.mark.parametrize("mode", ["direct", "gateway"])
@pytest.mark.parametrize("base", ["https://p.invalid/api", "https://p.invalid/api/v1"])
def test_messages_model_list_is_read_below_v1(monkeypatch, tmp_path, mode, base):
    seen = []

    class Opener:
        def open(self, request, timeout):
            seen.append(request.full_url.split("?")[0])
            raise OSError

    monkeypatch.setattr(catalog, "_OPENER", Opener())
    provider = Provider("p", "P", base, execution_mode=mode)
    with pytest.raises(catalog.ClaudapterError):
        catalog.fetch_models(Config({"p": provider}, path=tmp_path / "c.toml"), provider, token="synthetic")
    assert seen == ["https://p.invalid/api/v1/models"]
