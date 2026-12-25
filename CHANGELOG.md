# Changelog

All notable changes to ClaudApter are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Update offer.** Starting `claude-ca` in a terminal checks GitHub for a new release and lets you update now, later, or skip that version. `CLAUDE_CA_NO_UPDATE_CHECK=1` turns it off.
- **Automatic API type.** Setup finds which API a provider offers, completes the address and picks the connection. Nothing is generated.
- **Automatic adaptation.** When a provider refuses optional parts of a request, the request is sent again without them, and only what the provider really refuses stays out. This works for any provider and model, in gateway and Direct mode.
- After a session, the terminal says what the provider does not support, why requests failed and what to do.
- Documentation site (GitHub Pages) with quick start, installation, setup page guide, optional settings, commands, connections, retries, configuration file, troubleshooting and security. The README is now a short overview that links to it.

### Changed
- **New setup page.** It asks for a base URL and an API key; **More settings** holds five optional fields instead of about thirty. The page looks the same in both launchers and works on narrow screens.
- Technical options (gateway limits, reasoning compatibility, shared quota, capability checks and others) are set only in `config.toml` now. Existing values keep working and are kept when a provider is edited.
- **Run Claude Code** now remembers the chosen provider, model and effort. It used to apply to one session unless **Save as default** was selected.

### Fixed
- **Shorter waits.** When a busy provider says how soon to try again, the retry follows that instead of waiting a minute.
- In gateway mode, a model that calls a tool by a wrong name is told the real names instead of repeating the call.
- When the conversation and the output limit together no longer fitted the model's context window, every request failed. The limit is now lowered to the room that is left, or Claude Code compacts the conversation, in Direct mode too.
- An unknown error that never changes is shown after two retries instead of ten.
- An interrupted parallel tool call, or a damaged or unsupported picture or PDF, no longer blocks a conversation on translated providers.
- Answers survive empty or very large stream events, an emoji split in two, and a byte order mark at the start.
- Model lists are read when the provider leaves out the usual wrapper or cannot name the next page.
- A key with a typographic quotation mark or an accented letter is refused with an explanation. It was reported as a network problem.
- An update whose download was cut off no longer stops `claude-ca`.
- `config.toml` and `.env` files that are links stay links when setup saves them, and a file another program holds for a moment is still saved.
- Saving a key in setup keeps comments and other lines of your `.env` file, and `export NAME=value` lines are read. One unreadable line no longer hides the other keys.
- Your own `--settings` after `claude-ca run --` are joined with those of ClaudApter. They used to replace them, so web search and unsupported effort levels came back.
- On Windows, a project folder containing its own `claude.exe`, `node.exe` or `powershell.exe` could have that file run when `claude-ca` was started there. The current folder is no longer searched.
- Uninstalling on Linux or macOS replaced a linked shell profile with a copy, and removed the rest of the profile if the end marker of the added lines was missing.
- In Direct mode, an answer cut off halfway is asked for again, and a cancelled request no longer prints a Python error over the screen.
- `.env` and `config.toml` files saved by Windows editors with a byte order mark are read; other encodings get a clear message.
- A model the provider has removed is reported at once, with the provider's reason. The session used to hang for ten minutes.
- Setup prints its address, for terminals that cannot open a browser.
- When a provider took a request and never answered, Claude Code hung and the turn failed. The request is now sent once more, after two minutes in gateway mode and four in Direct mode.
- More providers' messages about a used-up free allowance are recognized, and a wait of an hour or more is no longer passed on.
- Many models mixed up the results of tools that ran at the same time, for example the contents of two files, without any error. The results are now sent in the order of the calls, in gateway and Direct mode.
- Z.AI and other Anthropic-compatible providers refused the whole conversation after Claude Code's tool search was used once. Tool search is now off by default for them.
- When a provider's free allowance for the day is used up, the message appears at once instead of after many silent retries.
- Conversations with several pictures or a large PDF no longer stop at 8 MB in gateway mode; the limit is now 32 MB.
- A broken tool call, a repeated call ID or content from another provider no longer blocks a conversation on translated providers, and small provider deviations no longer end an answer.
- On translated providers, work no longer stops halfway when a model writes a tool call as text, sends an empty answer or forgets a tool's name. The call is carried out, the question is asked again, or the model is told what was wrong. `<think>` sections no longer appear in the answer.
- Setup and the model list work with providers whose website firewall blocks Python's default name (Cloudflare error 1010); this was reported as a rejected key. A provider that is down, paused, or does not offer the chosen API is now named as such, with its own message.
- A conversation that outgrew the model's context window stayed stuck, because the provider's error was worded in a way Claude Code does not recognize. Claude Code now compacts it and continues, in Direct mode too.
- On translated providers Claude Code offered its web search tool although every call failed. The tool is now hidden there; it still works on Anthropic Messages providers that support it.
- In Direct mode with automatic retry, a redirect from the provider could send the API key to another host. Redirects are now refused.
- In Direct mode, a system proxy (`HTTP_PROXY`/`HTTPS_PROXY`) no longer captures Claude Code's local connection to the retry relay.
- `claude-ca run -p NAME` uses that provider's own model instead of the default provider's model. **Save as default** now also remembers the model for the provider.
- Model list errors in gateway mode name the cause (rejected key, wrong address, provider error) instead of "failed validation or exceeded its resource budget".
- Adding a second provider on the same address no longer silently replaces the first one.
- Setup showed the effort choice as "not applied" on some translated providers although it is sent.
- Compatibility notes print as one short line, once, and a future major Claude Code release no longer blocks launching.
- The model list of an Anthropic Messages provider whose base URL lacks `/v1` now loads in gateway mode.

