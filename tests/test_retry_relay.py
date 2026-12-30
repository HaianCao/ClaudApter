"""Loopback-only tests for the direct-mode retry relay and [retry] config."""

import gzip
import http.client
import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from protoverta.error_classes import RetryPolicy

from claudapter.config import Config, Provider, load, retry_policy, save
from claudapter.credentials import store_token
from claudapter.errors import ClaudapterError
from claudapter.launcher import build_invocation
from claudapter.retry_log import LOG_LIMIT_BYTES, RetryLog
from claudapter.retry_relay import RetryRelay

AZURE = b'{"type":"error","error":{"type":"invalid_request_error","message":"The requested item was created under a different Azure OpenAI resource."}}'
BAD_MODEL = b'{"type":"error","error":{"type":"invalid_request_error","message":"vendor/x is not a valid model ID"}}'
BUSY = b'{"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'


def sse(*events):
    return b"".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode() for event in events)


START = {
    "type": "message_start",
    "message": {
        "id": "m",
        "type": "message",
        "role": "assistant",
        "content": [],
        "model": "x",
        "usage": {"input_tokens": 1, "output_tokens": 0},
    },
}
BLOCK = {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}
DELTA = {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "PONG"}}
BLOCK_STOP = {"type": "content_block_stop", "index": 0}
END = {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 1}}
STOP = {"type": "message_stop"}
OVERLOADED = {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}
OK_STREAM = sse(START, BLOCK, DELTA, BLOCK_STOP, END, STOP)


