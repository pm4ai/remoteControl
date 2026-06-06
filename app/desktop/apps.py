from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional


@dataclass(frozen=True)
class AppCandidate:
    name: str
    paths: List[Path]


def find_app(env_var: str, candidates: Iterable[AppCandidate]) -> Optional[Path]:
    explicit = os.environ.get(env_var)
    if explicit:
        path = Path(explicit).expanduser()
        if path.exists():
            return path

    for candidate in candidates:
        for path in candidate.paths:
            if path.exists():
                return path

    return None


def qqlive_candidates() -> List[AppCandidate]:
    return [
        AppCandidate(
            name="QQLIVE",
            paths=[
                Path("/Applications/QQLIVE.app"),
                Path.home() / "Applications/QQLIVE.app",
                Path("/Applications/腾讯视频.app"),
                Path.home() / "Applications/腾讯视频.app",
                Path("/Applications/Tencent Video.app"),
            ],
        )
    ]


def tencent_meeting_candidates() -> List[AppCandidate]:
    return [
        AppCandidate(
            name="TencentMeeting",
            paths=[
                Path("/Applications/TencentMeeting.app"),
                Path.home() / "Applications/TencentMeeting.app",
                Path("/Applications/腾讯会议.app"),
                Path.home() / "Applications/腾讯会议.app",
            ],
        )
    ]


def find_qqlive() -> Optional[Path]:
    return find_app("TENCENT_VIDEO_APP_PATH", qqlive_candidates())


def find_tencent_meeting() -> Optional[Path]:
    return find_app("TENCENT_MEETING_APP_PATH", tencent_meeting_candidates())


def open_app(path: Path) -> None:
    subprocess.run(["open", str(path)], check=True)


def activate_app(app_name: str) -> None:
    script = f'tell application "{app_name}" to activate'
    subprocess.run(["osascript", "-e", script], check=True)
