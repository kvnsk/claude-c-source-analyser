"""Subprocess execution and tool availability."""

import os
import shutil
import subprocess
from typing import List, Optional, Tuple


def tool_available(name: str) -> bool:
    return shutil.which(name) is not None


def clang_binary() -> Optional[str]:
    for name in (
        "clang",
        "clang-18",
        "clang-17",
        "clang-16",
        "clang-15",
        "clang-14",
        "clang-13",
    ):
        if shutil.which(name):
            return name
    return None


def available_analyzers() -> dict:
    return {
        "gcc": tool_available("gcc"),
        "cppcheck": tool_available("cppcheck"),
        "clang": clang_binary() is not None,
        "flawfinder": tool_available("flawfinder"),
        "doxygen": tool_available("doxygen"),
        "rats": tool_available("rats"),
        "splint": tool_available("splint"),
    }


def run_command(
    cmd: List[str],
    *,
    cwd: Optional[str] = None,
    timeout: int = 120,
    env: Optional[dict] = None,
) -> Tuple[int, str, str]:
    """Run a command; return (returncode, stdout, stderr)."""
    base_env = os.environ.copy()
    base_env.setdefault("GCC_COLORS", "")
    base_env.setdefault("CLANG_COLOR_DIAGNOSTICS", "0")
    if env:
        base_env.update(env)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=base_env,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired:
        return -1, "", f"Command timed out after {timeout}s: {' '.join(cmd)}"
    except FileNotFoundError:
        return -1, "", f"Executable not found: {cmd[0] if cmd else ''}"
