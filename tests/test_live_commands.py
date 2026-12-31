"""Commands that contact the provider, from the arguments to what the user reads."""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from claudapter import http_deadline
from claudapter.cli import main


@pytest.fixture
def provider(tmp_path, monkeypatch):
    """A provider on this computer, and settings that use it."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _send(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            seen.append(self.path)
            self._send(200, {"data": [{"id": "model-a"}, {"id": "model-b"}]})

        def do_POST(self):
            asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(self.path)
            answer = server.answer
            self._send(*(answer(asked) if callable(answer) else answer))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.seen, server.answer = (
        seen,
        (200, {"type": "message", "role": "assistant", "content": [{"type": "text", "text": "pong"}]}),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("CLAUDE_CA_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.setenv("CLAUDE_CA_ENV_FILE", str(tmp_path / ".env"))
    monkeypatch.setenv("CLAUDE_CA_CACHE", str(tmp_path / "cache.json"))
    monkeypatch.setenv("CLAUDE_CA_NO_UPDATE_CHECK", "1")
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    (tmp_path / ".env").write_text("DEMO_TOKEN=fixture\n", encoding="utf-8")
    (tmp_path / "config.toml").write_text(
        f"""[[providers]]
id = "demo"
display_name = "Demo"
base_url = "http://127.0.0.1:{server.server_port}"
protocol = "messages"
""",
        encoding="utf-8",
    )
    yield server
    server.shutdown()
    server.server_close()


def test_models_are_listed(provider, capsys):
    assert main(["models", "-p", "demo"]) == 0
    assert [line.split("\t")[0] for line in capsys.readouterr().out.splitlines()] == ["model-a", "model-b"]


def test_doctor_sends_nothing_without_permission(provider, capsys):
    assert main(["doctor", "-p", "demo", "-m", "m"]) == 0
    assert "--allow-live" in capsys.readouterr().out
    assert provider.seen == []


@pytest.mark.parametrize(("status", "code"), [(200, 0), (401, 1)])
def test_doctor_tells_whether_the_provider_answers(provider, capsys, status, code):
    if status != 200:
        provider.answer = (status, {"type": "error", "error": {"type": "authentication_error", "message": "bad key"}})
    assert main(["doctor", "-p", "demo", "-m", "m", "--allow-live"]) == code
    assert "/v1/messages" in provider.seen[-1]


def test_the_next_address_of_a_provider_is_tried(provider, monkeypatch, capsys):
    """A name often has an IPv6 address first that nothing listens on."""
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        closed = unused.getsockname()

    def two_addresses(host, port, *_):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", target) for target in (closed, ("127.0.0.1", port))]

    monkeypatch.setattr(http_deadline.socket, "getaddrinfo", two_addresses)
    assert main(["models", "-p", "demo"]) == 0
    assert "model-a" in capsys.readouterr().out


CHOICE = ["-p", "demo", "-m", "m"]


@pytest.mark.parametrize(("status", "code"), [(200, 0), (401, 1)])
def test_doctor_checks_a_gateway_route(provider, tmp_path, capsys, status, code):
    settings = tmp_path / "config.toml"
    text = settings.read_text(encoding="utf-8")
    own = 'protocol = "messages"'
    settings.write_text(text.replace(own, 'protocol = "chat"\nexecution_mode = "gateway"'), encoding="utf-8")

    def answer(asked):
        """Repeat the question: the check looks for the word it sent."""
        if status != 200:
            return status, {"error": {"message": "bad key"}}
        message = {"role": "assistant", "content": json.dumps(asked["messages"])}
        choice = {"index": 0, "message": message, "finish_reason": "stop"}
        return 200, {"id": "c", "object": "chat.completion", "created": 1, "model": "m", "choices": [choice]}

    provider.answer = answer
    assert main(["doctor", *CHOICE]) == 0
    assert provider.seen == []
    assert main(["doctor", *CHOICE, "--allow-live", "--check", "text"]) == code
    assert "text: " in capsys.readouterr().out
    assert provider.seen and "chat/completions" in provider.seen[-1]
