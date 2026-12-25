from __future__ import annotations

import copy
import json
import secrets
import threading
import webbrowser
from dataclasses import replace
from http import HTTPStatus
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from .agent_models import validate_agent_models
from .catalog import _identity, cached_models, fetch_models, store_catalog
from .config import (
    EFFORTS,
    Config,
    Provider,
    claude_base_url,
    config_path,
    save,
    validate,
    validate_base_url,
    validate_capability_settings,
    validate_model_limits,
    validate_provider_id,
)
from .connection_probe import check_connection, find_api
from .credentials import env_path, get_token, remove_token, store_token
from .errors import ClaudapterError
from .gateway_options import validate_gateway_limits, validate_gateway_runtime
from .http_deadline import Deadline
from .launcher import launch, preflight
from .settings_store import SettingsGuard, atomic_bytes
from .web_http import SetupHTTPServer as ThreadingHTTPServer
from .web_http import SetupRequestHandler as BaseHTTPRequestHandler
from .web_http import render_page
from .web_security import local_request, token_matches

#: How the shared page differs between the two launchers.
_APP = {
    "command": "claude-ca",
    "header": "X-Claudapter-Token",
    "themeKey": "claudapter-theme",
    "native": "messages",
    "efforts": ["default", "low", "medium", "high", "xhigh", "max"],
    "effortDefault": "default",
    "effortKey": "effort",
    "choiceKey": "effort",
    "maxOutput": True,
    "subagentEffort": False,
    "subagentsNeedNative": False,
}
_HTML = render_page(Path(__file__).with_name("web_template.html"), "ClaudApter", "Claude Code", _APP)


def public_config(config: Config) -> dict[str, Any]:
    result: dict[str, Any] = {
        "providers": [
            {
                "id": p.id,
                "display_name": p.display_name,
                "base_url": p.base_url,
                "auth_mode": p.auth_mode,
                "default_model": p.default_model,
                "execution_mode": p.execution_mode,
                "protocol": p.protocol,
                "upstream_reasoning": p.upstream_reasoning,
                "capabilities_file": p.capabilities_file,
                "require_verified_capabilities": p.require_verified_capabilities,
                "has_key": bool(get_token(config, p.id)),
            }
            for p in config.providers.values()
        ],
        "defaults": {
            "provider": config.default_provider,
            "model": config.default_model,
            "effort": config.default_effort,
        },
    }
    for provider in result["providers"]:
        provider["gateway_limits"] = config.providers[provider["id"]].gateway_limits
        provider["model_limits"] = config.providers[provider["id"]].model_limits
        provider["gateway_runtime"] = config.providers[provider["id"]].gateway_runtime
        provider["agent_models"] = config.providers[provider["id"]].agent_models
    return result


def persist_provider_change(config: Config, updated: Config, provider_id: str, token: str | None) -> None:
    """Persist a provider edit and its secret, restoring the secret if config saving fails."""
    validate(updated)
    target = env_path(config)
    previous = target.read_bytes() if token is not None and target.exists() else None
    try:
        if token is not None:
            if token:
                store_token(config, provider_id, token)
            else:
                remove_token(config, provider_id)
        save(updated)
    except Exception as exc:
        if token is not None:
            try:
                if previous is None:
                    target.unlink(missing_ok=True)
                else:
                    atomic_bytes(target, previous)
            except OSError:
                raise ClaudapterError(
                    "Saving settings and restoring the API key failed. Check local storage permissions."
                ) from exc
        raise
    config.providers = updated.providers
    config.default_provider = updated.default_provider
    config.default_model = updated.default_model
    config.default_effort = updated.default_effort
    config.path = updated.path


_PROTOCOL_LABELS = {"messages": "Anthropic Messages", "chat": "Chat Completions", "responses": "Responses"}


def probe_urls(base_url: str, protocol: str) -> tuple[str, str]:
    """Model-list and endpoint URLs exactly as the launcher and gateway use them."""
    if protocol == "messages":
        base = claude_base_url(base_url)
        return base + "/v1/models", base + "/v1/messages"
    prefix = validate_base_url(base_url, protocol).rstrip("/")
    return prefix + "/models", prefix + ("/chat/completions" if protocol == "chat" else "/responses")


def _entered_or_saved_key(config: Config, body: dict) -> str:
    token = str(body.get("api_key") or "")
    if not token:
        try:
            token = get_token(config, validate_provider_id(str(body.get("id", "")).strip()))
        except ClaudapterError:
            token = ""
    return token


