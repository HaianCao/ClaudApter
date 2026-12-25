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

## 1. Provider

When no provider is saved yet, the form is already open. Later, choose the active provider from the list, or use **Add provider**, **Edit** and **Delete**.

| Field | What to enter |
|---|---|
| **Base URL** | The provider's API address, such as `https://provider.example/v1`. A missing `/v1` or an added endpoint such as `/chat/completions` is corrected automatically. |
| **API key** | Paste the key. When editing, leave it empty to keep the saved key. |
| **API type** (under **More settings**) | Leave it on *Automatic*: setup asks the provider which APIs it has. Anthropic Messages is preferred, because Claude Code speaks it itself. You can also choose one yourself. |

Select **Save provider**. Setup then:

- derives the provider's name and ID from the address (a second provider on the same address gets its own name, such as *OpenRouter 2*);
- checks the key with a free request (nothing is generated), and tells you if the key is rejected or the address has no such API;
- picks the authentication (`Authorization: Bearer` or `x-api-key`) and the [connection mode](connections.md) automatically.

The few other choices are under **More settings**; see [Optional settings](settings.md). Most people never need to open it.

### Tested providers

You only need the address and your key. These are the settings each provider was tested with:

| Provider | Base URL | API type | Connection |
|---|---|---|---|
| OpenRouter | `https://openrouter.ai/api/v1` | Anthropic Messages | Direct |
| NVIDIA NIM | `https://integrate.api.nvidia.com/v1` | Chat Completions | Local gateway |
| TokenHarbor | `https://tokenharbor.ai/v1` | Anthropic Messages | Local gateway |
| AgentRouter | `https://agentrouter.org` | Anthropic Messages | Direct (official client only) |
| ChatflowsAI | `https://ai.chatflowsai.com/v1` | Responses | Local gateway (no capacity when last checked) |
| OmniAI | `https://sub.omniai.cc/v1` | Responses | Local gateway (no capacity when last checked) |

AgentRouter accepts only its official CLIs, so it always runs **Direct** and its model list cannot be read: type the model ID yourself. Which models work depends on your key's group; keys in group `core1` have no model for Claude Code. TokenHarbor's free models need your consent to data sharing on its website first. Any other provider with a compatible API works too.

## 2. Model

| Control | What it does |
|---|---|
| **Model** | Start typing to search the provider's model list, or type an exact model ID. The number next to a model is its context window. |
| **Refresh list** | Reload the model list from the provider (this also happens each time you open the page or switch provider). |
| **Reasoning effort** | Claude Code's effort level: *Model default*, `low`, `medium`, `high`, `xhigh` or `max`. Chat Completions and Responses providers carry at most `high`. |
| **Run Claude Code** | Save this choice, close the page and start Claude Code in the terminal. |
| **Save without running** | Only save the choice for the next `claude-ca` launch. |

The model's context window and output limit are taken from the provider's model list when it reports them (OpenRouter and TokenHarbor do; NVIDIA NIM does not). Set them yourself under **More settings** if needed.

## Other things on the page

- The button in the top-right corner switches between light and dark colors.
- **Recorded sessions** appears when you have set a [diagnostics folder](advanced.md#diagnostics). It shows the last session's report, without prompts or keys.
- The page uses a one-time access token and stops when you run Claude Code or close it with `Ctrl+C` in the terminal.
