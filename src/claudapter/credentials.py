"""API keys, kept in a ``.env`` file next to ``config.toml``."""

from __future__ import annotations

import os
from pathlib import Path

from .config import Config, config_path, secret_names
from .key_file import checked_key, delete_keys, read_keys, save_key
from .settings_store import user_path


def env_path(config: Config | None = None) -> Path:
    override = os.environ.get("CLAUDE_CA_ENV_FILE")
    if override:
        return user_path(override).resolve()
    return (config.path if config and config.path else config_path()).with_name(".env")


def get_token(config: Config, provider_id: str) -> str:
    name, legacy = secret_names(provider_id)
    values = read_keys(env_path(config))
    # The old names are read only from ClaudApter's own file, because in the environment they may
    # belong to Claude Code.
    return values.get(name) or os.environ.get(name, "") or (values.get(legacy, "") if legacy != name else "")


def store_token(config: Config, provider_id: str, token: str) -> None:
    name, legacy = secret_names(provider_id)
    save_key(env_path(config), name, checked_key(token), old_names={legacy})


def remove_token(config: Config, provider_id: str) -> None:
    delete_keys(env_path(config), secret_names(provider_id))
