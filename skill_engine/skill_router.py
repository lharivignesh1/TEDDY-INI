"""Skill Router: maps tasks to skills and headless Blender QA/modelling tools."""

from __future__ import annotations

from typing import Any

from skill_engine.skill_discovery import discover_skills
from skill_engine.skill_loader import load_skill_context


def route_task_to_skills(prompt: str, geometry_type: str = "hard_surface") -> dict[str, Any]:
    selected = discover_skills(prompt, geometry_type=geometry_type, max_skills=8)
    skill_ids = [s["id"] for s in selected]
    context_text = load_skill_context(selected)

    recommended_tools = ["env_report", "qa_check", "check_export"]
    if "blender-pbr-materials" in skill_ids:
        recommended_tools.append("build_pbr_material")
    if "blender-hair-grooming" in skill_ids:
        recommended_tools.append("groom")
    if "blender-hardsurface-modeling" in skill_ids:
        recommended_tools.append("apply_stack")
    if "blender-camera-framing" in skill_ids:
        recommended_tools.append("camera_frame")

    return {
        "selected_skills": selected,
        "skill_ids": skill_ids,
        "recommended_tools": recommended_tools,
        "skill_context": context_text,
    }
