"""Main Scene Assembler orchestrating TEDDY's specialised 3D modelling workflows."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

from ai_engine.agents.agents import Agent3D
from ai_engine.providers.ollama_provider import OllamaProvider
from backend.app.services.blender.runner import blender_runner
from skill_engine.learning_loop import record_learning_entry
from skill_engine.skill_executor import run_blender_skill_tool
from skill_engine.skill_router import route_task_to_skills
from teddy_3d_engine.blender_controller import execute_blender_python_file
from teddy_3d_engine.camera_engine import CAMERA_HELPERS_PY
from teddy_3d_engine.cartoon_character_modelling import build_adaptive_character_py, build_cartoon_character_py
from teddy_3d_engine.character_modelling import CHARACTER_TEDDY_PY
from teddy_3d_engine.export_engine import EXPORT_HELPERS_PY
from teddy_3d_engine.geometry_engine import GEOMETRY_HELPERS_PY
from teddy_3d_engine.hard_surface_modelling import ARCHITECTURAL_HOUSE_PY, CERAMIC_MUG_PY, WOODEN_CHAIR_PY
from teddy_3d_engine.lighting_engine import LIGHTING_HELPERS_PY
from teddy_3d_engine.material_engine import MATERIAL_HELPERS_PY
from teddy_3d_engine.modelling_planner import ModellingPlanSpec, build_modelling_plan
from teddy_3d_engine.organic_modelling import reconstruct_organic_mesh
from teddy_3d_engine.quality_inspector import compare_render_with_reference, generate_quality_report
from teddy_3d_engine.reference_analyser import CharacterSpecification, ObjectSpecification, ReferenceAnalyser
from teddy_3d_engine.scene_planner import ModellingStrategyPlan, plan_modelling_strategy
from teddy_3d_engine.texture_engine import TEXTURE_HELPERS_PY
from teddy_3d_engine.visual_intelligence import TeddyVisualIntelligenceAgent, VisualAnalysisSpec


def _select_specialised_builder(prompt: str, vis: VisualAnalysisSpec) -> Optional[str]:
    text = f"{prompt} {vis.object_name} {vis.category} {' '.join(c.name for c in vis.components)}".lower()
    if any(k in text for k in ("house", "building", "storey", "story", "villa", "cottage")):
        return "house"
    if any(k in text for k in ("chair", "armchair", "stool")):
        return "chair"
    if any(k in text for k in ("mug", "coffee cup", "teacup")):
        return "mug"
    if any(k in text for k in ("teddy", "bear")):
        return "teddy"
    if "character" in vis.category.lower() or any(k in text for k in ("cartoon", "shinchan", "boy", "girl", "anime", "humanoid")):
        return "adaptive_character"
    return None


def _build_specialised_script(
    builder_key: str,
    blend_path: Path,
    glb_path: Path,
    render_path: Path,
    report_json_path: Path,
    char_spec: CharacterSpecification | None = None,
    modelling_plan: ModellingPlanSpec | None = None,
    multiview_prefix: Path | None = None,
    scale_override: tuple[float, float] | None = None,
) -> str:
    is_chibi = bool(modelling_plan and modelling_plan.head_to_body_ratio >= 0.39)
    cam_and_light = {
        "house": "setup_studio_lighting(target=(0.0, 0.0, 2.8), scale=2.2)\nsetup_framed_camera(location=(-6.8, -11.5, 4.8), target=(0.0, 0.0, 2.8), lens=38.0)",
        "chair": "setup_studio_lighting(target=(0.0, 0.0, 0.45), scale=0.6)\nsetup_framed_camera(location=(1.0, -1.4, 0.85), target=(0.0, 0.0, 0.45), lens=50.0)",
        "mug": "setup_studio_lighting(target=(0.0, 0.0, 0.055), scale=0.25)\nsetup_framed_camera(location=(0.18, -0.26, 0.14), target=(0.0, 0.0, 0.055), lens=55.0)",
        "teddy": "setup_studio_lighting(target=(0.0, 0.0, 0.95), scale=1.0)\nsetup_framed_camera(location=(0.0, -3.6, 1.35), target=(0.0, 0.0, 0.95), lens=50.0)",
        "cartoon_character": "setup_studio_lighting(target=(0.0, 0.0, 0.92), scale=0.95)\nsetup_framed_camera(location=(0.65, -2.55, 1.05), target=(0.0, 0.0, 0.92), lens=50.0)",
        "adaptive_character": (
            "setup_studio_lighting(target=(0.0, 0.0, 0.68), scale=0.85)\nsetup_framed_camera(location=(0.45, -2.15, 0.78), target=(0.0, 0.0, 0.68), lens=50.0)"
            if is_chibi
            else "setup_studio_lighting(target=(0.0, 0.0, 0.92), scale=0.95)\nsetup_framed_camera(location=(0.65, -2.55, 1.05), target=(0.0, 0.0, 0.92), lens=50.0)"
        ),
    }[builder_key]

    so = f"scale_override={list(scale_override)}" if scale_override else "scale_override=None"
    call_fn = {
        "house": "build_modern_two_storey_house()",
        "chair": "build_wooden_chair()",
        "mug": "build_ceramic_mug()",
        "teddy": "build_plush_teddy_bear()",
        "cartoon_character": "build_cartoon_character()",
        "adaptive_character": f"build_adaptive_character(stage_a_only=False, {so})",
    }[builder_key]

    extra_builder = ""
    if builder_key == "adaptive_character" and modelling_plan:
        extra_builder = build_adaptive_character_py(modelling_plan)
    elif builder_key == "cartoon_character" and char_spec:
        extra_builder = build_cartoon_character_py(char_spec)

    mv_arg = json.dumps(str(multiview_prefix.resolve())) if multiview_prefix else "None"
    cam_tgt = "(0.0, 0.0, 0.68)" if (builder_key == "adaptive_character" and is_chibi) else "(0.0, 0.0, 0.92)"
    cam_dist = "2.15" if (builder_key == "adaptive_character" and is_chibi) else "2.5"

    showcase = '''
if not bpy.app.background and bpy.context.window_manager and bpy.context.window_manager.windows:
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    if area:
        space = next((s for s in area.spaces if s.type == "VIEW_3D"), None)
        if space:
            space.shading.type = "MATERIAL"
        reg = next((r for r in area.regions if r.type == "WINDOW"), None)
        if reg:
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
                try:
                    bpy.ops.view3d.view_all(center=True)
                except Exception:
                    pass
'''

    return "\n".join(
        [
            "import json, math",
            "from pathlib import Path",
            "import bpy, bmesh",
            "from mathutils import Vector",
            GEOMETRY_HELPERS_PY,
            MATERIAL_HELPERS_PY,
            TEXTURE_HELPERS_PY,
            ARCHITECTURAL_HOUSE_PY,
            WOODEN_CHAIR_PY,
            CERAMIC_MUG_PY,
            CHARACTER_TEDDY_PY,
            extra_builder,
            LIGHTING_HELPERS_PY,
            CAMERA_HELPERS_PY,
            EXPORT_HELPERS_PY,
            "clean_scene()",
            call_fn,
            cam_and_light,
            f"save_and_export_all({json.dumps(str(blend_path.resolve()))}, {json.dumps(str(glb_path.resolve()))}, {json.dumps(str(render_path.resolve()))}, {json.dumps(str(report_json_path.resolve()))}, multiview_prefix={mv_arg}, cam_target={cam_tgt}, cam_dist={cam_dist})",
            showcase,
        ]
    )


async def run_teddy_3d_pipeline(
    project_name: str,
    prompt: str,
    image_paths: list[str],
    detail_level: str,
    workspace: Path,
    active_llm: str,
    vision_model: str,
    fallback_llm: str,
    visible_blender: bool = True,
    ollama_base_url: str = "http://127.0.0.1:11434",
    stage_cb: Optional[Callable[[str, str], None]] = None,
) -> dict[str, Any]:
    """Execute the 11-stage specialised 3D modelling pipeline."""
    t0 = time.monotonic()
    for sub in ("references", "specifications", "scripts", "blender", "exports", "renders", "logs", "reports"):
        (workspace / sub).mkdir(parents=True, exist_ok=True)

    blend_path = workspace / "blender" / "teddy_final.blend"
    glb_path = workspace / "exports" / "teddy_final.glb"
    render_path = workspace / "renders" / "teddy_final.png"
    multiview_prefix = workspace / "renders" / "teddy"
    analysis_path = workspace / "specifications" / "character_analysis.json"
    plan_path = workspace / "specifications" / "modelling_plan.json"
    log_path = workspace / "logs" / "modelling_log.txt"
    report_json_path = workspace / "reports" / "blender_exec.json"
    quality_json_path = workspace / "reports" / "quality_report.json"
    report_md_path = workspace / "reports" / "quality_report.md"
    script_path = workspace / "scripts" / "build_model.py"

    log_lines: list[str] = []

    def _emit(stage: str, msg: str) -> None:
        log_lines.append(f"[{stage}] {msg}")
        if stage_cb:
            stage_cb(stage, msg)

    provider = OllamaProvider(ollama_base_url)

    # STAGE 1: Visual Intelligence Agent (CV + Vision LLM)
    _emit("analysing", "Running TEDDY Visual Intelligence Agent (CV segmentation, proportions, colours + Vision LLM)...")
    vis_agent = TeddyVisualIntelligenceAgent(provider, vision_model, fallback_llm)
    ref_img_path = Path(image_paths[0]) if image_paths else None
    cutout_path = (workspace / "references" / "foreground_cutout.png") if ref_img_path else None
    vis_spec, _ = await vis_agent.analyse_image(ref_img_path, prompt, cutout_path=cutout_path)
    analysis_path.write_text(vis_spec.model_dump_json(indent=2), encoding="utf-8")

    # STAGE 2: 3D Modelling Planner & Skill Routing
    _emit("planning", f"Planning 3D hierarchy for {vis_spec.object_name} ({vis_spec.category})...")
    mod_plan = build_modelling_plan(vis_spec)
    plan_path.write_text(mod_plan.model_dump_json(indent=2), encoding="utf-8")
    routed_skills = route_task_to_skills(f"{prompt} {vis_spec.object_name}", mod_plan.strategy)
    _emit("planning", f"Selected skills: {', '.join(routed_skills['skill_ids'])}")

    builder_key = _select_specialised_builder(prompt, vis_spec)

    if builder_key:
        _emit("modelling", f"Building {mod_plan.strategy} geometry ({builder_key}) in Blender...")
        script_src = _build_specialised_script(
            builder_key,
            blend_path,
            glb_path,
            render_path,
            report_json_path,
            modelling_plan=mod_plan,
            multiview_prefix=multiview_prefix,
        )
        script_path.write_text(script_src, encoding="utf-8")
        blender_rep = execute_blender_python_file(
            script_path=script_path,
            report_json_path=report_json_path,
            visible=visible_blender,
            log_cb=lambda m: _emit("modelling", m),
        )
    elif image_paths:
        res_mc = 320 if detail_level.lower() in ("professional", "ultra") else 256
        _emit("modelling", f"Reconstructing 3D mesh from reference image via TripoSR GPU (res={res_mc})...")
        from ai_engine.image_to_3d.triposr_engine import open_glb_in_blender_and_save

        reconstruct_organic_mesh(Path(image_paths[0]), glb_path, resolution=res_mc, log_cb=lambda m: _emit("modelling", m))
        exe = blender_runner.get_executable()
        blender_rep = open_glb_in_blender_and_save(exe, glb_path, blend_path, render_path, report_json_path, visible=visible_blender)
    else:
        _emit("modelling", "Generating custom AI SceneSpec in Blender...")
        a3 = Agent3D(provider, active_llm, fallback_llm)
        scene_spec, _ = await a3.generate_spec(prompt, project_name, "realistic", detail_level)
        res = await blender_runner.execute_scene_spec(
            job_id="t3d",
            spec=scene_spec,
            workspace=workspace,
            visible=visible_blender,
            log_cb=lambda m: _emit("modelling", m),
        )
        if res.get("blend_path") and Path(res["blend_path"]).exists():
            Path(res["blend_path"]).replace(blend_path)
        if res.get("glb_path") and Path(res["glb_path"]).exists():
            Path(res["glb_path"]).replace(glb_path)
        if res.get("render_path") and Path(res["render_path"]).exists():
            Path(res["render_path"]).replace(render_path)
        blender_rep = {"success": True, "objects": [{"name": n, "vertices": 100, "materials": ["Mat"]} for n in res["report"]["objects_created"]]}

    _emit("quality_checking", "Running Quality Inspection (Silhouette IoU, Proportions, Colour, SSIM, blender-asset-qa)...")
    qa_tool_res = None
    if blend_path.exists():
        try:
            qa_tool_res = run_blender_skill_tool("qa_check", blend_path=blend_path, timeout_sec=45.0)
        except Exception:
            qa_tool_res = None

    front_render = workspace / "renders" / "teddy_front.png"
    compare_target = front_render if front_render.exists() else render_path
    visual_eval = None
    if ref_img_path and compare_target.exists():
        visual_eval = await compare_render_with_reference(provider, vision_model, ref_img_path, compare_target)
        # PHASE 9: Automatic Refinement Pass if proportion/silhouette score is low on adaptive character
        if (
            builder_key == "adaptive_character"
            and isinstance(visual_eval, dict)
            and visual_eval.get("proportion_accuracy", 100) < 75.0
        ):
            _emit("refining", f"Proportion accuracy {visual_eval.get('proportion_accuracy')}% < 75%; running automatic refinement pass...")
            script_src = _build_specialised_script(
                builder_key,
                blend_path,
                glb_path,
                render_path,
                report_json_path,
                modelling_plan=mod_plan,
                multiview_prefix=multiview_prefix,
                scale_override=(1.10, 0.96),
            )
            script_path.write_text(script_src, encoding="utf-8")
            blender_rep = execute_blender_python_file(script_path, report_json_path, visible=visible_blender)
            visual_eval = await compare_render_with_reference(provider, vision_model, ref_img_path, compare_target)

    elapsed = time.monotonic() - t0
    q_rep = generate_quality_report(
        project_name=project_name,
        strategy=mod_plan.strategy,
        blender_report=blender_rep,
        blend_path=blend_path,
        glb_path=glb_path,
        render_path=render_path,
        report_md_path=report_md_path,
        elapsed_sec=elapsed,
        visual_eval=visual_eval,
        report_json_path=quality_json_path,
    )
    log_path.write_text("\n".join(log_lines), encoding="utf-8")
    record_learning_entry(
        project_name=project_name,
        strategy=mod_plan.strategy,
        selected_skills=routed_skills["skill_ids"],
        quality_report=q_rep,
        techniques_used=[mod_plan.hierarchy.technique],
    )

    return {
        "object_spec": vis_spec.model_dump(),
        "strategy": mod_plan.model_dump(),
        "selected_skills": routed_skills["skill_ids"],
        "qa_check": qa_tool_res,
        "quality_report": q_rep,
        "blend_path": str(blend_path),
        "glb_path": str(glb_path),
        "render_path": str(render_path),
        "elapsed_sec": round(elapsed, 2),
    }
