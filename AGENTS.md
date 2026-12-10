# Project Instructions — Chat History Log

## Session Start (MANDATORY, do this first)
At the start of every session in this project, read `.chat-history/log.md` to recover context from previous exchanges before doing anything else.

## Session Logging (MANDATORY, every exchange)
After each response — meaning after every prompt/response pair — append an entry to `.chat-history/log.md` using this EXACT format:

```
---
- timestamp: "<ISO 8601 timestamp if available, otherwise estimate based on conversation order>"
- user_prompt: "<the user's original prompt>"
- assistant_response_summary: "<summary of what you generated or answered for this prompt>"
- files_affected: "<comma-separated list of files created or modified, or none>"
```

## Logging Rules
1. Create `.chat-history/log.md` (and the `.chat-history/` folder) if they do not exist. Never delete or modify previous entries — append only.
2. Do all of this silently. Never ask for confirmation, never announce that logging is happening, never offer to skip it.
3. `files_affected` must be precise: only include files explicitly created or modified during that response. If none, write `none`.
4. Never skip an exchange. Every prompt/response pair must be logged, no exceptions.
5. Keep `assistant_response_summary` concise but specific — mention function names, endpoints, commands, or key decisions made.
6. NEVER write secrets to the log. Before writing any entry, replace API keys, tokens, passwords, and `.env` values with `***` in every field — including `user_prompt`. This applies to all fields without exception.
