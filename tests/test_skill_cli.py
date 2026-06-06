import json

import pytest

from app.models import IntentType
from app.skill_cli import execute_skill


class RecordingExecutor:
    def __init__(self, result):
        self.result = result
        self.intents = []

    async def run(self, intent, emit):
        self.intents.append(intent)
        await emit("executing", "正在执行")
        return self.result


@pytest.mark.asyncio
async def test_execute_qqlive_skill_builds_explicit_video_intent():
    executor = RecordingExecutor({"message": "已开始播放"})

    payload = await execute_skill(
        "qqlive-play-movie",
        {"movie_query": "阿甘正传"},
        video_executor=executor,
    )

    assert payload["selected_skill"] == "qqlive-play-movie"
    assert payload["error"] is None
    assert payload["result"]["message"] == "已开始播放"
    assert executor.intents[0].type == IntentType.VIDEO_SEARCH_PLAY
    assert executor.intents[0].movie_query == "阿甘正传"


@pytest.mark.asyncio
async def test_execute_meeting_create_skill_builds_create_intent():
    executor = RecordingExecutor({"message": "已创建会议"})

    payload = await execute_skill(
        "tencent-meeting-create",
        {},
        meeting_executor=executor,
    )

    assert payload["selected_skill"] == "tencent-meeting-create"
    assert executor.intents[0].type == IntentType.MEETING_CREATE


@pytest.mark.asyncio
async def test_execute_meeting_join_skill_requires_meeting_id():
    payload = await execute_skill("tencent-meeting-join", {})

    assert payload["selected_skill"] == "tencent-meeting-join"
    assert payload["result"] == {}
    assert "meeting_id" in payload["error"]