def _detect_api(config: Config, body: dict, probe) -> tuple[dict, list[str]]:
    """Resolve ``protocol: auto``: find the provider's API, address and key header."""
    native = next(iter(_PROTOCOL_LABELS))
    token = _entered_or_saved_key(config, body)
    if not token:
        return {**body, "protocol": native, "auth_mode": "bearer"}, [
            f"Without an API key the provider API cannot be found, so {_PROTOCOL_LABELS[native]} was assumed."
        ]
    try:
        base_url, protocol, result = find_api(str(body.get("base_url", "")), token, _PROTOCOL_LABELS, probe_urls, probe)
    except ClaudapterError:
        return {**body, "protocol": native, "auth_mode": "bearer"}, []  # Saving reports the invalid URL.
    if result.key_rejected:
        raise ClaudapterError(result.notes[-1])
    body = {**body, "base_url": base_url, "protocol": protocol or native}
    if body.get("auth_mode") in (None, "", "auto"):
        body["auth_mode"] = result.auth_mode or "bearer"
    notes = list(result.notes)
    if result.official_client_only:
        body["execution_mode"] = "direct"
    elif protocol is not None:
        notes.insert(0, f"Found the {_PROTOCOL_LABELS[protocol]} API at {base_url}.")
        if protocol != native or body["auth_mode"] == "api_key":
            body["execution_mode"] = "gateway"
    return body, notes


def detect_connection(config: Config, body: dict, probe=check_connection) -> tuple[dict, list[str]]:
    """Resolve ``auth_mode: auto`` (Bearer, else x-api-key) before saving a provider.

    Uses the pasted key, or the saved one when editing. Never generates text.
    A key both auth styles reject is an error; anything else is saved with notes.
    """
    if body.get("protocol") == "auto":
        return _detect_api(config, body, probe)
    if str(body.get("auth_mode", "")) != "auto":
        return body, []
    body = {**body, "auth_mode": "bearer"}
    protocol = str(body.get("protocol", "messages"))
    token = _entered_or_saved_key(config, body)
    try:
        models_url, endpoint_url = probe_urls(str(body.get("base_url", "")), protocol)
    except ClaudapterError:
        return body, []  # Saving reports the invalid URL.
    if not token:
        return body, []
    result = probe(models_url, endpoint_url, token, protocol_label=_PROTOCOL_LABELS.get(protocol, protocol))
    if result.key_rejected:
        raise ClaudapterError(result.notes[-1])
    notes = list(result.notes)
    if result.auth_mode:
        body["auth_mode"] = result.auth_mode
    if result.official_client_only:
        # Only Claude Code itself is accepted, so it must reach the provider
        # directly, which works with the Anthropic Messages API alone.
        if protocol != "messages":
            body["protocol"] = "messages"
            notes.append(
                "Claude Code can reach this provider only with its own Anthropic Messages API, so the API was set to Anthropic Messages."
            )
        body["execution_mode"] = "direct"
    return body, notes


