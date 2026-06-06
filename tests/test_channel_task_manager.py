import pytest

from app.channel_task_manager import ChannelTaskManager
from app.history import CommandHistory
from app.openclaw_runner import OpenClawEvent, OpenClawResult


class FakeRunner:
    async def run(self, command):
        return OpenClawResult(
            selected_skill="qqlive-play-movie",
            events=[OpenClawEvent(stage="playing", message=f"执行：{command}", data={})],
            result={"message": "完成"},
        )


class EmptyRunner:
    async def run(self, command):
        return OpenClawResult(selected_skill=None, events=[], result={})


@pytest.mark.asyncio
async def test_channel_task_manager_streams_and_persists_events(tmp_path):
    manager = ChannelTaskManager(CommandHistory(tmp_path / "commands.db"), FakeRunner(), auto_start=False)

    task = manager.create_task("搜索阿甘正传")
    queue = manager.subscribe(task["id"])
    await manager.run_task(task["id"])

    final = manager.get_task(task["id"])
    assert final["status"] == "succeeded"
    assert final["selected_skill"] == "qqlive-play-movie"
    assert final["result"]["message"] == "完成"
    assert [event["stage"] for event in final["events"]] == ["accepted", "playing", "succeeded"]

    streamed = [await queue.get(), await queue.get(), await queue.get()]
    assert streamed[-1]["stage"] == "succeeded"


@pytest.mark.asyncio
async def test_channel_task_manager_does_not_succeed_without_execution_evidence(tmp_path):
    manager = ChannelTaskManager(CommandHistory(tmp_path / "commands.db"), EmptyRunner(), auto_start=False)

    task = manager.create_task("创建一个腾讯会议")
    await manager.run_task(task["id"])

    final = manager.get_task(task["id"])
    assert final["status"] == "failed"
    assert "没有返回可验证的执行结果" in final["error"]
