---
name: qqlive-play-movie
description: Use when the user asks to search for a movie or video in Tencent Video/QQLIVE and play it fullscreen on this Mac.
---

# QQLIVE Play Movie

Use this skill only when the user asks to search for and play a named movie or video in Tencent Video/QQLIVE on this Mac. Do not use it for general movie recommendations, summaries, web searches, or other video applications.

Extract the requested title as `movie_query`. If the title is missing, ask the user for it instead of executing.

Run this exact command with the extracted title JSON-escaped:

```bash
cd "$MOBILE_DESKTOP_AGENT_HOME" && .venv/bin/python -m app.skill_cli qqlive-play-movie --args-json '{"movie_query":"<movie title>"}'
```

The command prints one JSON object with `selected_skill`, `events`, `result`, and `error`.

- Treat `error: null` as successful execution.
- Treat a non-null `error` as failure. You may retry only when another attempt is likely to fix a transient focus/window issue.
- Do not claim playback succeeded unless this command returned `error: null`.
- Your final response must be the command's JSON object only, with no Markdown fence or commentary.
