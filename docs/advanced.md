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
