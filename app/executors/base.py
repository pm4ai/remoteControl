from __future__ import annotations

from typing import Awaitable, Callable, Dict, Protocol

from app.models import Intent

Emit = Callable[[str, str], Awaitable[None]]


class Executor(Protocol):
    async def run(self, intent: Intent, emit: Emit) -> Dict[str, str]:
        ...
