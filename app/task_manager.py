from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, Dict, Iterable, Optional

from app.models import Intent, IntentType, Task, TaskEvent, TaskStatus

Emit = Callable[[str, str], Awaitable[None]]


class TaskManager:
    def __init__(self, executors: Dict[IntentType, object], auto_start: bool = True):
        self._executors = executors
        self._auto_start = auto_start
        self._tasks: Dict[str, Task] = {}
        self._subscribers: Dict[str, set] = {}
        self._lock = asyncio.Lock()

    def create_task(self, intent: Intent) -> Task:
        task = Task(intent=intent)
        self._tasks[task.id] = task
        self._record(task, TaskEvent(stage="accepted", message="任务已接收，等待本机执行。"))
        if self._auto_start:
            asyncio.create_task(self.run_task(task.id))
        return task

    def get_task(self, task_id: str) -> Task:
        try:
            return self._tasks[task_id]
        except KeyError as exc:
            raise KeyError(f"Task not found: {task_id}") from exc

    async def run_task(self, task_id: str) -> None:
        async with self._lock:
            task = self.get_task(task_id)
            executor = self._executors.get(task.intent.type)
            if executor is None:
                task.status = TaskStatus.FAILED
                task.error = f"No executor for {task.intent.type.value}"
                self._record(task, TaskEvent(stage="failed", message=task.error))
                return

            task.status = TaskStatus.RUNNING

            async def emit(stage: str, message: str) -> None:
                self._record(task, TaskEvent(stage=stage, message=message))

            try:
                result = await executor.run(task.intent, emit)
            except Exception as exc:
                task.status = TaskStatus.FAILED
                task.error = str(exc)
                self._record(task, TaskEvent(stage="failed", message=str(exc)))
                return

            task.status = TaskStatus.SUCCEEDED
            task.result = result or {}
            self._record(task, TaskEvent(stage="succeeded", message="任务执行完成。"))

    def subscribe(self, task_id: str) -> asyncio.Queue:
        self.get_task(task_id)
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(task_id, set()).add(queue)
        for event in self._tasks[task_id].events:
            queue.put_nowait(event)
        return queue

    def unsubscribe(self, task_id: str, queue: asyncio.Queue) -> None:
        subscribers = self._subscribers.get(task_id)
        if subscribers:
            subscribers.discard(queue)

    def _record(self, task: Task, event: TaskEvent) -> None:
        task.add_event(event)
        for queue in self._subscribers.get(task.id, set()):
            queue.put_nowait(event)
