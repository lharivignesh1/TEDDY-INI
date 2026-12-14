"""Compatibility & Environment Checker for TEDDY's Blender Skills."""

from __future__ import annotations

from typing import Any

from backend.app.services.system_info import detect_blender_executable
from skill_engine.skill_executor import run_blender_skill_tool


def check_blender_skill_compatibility() -> dict[str, Any]:
    blender = detect_blender_executable()
    if not blender.get("installed"):
        return {"compatible": False, "reason": "Blender not installed", "blender": blender}

    env_res = run_blender_skill_tool("env_report", tool_args=["--limit", "5"], timeout_sec=30.0)
    return {
        "compatible": env_res.get("returncode") == 0,
        "blender": blender,
        "env_report": env_res.get("result"),
    }
