from __future__ import annotations

import asyncio
from typing import Dict, Optional

from app.history import CommandHistory
from app.openclaw_runner import OpenClawRunner


class ChannelTaskManager:
    def __init__(self, history: CommandHistory, runner: OpenClawRunner, auto_start: bool = True):
        self.history = history
        self.runner = runner
        self.auto_start = auto_start
        self._subscribers: Dict[str, set[asyncio.Queue]] = {}
        self._lock = asyncio.Lock()

    def create_task(self, raw_command: str) -> dict:
        command = self.history.create_command(raw_command)
        self._record(command.id, "accepted", "任务已接收，交给 OpenClaw。")
        if self.auto_start:
            asyncio.create_task(self.run_task(command.id))
        return self.get_task(command.id)

    def get_task(self, task_id: str) -> dict:
        return self.history.get_command(task_id)

    def list_tasks(self, status: Optional[str] = None) -> list[dict]:
        return self.history.list_commands(status=status)

    async def run_task(self, task_id: str) -> None:
        async with self._lock:
            task = self.history.get_command(task_id)
            self.history.mark_running(task_id)
            result = await self.runner.run(task["raw_command"])
            if result.selected_skill:
                self.history.mark_running(task_id, selected_skill=result.selected_skill)
            for event in result.events:
                self._record(task_id, event.stage, event.message, event.data)
            if result.failed:
                self.history.mark_failed(task_id, result.error or "OpenClaw failed", result.result)
                self._record(task_id, "failed", result.error or "OpenClaw failed")
                return
            if not result.selected_skill and not result.events and not result.result:
                error = "OpenClaw 没有返回可验证的执行结果，任务未确认完成。"
                self.history.mark_failed(task_id, error, result.result)
                self._record(task_id, "failed", error)
                return
            self.history.mark_succeeded(task_id, result.result)
            self._record(task_id, "succeeded", result.result.get("message", "任务执行完成。"), result.result)

    def subscribe(self, task_id: str) -> asyncio.Queue:
        task = self.history.get_command(task_id)
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(task_id, set()).add(queue)
        for event in task["events"]:
            queue.put_nowait(event)
        return queue

    def unsubscribe(self, task_id: str, queue: asyncio.Queue) -> None:
        subscribers = self._subscribers.get(task_id)
        if subscribers:
            subscribers.discard(queue)

    def _record(self, task_id: str, stage: str, message: str, data: Optional[dict] = None) -> None:
        self.history.add_event(task_id, stage, message, data or {})
        event = self.history.get_command(task_id)["events"][-1]
        for queue in self._subscribers.get(task_id, set()):
            queue.put_nowait(event)
