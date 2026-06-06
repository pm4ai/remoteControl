from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple

import pyperclip

from app.desktop.apps import open_app


class AutomationPermissionError(RuntimeError):
    pass


def require_pyautogui():
    try:
        import pyautogui
    except Exception as exc:  # pragma: no cover - environment dependent
        raise AutomationPermissionError(
            "PyAutoGUI unavailable. Install dependencies and grant Accessibility/Input Monitoring permissions."
        ) from exc

    pyautogui.PAUSE = 0.25
    return pyautogui


def launch_and_wait(path: Path, seconds: float = 3.0, activate_name: Optional[str] = None) -> None:
    open_app(path)
    if activate_name:
        subprocess.run(["osascript", "-e", f'tell application "{activate_name}" to activate'], check=False)
    time.sleep(seconds)
    if activate_name:
        subprocess.run(["osascript", "-e", f'tell application "{activate_name}" to activate'], check=False)


def paste_text(text: str) -> None:
    pyautogui = require_pyautogui()
    pyperclip.copy(text)
    pyautogui.hotkey("command", "v")


def press_sequence(*keys: str) -> None:
    pyautogui = require_pyautogui()
    for key in keys:
        pyautogui.press(key)


def hotkey(*keys: str) -> None:
    require_pyautogui().hotkey(*keys)


def click_named_button(process_name: str, labels: list[str]) -> bool:
    label_checks = " or ".join(
        [f'name of b contains "{label}" or description of b contains "{label}"' for label in labels]
    )
    script = f'''
tell application "System Events"
  if not (exists process "{process_name}") then return "missing-process"
  tell process "{process_name}"
    set frontmost to true
    repeat with w in windows
      try
        set matches to buttons of w whose {label_checks}
        if (count of matches) > 0 then
          click item 1 of matches
          return "clicked"
        end if
      end try
    end repeat
  end tell
end tell
return "not-found"
'''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=False)
    return result.stdout.strip() == "clicked"


def window_rect(process_name: str) -> Optional[Tuple[int, int, int, int]]:
    script = f'''
tell application "System Events"
  if not (exists process "{process_name}") then return "missing-process"
  tell process "{process_name}"
    if not (exists window 1) then return "missing-window"
    set p to position of window 1
    set s to size of window 1
    return (item 1 of p as text) & "," & (item 2 of p as text) & "," & (item 1 of s as text) & "," & (item 2 of s as text)
  end tell
end tell
'''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=False)
    raw = result.stdout.strip()
    if result.returncode != 0 or "," not in raw:
        return None
    x, y, width, height = [int(float(part)) for part in raw.split(",")]
    return x, y, width, height


def click_window_ratio(process_name: str, x_ratio: float, y_ratio: float) -> bool:
    rect = window_rect(process_name)
    if rect is None:
        return False
    x, y, width, height = rect
    pyautogui = require_pyautogui()
    pyautogui.click(x + int(width * x_ratio), y + int(height * y_ratio))
    return True
