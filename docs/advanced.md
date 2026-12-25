# Advanced

## MCP servers

External stdio MCP servers can be selected for one launch with `CLAUDE_CA_MCP_CONFIG`, pointing to a JSON file:

```json
{
  "mcpServers": {
    "files": {
      "command": "C:/tools/mcp-files.exe",
      "args": ["--root", "."],
      "env_vars": ["FILES_TOKEN"]
    }
  }
}
```

`command` must be an absolute path. Keys stay in the named environment variables. No global MCP registration is changed.

## Subagents

Subagents and background tasks use the model you selected (tested on Claude Code 2.1.308, 2.1.318 and 2.1.319, through native Messages or translated routes), or the **Subagent model** set under [More settings](settings.md). Separate models for the Haiku, Sonnet, Opus and Fable aliases can be set with [`agent_models`](config-file.md#advanced-provider-settings).

Known capability, effort and budget limits are checked for each requested model. Custom agent definitions and explicit overrides keep Claude Code's precedence. Detached execution and resuming closed children are not covered.

## Diagnostics

Set [`diagnostics_dir`](config-file.md#gateway-runtime) to record per-session diagnostics. Diagnostics never include prompts or keys; reopen setup and open **Recorded sessions** to view the last report. For route checks against the real provider, see [`doctor`](commands.md#checking-a-provider-doctor).

## Connection details

Setup picks one of two ways to reach the provider:

```text
Gateway:  Claude Code ──Messages──▶ Protoverta (127.0.0.1) ──Messages / Chat / Responses──▶ provider
Direct:   Claude Code ──Anthropic Messages──▶ local retry relay (127.0.0.1) ──▶ provider
```

| | Local gateway (default) | Direct |
|---|---|---|
| Path | Claude Code → Protoverta on your computer → provider | Claude Code → provider (through a small retry relay) |
| Provider APIs | Anthropic Messages, Chat Completions or Responses (translated) | Anthropic Messages only |
| Extras | Retries by error class, stream checks, keep-alives, clear errors, `x-api-key` providers | Retries |
| Choose when | Almost always | The provider accepts only the official client (for example AgentRouter); chosen automatically |

Setup chooses the mode for you. To change it, set `execution_mode = "gateway"` or `"direct"` for the provider in the [configuration file](config-file.md). Your API key stays on your computer in both modes: in gateway mode, Claude Code only gets a temporary local token.

### What is translated

When the provider speaks another API than Anthropic Messages, Protoverta converts each request and response on your computer:

- text, streaming, user images (URL or base64) and function tools, including several tool calls;
- reasoning: public reasoning is kept where the target API can represent it and omitted otherwise; it is never shown as answer text or given a fake signature;
- token usage, corrected with the provider's real counts at the end.

Not translated: hosted tools (web search and similar), audio/video, provider-owned file IDs and compaction state, and hidden reasoning history between APIs. Compacting a conversation works as usual. Translated sessions hide web search and disable thinking and unsupported experimental features in the child process. Sessions containing unsupported blocks cannot be resumed through translation.

Unsupported requests fail with a clear error instead of being silently changed. Details for every route: [Protoverta documentation](https://haiancao.github.io/Protoverta/).

### Model limits

Claude Code is given `CLAUDE_CODE_MAX_CONTEXT_TOKENS` and `CLAUDE_CODE_MAX_OUTPUT_TOKENS` from the provider's model list when reported (OpenRouter and TokenHarbor do; NVIDIA NIM does not). The output limit is capped at half the context window. Values set under **More settings** always win.

The launcher also sets `CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK=1` (unless you set it), so Claude Code does not switch a flagged request to a built-in Claude model your provider does not serve.

Tool search is off for every provider except `api.anthropic.com`, because some Anthropic-compatible providers (Z.AI, for example) refuse the whole conversation once it was used. If yours supports it, set the environment variable `ENABLE_TOOL_SEARCH=true` before starting; this saves tokens when you have many MCP tools.

:::{note}
Anthropic does not support routing Claude Code to non-Claude models through third-party gateways. A model in a provider's list is not guaranteed to work well with Claude Code.
:::

### What adaptation leaves out

1. When a provider refuses a request as invalid, the request is sent again at once with only its essential parts: the conversation, the tools and their results.
2. If that works, the optional parts are tried again one at a time in later requests. Only what this model refuses stays out.
3. When the session ends, one line in the terminal says what was left out. Every step is in `retry.log`.

Optional parts are, for example, cache hints, reasoning settings, detailed tool schemas and beta features. Pictures are left out only as a last resort, and a note in the conversation tells the model that a picture is missing. An output limit above the provider's maximum, or above the room left beside the conversation, is lowered to fit.

This cannot help when a key is refused, an allowance is used up, a model is overloaded, or a model is too weak for Claude Code. Those errors are reported with what to do about them. In **Direct** mode, adaptation needs [automatic retry](retries.md) to be on, which is the default.

## For contributors

```bash
python -m pip install -e ".[test]"
python -m pytest
```

To build this documentation locally:

```bash
python -m pip install -r docs/requirements.txt
python -m sphinx -W -b html docs docs/_build/html
```

- Test an unpublished Protoverta build with `-ProtovertaWheel PATH` / `--protoverta-wheel PATH`.
- Installer smoke tests can pass `-NoPathChanges` / `--no-path-changes`; also redirect `APPDATA` and `LOCALAPPDATA` (or `HOME`) in a disposable shell, because the flag alone does not isolate data paths.
- Details of the Windows installer: [Windows installation](windows-installation.md). Client version policies: [Harness compatibility](harness-compatibility.md).
