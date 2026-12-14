"""Skill Executor: runs EL4CTEO/blender-skills headless tools against Blender 5.3.1."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

from backend.app.services.blender.runner import blender_runner

RUNNER_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "knowledge_sources"
    / "blender-skills"
    / "skills"
    / "blender-core"
    / "scripts"
    / "run_in_blender.py"
)


def run_blender_skill_tool(
    tool_name: str,
    blend_path: Optional[Path] = None,
    tool_args: Optional[list[str]] = None,
    require_pass: bool = False,
    timeout_sec: float = 60.0,
) -> dict[str, Any]:
    """Execute one of the 45 documented headless tools via run_in_blender.py."""
    if not RUNNER_SCRIPT.exists():
        return {"ok": False, "error": f"Runner script missing: {RUNNER_SCRIPT}"}

    exe = blender_runner.get_executable()
    env = os.environ.copy()
    env["BLENDER_EXE"] = exe

    cmd = [sys.executable, str(RUNNER_SCRIPT)]
    if blend_path and blend_path.exists():
        cmd.extend(["--blend", str(blend_path.resolve())])
    else:
        cmd.append("--empty")
    cmd.extend(["--tool", tool_name])
    if require_pass:
        cmd.append("--require-pass")
    if tool_args:
        cmd.append("--")
        cmd.extend(tool_args)

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout_sec)
    stdout = proc.stdout.strip()
    parsed: Any = None
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                parsed = json.loads(line)
                break
            except json.JSONDecodeError:
                continue

    return {
        "returncode": proc.returncode,
        "tool": tool_name,
        "result": parsed,
        "raw_stdout": stdout[-1000:],
        "raw_stderr": proc.stderr[-500:],
    }