## [0.3.1] - 2026-11-11

Still uses Protoverta 0.4.0.

### Added
- Linux and macOS support: `scripts/install.sh` / `scripts/uninstall.sh` install
  claude-ca for the current user (no sudo) with the same pinned, hash-verified
  Protoverta wheel as Windows, and keep the previous environment on update.
  Settings follow `$XDG_CONFIG_HOME` / `$XDG_CACHE_HOME`. CI runs the tests and
  the install lifecycle on Ubuntu and macOS.

### Fixed
- A provider that accepts only the official Claude Code (AgentRouter) is now saved with
  the Anthropic Messages API and Direct mode whatever API was chosen; before, choosing another
  API left it on the local gateway and every request failed with
  `401 unauthorized client detected`.
- Setup no longer mistakes a provider's website for its API (an address
  missing `/v1`): it says so instead of reporting the key as accepted.

## [0.3.0] - 2026-11-11

Requires Protoverta 0.4.0; the installer pins and verifies its wheel.

### Changed
- Gateway model discovery skips catalog entries the provider reports with
  invalid data instead of failing, and says how many it skipped. Malformed
  token limits are dropped rather than retried without limits.
- Error messages and setup hints no longer mention a "preview" core.
- README: setup page screenshot and a connection diagram.
- Base URL rules and the loopback proxy bypass live in one module shared
  verbatim with the other launcher (checked for drift in CI). Invalid base
  URLs now get a message naming the exact problem.
- Type-checked with mypy in CI; the deadline transport keeps its own TLS
  context instead of reading a private `urllib` attribute.

### Removed
- Fallbacks for Protoverta builds older than the pinned version.

## [0.2.0] - 2026-11-10

Merges the gateway preview into `main`.

### Added
- Setup needs only the base URL, the API key and the API the provider speaks.
  The name and ID come from the address, authentication is detected (Bearer,
  or `x-api-key` when the provider needs it) and the key is checked without
  generating anything. Rejected keys, missing endpoints, providers without a
  model list and providers that accept only official CLIs are explained.
