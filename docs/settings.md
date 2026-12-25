# Optional settings

Everything in **More settings (optional)** on the provider form. Leave a field empty to keep the automatic behaviour. Settings marked *gateway* apply only when the provider uses the local Protoverta gateway (see [Connections](connections.md)).

## Connection details

Filled in automatically from the address; change them only if you need to.

| Setting | Meaning |
|---|---|
| **Provider ID** | Internal name, lowercase, `_` or `-` between words. Used with `-p` on the command line and to name the key variable (`ID_TOKEN`). |
| **Display name** | The name shown in the provider list. |
| **Authentication** | *Automatic* (recommended) tries `Authorization: Bearer` and switches to `x-api-key` only if the provider rejects Bearer; the result is saved. Or force *Bearer token* or *API key (x-api-key header)*. |
| **Connection mode** | *Local Protoverta gateway* (recommended) or *Direct to the provider* (Anthropic Messages only). Chat Completions and Responses require the gateway. |

## Model limits (context window / max output)

Claude Code assumes Claude model sizes for unknown model IDs. Set the real limits so auto-compact and requested output stay within them.

| Setting | Meaning |
|---|---|
| **Context window tokens** | Sets `CLAUDE_CODE_MAX_CONTEXT_TOKENS`. Empty: taken from the provider's model list, else Claude Code's default. |
| **Max output tokens** | Sets `CLAUDE_CODE_MAX_OUTPUT_TOKENS`. Empty: taken from the model list and capped at half the context window. |

## Agent models

Which models Claude Code uses for subagents and its Haiku/Sonnet/Opus/Fable aliases (see [Advanced](advanced.md#subagents)).

| Setting | Meaning |
|---|---|
| **Agent model policy** | *Use selected model at launch* (recommended), *Inherit harness settings*, or *Custom models*. |
| **Default / Haiku / Sonnet / Opus / Fable model ID** | *Custom only.* Exact model IDs on the same provider for each slot. |

## Advanced gateway options

The remaining settings are grouped under **Advanced gateway options**. Most people never need them.

### Reasoning settings

| Setting | Meaning |
|---|---|
| **Compatibility** | *Automatic* (recommended): native Messages keeps the provider's thinking; translated routes keep the model's default reasoning and omit what Messages cannot represent. Manual options: *provider default / client effort*, *disable — standard API*, *disable — OpenRouter* (gateway). Disabling is a request; some models ignore or reject it. |

### Gateway runtime limits

*Gateway.* Empty uses the default shown.

| Setting | Default |
|---|---|
| Socket I/O timeout (seconds) | 300 |
| Total request deadline (seconds) | 3600 |
| No-content-progress timeout (seconds) | 300 |
| Concurrent requests | 16 |
| Total stream bytes | 33554432 (32 MiB) |
| Stream items | 1024 |
| Tool argument bytes | 8388608 (8 MiB) |

### Provider profiles, shared quota and retries

*Gateway.* Empty keeps the normal behaviour.

| Setting | Meaning |
|---|---|
| **Provider profiles file** | A Protoverta provider profile file with recorded provider behaviour. |
| **Shared quota SQLite file** | Absolute path of a database shared by every session (and both launchers) using the same upstream account. |
| **Requests per shared window** / **Shared window (seconds)** | Request budget across those sessions. |
| **Shared concurrent requests** | Concurrency budget across those sessions. |
| **HTTP attempts** | 1 disables these retries; at most 4. Retries only explicit temporary HTTP rejections before a response. |
| **Maximum retry wait (seconds)** | Upper bound for one wait. |
| **Catalog metadata policy file** | A file describing which model-list metadata to trust. |
| **Context preflight** | Check the request size against the model's context window before sending: off, estimate, or reject when only an estimate is available. |
| **Require verified route evidence** | Only allow routes with recorded `doctor` evidence. |
| **Local diagnostics directory** | Folder for per-session diagnostics (no prompts or keys); shown under **Last session diagnostics**. |
| **Token count endpoint policy** | off, estimate, or native token counting. |
| **Certified prompt caching** | off or ephemeral, for providers certified for it. |
| **Require matching code/profile evidence** / **Maximum evidence age (days)** | Reject evidence recorded with another version or older than this. |
| **OpenRouter Chat provider/endpoint slug** | Pin one OpenRouter upstream (disables OpenRouter's fallback). |

These are separate from [automatic retry](retries.md), which is on by default.

### Model compatibility checks

*Gateway.*

| Setting | Meaning |
|---|---|
| **Capability registry file** | A local JSON registry of recorded model capabilities. Relative paths start at the configuration folder. |
| **Require verified capabilities** | Also block requests whose model has no record. |

Unsupported features are blocked before any API call. Leave this empty unless you maintain capability records for your provider's exact API prefix and model IDs.
