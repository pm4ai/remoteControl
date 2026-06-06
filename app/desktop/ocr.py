from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


def capture_screen() -> Path:
    path = Path(tempfile.gettempdir()) / "mobile-desktop-agent-screen.png"
    subprocess.run(["screencapture", "-x", str(path)], check=True)
    return path


def read_screen_text() -> str:
    image_path = capture_screen()
    try:
        from paddleocr import PaddleOCR  # type: ignore
    except Exception:
        return ""

    ocr = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
    result = ocr.ocr(str(image_path), cls=True)
    lines = []
    for page in result or []:
        for item in page or []:
            if len(item) >= 2 and item[1]:
                lines.append(str(item[1][0]))
    return "\n".join(lines)
