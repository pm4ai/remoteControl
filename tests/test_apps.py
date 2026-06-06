from pathlib import Path

from app.desktop.apps import AppCandidate, find_app


def test_find_app_prefers_explicit_env_path(monkeypatch, tmp_path):
    app_path = tmp_path / "QQLIVE.app"
    app_path.mkdir()
    monkeypatch.setenv("TENCENT_VIDEO_APP_PATH", str(app_path))

    result = find_app(
        env_var="TENCENT_VIDEO_APP_PATH",
        candidates=[AppCandidate(name="QQLIVE", paths=[])],
    )

    assert result == app_path


def test_find_app_checks_candidate_paths(monkeypatch, tmp_path):
    monkeypatch.delenv("TENCENT_VIDEO_APP_PATH", raising=False)
    app_path = tmp_path / "TencentMeeting.app"
    app_path.mkdir()

    result = find_app(
        env_var="TENCENT_VIDEO_APP_PATH",
        candidates=[AppCandidate(name="TencentMeeting", paths=[app_path])],
    )

    assert result == app_path


def test_find_app_returns_none_when_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("TENCENT_VIDEO_APP_PATH", raising=False)

    result = find_app(
        env_var="TENCENT_VIDEO_APP_PATH",
        candidates=[AppCandidate(name="QQLIVE", paths=[tmp_path / "Missing.app"])],
    )

    assert result is None
