"""PART 10 Skill-Guided Blender 5.3.1 Tests (Tests 1-5)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from skill_engine.compatibility_checker import check_blender_skill_compatibility
from skill_engine.skill_executor import run_blender_skill_tool
from skill_engine.skill_router import route_task_to_skills
from skill_engine.skill_validator import check_upstream_updates, validate_installed_skills
from teddy_3d_engine.blender_controller import execute_blender_python_file
from teddy_3d_engine.quality_inspector import generate_quality_report
from teddy_3d_engine.scene_assembler import _build_specialised_script


def run_all() -> dict:
    val = validate_installed_skills()
    compat = check_blender_skill_compatibility()
    upstream = check_upstream_updates()

    cases = [
        ("test_1_architectural_house", "house", "architectural", "Create a modern two-storey house from a reference image", "SkillTest_House"),
        ("test_2_organic_teddy", "teddy", "character", "Create a realistic caramel-brown teddy bear", "SkillTest_Teddy"),
        ("test_3_hardsurface_chair", "chair", "hard_surface", "Create a detailed wooden chair", "SkillTest_Chair"),
        ("test_4_materials_mug", "mug", "hard_surface", "Create a realistic ceramic mug", "SkillTest_Mug"),
        ("test_5_fur_plush", "teddy", "character", "Create a small plush character with realistic fur", "SkillTest_FurPlush"),
    ]

    test_results = {}
    for key, builder_key, gtype, prompt, proj in cases:
        t0 = time.monotonic()
        routed = route_task_to_skills(prompt, gtype)
        ws = Path("TEDDY_Projects") / proj
        for sub in ("references", "specifications", "scripts", "blender", "exports", "renders", "logs", "reports"):
            (ws / sub).mkdir(parents=True, exist_ok=True)

        blend_path = ws / "blender" / "final_model.blend"
        glb_path = ws / "exports" / "final_model.glb"
        render_path = ws / "renders" / "final_render.png"
        report_json_path = ws / "reports" / "blender_exec.json"
        report_md_path = ws / "reports" / "quality_report.md"
        script_path = ws / "scripts" / "build_model.py"

        script_path.write_text(_build_specialised_script(builder_key, blend_path, glb_path, render_path, report_json_path), encoding="utf-8")
        blender_rep = execute_blender_python_file(script_path, report_json_path, visible=False)
        qa_res = run_blender_skill_tool("qa_check", blend_path=blend_path, timeout_sec=45.0)
        elapsed = time.monotonic() - t0
        q_rep = generate_quality_report(proj, gtype, blender_rep, blend_path, glb_path, render_path, report_md_path, elapsed)

        test_results[key] = {
            "passed": q_rep["passed"] and qa_res["returncode"] == 0,
            "selected_skills": routed["skill_ids"],
            "recommended_tools": routed["recommended_tools"],
            "object_count": q_rep["object_count"],
            "qa_check_ok": (qa_res.get("result") or {}).get("ok"),
            "elapsed_sec": round(elapsed, 2),
        }

    return {
        "validation": val,
        "compatibility": compat,
        "upstream": upstream,
        "tests": test_results,
    }


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))
