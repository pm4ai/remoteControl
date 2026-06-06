import subprocess

import pytest

from app.openclaw_runner import OpenClawEvent, OpenClawRunner, parse_openclaw_result


def test_runner_defaults_to_configured_main_agent(monkeypatch):
    monkeypatch.delenv("OPENCLAW_AGENT", raising=False)

    runner = OpenClawRunner()

    assert runner.agent == "main"


def test_runner_can_read_agent_from_environment(monkeypatch):
    monkeypatch.setenv("OPENCLAW_AGENT", "laowang")

    runner = OpenClawRunner()

    assert runner.agent == "laowang"


@pytest.mark.asyncio
async def test_runner_extracts_noisy_openclaw_output_and_rejects_plain_text(monkeypatch):
    def fake_run(*_args, **_kwargs):
        return subprocess.CompletedProcess(
            args=["openclaw"],
            returncode=0,
            stdout='gateway connect failed\n{"payloads":[{"text":"收到"}],"meta":{"durationMs":1}}\n',
            stderr="",
        )

    monkeypatch.setattr("app.openclaw_runner.subprocess.run", fake_run)
    runner = OpenClawRunner(agent="main")

    result = await runner.run("创建一个腾讯会议")

    assert result.failed
    assert result.result["assistant_text"] == "收到"


def test_parse_openclaw_result_extracts_skill_events_and_result():
    raw = {
        "selected_skill": "qqlive-play-movie",
        "events": [{"stage": "playing", "message": "正在全屏播放"}],
        "result": {"message": "已开始播放"},
    }

    parsed = parse_openclaw_result(raw)

    assert parsed.selected_skill == "qqlive-play-movie"
    assert parsed.events == [OpenClawEvent(stage="playing", message="正在全屏播放", data={})]
    assert parsed.result["message"] == "已开始播放"


def test_parse_openclaw_envelope_extracts_structured_payload_text():
    raw = {
        "payloads": [
            {
                "text": '{"selected_skill":"tencent-meeting-create","events":[{"stage":"launching","message":"正在打开腾讯会议"}],"result":{"message":"已创建腾讯会议"},"error":null}'
            }
        ],
        "meta": {"durationMs": 20},
    }

    parsed = parse_openclaw_result(raw)

    assert parsed.selected_skill == "tencent-meeting-create"
    assert parsed.events[0].stage == "launching"
    assert parsed.result["message"] == "已创建腾讯会议"


def test_parse_openclaw_envelope_rejects_plain_conversation():
    parsed = parse_openclaw_result({"payloads": [{"text": "好的，我会帮你处理。"}]})

    assert parsed.failed
    assert "structured execution result" in parsed.error


def test_parse_openclaw_envelope_extracts_json_after_explanation():
    raw = {
        "payloads": [
            {
                "text": '需要用户提供会议号。\\n\\n{"selected_skill":null,"events":[{"stage":"validation","message":"缺少会议号","data":{}}],"result":{"message":"请提供会议号"},"error":"缺少 meeting_id"}'
            }
        ]
    }

    parsed = parse_openclaw_result(raw)

    assert parsed.failed
    assert parsed.events[0].stage == "validation"
    assert parsed.result["message"] == "请提供会议号"
    assert parsed.error == "缺少 meeting_id"


@pytest.mark.asyncio
async def test_runner_reports_invalid_json_as_failure(monkeypatch):
    def fake_run(*_args, **_kwargs):
        return subprocess.CompletedProcess(args=["openclaw"], returncode=0, stdout="not-json", stderr="")

    monkeypatch.setattr("app.openclaw_runner.subprocess.run", fake_run)
    runner = OpenClawRunner(agent="mobile-desktop")

    result = await runner.run("搜索阿甘正传")

    assert result.failed
    assert "invalid JSON" in result.error
