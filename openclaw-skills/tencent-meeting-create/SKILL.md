---
name: tencent-meeting-create
description: Use when the user asks to create, start, or launch a Tencent Meeting on this Mac.
---

# Tencent Meeting Create

Use this skill only when the user asks to immediately create, start, launch, or open a quick Tencent Meeting on this Mac. Do not use it for scheduling a future meeting through the Tencent Meeting API.

Run:

```bash
cd "$MOBILE_DESKTOP_AGENT_HOME" && .venv/bin/python -m app.skill_cli tencent-meeting-create --args-json '{}'
```

The command prints one JSON object with `selected_skill`, `events`, `result`, and `error`.

- Treat `error: null` as successful execution.
- Treat a non-null `error` as failure. You may retry only for a likely transient focus/window issue.
- Do not claim a meeting was created unless this command returned `error: null`.
- Your final response must be the command's JSON object only, with no Markdown fence or commentary.
