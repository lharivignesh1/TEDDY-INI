"""Dependency Manager for TEDDY Skill Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.services.system_info import detect_blender_executable


def check_dependencies() -> dict[str, Any]:
    root = Path(__file__).resolve().parents[1]
    runner = root / "knowledge_sources" / "blender-skills" / "skills" / "blender-core" / "scripts" / "run_in_blender.py"
    registry = root / "skills" / "blender" / "SKILL_REGISTRY.json"
    blender = detect_blender_executable()

    blendrelay_installed = False
    try:
        import blendrelay_mcp  # noqa: F401

        blendrelay_installed = True
    except Exception:
        pass

    return {
        "blender_installed": blender.get("installed", False),
        "blender_version": blender.get("version"),
        "runner_present": runner.exists(),
        "registry_present": registry.exists(),
        "blendrelay_mcp_installed": blendrelay_installed,
    }