- Running `claude-ca` with no provider opens setup.
- Automatic retry by error class (rate limit, overloaded, server, network,
  stream interrupted, backend mismatch, unknown), configurable in `[retry]`:
  Protoverta retries in gateway mode, a local relay in direct mode.
  Deterministic errors (rejected key, no credit, unknown model, context too
  long, content policy, invalid request) are shown at once. Decisions are
  logged to a bounded `retry.log`.
- AgentRouter preset (direct, official-client only).
- Troubleshooting and "How ClaudApter connects" sections in the README.

### Changed
- The local Protoverta gateway (0.3.0) is installed with every install and
  is the default for new providers; providers saved by 0.1 keep their mode.
  The installer verifies the gateway wheel's SHA-256 before installing it.
  `-WithGateway` is still accepted and changes nothing.
- Provider errors on model refresh are shown as one actionable sentence.
- The CLI version probe waits up to 15 s (a cold first start of the native CLI
  could exceed 3 s and silently disable version-gated features).

- With the inherit agent policy, global `ANTHROPIC_DEFAULT_*_MODEL`,
  `ANTHROPIC_SMALL_FAST_MODEL` and `CLAUDE_CODE_SUBAGENT_MODEL` values are kept and
  a notice explains that background tasks and subagents use them.

### Fixed
- Chat Completions and Responses providers failed with "only low, medium, and
  high effort are portable": with the effort left at *Model default*, Claude
  Code 2.1.319 sends `xhigh`. Translated sessions now set Claude Code's
  `maxEffortLevel` to `high`, which Claude Code applies to every effort source.

### Security
- The setup page cannot be framed (`frame-ancestors 'none'`, `X-Frame-Options: DENY`).

## Gateway preview (0.2.0a1, 0.2.0a2)

### Added
- Setup page presets for tested providers (OpenRouter, NVIDIA NIM and TokenHarbor): the address,
  protocol and connection mode are filled in, so a new user only pastes an API
  key. The provider ID is derived from the display name.
- Model limits are taken automatically from the selected model's maximums when
  the provider reports them in its model list (context window and maximum output tokens (output capped at half the window)); values set on the
  provider still win. The setup page shows the limits a session will use.
- Optional local Protoverta gateway: Chat Completions and Responses providers, pinned to Protoverta 0.3.0a11.
- Automatic reasoning policy that works with providers whose reasoning cannot
  be turned off (reasoning a route cannot carry is dropped, never invented).
- Model limits in setup (context window and maximum output tokens).
- Session-scoped auxiliary and child-model policies, verified subagent subset,
  route checks (`claude-ca doctor`), session diagnostics and capability registries.
- README badges, Protoverta links, package metadata, contributor guide and
  issue templates.

### Changed
- Runs newer Claude Code releases with verified settings and a warning instead of
  failing; verified on Claude Code 2.1.308, 2.1.318 and 2.1.319.
- Ctrl+C in non-interactive runs is left to Claude Code, so it can shut down
  cleanly.
- CI tests Python 3.11, 3.13 and 3.14; GitHub Actions use Node 24 releases.

### Fixed
- The setup page script is syntax-checked in tests (a syntax error disables the
  whole page).
- Saved configurations containing a DEL character (U+007F) could no longer be
  loaded.
- Provider model catalogs nested deeper than 64 levels are rejected on every
  Python version (Python 3.14 no longer raised RecursionError for them).
- Setup and discovery boundaries: invalid API prefixes, stale cache writes,
  deeply nested setup requests, credential collisions and proxy handling for
  the local gateway.
- `CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK=1` is set for sessions, so a flagged request
  is not switched to a built-in Claude model the provider does not serve.

## Stable launcher (`main`)

### 0.1.1 - 2026-11-09
- Failed provider requests are retried through a local relay (up to 10 times,
  60 s apart, configurable in `[retry]`).

See the [commit history of `main`](https://github.com/HaianCao/ClaudApter/commits/main).
