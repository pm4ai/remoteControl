import asyncio
from pathlib import Path

import pytest

from app.executors.video import VideoExecutor
from app.models import Intent, IntentType


@pytest.mark.asyncio
async def test_video_executor_uses_verified_qqlive_search_and_play_coordinates(monkeypatch, tmp_path):
    calls = []
    app_path = tmp_path / "QQLIVE.app"
    app_path.mkdir()

    monkeypatch.setattr("app.executors.video.find_qqlive", lambda: app_path)

    def record(name):
        def inner(*args):
            calls.append((name, args))
            return True

        return inner

    monkeypatch.setattr("app.executors.video.launch_and_wait", record("launch_and_wait"))
    monkeypatch.setattr("app.executors.video.click_window_ratio", record("click_window_ratio"))
    monkeypatch.setattr("app.executors.video.hotkey", record("hotkey"))
    monkeypatch.setattr("app.executors.video.paste_text", record("paste_text"))
    monkeypatch.setattr("app.executors.video.press_sequence", record("press_sequence"))
    monkeypatch.setattr("app.executors.video.capture_screen", record("capture_screen"))
    async def fake_sleep(*_args, **_kwargs):
        return None

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    events = []

    async def emit(stage, message):
        events.append((stage, message))

    result = await VideoExecutor().run(
        Intent(type=IntentType.VIDEO_SEARCH_PLAY, movie_query="哪吒"),
        emit,
    )

    assert ("click_window_ratio", ("QQLive", 0.46, 0.04)) in calls
    assert ("launch_and_wait", (app_path, 4.0, "QQLive")) in calls
    assert ("hotkey", ("command", "a")) in calls
    assert ("press_sequence", ("delete",)) not in calls
    assert ("press_sequence", ("backspace",)) not in calls
    assert ("paste_text", ("哪吒",)) in calls
    assert ("click_window_ratio", ("QQLive", 0.34, 0.42)) in calls
    assert ("click_window_ratio", ("QQLive", 0.18, 0.34)) in calls
    assert ("press_sequence", ("f",)) in calls
    assert ("capture_screen", ()) in calls
    assert result["message"] == "已在 QQLIVE 中搜索并开始播放：哪吒"
    assert [stage for stage, _ in events] == ["launching", "searching", "playing", "verifying"]
