# Quick start

Three steps, about two minutes. You need an API key from a provider (for example [OpenRouter](https://openrouter.ai/keys)).

## 1. Install


::::{tab-set}
:sync-group: os

:::{tab-item} Windows
:sync: windows

In **PowerShell**:

```powershell
& ([scriptblock]::Create((irm "https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/install.ps1")))
```

:::

:::{tab-item} Linux / macOS
:sync: unix

In a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/install.sh | bash
```

:::
::::

The installer adds the `claude-ca` command, the local Protoverta gateway and, if missing, the official Claude Code CLI. No administrator rights or `sudo` are needed.

## 2. Connect a provider

Open a **new** terminal (so the updated `PATH` is used) and run:

```bash
claude-ca
```

Your browser opens the setup page. In **1 · Provider**:

1. Select **＋ Add**.
2. Paste your provider's **Base URL** and **API key**. The addresses of the tested providers are listed under [Tested providers](setup-page.md#tested-providers).
3. Choose the **Upstream protocol**: the API your provider offers.
4. Select **Save provider**. The key is checked for free; nothing is generated.

```{image} images/setup-page.png
:alt: The ClaudApter setup page with the Add provider form open
:class: la-shot
```

## 3. Pick a model and run

In **2 · Model**, start typing to search the provider's models (or type the exact model ID), choose the Effort, then select **Run Claude Code**. The page closes and Claude Code starts in the terminal.

Next time just run `claude-ca` in any project folder: it starts with your saved provider and model. Run `claude-ca setup` to change them.

:::{tip}
Select **Save as default** to keep the model and effort for future launches. **Run Claude Code** alone uses them for this session only.
:::
