# ClaudApter

::::{container} la-hero

```{image} _static/logo-light.png
:alt: ClaudApter logo
:class: only-light
```

```{image} _static/logo-dark.png
:alt: ClaudApter logo
:class: only-dark
```

```{container} la-tagline
Use **Claude Code** with the model provider you choose. Paste a base URL and an API key, pick a model, and run.
ClaudApter never modifies the official Claude Code CLI.
```

:::{container} la-actions

```{button-ref} quickstart
:color: primary
:ref-type: doc

Get started in 2 minutes
```

```{button-ref} setup-page
:color: secondary
:outline:
:ref-type: doc

Setup page guide
```

```{button-link} https://github.com/HaianCao/ClaudApter
:color: secondary
:outline:

GitHub
```

:::
::::

## Install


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

Then open a **new** terminal and run `claude-ca`. The setup page opens in your browser. Full details: [Installation](install.md).

## What you get

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} {octicon}`browser` Simple setup page
:class-card: la-card
:link: setup-page
:link-type: doc

Four fields: tested provider, base URL, API key, API type. Everything else is automatic.
:::

:::{grid-item-card} {octicon}`arrow-switch` Any compatible API
:class-card: la-card
:link: connections
:link-type: doc

Claude Code speaks Anthropic Messages. Providers that speak Chat Completions or Responses are translated on your computer.
:::

:::{grid-item-card} {octicon}`sync` Automatic retries
:class-card: la-card
:link: retries
:link-type: doc

Rate limits and temporary failures are retried for you, without resending output you already saw.
:::

:::{grid-item-card} {octicon}`terminal` One command
:class-card: la-card
:link: commands
:link-type: doc

`claude-ca` launches with your saved provider and model from any folder.
:::

:::{grid-item-card} {octicon}`lock` Keys stay local
:class-card: la-card
:link: security
:link-type: doc

Keys are stored on your computer; the setup page and gateway listen on `127.0.0.1` only.
:::

:::{grid-item-card} {octicon}`tools` Fine control when needed
:class-card: la-card
:link: settings
:link-type: doc

Optional settings for limits, reasoning, agent models, retries and capability checks.
:::
::::

```{toctree}
:hidden:
:caption: Start here

quickstart
install
setup-page
```

```{toctree}
:hidden:
:caption: Use

commands
connections
retries
troubleshooting
```

```{toctree}
:hidden:
:caption: Reference

settings
config-file
advanced
security
windows-installation
harness-compatibility
```
