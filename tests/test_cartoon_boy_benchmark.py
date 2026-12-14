"""Section 12 Acceptance Test: Cartoon Boy Benchmark in Blender 5.3.1."""

from __future__ import annotations

import json
import time
from pathlib import Path

from skill_engine.learning_loop import record_learning_entry
from skill_engine.skill_executor import run_blender_skill_tool
from skill_engine.skill_router import route_task_to_skills
from teddy_3d_engine.blender_controller import execute_blender_python_file
from teddy_3d_engine.quality_inspector import generate_quality_report
from teddy_3d_engine.reference_analyser import (
    CharacterClothingSpec,
    CharacterFaceSpec,
    CharacterHairSpec,
    CharacterSpecification,
)
from teddy_3d_engine.scene_assembler import _build_specialised_script


def run_benchmark() -> dict:
    t0 = time.monotonic()
    ws = Path("TEDDY_Projects/Section12_CartoonBoy_Benchmark")
    for sub in ("references", "specifications", "scripts", "blender", "exports", "renders", "logs", "reports"):
        (ws / sub).mkdir(parents=True, exist_ok=True)

    char_spec = CharacterSpecification(
        character_name="CartoonBoy",
        character_type="cartoon_boy",
        head_to_body_ratio=0.38,
        face=CharacterFaceSpec(eye_color="#5A3820", eyebrow_color="#4A2C18", expression="smiling", has_visible_teeth=True, skin_tone="#F2B892"),
        hair=CharacterHairSpec(color="#5C351E", style="voluminous_swept", volume="high"),
        clothing=CharacterClothingSpec(
            inner_top_type="hoodie",
            inner_top_color="#F2C12E",
            outer_vest_type="denim_vest",
            outer_vest_color="#2B5B8C",
            trousers_color="#22446B",
            footwear_type="sneakers",
            footwear_primary_color="#255894",
            footwear_secondary_color="#F4F4F4",
        ),
        has_backpack=True,
        backpack_color="#24548A",
        has_wristwatch=True,
        wristwatch_color="#22262B",
    )

    routed = route_task_to_skills("Create a cartoon boy with brown eyes, brown hair, yellow hoodie, blue denim vest, blue trousers, backpack, wristwatch, blue and white sneakers", "character")
    blend_path = ws / "blender" / "teddy_final.blend"
    glb_path = ws / "exports" / "teddy_final.glb"
    render_path = ws / "renders" / "teddy_final.png"
    mv_prefix = ws / "renders" / "teddy"
    spec_path = ws / "specifications" / "character_specification.json"
    log_path = ws / "logs" / "modelling_log.txt"
    report_json_path = ws / "reports" / "blender_exec.json"
    quality_json_path = ws / "reports" / "quality_report.json"
    report_md_path = ws / "reports" / "quality_report.md"
    script_path = ws / "scripts" / "build_model.py"

    spec_path.write_text(char_spec.model_dump_json(indent=2), encoding="utf-8")
    script_src = _build_specialised_script(
        "cartoon_character",
        blend_path,
        glb_path,
        render_path,
        report_json_path,
        char_spec=char_spec,
        multiview_prefix=mv_prefix,
    )
    script_path.write_text(script_src, encoding="utf-8")

    logs: list[str] = []
    blender_rep = execute_blender_python_file(script_path, report_json_path, visible=False, log_cb=logs.append)
    qa_res = run_blender_skill_tool("qa_check", blend_path=blend_path, timeout_sec=45.0)
    elapsed = time.monotonic() - t0
    log_path.write_text("\n".join(logs), encoding="utf-8")

    q_rep = generate_quality_report(
        project_name="Section12_CartoonBoy_Benchmark",
        strategy="character",
        blender_report=blender_rep,
        blend_path=blend_path,
        glb_path=glb_path,
        render_path=render_path,
        report_md_path=report_md_path,
        elapsed_sec=elapsed,
        report_json_path=quality_json_path,
    )
    record_learning_entry(
        project_name="Section12_CartoonBoy_Benchmark",
        strategy="character",
        selected_skills=routed["skill_ids"],
        quality_report=q_rep,
        techniques_used=["subsurf_anatomy", "layered_eyes", "bezier_hair_strands", "layered_hoodie_vest", "anatomical_hands", "multipart_sneakers"],
    )

    deliverables = [
        blend_path,
        glb_path,
        render_path,
        ws / "renders" / "teddy_front.png",
        ws / "renders" / "teddy_side.png",
        ws / "renders" / "teddy_three_quarter.png",
        spec_path,
        log_path,
        quality_json_path,
    ]
    return {
        "passed": q_rep["passed"] and all(p.exists() and p.stat().st_size > 0 for p in deliverables),
        "object_count": q_rep["object_count"],
        "total_vertices": q_rep["total_vertices"],
        "qa_check_ok": (qa_res.get("result") or {}).get("ok"),
        "elapsed_sec": round(elapsed, 2),
        "deliverables": [str(p) for p in deliverables],
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
