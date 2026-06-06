from __future__ import annotations

import subprocess
from typing import Sequence


def openclaw_shell_command(args: Sequence[str]) -> str:
    quoted = " ".join(_shell_quote(arg) for arg in args)
    return f"source ~/.nvm/nvm.sh && nvm use 22 >/dev/null && openclaw {quoted}"


def run_openclaw(args: Sequence[str], timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["zsh", "-lc", openclaw_shell_command(args)],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"
