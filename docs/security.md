# Privacy and security

- **Keys stay on your computer.** They are stored in a local `.env` file in plain text; protect it and never commit or share it. They are kept separate from Claude Code's own login.
- **Local only.** The setup page listens on `127.0.0.1` with a one-time access token. The gateway (or the direct-mode retry relay) also listens on `127.0.0.1` and stops when Claude Code exits.
- **Update check.** Starting the launcher in a terminal asks `github.com` for the newest release number. Nothing about you, your providers or your projects is sent. [Turn it off](install.md#updates).
- **No conversation storage.** Nothing adds credentials to requests or stores conversation content. `retry.log` keeps only request paths and provider error messages; diagnostics omit prompts and keys.
- **Gateway mode** keeps the provider key inside the launcher; Claude Code gets only a temporary local token. **Direct mode** passes the provider key to Claude Code.
- **Verified installs.** The installer verifies the SHA-256 of the pinned Protoverta release before installing it.
- **Claude Code is not modified.** ClaudApter passes its settings for one session only and does not edit Claude Code's own settings or saved sessions.

`doctor --allow-live` sends small real requests and may cost money.

Found a vulnerability? See [SECURITY.md](https://github.com/HaianCao/ClaudApter/blob/main/SECURITY.md).
