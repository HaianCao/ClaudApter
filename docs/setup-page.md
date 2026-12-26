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

Select **Save provider**. Setup then:

- derives the provider's name and ID from the address (a second provider on the same address gets its own name, such as *OpenRouter 2*);
- checks the key with a free request (nothing is generated), and tells you if the key is rejected or the address has no such API;
- picks the authentication (`Authorization: Bearer` or `x-api-key`) and the [connection](connections.md) automatically.

### More settings

Both are automatic. Most people never open this.

| Field | Meaning |
|---|---|
| **API type** | Leave it on *Automatic*: setup asks the provider which APIs it has. Anthropic Messages is preferred, because Claude Code speaks it itself. You can also choose one yourself. |
| **Name** | Shown in the provider list. The provider ID used with `-p` is made from it once, when the provider is added. |

Everything else is automatic too. Values you set in the [configuration file](config-file.md) are kept when you edit the provider here, except those the newly chosen API cannot use.

The base URLs of well-known providers are listed under [Providers](providers.md).

## 2. Model

| Control | What it does |
|---|---|
| **Model** | Select a model, start typing to search, or type an exact model ID. The number next to a model is its context window. The list is loaded from the provider each time you open the page or switch provider. |
| **Reasoning effort** | Folded away, because the default suits most work. Claude Code's effort level: *Model default*, `low`, `medium`, `high`, `xhigh` or `max`. Chat Completions and Responses providers carry at most `high`. |
| **Run Claude Code** | Save this choice, close the page and start Claude Code in the terminal. |
| **Save without running** | Only save the choice for the next `claude-ca` launch. |

The model's context window and output limit are taken from the provider's model list when the provider reports them. When a conversation still grows too long, Claude Code is told so and compacts it.

## Other things on the page

- The button in the top-right corner switches between light and dark colors.
- **Recorded sessions** appears when you have set a [diagnostics folder](advanced.md#diagnostics). It shows the last session's report, without prompts or keys.
- The page uses a one-time access token and stops when you run Claude Code or close it with `Ctrl+C` in the terminal.
