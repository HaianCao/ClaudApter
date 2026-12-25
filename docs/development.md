# Development

For people who work on ClaudApter itself. [CONTRIBUTING.md](https://github.com/HaianCao/ClaudApter/blob/main/CONTRIBUTING.md) has the setup, the checks and the rules for pull requests.

## Trying the installer safely

- `-NoPathChanges` / `--no-path-changes` leaves your `PATH` alone. Also point `APPDATA` and `LOCALAPPDATA` (or `HOME`) to a temporary folder.
- `-ProtovertaWheel PATH` / `--protoverta-wheel PATH` installs a Protoverta build that is not released yet.

## How the Windows installer works

Everything is in `%LOCALAPPDATA%\Programs\claudapter`:

```text
bin/claude-ca.exe      starts the current version; PATH points here
bin/launcher.json       format and checksum of the starter
current.txt             ID of the current version
environments/<ID>/      one Python environment per installed version
install.lock            prevents two installers at the same time
```

1. The installer creates a new environment and installs ClaudApter and Protoverta into it. Existing environments are never changed.
2. It checks the result with `pip check` and by starting the program.
3. Only then does it replace `current.txt`, in one step.

If anything fails before the last step, the old version stays in use. Sessions that are running keep the version they started with, so old environments are kept until you uninstall.

To go back to an earlier version by hand, load `scripts/install-environment.ps1`, take the lock with `Open-AdapterInstallLock ROOT` and call `Set-AdapterCurrentEnvironment ROOT ID`. Settings are not changed.

## Versions of Claude Code

At start, ClaudApter runs `claude --version` to choose settings that this version understands.

| Version | Behaviour |
|---|---|
| 2.1.308, 2.1.318 and 2.1.319 | Tested |
| Newer | Same settings, with a note in the terminal |
| Older than 2.1.308, or unknown | Starts with basic settings and a note. A model set for subagents is refused |

For a provider that speaks another API, ClaudApter turns off what cannot be translated: experimental beta features, structured outputs, prompt caching and tool search.

The list of tested versions is in `src/claudapter/harness.py`.
