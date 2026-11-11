# Commands

`claude-ca` works from any folder after installation. `-p` takes a **provider ID** (see `claude-ca providers`), `-m` an exact **model ID**.

| Command | What it does |
|---|---|
| `claude-ca` | Start Claude Code with the saved provider, model and effort. Opens setup the first time. |
| `claude-ca setup` | Open the setup page. |
| `claude-ca run [-p ID] [-m MODEL] [-e EFFORT] [-- ARGS]` | Start Claude Code with another provider/model for this run. |
| `claude-ca print [-p ID] [-m MODEL] -- "PROMPT"` | Non-interactive run (`claude -p`). |
| `claude-ca resume [-p ID] [-m MODEL] -- SESSION_ID` | Resume a Claude Code session. |
| `claude-ca continue [-p ID] [-m MODEL]` | Continue the most recent session. |
| `claude-ca providers` | List saved providers. |
| `claude-ca models -p ID` | List the provider's models. |
| `claude-ca validate` | Check the configuration file. |
| `claude-ca doctor -p ID -m MODEL` | Check a provider and model; see below. |

`-e/--effort` accepts `default`, `low`, `medium`, `high`, `xhigh`, `max`. Everything after `--` is passed to Claude Code unchanged, for example:

```bash
claude-ca print -p openrouter -m MODEL_ID -- "Explain this repository"
```

Inside Claude Code, `/model` lists the selected model and the configured agent models. Press **s** in the picker to switch for this session only.

## Checking a provider: `doctor`

```bash
claude-ca doctor -p PROVIDER -m MODEL
```

Without `--allow-live`, `doctor` checks your configuration and makes no provider requests. With it, it sends small real requests, which **may cost money**:

```bash
claude-ca doctor -p PROVIDER -m MODEL --allow-live --check text --check streaming --report report.json
```

| Option | Meaning |
|---|---|
| `--allow-live` | Allow bounded provider requests. |
| `--check NAME` | Repeatable: `text`, `streaming`, `tools`, `streaming_tools`, `tool_result`, `history_replay`. |
| `--report FILE` | Write the passed checks to a new JSON file. |

Run `claude-ca --help` or `claude-ca COMMAND --help` for the full list of options.
