"""Section 17 Blender 5.3.1 Integration Tests (Chair, Modern House, Teddy Bear, Ceramic Mug)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from teddy_3d_engine.blender_controller import execute_blender_python_file
from teddy_3d_engine.quality_inspector import generate_quality_report
from teddy_3d_engine.scene_assembler import _build_specialised_script


def run_section17_tests() -> dict[str, dict]:
    cases = [
        ("test_1_wooden_chair", "chair", "hard_surface", "Section17_WoodenChair"),
        ("test_2_modern_house", "house", "architectural", "Section17_ModernHouse"),
        ("test_3_teddy_bear", "teddy", "character", "Section17_TeddyBear"),
        ("test_4_ceramic_mug", "mug", "hard_surface", "Section17_CeramicMug"),
    ]
    summary: dict[str, dict] = {}
    for test_key, builder_key, strategy, proj_name in cases:
        t0 = time.monotonic()
        ws = Path("TEDDY_Projects") / proj_name
        for sub in ("references", "specifications", "scripts", "blender", "exports", "renders", "logs", "reports"):
            (ws / sub).mkdir(parents=True, exist_ok=True)

        blend_path = ws / "blender" / "final_model.blend"
        glb_path = ws / "exports" / "final_model.glb"
        render_path = ws / "renders" / "final_render.png"
        report_json_path = ws / "reports" / "blender_exec.json"
        report_md_path = ws / "reports" / "quality_report.md"
        script_path = ws / "scripts" / "build_model.py"

        script_src = _build_specialised_script(builder_key, blend_path, glb_path, render_path, report_json_path)
        script_path.write_text(script_src, encoding="utf-8")

        blender_rep = execute_blender_python_file(script_path, report_json_path, visible=False)
        elapsed = time.monotonic() - t0
        q_rep = generate_quality_report(
            project_name=proj_name,
            strategy=strategy,
            blender_report=blender_rep,
            blend_path=blend_path,
            glb_path=glb_path,
            render_path=render_path,
            report_md_path=report_md_path,
            elapsed_sec=elapsed,
        )
        summary[test_key] = {
            "passed": q_rep["passed"],
            "object_count": q_rep["object_count"],
            "total_vertices": q_rep["total_vertices"],
            "elapsed_sec": round(elapsed, 2),
            "render_path": str(render_path),
        }
    return summary


if __name__ == "__main__":
    print(json.dumps(run_section17_tests(), indent=2))