class Upstream:
    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []
        upstream = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                upstream.requests.append((self.path, dict(self.headers), body))
                reply = upstream.replies.pop(0) if len(upstream.replies) > 1 else upstream.replies[0]
                status, kind, payload, *headers = reply
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(payload)))
                for name, value in headers:
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/api"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def call(url, body=b'{"model":"m","stream":true}'):
    request = urllib.request.Request(
        url + "/v1/messages?beta=true",
        data=body,
        headers={"Authorization": "Bearer key", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers


class RelayTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log_path = Path(directory.name) / "retry.log"

    def relay(self, upstream, **policy):
        relay = RetryRelay(
            upstream.url,
            RetryPolicy(**{"delay_seconds": 0, "jitter": 0, **policy}),
            "messages",
            RetryLog(self.log_path),
        )
        relay.__enter__()
        self.addCleanup(relay.__exit__, None, None, None)
        self.addCleanup(upstream.close)
        return relay.base_url

    def log(self):
        return self.log_path.read_text(encoding="utf-8") if self.log_path.exists() else ""

    def test_a_whole_json_answer_reaches_claude_code_as_a_stream(self):
        answer = {
            "id": "m",
            "type": "message",
            "role": "assistant",
            "model": "x",
            "content": [{"type": "text", "text": "PONG"}],
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 5, "output_tokens": 3},
        }
        busy = {"type": "error", "error": {"type": "api_error", "message": "backend busy"}}
        upstream = Upstream(
            (200, "application/json", json.dumps(busy).encode()),
            (200, "application/json; charset=utf-8", json.dumps(answer).encode()),
        )
        status, body, headers = call(self.relay(upstream))
        self.assertEqual((status, headers["Content-Type"]), (200, "text/event-stream"))
        self.assertIn(b"event: content_block_delta", body)
        self.assertIn(b"PONG", body)
        self.assertIn(b"event: message_stop", body)
        self.assertEqual(len(upstream.requests), 2)
        self.assertIn("backend busy", self.log())

    def test_a_stream_with_the_wrong_content_type_is_passed_on(self):
        upstream = Upstream((200, "application/json", OK_STREAM))
        self.assertEqual(call(self.relay(upstream))[:2], (200, OK_STREAM))

    def test_an_answer_gets_the_parts_claude_code_needs(self):
        unnamed = b"".join(f"data: {json.dumps(event)}\n\n".encode() for event in (START, BLOCK, DELTA, END, STOP))
        for payload in (unnamed, unnamed[:-1], unnamed + b": bye\n\n"):
            with self.subTest(end=payload[-8:]):
                upstream = Upstream((200, "text/event-stream", payload))
                self.assertEqual(call(self.relay(upstream))[1].replace(b": keepalive\n\n", b""), OK_STREAM)

    def test_an_answer_with_a_stop_reason_gets_the_last_event(self):
        upstream = Upstream((200, "text/event-stream", sse(START, BLOCK, DELTA, END)))
        self.assertEqual(call(self.relay(upstream))[1], OK_STREAM)

    def test_a_whole_answer_arrives_however_the_connection_ends(self):
        """A proxy may compress answers unasked, or close without the end of the chunks."""
        cut = b"%x\r\n%s\r\n" % (len(OK_STREAM), OK_STREAM)
        for name, value, payload in (
            ("Content-Encoding", "gzip", gzip.compress(OK_STREAM)),
            ("Transfer-Encoding", "chunked", cut),
        ):
            with self.subTest(header=name):
                upstream = Upstream((200, "text/event-stream", payload, (name, value)))
                self.assertEqual(call(self.relay(upstream))[1], OK_STREAM)

    def test_half_an_event_at_the_end_is_not_sent(self):
        cut = sse(START, BLOCK, DELTA) + b'event: content_block_delta\ndata: {"type": "content_blo'
        upstream = Upstream((200, "text/event-stream", cut))
        self.assertEqual(call(self.relay(upstream))[1], sse(START, BLOCK, DELTA))

    def test_a_whole_json_answer_arrives_complete_however_long(self):
        text = "Xin chào " * 40_000
        upstream = Upstream(
            (
                200,
                "application/json",
                json.dumps(
                    {
                        "id": "m",
                        "type": "message",
                        "role": "assistant",
                        "model": "m",
                        "content": [{"type": "text", "text": text}],
                        "stop_reason": "end_turn",
                        "usage": {"input_tokens": 1, "output_tokens": 1},
                    }
                ).encode(),
            )
        )
        body = call(self.relay(upstream), b'{"model":"m","stream":true}')[1]
        events = [json.loads(line[6:]) for line in body.decode().splitlines() if line.startswith("data: ")]
        self.assertIn(text, "".join(json.dumps(event, ensure_ascii=False) for event in events))
        self.assertEqual(events[-1]["type"], "message_stop")

    def test_a_json_answer_stays_json_when_no_stream_was_asked_for(self):
        answer = json.dumps(
            {
                "id": "m",
                "type": "message",
                "role": "assistant",
                "model": "m",
                "content": [{"type": "text", "text": "PONG"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }
        ).encode()
        upstream = Upstream((200, "application/json", answer))
        status, body, headers = call(self.relay(upstream), b'{"model":"m"}')
        self.assertEqual((status, body, headers["Content-Type"]), (200, answer, "application/json"))

    def test_a_request_sent_in_chunks_arrives_whole(self):
        upstream = Upstream((200, "text/event-stream", OK_STREAM))
        relay = self.relay(upstream)
        connection = http.client.HTTPConnection("127.0.0.1", urlsplit(relay).port, timeout=10)
        self.addCleanup(connection.close)
        path = urlsplit(relay).path + "/v1/messages"
        pieces = [b'{"model":"m",', b'"stream":true}']
        connection.request("POST", path, iter(pieces), {"Transfer-Encoding": "chunked"}, encode_chunked=True)
        self.assertEqual(connection.getresponse().read(), OK_STREAM)
        self.assertEqual(len(upstream.requests), 1)

    def test_a_cli_that_gives_up_ends_the_retries(self):
        upstream = Upstream((503, "application/json", b'{"error":{"message":"overloaded"}}'))
        relay = self.relay(upstream, delay_seconds=30)
        connection = http.client.HTTPConnection("127.0.0.1", urlsplit(relay).port, timeout=10)
        connection.request("POST", urlsplit(relay).path + "/v1/messages", b'{"model":"m","stream":true}')
        deadline = time.monotonic() + 5
        while "retry 1" not in self.log() and time.monotonic() < deadline:
            time.sleep(0.02)
        connection.close()
        while "cancelled" not in self.log() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertIn("the CLI cancelled the request", self.log())
        self.assertEqual(len(upstream.requests), 1)

    def test_an_error_event_before_any_content_becomes_an_http_error(self):
        too_long = {"type": "invalid_request_error", "message": "prompt is too long: 210000 tokens > 200000 maximum"}
        cases = [
            (sse(START, {"type": "error", "error": {"type": "authentication_error", "message": "bad key"}}), 401),
            (sse(START, {"type": "error", "error": {"type": "unheard_of", "message": "odd"}}), 500),
            (sse(START, {"type": "error", "error": too_long}), 400),
            (sse(START), 502),
        ]
        for payload, expected in cases:
            with self.subTest(expected=expected):
                upstream = Upstream((200, "text/event-stream", payload))
                status, body, _ = call(self.relay(upstream, max_retries=0), b'{"model":"m"}')
                self.assertEqual(status, expected)
                self.assertEqual(json.loads(body)["type"], "error")

    def test_transient_errors_are_retried_and_classified_in_the_log(self):
        upstream = Upstream(
            (400, "application/json", AZURE), (529, "application/json", BUSY), (200, "text/event-stream", OK_STREAM)
        )
        status, body, _ = call(self.relay(upstream))
        self.assertEqual((status, body), (200, OK_STREAM))
        self.assertEqual(len(upstream.requests), 3)
        path, headers, _sent = upstream.requests[-1]
        self.assertEqual(path, "/api/v1/messages?beta=true")
        self.assertEqual(headers["Authorization"], "Bearer key")
        self.assertIn("backend_mismatch (HTTP 400)", self.log())
        self.assertIn("overloaded (HTTP 529)", self.log())
        self.assertIn("succeeded after 2 retries", self.log())

    def test_deterministic_error_is_not_retried_and_marked_final(self):
        upstream = Upstream((400, "application/json", BAD_MODEL), (200, "text/event-stream", OK_STREAM))
        status, _body, headers = call(self.relay(upstream))
        self.assertEqual((status, len(upstream.requests)), (400, 1))
        self.assertEqual(headers.get("x-should-retry"), "false")
        self.assertIn("not retried: model_not_found", self.log())

    def test_claude_code_is_told_about_a_wait_and_the_next_request_continues_it(self):
        upstream = Upstream((529, "application/json", BUSY), (200, "text/event-stream", OK_STREAM))
        url = self.relay(upstream, delay_seconds=3)
        watched = b'{"model":"m","stream":true,"tools":[{"name":"Bash"}],"messages":[]}'
        status, body, headers = call(url, watched)
        self.assertEqual((status, headers["Retry-After"], headers["x-should-retry"]), (503, "3", "true"))
        self.assertIn("The model is busy (HTTP 529): Overloaded.", json.loads(body)["error"]["message"])
        self.assertEqual(len(upstream.requests), 1)
        self.assertEqual(call(url, watched)[:2], (200, OK_STREAM))
        self.assertEqual(len(upstream.requests), 2)
        self.assertIn("succeeded after 1 retries", self.log())

    def test_exhausted_retries_and_give_up_window(self):
        upstream = Upstream((503, "application/json", BUSY))
        url = self.relay(upstream, max_retries=2)
        status, body, _ = call(url)
        self.assertEqual(status, 422)
        self.assertIn("The model is busy (HTTP 503): Overloaded. Try again later", json.loads(body)["error"]["message"])
        self.assertEqual(len(upstream.requests), 3)
        self.assertEqual(call(url)[0], 422)  # The CLI's immediate follow-up.
        self.assertEqual(len(upstream.requests), 4)
        self.assertIn("gave up after 2 retries", self.log())
        self.assertIn("passed through", self.log())

    def test_stream_failing_before_content_is_retried_and_after_content_passed_through(self):
        upstream = Upstream(
            (200, "text/event-stream", sse(START, OVERLOADED)),
            (200, "text/event-stream", b""),
            (200, "text/event-stream", OK_STREAM),
        )
        self.assertEqual(call(self.relay(upstream))[:2], (200, OK_STREAM))
        self.assertEqual(len(upstream.requests), 3)
        partial = sse(START, BLOCK, DELTA, OVERLOADED)
        upstream = Upstream((200, "text/event-stream", partial), (200, "text/event-stream", OK_STREAM))
        self.assertEqual(call(self.relay(upstream))[:2], (200, partial))
        self.assertEqual(len(upstream.requests), 1)

    def test_failed_stream_becomes_the_matching_http_error_when_retries_run_out(self):
        upstream = Upstream((200, "text/event-stream", sse(START, OVERLOADED)))
        status, body, headers = call(self.relay(upstream, max_retries=1), b'{"model":"m"}')
        self.assertEqual(status, 529)
        self.assertEqual(json.loads(body)["error"]["type"], "overloaded_error")
        self.assertEqual(headers.get("x-should-retry"), "false")

    def test_unreachable_provider(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        with RetryRelay(
            f"http://127.0.0.1:{port}/api", RetryPolicy(max_retries=2, delay_seconds=0, jitter=0), "messages"
        ) as relay:
            status, body, _headers = call(relay.base_url)
        self.assertEqual(status, 422)
        self.assertIn("The provider cannot be reached.", json.loads(body)["error"]["message"])

    def test_cancelled_request_stops_waiting(self):
        upstream = Upstream((503, "application/json", BUSY))
        url = self.relay(upstream, delay_seconds=30)
        port = int(url.split(":")[2].split("/")[0])
        with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
            client.sendall(b"POST /api/v1/messages HTTP/1.1\r\nHost: x\r\nContent-Length: 2\r\n\r\n{}")
            deadline = time.monotonic() + 5
            while not upstream.requests and time.monotonic() < deadline:
                time.sleep(0.05)
        deadline = time.monotonic() + 5
        while "cancelled" not in self.log() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertIn("cancelled the request", self.log())
        self.assertEqual(len(upstream.requests), 1)

    def test_log_is_bounded(self):
        log = RetryLog(self.log_path)
        self.log_path.write_text("x" * (LOG_LIMIT_BYTES + 1), encoding="utf-8")
        log("next")
        self.assertTrue(self.log_path.with_name("retry.log.1").exists())
        self.assertLess(self.log_path.stat().st_size, 100)


class RetryConfigTests(unittest.TestCase):
    def test_absent_table_uses_defaults_and_is_not_written(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            save(Config(path=path))
            self.assertNotIn("[retry]", path.read_text(encoding="utf-8"))
            self.assertEqual(retry_policy(load(path)), RetryPolicy())

    def test_table_written_by_0_1_x_round_trips(self):
        # ClaudApter 0.1.1 wrote exactly this table.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text(
                "schema_version = 1\n\n[retry]\nenabled = true\nmax_retries = 3\ndelay_seconds = 5\nskip_status = [401, 403]\n",
                encoding="utf-8",
            )
            config = load(path)
            save(config)
            self.assertEqual(
                load(path).retry, {"enabled": True, "max_retries": 3, "delay_seconds": 5, "skip_status": [401, 403]}
            )
            policy = retry_policy(load(path))
            self.assertEqual(
                (policy.max_retries, policy.delay_seconds, policy.skip_status), (3, 5, frozenset({401, 403}))
            )

    def test_invalid_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            for table in (
                "max_retries = -1",
                "delay_seconds = 3601",
                "enabled = 1",
                'retry_classes = ["nope"]',
                "surprise = 1",
            ):
                path.write_text(f"schema_version = 1\n\n[retry]\n{table}\n", encoding="utf-8")
                with self.subTest(table=table), self.assertRaises(ClaudapterError):
                    load(path)

    def test_config_still_loads_when_the_core_is_missing(self):
        # The setup page must open to repair a broken install; launching says how.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text("schema_version = 1\n\n[retry]\nmax_retries = 3\n", encoding="utf-8")
            with patch("claudapter.config.RetryPolicy", None):
                config = load(path)
                with self.assertRaisesRegex(ClaudapterError, "installer"):
                    retry_policy(config)

    def test_claude_code_gets_a_longer_timeout_through_the_relay(self):
        with tempfile.TemporaryDirectory() as directory:
            provider = Provider("demo", "Demo", "https://gateway.test/v1")
            config = Config({"demo": provider}, path=Path(directory) / "config.toml")
            store_token(config, "demo", "secret")
            with (
                patch("claudapter.command.shutil.which", return_value="claude.exe"),
                patch.dict("os.environ", {}, clear=False) as environ,
            ):
                environ.pop("API_TIMEOUT_MS", None)
                _, relayed = build_invocation(config, provider, "m", "default", [], relay_url="http://127.0.0.1:5000")
                _, plain = build_invocation(config, provider, "m", "default", [])
        self.assertEqual(relayed["ANTHROPIC_BASE_URL"], "http://127.0.0.1:5000")
        self.assertEqual(relayed["API_TIMEOUT_MS"], "1320000")  # 10 x 60 s x 1.2 + 600 s.
        self.assertEqual(plain["ANTHROPIC_BASE_URL"], "https://gateway.test")
        self.assertNotIn("API_TIMEOUT_MS", plain)


if __name__ == "__main__":
    unittest.main()
