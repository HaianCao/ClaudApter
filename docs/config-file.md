# Configuration file

The setup page writes everything for you. Edit the file by hand only for options the page does not show, such as [`[retry]`](retries.md).

| File | Windows | Linux / macOS |
|---|---|---|
| Settings | `%APPDATA%\claudapter\config.toml` | `~/.config/claudapter/config.toml` |
| API keys | `.env` next to `config.toml` | `.env` next to `config.toml` |

Check the file after editing:

```bash
claude-ca validate
```

## Example

```toml
schema_version = 1

[defaults]
provider = "openrouter"
model = "MODEL_ID"
effort = "default"

[retry]
max_retries = 5

[[providers]]
id = "openrouter"
display_name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
protocol = "messages"          # messages, chat or responses
execution_mode = "direct"      # or "gateway"
auth_mode = "bearer"           # or "api_key" (x-api-key header)
upstream_reasoning = "auto"
```

Common provider keys:

| Key | Meaning |
|---|---|
| `base_url` | Provider API address. |
| `protocol` | `responses`, `chat` or `messages`. |
| `execution_mode` | `gateway` or `direct` ([Connections](connections.md)). |
| `auth_mode` | `bearer` or `api_key` (`x-api-key` header, gateway only). Setup's *Automatic* choice is saved as one of these. |
| `upstream_reasoning` | `auto`, `provider_default`, `disabled`, `openrouter_disabled`. |
| `model_limits` | Context window and max output for the model. |
| `gateway_limits`, `gateway_runtime` | The gateway settings from [Optional settings](settings.md). |
| `capabilities_file`, `require_verified_capabilities` | [Model compatibility checks](settings.md#model-compatibility-checks). |

## API keys

Keys are saved as `PROVIDER_ID_TOKEN=...` in the `.env` file, in plain text. Protect it and never commit or share it. A key in the file wins over an environment variable with the same name; the environment variable is used only when the file has no value. Provider IDs must give distinct variable names (`a-b` and `a_b` both become `A_B_TOKEN`).

## Environment variables

| Variable | Effect |
|---|---|
| `CLAUDE_CA_CONFIG` | Path of `config.toml`. |
| `CLAUDE_CA_CACHE` | Path of the model cache file. |
| `CLAUDE_CA_ENV_FILE` | Path of the `.env` key file. |
| `CLAUDE_CA_MCP_CONFIG` | MCP servers for one launch ([Advanced](advanced.md#mcp-servers)). |
| `HTTPS_PROXY`, `NO_PROXY` | Reach providers through a proxy. |
