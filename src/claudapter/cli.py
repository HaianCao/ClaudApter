"""The ``claude-ca`` command."""

from __future__ import annotations

import argparse
import sys
import warnings

from .catalog import fetch_models, probe_messages
from .config import EFFORTS, Config, cache_path, load
from .credentials import get_token
from .errors import ClaudapterError
from .launcher import launch
from .updates import App, offer_update

_shown_notes: set[str] = set()


def _show_warning(message, category, filename, lineno, file=None, line=None) -> None:
    """Print a compatibility note once, without Python's file name and source line."""
    if str(message) not in _shown_notes:
        _shown_notes.add(str(message))
        print(f"Note: {message}", file=sys.stderr)


def _provider(config: Config, provider_id: str):
    provider = config.providers.get(provider_id)
    if not provider:
        raise ClaudapterError("Choose a configured provider with -p, or run claude-ca setup.")
    return provider


_UPDATES = App("ClaudApter", "claude-ca", "CLAUDE_CA_NO_UPDATE_CHECK", "-SkipClaudeInstall")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claude-ca", description="ClaudApter — configure providers and launch Claude Code"
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("setup", help="Open the local configuration page")
    for name in ("run", "print", "resume", "continue"):
        cmd = sub.add_parser(name)
        cmd.add_argument("-p", "--provider")
        cmd.add_argument("-m", "--model")
        cmd.add_argument("-e", "--effort", choices=sorted(EFFORTS))
        cmd.add_argument("args", nargs=argparse.REMAINDER, help="Claude Code arguments after --")
    sub.add_parser("providers", help="List configured providers")
    models = sub.add_parser("models", help="List provider models")
    models.add_argument("-p", "--provider", required=True)
    doctor = sub.add_parser("doctor", help="Check a provider and model")
    doctor.add_argument("-p", "--provider", required=True)
    doctor.add_argument("-m", "--model", required=True)
    doctor.add_argument(
        "--allow-live", action="store_true", help="Allow bounded provider route checks (may incur cost)"
    )
    doctor.add_argument(
        "--check",
        action="append",
        choices=["text", "streaming", "tools", "streaming_tools", "tool_result", "history_replay"],
    )
    doctor.add_argument("--report", help="Write positive route evidence to a new JSON file")
    sub.add_parser("validate", help="Validate ClaudApter configuration")
    return parser


def _doctor(config: Config, args: argparse.Namespace) -> int:
    provider = _provider(config, args.provider)
    if provider.execution_mode == "gateway" or args.check or args.report:
        from .route_doctor import route_doctor

        checks = route_doctor(
            config, provider, args.model, allow_live=args.allow_live, checks=args.check, report=args.report
        )
        for item in checks:
            print(f"{item['case']}: {item['outcome']} ({item['requests']} requests, {item['duration_ms']} ms)")
        if not args.allow_live:
            print("The settings are valid. Add --allow-live to send test requests, which may cost money.")
            return 0
        return 0 if all(item["passed"] for item in checks) else 1
    if not args.allow_live:
        if not get_token(config, provider.id):
            raise ClaudapterError(f"No API key is saved for {provider.display_name}. Run claude-ca setup and paste it.")
        print("The settings are valid. Add --allow-live to send a test request, which may cost money.")
        return 0
    probe_messages(config, provider, args.model)
    print("The provider answered the test request.")
    return 0


def _run(config: Config, args: argparse.Namespace) -> int:
    """Start Claude Code with the chosen or default provider and model."""
    mode = args.command or "run"
    provider_id = getattr(args, "provider", None) or config.default_provider
    provider = _provider(config, provider_id)
    # The default model belongs to the default provider only; another
    # provider would be asked for a model it does not serve.
    default_model = config.default_model if provider.id == config.default_provider else ""
    model = getattr(args, "model", None) or default_model or provider.default_model
    if not model:
        raise ClaudapterError(f"No model selected for {provider.display_name}. Add -m MODEL or run claude-ca setup.")
    effort = getattr(args, "effort", None) or config.default_effort
    extra = getattr(args, "args", [])
    if extra and extra[0] == "--":
        extra = extra[1:]
    return launch(config, provider, model, effort, extra, mode)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    warnings.showwarning = _show_warning
    try:
        if args.command != "validate":
            code = offer_update(
                _UPDATES,
                cache_path().parent,
                sys.argv[1:] if argv is None else argv,
                ask=args.command in {None, "setup", "run", "resume", "continue"},
            )
            if code is not None:
                return code
        config = load()
        first_run = args.command in (None, "run") and not config.providers and not getattr(args, "provider", None)
        if args.command == "setup" or first_run:
            from .web import serve

            if first_run:
                print(
                    "No provider is set up yet. Opening ClaudApter setup: add your endpoint and API key there.",
                    file=sys.stderr,
                )
            return serve(config)
        if args.command == "validate":
            print("Configuration is valid.")
            return 0
        if args.command == "providers":
            for provider in config.providers.values():
                print(f"{provider.id}\t{provider.display_name}\t{provider.base_url}")
            return 0
        if args.command == "models":
            for item in fetch_models(config, _provider(config, args.provider)):
                print(f"{item['id']}\t{item['display_name']}")
            return 0
        if args.command == "doctor":
            return _doctor(config, args)
        return _run(config, args)
    except (ClaudapterError, OSError) as exc:
        print(f"claude-ca: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
