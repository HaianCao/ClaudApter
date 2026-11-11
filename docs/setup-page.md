# The setup page

The setup page is a small web page that runs on your own computer (`127.0.0.1`). It opens automatically the first time you run `claude-ca`; open it again any time with:

```bash
claude-ca setup
```

The page has two steps, top to bottom.

```{image} images/setup-page.png
:alt: The ClaudApter setup page
:class: la-shot
```

## 1 · Provider

When no provider is saved yet, the **Add provider** form is already open. Later, choose the active provider from the list, or use **＋ Add**, **Edit selected** and **Delete selected**.

| Field | What to enter |
|---|---|
| **Start from a tested provider** | Pick a preset to fill in the address and API type, or keep *Custom provider*. A link shows where to get a key. |
| **Base URL** | The provider's API address, usually ending in `/v1`. Do not add `/messages` or `/chat/completions`. |
| **API key** | Paste only the key, without `Bearer `. When editing, leave it empty to keep the saved key. |
| **Upstream protocol** | The API your provider offers: Anthropic Messages (used as is) or Chat Completions or Responses (translated on your computer). |

Select **Save provider**. Setup then:

- derives the provider's name and ID from the address;
- checks the key with a free request (nothing is generated), and tells you if the key is rejected or the address has no such API;
- picks the authentication (`Authorization: Bearer` or `x-api-key`) and the [connection mode](connections.md) automatically.

You can change any of these under **More settings (optional)**; see [Optional settings](settings.md). Most people never need to open it.

### Tested providers

| Preset | Base URL | Upstream protocol | Connection |
|---|---|---|---|
| OpenRouter | `https://openrouter.ai/api/v1` | Anthropic Messages | Direct |
| NVIDIA NIM | `https://integrate.api.nvidia.com/v1` | Chat Completions | Local gateway |
| TokenHarbor | `https://tokenharbor.ai/v1` | Anthropic Messages | Local gateway |
| AgentRouter | `https://agentrouter.org` | Anthropic Messages | Direct (official client only) |

AgentRouter accepts only its official CLIs, so it always runs **Direct** and its model list cannot be read: type the model ID yourself. Any other provider with a compatible API works too; choose *Custom provider*.

## 2 · Model

| Control | What it does |
|---|---|
| **Model ID** | Start typing to search the provider's model list, or type an exact model ID. |
| **↻ Refresh models** | Reload the model list from the provider (it is cached for an hour). |
| **Effort** | Claude Code's effort level: *Model default*, `low`, `medium`, `high`, `xhigh` or `max`. |
| **Save as default** | Save provider, model and effort for future `claude-ca` launches. |
| **Run Claude Code** | Close the page and start Claude Code in the terminal with this selection, for this session only. |

The model's context window and output limit are taken from the provider's model list when it reports them (OpenRouter and TokenHarbor do; NVIDIA NIM does not). Set them yourself under **More settings → Model limits** if needed.

## Other things on the page

- **Dark mode** toggle in the top-right corner.
- **Last session diagnostics** at the bottom, when diagnostics are enabled, shows the report of the previous session (no prompts or keys).
- The page uses a one-time access token and stops when you run Claude Code or close it with `Ctrl+C` in the terminal.
