from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from time import time
from typing import Any, Dict, List, Optional
from uuid import uuid4


class IntentType(str, Enum):
    VIDEO_SEARCH_PLAY = "video_search_play"
    MEETING_CREATE = "meeting_create"
    MEETING_JOIN = "meeting_join"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class Intent:
    type: IntentType
    raw_text: str = ""
    movie_query: Optional[str] = None
    meeting_id: Optional[str] = None


@dataclass(frozen=True)
class TaskEvent:
    stage: str
    message: str
    timestamp: float = field(default_factory=time)
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Task:
    intent: Intent
    id: str = field(default_factory=lambda: uuid4().hex)
    status: TaskStatus = TaskStatus.PENDING
    events: List[TaskEvent] = field(default_factory=list)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time)
    updated_at: float = field(default_factory=time)

    def add_event(self, event: TaskEvent) -> None:
        self.events.append(event)
        self.updated_at = time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status.value,
            "intent": {
                "type": self.intent.type.value,
                "raw_text": self.intent.raw_text,
                "movie_query": self.intent.movie_query,
                "meeting_id": self.intent.meeting_id,
            },
            "events": [
                {
                    "stage": event.stage,
                    "message": event.message,
                    "timestamp": event.timestamp,
                    "data": event.data,
                }
                for event in self.events
            ],
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
