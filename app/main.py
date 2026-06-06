from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.channel_task_manager import ChannelTaskManager
from app.desktop.apps import find_qqlive, find_tencent_meeting
from app.desktop.openclaw import run_openclaw
from app.history import CommandHistory
from app.openclaw_runner import OpenClawRunner

STATIC_DIR = Path(__file__).parent / "static"
DEFAULT_HISTORY_PATH = Path("data/commands.sqlite")


class TaskRequest(BaseModel):
    command: str


def create_app(auto_start_tasks: bool = True, runner=None, history_path: Optional[Path] = None) -> FastAPI:
    api = FastAPI(title="Mobile Desktop Agent")
    history_store = CommandHistory(history_path or DEFAULT_HISTORY_PATH)
    manager = ChannelTaskManager(
        history=history_store,
        runner=runner or OpenClawRunner(),
        auto_start=auto_start_tasks,
    )
    api.state.manager = manager

    if STATIC_DIR.exists():
        api.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @api.get("/")
    async def index():
        return FileResponse(STATIC_DIR / "index.html")

    @api.get("/admin")
    async def admin():
        return FileResponse(STATIC_DIR / "admin.html")

    @api.get("/api/health")
    async def health():
        openclaw_status = _openclaw_status()
        qqlive_path = find_qqlive()
        meeting_path = find_tencent_meeting()
        return {
            "openclaw": openclaw_status,
            "qqlive": {"available": qqlive_path is not None, "path": str(qqlive_path) if qqlive_path else None},
            "tencent_meeting": {
                "available": meeting_path is not None,
                "path": str(meeting_path) if meeting_path else None,
            },
        }

    @api.post("/api/tasks")
    async def create_task(request: TaskRequest):
        command = request.command.strip()
        if not command:
            raise HTTPException(status_code=400, detail="Command cannot be empty")
        return manager.create_task(command)

    @api.get("/api/history")
    async def history(status: Optional[str] = None):
        return manager.list_tasks(status=status)

    @api.get("/api/tasks/{task_id}")
    async def get_task(task_id: str):
        try:
            return manager.get_task(task_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.websocket("/ws/tasks/{task_id}")
    async def task_socket(websocket: WebSocket, task_id: str):
        await websocket.accept()
        try:
            queue = manager.subscribe(task_id)
        except KeyError:
            await websocket.send_json({"stage": "failed", "message": f"Task not found: {task_id}"})
            await websocket.close(code=1008)
            return

        try:
            while True:
                event = await queue.get()
                await websocket.send_json(event)
                task = manager.get_task(task_id)
                if task["status"] in {"succeeded", "failed"} and queue.empty():
                    await websocket.send_json(task)
                    await websocket.close()
                    return
        except WebSocketDisconnect:
            return
        finally:
            manager.unsubscribe(task_id, queue)

    return api


def _openclaw_status():
    if shutil.which("openclaw") is None:
        return {"available": False, "message": "openclaw command not found in PATH"}
    try:
        result = run_openclaw(["--version"], timeout=10)
    except Exception as exc:
        return {"available": False, "message": str(exc)}
    return {
        "available": result.returncode == 0,
        "message": (result.stdout or result.stderr).strip(),
    }


app = create_app()
