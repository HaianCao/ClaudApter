# How ClaudApter connects

You do not choose a connection. Enter the base URL and the API key, and setup does the rest:

- it finds out which API the provider has: Anthropic Messages, Chat Completions or Responses;
- if that is not the API Claude Code speaks, everything is translated on your computer;
- it finds out how the provider wants to receive the key.

Your API key stays on your computer and is sent only to your provider.

## Automatic adaptation

Providers support different parts of the same API. When one refuses a request, ClaudApter sends it again without the optional parts and remembers what this model does not accept. After the session, one line in the terminal says what was left out.

## What cannot be fixed automatically

- **Web search** built into Claude Code runs on the servers of its maker. Other providers usually do not have it, so it is left out; the rest of the session works. Some platforms, such as OpenRouter, run the search themselves and may charge for each one, [even with a free model](providers.md#choosing-a-model).
- A refused key, a used-up allowance or an overloaded model. The error message says what to do.
- A model that is too weak for Claude Code. Try another one from the list.

How it works in detail: [Connection details](advanced.md#connection-details).