def serve(config: Config) -> int:
    token = secrets.token_urlsafe(32)
    requested_run: tuple[Provider, str, str] | None = None
    state_lock = threading.RLock()
    guard = SettingsGuard(config.path or config_path())
    refreshes = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def _json(self, value: dict, status: int = 200):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            return local_request(self.headers, server.server_port) and token_matches(
                self.headers.get("X-Claudapter-Token", ""), token
            )

        def _body(self) -> dict:
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 64_000:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ClaudapterError("Request body must be a JSON object.")
                return body
            except RecursionError:
                raise ClaudapterError("JSON request nesting is too deep.") from None
            except (ValueError, json.JSONDecodeError) as exc:
                raise ClaudapterError("Invalid JSON request.") from exc

        def _provider(self, value: str) -> Provider:
            provider = config.providers.get(value)
            if not provider:
                raise ClaudapterError("Choose a configured provider.")
            return provider

        def do_GET(self):
            if not local_request(self.headers, server.server_port):
                self._json({"error": "Setup is local-only."}, HTTPStatus.FORBIDDEN)
                return
            parsed = urlsplit(self.path)
            if parsed.path == "/":
                supplied = parse_qs(parsed.query).get("token", [""])[0]
                if not token_matches(supplied, token):
                    self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                    return
                page = _HTML.replace("__SESSION_TOKEN__", token).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
                )
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
                return
            if parsed.path in {
                "/assets/ClaudApter_black.png",
                "/assets/ClaudApter_white.png",
                "/assets/ClaudApter_black_icon.png",
                "/assets/ClaudApter_white_icon.png",
            }:
                asset_name = parsed.path.rsplit("/", 1)[-1]
                packaged = Path(__file__).with_name("assets") / asset_name
                source = Path(__file__).resolve().parents[2] / "assets" / asset_name
                asset_path = packaged if packaged.is_file() else source
                if not asset_path.is_file():
                    self._json({"error": "Brand asset not found"}, HTTPStatus.NOT_FOUND)
                    return
                payload = asset_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "public, max-age=3600")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                try:
                    self.wfile.write(payload)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass  # A closed tab can cancel an in-flight brand asset.
                return
            if not self._authorized():
                self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                return
            try:
                if parsed.path == "/api/config":
                    with state_lock:
                        self._json(public_config(config))
                elif parsed.path == "/api/diagnostics":
                    from .gateway_options import diagnostic_report

                    provider = self._provider(parse_qs(parsed.query).get("provider", [""])[0])
                    self._json(diagnostic_report(config.path or config_path(), provider))
                elif parsed.path == "/api/models":
                    with state_lock:
                        provider = self._provider(parse_qs(parsed.query).get("provider", [""])[0])
                    models, stale = cached_models(config, provider)
                    self._json({"models": models, "stale": stale})
                elif parsed.path == "/api/model-status":
                    from .model_selection import model_status

                    query = parse_qs(parsed.query)
                    provider = self._provider(query.get("provider", [""])[0])
                    model = query.get("model", [""])[0]
                    if len(model) > 512:
                        raise ClaudapterError("Model ID is too long.")
                    self._json(model_status(config, provider, model))
                else:
                    self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            except (ClaudapterError, OSError) as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

        def do_POST(self):
            if not self._authorized():
                self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                return
            try:
                self.connection.settimeout(15)
                body = self._body()
                if urlsplit(self.path).path == "/api/models/refresh":
                    self._refresh(body)
                    return
                self._notes: list[str] = []
                if urlsplit(self.path).path == "/api/provider":
                    # Network checks run before taking the settings lock.
                    body, self._notes = detect_connection(config, body)
                with state_lock, guard.edit():
                    self._post(body)
            except TimeoutError:
                self._json({"error": "Setup request timed out."}, HTTPStatus.REQUEST_TIMEOUT)
            except ClaudapterError as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except (OSError, ValueError):
                self._json(
                    {
                        "error": "Could not save settings. Reopen setup if settings changed elsewhere; check local storage permissions."
                    },
                    HTTPStatus.BAD_REQUEST,
                )

        def _refresh(self, body):
            with state_lock, guard.edit():
                snapshot = copy.deepcopy(config)
                provider = snapshot.providers.get(str(body.get("provider", "")))
                if provider is None:
                    raise ClaudapterError("Choose a configured provider.")
                credential = get_token(snapshot, provider.id)
                identity = _identity(snapshot, provider, token=credential)
                budget = Deadline(12)
                refreshes.add(budget)
            entries: list[Any] = []
            try:
                with budget:
                    models = fetch_models(
                        snapshot, provider, cache_sink=entries.append, budget=budget, token=credential
                    )
                with state_lock, guard.edit():
                    current = config.providers.get(provider.id)
                    if (
                        requested_run is not None
                        or current is None
                        # Choosing a default model does not affect the model list.
                        or replace(current, default_model=provider.default_model) != provider
                        or _identity(config, current) != identity
                        or (entries and entries[0]["identity"] != identity)
                    ):
                        raise ClaudapterError("Provider settings changed during refresh. Refresh models again.")
                    if entries:
                        store_catalog(config, provider.id, entries[0])
                self._json({"models": models})
            finally:
                with state_lock:
                    refreshes.discard(budget)

        def _post(self, body):
            nonlocal requested_run
            if not self._authorized():
                self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                return
            path = urlsplit(self.path).path
            state_lock.acquire()
            try:
                if path == "/api/provider":
                    provider_id = validate_provider_id(str(body.get("id", "")).strip())
                    display_name = str(body.get("display_name", "")).strip()
                    if not display_name:
                        raise ClaudapterError("Display name is required.")
                    old_provider = config.providers.get(provider_id)
                    mode = str(body.get("auth_mode", old_provider.auth_mode if old_provider else "bearer"))
                    if mode not in {"bearer", "api_key"}:
                        raise ClaudapterError("Choose Bearer token or API key authentication.")
                    default_model = str(body.get("default_model", "")).strip() or (
                        old_provider.default_model if old_provider else ""
                    )
                    execution_mode = str(
                        body.get("execution_mode", old_provider.execution_mode if old_provider else "gateway")
                    )
                    protocol = str(body.get("protocol", old_provider.protocol if old_provider else "messages"))
                    if "execution_mode" not in body and protocol != "messages":
                        execution_mode = "gateway"
                    if old_provider and execution_mode != "gateway":
                        # Direct connections cannot carry gateway settings.
                        old_provider = replace(
                            old_provider,
                            gateway_limits={},
                            gateway_runtime={},
                            capabilities_file="",
                            require_verified_capabilities=False,
                            upstream_reasoning="auto",
                        )
                    upstream_reasoning = str(
                        body.get("upstream_reasoning", old_provider.upstream_reasoning if old_provider else "auto")
                    )
                    capabilities_file, require_verified = validate_capability_settings(
                        body.get("capabilities_file", old_provider.capabilities_file if old_provider else ""),
                        body.get(
                            "require_verified_capabilities",
                            old_provider.require_verified_capabilities if old_provider else False,
                        ),
                        execution_mode,
                    )
                    provider = Provider(
                        provider_id,
                        display_name,
                        validate_base_url(str(body.get("base_url", "")), protocol),
                        mode,
                        default_model,
                        execution_mode,
                        protocol,
                        upstream_reasoning,
                        capabilities_file,
                        require_verified,
                    )
                    provider.gateway_limits = validate_gateway_limits(
                        body.get("gateway_limits", old_provider.gateway_limits if old_provider else {}), execution_mode
                    )
                    provider.gateway_runtime = validate_gateway_runtime(
                        body.get("gateway_runtime", old_provider.gateway_runtime if old_provider else {}),
                        execution_mode,
                    )
                    provider.agent_models = validate_agent_models(
                        body.get("agent_models", old_provider.agent_models if old_provider else {"policy": "selected"})
                    )
                    provider.model_limits = validate_model_limits(
                        body.get("model_limits", old_provider.model_limits if old_provider else {})
                    )
                    updated = copy.deepcopy(config)
                    updated.providers[provider_id] = provider
                    persist_provider_change(
                        config, updated, provider_id, str(body["api_key"]) if body.get("api_key") else None
                    )
                    self._json({**public_config(config), "notes": getattr(self, "_notes", [])})
                    return
                if path == "/api/default":
                    provider = self._provider(str(body.get("provider", "")))
                    model = str(body.get("model", "")).strip()
                    effort = str(body.get("effort", "default"))
                    if not model or effort not in EFFORTS:
                        raise ClaudapterError("Choose a model and valid effort level.")
                    updated = copy.deepcopy(config)
                    updated.default_provider, updated.default_model, updated.default_effort = provider.id, model, effort
                    # Also used by `-p` when another provider is the default.
                    updated.providers[provider.id].default_model = model
                    persist_provider_change(config, updated, provider.id, None)
                    self._json(public_config(config))
                    return
                if path == "/api/run":
                    provider = self._provider(str(body.get("provider", "")))
                    model = str(body.get("model", "")).strip()
                    effort = str(body.get("effort", "default"))
                    preflight(config, provider, model, effort)
                    requested_run = provider, model, effort
                    self._json({"ready": True})
                    threading.Thread(target=server.shutdown, daemon=True).start()
                    return
                self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            except TimeoutError:
                raise  # The outer POST boundary sends the shared 408 contract.
            except (ClaudapterError, OSError) as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            finally:
                state_lock.release()

        def do_DELETE(self):
            if not self._authorized():
                self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                return
            try:
                with state_lock, guard.edit():
                    self._delete()
            except (OSError, ValueError):
                self._json(
                    {"error": "Could not remove provider. Reopen setup if settings changed elsewhere."},
                    HTTPStatus.BAD_REQUEST,
                )

        def _delete(self):
            if not self._authorized():
                self._json({"error": "Unauthorized"}, HTTPStatus.FORBIDDEN)
                return
            provider_id = parse_qs(urlsplit(self.path).query).get("provider", [""])[0]
            state_lock.acquire()
            try:
                if provider_id not in config.providers:
                    self._json({"error": "Unknown provider"}, HTTPStatus.NOT_FOUND)
                    return
                updated = copy.deepcopy(config)
                del updated.providers[provider_id]
                if updated.default_provider == provider_id:
                    updated.default_provider = updated.default_model = ""
                persist_provider_change(config, updated, provider_id, "")
                self._json(public_config(config))
            except (ClaudapterError, OSError) as exc:
                self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            finally:
                state_lock.release()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    url = f"http://127.0.0.1:{server.server_port}/?token={token}"
    print("ClaudApter setup is open in your browser. Press Ctrl+C to stop it.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        with state_lock:
            pending = tuple(refreshes)
        for budget in pending:
            budget.cancel()
        server.server_close()
    if requested_run:
        return launch(config, *requested_run, [])
    return 0
