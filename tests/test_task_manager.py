import asyncio

import pytest

from app.models import Intent, IntentType, TaskStatus
from app.task_manager import TaskManager


class SuccessfulExecutor:
    async def run(self, intent, emit):
        await emit("launching", "Opening app")
        return {"message": f"handled {intent.type.value}"}


class FailingExecutor:
    async def run(self, intent, emit):
        await emit("launching", "Opening app")
        raise RuntimeError("app missing")


@pytest.mark.asyncio
async def test_task_manager_marks_success():
    manager = TaskManager(
        executors={IntentType.MEETING_CREATE: SuccessfulExecutor()},
        auto_start=False,
    )

    task = manager.create_task(Intent(type=IntentType.MEETING_CREATE))
    await manager.run_task(task.id)

    saved = manager.get_task(task.id)
    assert saved.status == TaskStatus.SUCCEEDED
    assert saved.result == {"message": "handled meeting_create"}
    assert [event.stage for event in saved.events] == ["accepted", "launching", "succeeded"]


@pytest.mark.asyncio
async def test_task_manager_marks_failure():
    manager = TaskManager(
        executors={IntentType.MEETING_CREATE: FailingExecutor()},
        auto_start=False,
    )

    task = manager.create_task(Intent(type=IntentType.MEETING_CREATE))
    await manager.run_task(task.id)

    saved = manager.get_task(task.id)
    assert saved.status == TaskStatus.FAILED
    assert saved.error == "app missing"
    assert [event.stage for event in saved.events] == ["accepted", "launching", "failed"]


@pytest.mark.asyncio
async def test_task_manager_broadcasts_events():
    manager = TaskManager(
        executors={IntentType.MEETING_CREATE: SuccessfulExecutor()},
        auto_start=False,
    )

    task = manager.create_task(Intent(type=IntentType.MEETING_CREATE))
    queue = manager.subscribe(task.id)
    await manager.run_task(task.id)

    events = []
    while not queue.empty():
        events.append((await queue.get()).stage)

    assert events == ["accepted", "launching", "succeeded"]
    manager.unsubscribe(task.id, queue)
