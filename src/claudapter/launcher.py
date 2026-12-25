"""Start Claude Code with a provider, directly or through the local gateway."""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlsplit

from .agent_models import agent_environment
from .catalog import cached_model_names
from .command import command_prefix, find_program, foreground_child
from .config import (
    EFFORTS,
    Config,
    Provider,
    cache_path,
    claude_base_url,
    config_path,
    model_limit_environment,
    retry_policy,
    secret_var,
    validate_capability_settings,
    validate_model_limits,
)
from .credentials import get_token
from .errors import ClaudapterError
from .gateway_options import runtime_options, session_options, validate_gateway_limits
from .harness import cross_protocol_environment, detect_version, schema_supported
from .key_file import checked_key
from .mcp import environment_references, load_servers, session_arguments
from .provider_url import bypass_loopback_proxy
from .retry_log import RetryLog, show_report
from .settings_store import user_path


def session_model_limits(config: Config, provider: Provider, model: str, token=None) -> dict:
    """Model limits for this launch.

    Limits set on the provider win. Any limit left empty comes from the
    selected model's maximum as the provider reports it in its model list
    (cached by setup or ``models list``); providers that report nothing keep
    Claude Code's own defaults.
    """
    from .catalog import cached_model_limits, launch_limits

    manual = dict(provider.model_limits)
    try:
        reported = cached_model_limits(config, provider, model, token=token)
    except (OSError, RuntimeError, ValueError):
        reported = {}  # Never fail a launch over the optional catalog cache.
    limits = {**launch_limits(reported), **manual}
    context, output = limits.get("context_window"), limits.get("max_output_tokens")
    if context and output and "max_output_tokens" not in manual:
        # A reported output maximum keeps half of the session's window for input.
        limits["max_output_tokens"] = min(output, context // 2)
    try:
        validate_model_limits(limits)
    except ClaudapterError:
        return manual
    return limits


# Global model choices Claude Code reads for background tasks and subagents.
GLOBAL_MODEL_VARIABLES = (
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_FABLE_MODEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
)


def model_override_notice(provider: Provider, environ=None) -> str | None:
    """Explain inherited global model variables instead of silently dropping them.

    With the inherit agent policy ClaudApter leaves these user settings alone;
    they may name models another provider serves.
    """
    environ = os.environ if environ is None else environ
    if provider.agent_models.get("policy", "inherit") != "inherit":
        return None
    names = [name for name in GLOBAL_MODEL_VARIABLES if environ.get(name)]
    if not names:
        return None
    return (
        f"Note: {', '.join(names)} {'is' if len(names) == 1 else 'are'} set in your environment, so Claude Code uses "
        f"{'it' if len(names) == 1 else 'them'} for background tasks and subagents on {provider.display_name}. "
        "If those models are not available there, unset them or choose agent models in claude-ca setup."
    )


def session_effort(provider: Provider, effort: str) -> str:
    """The effort this session can use; translated routes carry at most ``high``."""
    return "high" if provider.protocol != "messages" and effort in {"xhigh", "max"} else effort


def _retry_timeout_ms(policy) -> int:
    """Claude Code's request timeout must outlast the retry waits (cap 30 min)."""
    waits = min(policy.max_total_seconds, policy.max_retries * policy.delay_seconds * (1 + policy.jitter))
    return int(min((waits + 600) * 1000, 1_800_000))


#: Settings of the user's own Claude Code account or cloud, which would win over the provider.
_INHERITED_SETTINGS = (
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_CUSTOM_HEADERS",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_MODEL",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "CLAUDE_CODE_SETUP_TOKEN",
    "CLAUDE_CODE_EFFORT_LEVEL",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_AWS",
)


def _check_provider(provider: Provider) -> None:
    """Refuse settings the connection cannot carry."""
    validate_capability_settings(
        provider.capabilities_file, provider.require_verified_capabilities, provider.execution_mode
    )
    if provider.upstream_reasoning not in ("auto", "provider_default", "disabled", "openrouter_disabled") or (
        provider.execution_mode != "gateway" and provider.upstream_reasoning not in ("auto", "provider_default")
    ):
        raise ClaudapterError("An explicit upstream reasoning policy requires gateway mode.")
    if provider.execution_mode not in {"direct", "gateway"}:
        raise ClaudapterError("Unsupported execution mode.")
    if provider.protocol not in {"messages", "chat", "responses"}:
        raise ClaudapterError("Unsupported provider protocol.")
    if provider.protocol != "messages" and provider.execution_mode != "gateway":
        raise ClaudapterError("Chat and Responses providers require gateway mode.")


def _child_environment(
    provider: Provider, token: str, gateway_url: str | None, gateway_token: str | None, relay_url: str | None
) -> dict[str, str]:
    """Claude Code's environment: where it connects and with which key."""
    env = os.environ.copy()
    for name in _INHERITED_SETTINGS:
        env.pop(name, None)
    if provider.execution_mode == "gateway":
        if not gateway_url or not gateway_token:
            raise ClaudapterError("Gateway mode requires a running local Protoverta gateway.")
        env.pop(secret_var(provider.id), None)
        env["ANTHROPIC_BASE_URL"] = gateway_url
        env["ANTHROPIC_AUTH_TOKEN"] = gateway_token
        bypass_loopback_proxy(env)
    else:
        env["ANTHROPIC_BASE_URL"] = relay_url or claude_base_url(provider.base_url)
        if relay_url:
            bypass_loopback_proxy(env)
        env["ANTHROPIC_AUTH_TOKEN" if provider.auth_mode == "bearer" else "ANTHROPIC_API_KEY"] = token
    return env


def _model_picker(config: Config, provider: Provider, model: str, token: str) -> dict[str, Any]:
    """Offer only this session's models in Claude Code's ``/model`` menu."""
    identifiers = tuple(
        dict.fromkeys((model,) + tuple(value for key, value in provider.agent_models.items() if key != "policy"))
    )
    names = cached_model_names(config, provider, identifiers, token=token)
    return {
        "replaceBuiltInOptions": True,
        "options": [
            {
                "model": mid,
                "label": names.get(mid, mid),
                "description": "Session model; capabilities are checked separately.",
            }
            for mid in identifiers
        ],
    }


def _merged(theirs: Any, ours: Any) -> Any:
    if isinstance(theirs, dict) and isinstance(ours, dict):
        return {**theirs, **{key: _merged(theirs.get(key), value) for key, value in ours.items()}}
    if isinstance(theirs, list) and isinstance(ours, list):
        return [*theirs, *(item for item in ours if item not in theirs)]
    return ours


def _with_user_settings(settings: dict[str, Any], extra: list[str]) -> tuple[dict[str, Any], list[str]]:
    """Join the user's own ``--settings`` with the launcher's; Claude Code reads only the last one.

    A value that cannot be read stays in the arguments, so that Claude Code reports it.
    """
    options = extra[: extra.index("--")] if "--" in extra else extra
    places = [index for index, arg in enumerate(options) if arg == "--settings" or arg.startswith("--settings=")]
    if not settings or not places:
        return settings, extra
    start = places[-1]
    joined = extra[start].startswith("--settings=")
    end = start + (1 if joined else 2)
    value = extra[start].partition("=")[2] if joined else "".join(extra[start + 1 : end])
    try:
        text = value if value.lstrip().startswith("{") else user_path(value).read_text(encoding="utf-8-sig")
        theirs = json.loads(text)
    except (OSError, ValueError, RecursionError):
        return settings, extra
    if not isinstance(theirs, dict):
        return settings, extra
    return _merged(theirs, settings), [*extra[:start], *extra[end:]]


@contextmanager
def _joined_settings(args: list[str], extra: list[str]) -> Iterator[list[str]]:
    """The command line with one settings value for the launcher and the user.

    The joined value goes through a private file: the user's settings may hold
    keys, which other programs could read from the command line.
    """
    own = args[: len(args) - len(extra)]
    if "--settings" not in own:
        yield args
        return
    place = own.index("--settings") + 1
    settings, rest = _with_user_settings(json.loads(own[place]), extra)
    if rest == extra:
        yield args
        return
    with tempfile.TemporaryDirectory(prefix="claudapter-settings-") as folder:
        path = os.path.join(folder, "settings.json")
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as stream:
            json.dump(settings, stream)
        yield [*own[:place], path, *own[place + 1 :], *rest]


def build_invocation(
    config: Config,
    provider: Provider,
    model: str,
    effort: str,
    extra: list[str],
    mode: str = "run",
    *,
    gateway_url: str | None = None,
    gateway_token: str | None = None,
    relay_url: str | None = None,
) -> tuple[list[str], dict[str, str]]:
    """The command line and environment that start Claude Code with this provider."""
    _check_provider(provider)
    cross_protocol = provider.protocol != "messages"
    effort = session_effort(provider, effort)
    executable = find_program("claude")
    if not executable:
        raise ClaudapterError("Claude Code CLI was not found on PATH. Install it and verify with: claude --version")
    try:
        prefix = command_prefix(executable, "claude", "@anthropic-ai/claude-code")
    except ValueError as exc:
        raise ClaudapterError(str(exc)) from None
    token = get_token(config, provider.id)
    if not token:
        raise ClaudapterError(f"No API key is saved for {provider.display_name}.")
    token = checked_key(token)
    if not model.strip():
        raise ClaudapterError("Choose a model or enter its exact model ID.")
    if effort not in EFFORTS:
        raise ClaudapterError("Invalid effort level.")
    env = _child_environment(provider, token, gateway_url, gateway_token, relay_url)
    policy = retry_policy(config)
    if policy.enabled and policy.max_retries and (relay_url or provider.execution_mode == "gateway"):
        # An explicit user value is respected.
        env.setdefault("API_TIMEOUT_MS", str(_retry_timeout_ms(policy)))
    # Claude Code 2.1.312+ may switch to a built-in Claude model when a request
    # is flagged; provider/gateway model IDs have no such fallback. An explicit
    # user value is respected.
    env.setdefault("CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK", "1")
    # Tool search puts items into the conversation that only some Anthropic-compatible
    # providers accept; the others then refuse every later request of the session.
    if urlsplit(provider.base_url).hostname != "api.anthropic.com":
        env.setdefault("ENABLE_TOOL_SEARCH", "false")
    env.update(model_limit_environment(session_model_limits(config, provider, model, token)))
    args = [*prefix, "--model", model]
    managed_agents = agent_environment(prefix, provider.agent_models, model)
    env.update(managed_agents)
    settings = {"env": managed_agents} if managed_agents else {}
    if provider.execution_mode == "gateway" and schema_supported(detect_version(prefix)):
        settings["modelPicker"] = _model_picker(config, provider, model, token)
    if cross_protocol:
        # These settings apply to this session only; the user's files stay unchanged.
        env.update(cross_protocol_environment(prefix))
        # Translated routes carry low/medium/high only; Claude Code 2.1.319
        # otherwise sends its own default "xhigh". Claude Code clamps every
        # effort source (default, /effort, --effort) to this cap itself.
        settings["maxEffortLevel"] = "high"
        # Web search runs on Anthropic's servers and has no translation: every
        # call would fail, so the model must not be offered the tool.
        settings["permissions"] = {"deny": ["WebSearch"]}
    if cross_protocol or provider.upstream_reasoning not in ("auto", "provider_default"):
        env.update({"MAX_THINKING_TOKENS": "0", "CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING": "1"})
        settings["alwaysThinkingEnabled"] = False
    if settings:
        args += ["--settings", json.dumps(settings)]
    if effort != "default":
        args += ["--effort", effort]
    if mode == "print":
        args.append("-p")
    elif mode == "continue":
        args.append("--continue")
    elif mode == "resume":
        args.append("--resume")
    elif mode != "run":
        raise ClaudapterError("Unsupported launch mode.")
    args += extra
    if any(not isinstance(arg, str) or "\0" in arg for arg in args):
        raise ClaudapterError("CLI arguments must be strings without NUL characters.")
    try:
        environment_references(load_servers(os.environ.get("CLAUDE_CA_MCP_CONFIG")), env)
    except ValueError as exc:
        raise ClaudapterError(str(exc)) from None
    return args, env


def _automatic_reasoning(upstream) -> tuple[str, str | None]:
    """Resolve ``auto`` with the core's route policy.

    Returns (upstream_reasoning, reasoning_output or None).
    """
    from protoverta.automatic_reasoning import automatic_route_reasoning

    policy, _, output = automatic_route_reasoning("messages", upstream.value)
    return policy, None if output == "reject" else output


#: Pictures and PDFs travel inside every request; Anthropic accepts 32 MB as well.
MAX_REQUEST_BYTES = 32 * 1024 * 1024


def _gateway(config: Config, provider: Provider, model: str | None = None):
    try:
        from protoverta.core import Protocol
        from protoverta.server import GatewayConfig, gateway_session
    except ImportError as exc:
        raise ClaudapterError(
            "Gateway mode needs a compatible Protoverta build installed in this Python environment."
        ) from exc
    try:
        upstream = Protocol(provider.protocol)
        base_url = (
            claude_base_url(provider.base_url) + "/v1"
            if upstream == Protocol.MESSAGES
            else provider.base_url.rstrip("/")
        )
        options: dict[str, Any] = {"max_body_bytes": MAX_REQUEST_BYTES, "adapt_requests": True}
        if upstream != Protocol.MESSAGES:
            options.update(client_profile="claude", messages_usage_policy="deferred")
        if model is not None:
            from protoverta.model_snapshot import ModelSnapshot, SnapshotModel

            from .agent_models import validate_agent_models
            from .catalog import cached_model_names

            policy = validate_agent_models(provider.agent_models)
            identifiers = (model,) + tuple(value for key, value in policy.items() if key != "policy")
            names = cached_model_names(config, provider, identifiers)
            options["model_snapshot"] = ModelSnapshot(
                base_url, upstream, tuple(SnapshotModel(mid, names.get(mid, mid)) for mid in dict.fromkeys(identifiers))
            )
        options.update(runtime_options(provider.gateway_runtime, provider.execution_mode, config.path or config_path()))
        options.update(validate_gateway_limits(provider.gateway_limits, provider.execution_mode))
        capabilities_file, required = validate_capability_settings(
            provider.capabilities_file, provider.require_verified_capabilities, provider.execution_mode
        )
        if capabilities_file:
            from protoverta.capabilities import CapabilityRegistry

            path = user_path(capabilities_file)
            if not path.is_absolute():
                path = (config.path or config_path()).resolve().parent / path
            options.update(capabilities=CapabilityRegistry.load(path), require_verified_capabilities=required)
        reasoning_policy = provider.upstream_reasoning
        if reasoning_policy == "auto":
            reasoning_policy, reasoning_output = _automatic_reasoning(upstream)
            if reasoning_output is not None:
                options["reasoning_output"] = reasoning_output
        policy = retry_policy(config)
        options["retry_log"] = RetryLog(cache_path(config).parent / "retry.log")
        if policy.enabled and policy.max_retries:
            options["retry_policy"] = policy
        gateway = GatewayConfig(
            upstream,
            base_url,
            checked_key(get_token(config, provider.id)),
            secrets.token_urlsafe(32),
            "x-api-key" if provider.auth_mode == "api_key" else "bearer",
            upstream_reasoning=reasoning_policy,
            **options,
        )
    except (ImportError, OSError, TypeError, ValueError) as exc:
        raise ClaudapterError(f"Invalid or incompatible Protoverta gateway configuration: {exc}") from exc
    return gateway, gateway_session


def _verify_capabilities(gateway, model: str, effort: str) -> None:
    registry = getattr(gateway, "capabilities", None)
    if registry is None:
        return
    features = {"text", "streaming"}
    if gateway.upstream_reasoning == "provider_default" and effort != "default":
        features.add("reasoning_effort")
    try:
        report = registry.assess(gateway.upstream_base_url, gateway.upstream_protocol, model, features)
        report.require(verified=gateway.require_verified_capabilities)
        from protoverta.capabilities import route_policies
        from protoverta.evidence_identity import evidence_options

        registry.assess_route(
            gateway.upstream_base_url,
            gateway.upstream_protocol,
            model,
            features,
            source_protocol="messages",
            streaming=True,
            client_profile=gateway.client_profile,
            policies=route_policies(gateway),
            **evidence_options(gateway),
        ).require(
            verified=gateway.require_verified_routes
            or gateway.require_current_evidence
            or gateway.evidence_max_age_days is not None
        )
    except ValueError as exc:
        raise ClaudapterError(f"Model compatibility check failed: {exc}") from exc


def preflight(config: Config, provider: Provider, model: str, effort: str) -> None:
    if provider.execution_mode == "gateway":
        gateway, _ = _gateway(config, provider, model)
        _verify_capabilities(gateway, model, effort)
        build_invocation(
            config, provider, model, effort, [], gateway_url="http://127.0.0.1:0", gateway_token="preflight"
        )
    else:
        build_invocation(config, provider, model, effort, [])


def launch(config: Config, provider: Provider, model: str, effort: str, extra: list[str], mode: str = "run") -> int:
    def run(args, env):
        try:
            with (
                session_arguments(os.environ.get("CLAUDE_CA_MCP_CONFIG"), env) as options,
                _joined_settings(args, extra) as command,
            ):
                # The program may be two arguments, node.exe and cli.js. --model is the first option
                # after them, before the user's own arguments.
                index = command.index("--model")
                with foreground_child():
                    return subprocess.run(
                        [*command[:index], *options, *command[index:]], env=env, check=False
                    ).returncode
        except ValueError as exc:
            raise ClaudapterError(str(exc)) from None

    notice = model_override_notice(provider)
    if notice:
        print(notice, file=sys.stderr)
    if session_effort(provider, effort) != effort:
        print(f"Note: {provider.display_name} supports effort up to high here; using high.", file=sys.stderr)
    try:
        if provider.execution_mode == "gateway":
            gateway, gateway_session = _gateway(config, provider, model)
            _verify_capabilities(gateway, model, effort)
            with (
                session_options(config.path or config_path(), provider) as observer_options,
                gateway_session(gateway, **observer_options) as origin,
            ):
                args, env = build_invocation(
                    config,
                    provider,
                    model,
                    effort,
                    extra,
                    mode,
                    gateway_url=origin,
                    gateway_token=gateway.inbound_token,
                )
                code = run(args, env)
            show_report(getattr(gateway, "retry_log", None))
            return code
        policy = retry_policy(config)
        if not policy.enabled or not policy.max_retries:
            return run(*build_invocation(config, provider, model, effort, extra, mode))
        from .retry_relay import RetryRelay

        log = RetryLog(cache_path(config).parent / "retry.log")
        with RetryRelay(claude_base_url(provider.base_url), policy, "messages", log) as relay:
            code = run(*build_invocation(config, provider, model, effort, extra, mode, relay_url=relay.base_url))
        show_report(log)
        return code
    except OSError as exc:
        raise ClaudapterError(f"Could not start Claude Code: {exc}") from exc
