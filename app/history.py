from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from time import time
from typing import Any, Dict, List, Optional
from uuid import uuid4


@dataclass(frozen=True)
class CommandRecord:
    id: str
    raw_command: str
    status: str


class CommandHistory:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def create_command(self, raw_command: str) -> CommandRecord:
        command_id = uuid4().hex
        now = time()
        with self._connect() as db:
            db.execute(
                """
                insert into commands (id, raw_command, status, created_at)
                values (?, ?, ?, ?)
                """,
                (command_id, raw_command, "queued", now),
            )
        return CommandRecord(id=command_id, raw_command=raw_command, status="queued")

    def mark_running(self, command_id: str, selected_skill: Optional[str] = None) -> None:
        with self._connect() as db:
            db.execute(
                """
                update commands
                set status = ?, selected_skill = coalesce(?, selected_skill), started_at = coalesce(started_at, ?)
                where id = ?
                """,
                ("running", selected_skill, time(), command_id),
            )

    def mark_succeeded(self, command_id: str, result: Dict[str, Any]) -> None:
        with self._connect() as db:
            db.execute(
                "update commands set status = ?, result_json = ?, finished_at = ? where id = ?",
                ("succeeded", json.dumps(result, ensure_ascii=False), time(), command_id),
            )

    def mark_failed(self, command_id: str, error: str, result: Optional[Dict[str, Any]] = None) -> None:
        with self._connect() as db:
            db.execute(
                "update commands set status = ?, error = ?, result_json = ?, finished_at = ? where id = ?",
                (
                    "failed",
                    error,
                    json.dumps(result or {}, ensure_ascii=False),
                    time(),
                    command_id,
                ),
            )

    def add_event(self, command_id: str, stage: str, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        with self._connect() as db:
            db.execute(
                """
                insert into command_events (id, command_id, stage, message, data_json, created_at)
                values (?, ?, ?, ?, ?, ?)
                """,
                (uuid4().hex, command_id, stage, message, json.dumps(data or {}, ensure_ascii=False), time()),
            )

    def get_command(self, command_id: str) -> Dict[str, Any]:
        with self._connect() as db:
            row = db.execute("select * from commands where id = ?", (command_id,)).fetchone()
            if row is None:
                raise KeyError(f"Command not found: {command_id}")
            events = db.execute(
                "select * from command_events where command_id = ? order by created_at asc",
                (command_id,),
            ).fetchall()
        return self._command_to_dict(row, events)

    def list_commands(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "select * from commands"
        params: tuple[Any, ...] = ()
        if status:
            query += " where status = ?"
            params = (status,)
        query += " order by created_at desc"
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return [self._command_summary(row) for row in rows]

    def _init_schema(self) -> None:
        with self._connect() as db:
            db.execute(
                """
                create table if not exists commands (
                    id text primary key,
                    raw_command text not null,
                    status text not null,
                    selected_skill text,
                    result_json text,
                    error text,
                    created_at real not null,
                    started_at real,
                    finished_at real
                )
                """
            )
            db.execute(
                """
                create table if not exists command_events (
                    id text primary key,
                    command_id text not null,
                    stage text not null,
                    message text not null,
                    data_json text not null,
                    created_at real not null,
                    foreign key (command_id) references commands(id)
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def _command_to_dict(self, row: sqlite3.Row, events: list[sqlite3.Row]) -> Dict[str, Any]:
        data = self._command_summary(row)
        data["events"] = [
            {
                "id": event["id"],
                "stage": event["stage"],
                "message": event["message"],
                "data": json.loads(event["data_json"]),
                "created_at": event["created_at"],
            }
            for event in events
        ]
        return data

    def _command_summary(self, row: sqlite3.Row) -> Dict[str, Any]:
        result = json.loads(row["result_json"]) if row["result_json"] else None
        return {
            "id": row["id"],
            "raw_command": row["raw_command"],
            "status": row["status"],
            "selected_skill": row["selected_skill"],
            "result": result,
            "error": row["error"],
            "created_at": row["created_at"],
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
        }
