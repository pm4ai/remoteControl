from __future__ import annotations

import asyncio
import json
import os
import subprocess
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.desktop.openclaw import openclaw_shell_command


@dataclass(frozen=True)
class OpenClawEvent:
    stage: str
    message: str
    data: Dict[str, Any]


@dataclass(frozen=True)
class OpenClawResult:
    selected_skill: Optional[str]
    events: List[OpenClawEvent]
    result: Dict[str, Any]
    error: Optional[str] = None

    @property
    def failed(self) -> bool:
        return self.error is not None


class OpenClawRunner:
    def __init__(self, agent: Optional[str] = None, timeout: int = 600):
        self.agent = agent or os.getenv("OPENCLAW_AGENT", "main")
        self.timeout = timeout

    async def run(self, command: str) -> OpenClawResult:
        return await asyncio.to_thread(self._run_sync, command)

    def _run_sync(self, command: str) -> OpenClawResult:
        message = _execution_message(command)
        args = [
            "agent",
            "--agent",
            self.agent,
            "--session-key",
            f"agent:{self.agent}:web-channel",
            "--message",
            message,
            "--json",
        ]
        try:
            completed = subprocess.run(
                ["zsh", "-lc", openclaw_shell_command(args)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except Exception as exc:
            return OpenClawResult(selected_skill=None, events=[], result={}, error=str(exc))
        if completed.returncode != 0:
            return OpenClawResult(
                selected_skill=None,
                events=[],
                result={"stderr": completed.stderr, "stdout": completed.stdout},
                error=completed.stderr.strip() or "OpenClaw command failed",
            )
        try:
            payload = _loads_openclaw_stdout(completed.stdout)
        except json.JSONDecodeError:
            return OpenClawResult(
                selected_skill=None,
                events=[],
                result={"stdout": completed.stdout, "stderr": completed.stderr},
                error="OpenClaw returned invalid JSON",
            )
        return parse_openclaw_result(payload)


def _loads_openclaw_stdout(stdout: str) -> Dict[str, Any]:
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        marker = stdout.rfind("\n{")
        if marker == -1:
            raise
        return json.loads(stdout[marker + 1 :])


def parse_openclaw_result(payload: Dict[str, Any]) -> OpenClawResult:
    payloads = payload.get("payloads")
    if isinstance(payloads, list) and payloads:
        text = payloads[0].get("text") if isinstance(payloads[0], dict) else None
        if not isinstance(text, str):
            return OpenClawResult(
                selected_skill=None,
                events=[],
                result={},
                error="OpenClaw returned no structured execution result",
            )
        try:
            nested = _loads_json_object_from_text(text)
        except json.JSONDecodeError:
            return OpenClawResult(
                selected_skill=None,
                events=[],
                result={"assistant_text": text},
                error="OpenClaw returned no structured execution result",
            )
        if not isinstance(nested, dict):
            return OpenClawResult(
                selected_skill=None,
                events=[],
                result={"assistant_text": text},
                error="OpenClaw returned no structured execution result",
            )
        payload = nested

    events = [
        OpenClawEvent(
            stage=str(event.get("stage", "progress")),
            message=str(event.get("message", "")),
            data=dict(event.get("data") or {}),
        )
        for event in payload.get("events", [])
    ]
    return OpenClawResult(
        selected_skill=payload.get("selected_skill"),
        events=events,
        result=dict(payload.get("result") or {}),
        error=payload.get("error"),
    )


def _strip_json_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```json") and stripped.endswith("```"):
        return stripped[7:-3].strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        return stripped[3:-3].strip()
    return stripped


def _loads_json_object_from_text(text: str) -> Dict[str, Any]:
    stripped = _strip_json_fence(text)
    try:
        payload = json.loads(stripped)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass

    decoder = json.JSONDecoder()
    for index, character in enumerate(stripped):
        if character != "{":
            continue
        try:
            payload, _ = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    raise json.JSONDecodeError("No JSON object found", stripped, 0)


def _execution_message(command: str) -> str:
    return f"""你是本机助手的唯一任务编排大脑。请理解命令、选择并实际调用合适的 OpenClaw Skill。

用户命令：{command}

要求：
1. 不要仅用文字声称任务完成，必须实际调用 Skill。
2. Skill 失败时，由你决定重试、选择替代 Skill，或返回需要用户补充的信息。
3. 最终回复只能是一个 JSON 对象，不要使用 Markdown 代码块或附加解释。
4. JSON 格式必须为：
{{"selected_skill":"skill-name-or-null","events":[{{"stage":"stage","message":"中文过程说明","data":{{}}}}],"result":{{"message":"中文最终结果"}},"error":null}}
5. 如果未实际执行，error 必须说明原因，不能返回成功。
"""
