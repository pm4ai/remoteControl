from fastapi.testclient import TestClient

from app.main import create_app
from app.openclaw_runner import OpenClawResult, OpenClawRunner


class FakeRunner:
    async def run(self, command):
        return OpenClawResult(
            selected_skill="qqlive-play-movie",
            events=[],
            result={"message": f"accepted {command}"},
        )


def test_app_uses_openclaw_as_the_only_default_runner(tmp_path):
    app = create_app(auto_start_tasks=False, history_path=tmp_path / "db.sqlite")

    assert type(app.state.manager.runner) is OpenClawRunner


def test_health_reports_dependencies():
    client = TestClient(create_app(auto_start_tasks=False))

    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert "openclaw" in body
    assert "qqlive" in body
    assert "tencent_meeting" in body


def test_create_task_accepts_any_command_for_openclaw(tmp_path):
    client = TestClient(create_app(auto_start_tasks=False, runner=FakeRunner(), history_path=tmp_path / "db.sqlite"))

    response = client.post("/api/tasks", json={"command": "删除桌面文件"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "queued"
    assert body["raw_command"] == "删除桌面文件"


def test_create_task_accepts_meeting_command(tmp_path):
    client = TestClient(create_app(auto_start_tasks=False, runner=FakeRunner(), history_path=tmp_path / "db.sqlite"))

    response = client.post("/api/tasks", json={"command": "创建一个腾讯会议"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "queued"
    assert body["raw_command"] == "创建一个腾讯会议"


def test_history_endpoint_lists_commands(tmp_path):
    client = TestClient(create_app(auto_start_tasks=False, runner=FakeRunner(), history_path=tmp_path / "db.sqlite"))
    client.post("/api/tasks", json={"command": "创建一个腾讯会议"})

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()[0]["raw_command"] == "创建一个腾讯会议"
