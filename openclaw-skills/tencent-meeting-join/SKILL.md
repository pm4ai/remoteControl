---
name: tencent-meeting-join
description: Use when the user asks to join a Tencent Meeting and provides a meeting ID.
---

# Tencent Meeting Join

Use this skill only when the user asks to join a Tencent Meeting on this Mac and provides a meeting ID. If the meeting ID is missing, ask the user for it instead of executing.

Normalize the meeting ID to digits, then run:

```bash
cd "$MOBILE_DESKTOP_AGENT_HOME" && .venv/bin/python -m app.skill_cli tencent-meeting-join --args-json '{"meeting_id":"<meeting id>"}'
```

The command prints one JSON object with `selected_skill`, `events`, `result`, and `error`.

- Treat `error: null` as successful execution.
- Treat a non-null `error` as failure. You may retry only for a likely transient focus/window issue.
- Do not claim the meeting was joined unless this command returned `error: null`.
- Your final response must be the command's JSON object only, with no Markdown fence or commentary.
