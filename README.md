<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/ClaudApter_black.png">
    <img src="assets/ClaudApter_white.png" width="224" alt="ClaudApter logo">
  </picture>
  <p><strong>Use Claude Code with the model provider you choose.</strong></p>
  <p>Paste a base URL and an API key, pick a model, and run. ClaudApter never modifies the official Claude Code CLI.</p>
  <p>
    <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-ad572a?style=flat-square"></a>
    <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776ab?style=flat-square&logo=python&logoColor=white">
    <img alt="Windows, Linux and macOS" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-0078d4?style=flat-square">
    <a href="https://github.com/HaianCao/ClaudApter/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/HaianCao/ClaudApter/ci.yml?branch=main&style=flat-square&label=tests"></a>
    <a href="https://haiancao.github.io/ClaudApter/"><img alt="Documentation" src="https://img.shields.io/badge/docs-online-ad572a?style=flat-square"></a>
  </p>
  <p><a href="https://haiancao.github.io/ClaudApter/"><strong>Documentation</strong></a> &middot; <a href="https://haiancao.github.io/ClaudApter/quickstart.html">Quick start</a> &middot; <a href="https://haiancao.github.io/ClaudApter/setup-page.html">Setup page</a> &middot; <a href="https://haiancao.github.io/ClaudApter/troubleshooting.html">Troubleshooting</a></p>
</div>

---

Claude Code speaks the Anthropic Messages API. ClaudApter connects it to any provider that offers Anthropic Messages, Chat Completions or Responses; other APIs are translated on your computer by the local [Protoverta](https://github.com/HaianCao/Protoverta) gateway. Keys stay on your computer. A model in a provider's list is not guaranteed to work with Claude Code; [Anthropic does not support routing Claude Code to non-Claude models through third-party gateways](https://code.claude.com/docs/en/llm-gateway).

## Install

**Windows** (PowerShell):

```powershell
& ([scriptblock]::Create((irm "https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/install.ps1")))
```

**Linux / macOS**:

```bash
curl -fsSL https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/install.sh | bash
```

Requires Python 3.11+ (Windows can install it for you). The official Claude Code CLI is installed if missing. No administrator rights or `sudo`.

## Update

`claude-ca` tells you at start when a new version is out and asks whether to update. You can also run the **same install command again**. Your providers and API keys are kept, and the new version is checked before it replaces the current one, so a failed update leaves `claude-ca` working.

## Uninstall

**Windows** (PowerShell):

```powershell
& ([scriptblock]::Create((irm "https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/uninstall.ps1")))
```

**Linux / macOS**:

```bash
curl -fsSL https://raw.githubusercontent.com/HaianCao/ClaudApter/main/scripts/uninstall.sh | bash
```

This removes ClaudApter and its `PATH` entries, not the official Claude Code CLI. Your settings and keys are kept unless you choose to delete them (Windows asks; on Linux/macOS add `-s -- --delete-data` after `bash`). Options: [Installation](https://haiancao.github.io/ClaudApter/install.html).

## Use

1. Open a **new** terminal and run `claude-ca`. The setup page opens in your browser.
2. Paste your provider's base URL and API key, and select **Save provider**. Base URLs of OpenAI, Anthropic, Google Gemini, DeepSeek, OpenRouter, NVIDIA NIM, Groq and others: [Providers](https://haiancao.github.io/ClaudApter/providers.html).
3. Pick a model and select **Run Claude Code**.

<p align="center"><img src="docs/images/setup-page.png" width="640" alt="ClaudApter setup page"></p>

Next time, `claude-ca` starts with your saved provider and model:

```bash
claude-ca                                # launch with saved defaults
claude-ca setup                          # change provider or model
claude-ca run -p PROVIDER -m MODEL_ID    # another provider/model for one run
claude-ca print -p PROVIDER -m MODEL_ID -- "Explain this repository"
claude-ca providers
claude-ca models -p PROVIDER
```

## Documentation

| | |
|---|---|
| [Setup page](https://haiancao.github.io/ClaudApter/setup-page.html) | Every field, model and effort |
| [Providers](https://haiancao.github.io/ClaudApter/providers.html) | Base URLs of well-known providers, choosing a model |
| [Optional settings](https://haiancao.github.io/ClaudApter/settings.html) | Everything under **More settings** |
| [Commands](https://haiancao.github.io/ClaudApter/commands.html) | All `claude-ca` commands and `doctor` checks |
| [How it connects](https://haiancao.github.io/ClaudApter/connections.html) | What setup does for you, what is adapted automatically |
| [Automatic retry](https://haiancao.github.io/ClaudApter/retries.html) | What is retried and how to change it |
| [Configuration file](https://haiancao.github.io/ClaudApter/config-file.html) | `config.toml`, API keys, environment variables |
| [Troubleshooting](https://haiancao.github.io/ClaudApter/troubleshooting.html) | Common errors and fixes |
| [Privacy and security](https://haiancao.github.io/ClaudApter/security.html) | Where keys live and what runs locally |

## For contributors

```bash
python -m pip install -e ".[test]"
python -m pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [Advanced](https://haiancao.github.io/ClaudApter/advanced.html#for-contributors).

## License

ClaudApter is licensed under the [MIT License](LICENSE).
