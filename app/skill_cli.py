from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any, Optional

from app.executors.meeting import MeetingExecutor
from app.executors.video import VideoExecutor
from app.models import Intent, IntentType


async def execute_skill(
    skill_name: str,
    arguments: dict[str, Any],
    *,
    video_executor: Optional[VideoExecutor] = None,
    meeting_executor: Optional[MeetingExecutor] = None,
) -> dict[str, Any]:
    events: list[dict[str, Any]] = []

    async def emit(stage: str, message: str) -> None:
        events.append({"stage": stage, "message": message, "data": {}})

    try:
        intent, executor = _build_execution(
            skill_name,
            arguments,
            video_executor or VideoExecutor(),
            meeting_executor or MeetingExecutor(),
        )
        result = await executor.run(intent, emit)
        return {
            "selected_skill": skill_name,
            "events": events,
            "result": dict(result or {}),
            "error": None,
        }
    except Exception as exc:
        return {
            "selected_skill": skill_name,
            "events": events,
            "result": {},
            "error": str(exc),
        }


def _build_execution(
    skill_name: str,
    arguments: dict[str, Any],
    video_executor: VideoExecutor,
    meeting_executor: MeetingExecutor,
) -> tuple[Intent, Any]:
    if skill_name == "qqlive-play-movie":
        movie_query = str(arguments.get("movie_query") or "").strip()
        if not movie_query:
            raise ValueError("movie_query is required")
        return (
            Intent(
                type=IntentType.VIDEO_SEARCH_PLAY,
                raw_text=f"播放{movie_query}",
                movie_query=movie_query,
            ),
            video_executor,
        )
    if skill_name == "tencent-meeting-create":
        return (
            Intent(type=IntentType.MEETING_CREATE, raw_text="创建一个腾讯会议"),
            meeting_executor,
        )
    if skill_name == "tencent-meeting-join":
        meeting_id = str(arguments.get("meeting_id") or "").strip()
        if not meeting_id:
            raise ValueError("meeting_id is required")
        return (
            Intent(
                type=IntentType.MEETING_JOIN,
                raw_text=f"加入腾讯会议 {meeting_id}",
                meeting_id=meeting_id,
            ),
            meeting_executor,
        )
    raise ValueError(f"Unsupported skill: {skill_name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("skill_name")
    parser.add_argument("--args-json", default="{}")
    options = parser.parse_args()

    try:
        arguments = json.loads(options.args_json)
        if not isinstance(arguments, dict):
            raise ValueError("--args-json must decode to an object")
    except (json.JSONDecodeError, ValueError) as exc:
        print(
            json.dumps(
                {
                    "selected_skill": options.skill_name,
                    "events": [],
                    "result": {},
                    "error": str(exc),
                },
                ensure_ascii=False,
            )
        )
        return 2

    payload = asyncio.run(execute_skill(options.skill_name, arguments))
    print(json.dumps(payload, ensure_ascii=False))
    return 1 if payload["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
