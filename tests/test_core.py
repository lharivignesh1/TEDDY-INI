"""Core unit and integration tests for TEDDY."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_engine.agents.agents import _extract_json
from ai_engine.agents.desktop_planner import DesktopModellingPlanner
from ai_engine.providers.ollama_provider import OllamaProvider
from backend.app.main import app
from backend.app.services.creation_2d.engine import export_2d_composition, render_svg
from blender_engine.core.script_generator import generate_blender_script
from shared.schemas.desktop_plan import ReferenceComponentSpec, ReferenceSpecification
from shared.schemas.scene_spec import Composition2DSpec, Element2DSpec, SceneObjectSpec, SceneSpec
from training.datasets.dataset_manager import export_jsonl_dataset


def test_scene_spec_validation_rejects_unsafe_names():
    with pytest.raises(ValueError):
        SceneObjectSpec(type="cube", name="bad; rm -rf /")


def test_scene_spec_validation_rejects_out_of_bounds_coords():
    with pytest.raises(ValueError):
        SceneObjectSpec(type="cube", name="FarCube", location=[999.0, 0.0, 0.0])


def test_blender_script_generation_contains_spec_and_paths(tmp_path: Path):
    spec = SceneSpec(
        project_name="RedCubeTest",
        objects=[
            SceneObjectSpec(
                type="cube",
                name="RedCube",
                dimensions=[2.0, 2.0, 2.0],
                material="red",
                modifiers=[{"type": "bevel", "width": 0.1, "segments": 3}],
            )
        ],
    )
    script = generate_blender_script(
        spec=spec,
        blend_path=tmp_path / "RedCubeTest.blend",
        glb_path=tmp_path / "RedCubeTest.glb",
        render_path=tmp_path / "preview.png",
        report_path=tmp_path / "report.json",
    )
    assert "RedCube" in script
    assert "bpy.ops.wm.save_as_mainfile" in script
    assert "bpy.ops.export_scene.gltf" in script
    assert "BEVEL" in script


def test_2d_engine_svg_and_png_export(tmp_path: Path):
    spec = Composition2DSpec(
        title="Energy Conservation Poster",
        width=800,
        height=600,
        background="#0F172A",
        elements=[
            Element2DSpec(type="rect", id="card", x=40, y=40, width=720, height=520, fill="#1E293B", border_radius=24),
            Element2DSpec(type="circle", id="sun", cx=400, cy=200, r=60, fill="#FACC15"),
            Element2DSpec(type="text", id="headline", x=400, y=360, text="Save Energy Today", font_size=42, fill="#F8FAFC", text_anchor="middle"),
        ],
        exports=["svg", "png"],
    )
    svg = render_svg(spec)
    assert "<svg" in svg
    assert "Save Energy Today" in svg

    outputs = export_2d_composition(spec, tmp_path, stem="energy_poster")
    assert len(outputs) == 2
    for p in outputs:
        assert p.exists() and p.stat().st_size > 0


def test_training_dataset_export_requires_consent(tmp_path: Path):
    records = [
        {"prompt": "Private unapproved", "structured_output": {"mode": "3d"}, "approved_by_user": False},
        {"prompt": "Create a red cube", "structured_output": {"mode": "3d", "objects": []}, "approved_by_user": True},
        {"prompt": "Create a red cube", "structured_output": {"mode": "3d", "objects": []}, "approved_by_user": True},
    ]
    res = export_jsonl_dataset(records, tmp_path)
    assert res["total_cleaned"] == 1
    train_lines = Path(res["train_path"]).read_text(encoding="utf-8").strip().splitlines()
    assert len(train_lines) == 1
    parsed = json.loads(train_lines[0])
    assert parsed["messages"][1]["content"] == "Create a red cube"


def test_extract_json_repairs_missing_commas():
    broken = '{\n  "mode": "3d"\n  "objects": [{"name": "A"}\n  {"name": "B"}]\n}'
    parsed = _extract_json(broken)
    assert parsed["mode"] == "3d"
    assert len(parsed["objects"]) == 2


def test_desktop_planner_compiles_wooden_chair_steps():
    ref = ReferenceSpecification(
        subject="Wooden Chair",
        reference_accurate=True,
        silhouette_summary="Four-legged wooden chair with flat seat and vertical backrest",
        overall_proportions="Standard dining chair",
        components=[
            ReferenceComponentSpec(name="Seat", shape_hint="cube", relative_size=[0.9, 0.9, 0.08], relative_position=[0, 0, 0.9], material_type="wood"),
            ReferenceComponentSpec(name="Backrest", shape_hint="cube", relative_size=[0.9, 0.08, 0.9], relative_position=[0, 0.41, 1.38], material_type="wood"),
        ],
    )
    planner = DesktopModellingPlanner(OllamaProvider(), "ornith-1.5:9b")
    plan = planner.compile_desktop_steps(ref)
    assert plan.reference_accurate is True
    actions = [s.action for s in plan.steps]
    assert "clear_default_scene" in actions
    assert "add_mesh" in actions
    assert "inspect_view" in actions
    assert "save_blend" in actions


def test_fastapi_health_and_project_lifecycle():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"

        # Create project
        cr = client.post(
            "/api/projects",
            json={"name": "Pytest_Cube", "mode": "3d_object", "style": "stylized", "prompt": "Red cube"},
        )
        assert cr.status_code == 200
        pid = cr.json()["id"]

        # List & get
        lr = client.get("/api/projects")
        assert any(p["id"] == pid for p in lr.json())

        gr = client.get(f"/api/projects/{pid}")
        assert gr.status_code == 200
        assert gr.json()["name"] == "Pytest_Cube"

        # Clean up
        dr = client.delete(f"/api/projects/{pid}")
        assert dr.status_code == 200


def test_visual_intelligence_and_planner_and_cv_metrics(tmp_path):
    """Verify CV visual metrics, modelling planner, and quantitative comparison metrics."""
    import numpy as np
    from PIL import Image
    from teddy_3d_engine.visual_intelligence import (
        extract_cv_visual_metrics,
        VisualAnalysisSpec,
        ComponentAnalysis,
    )
    from teddy_3d_engine.modelling_planner import build_modelling_plan
    from teddy_3d_engine.quality_inspector import compute_quantitative_cv_metrics

    # Create a synthetic reference image with transparent background and coloured silhouette
    img = Image.new("RGBA", (200, 300), (0, 0, 0, 0))
    arr = np.array(img)
    # Head (skin)
    arr[20:110, 60:140] = [245, 200, 168, 255]
    # Torso (red)
    arr[110:210, 65:135] = [210, 30, 30, 255]
    # Shorts (yellow)
    arr[210:260, 70:130] = [235, 210, 30, 255]
    ref_path = tmp_path / "ref.png"
    Image.fromarray(arr, "RGBA").save(ref_path)

    cv_metrics = extract_cv_visual_metrics(ref_path)
    assert cv_metrics["aspect_ratio"] > 0.2
    assert cv_metrics["symmetry_score"] > 0.8
    assert len(cv_metrics["region_colors"]) >= 3

    vis = VisualAnalysisSpec(
        object_name="Test Character",
        category="Cartoon character",
        overall_style="Stylized chibi cartoon",
        proportions={"head_to_body_ratio": 0.45, "head_width_ratio": 0.85, "body_width_ratio": 0.72},
        cv_metrics=cv_metrics,
        style_traits={
            "hair_style": "close_cropped",
            "eye_style": "black_with_white_highlight",
            "mouth_style": "open_oval",
            "clothing_bottom": "shorts",
            "has_socks": True,
        },
        components=[
            ComponentAnalysis(name="head", shape="Rounded chibi head", position="top", colour="#F5C8A8", material="skin"),
            ComponentAnalysis(name="upper_clothing", shape="T-shirt torso", position="center", colour="#D21E1E", material="fabric"),
        ],
    )
    plan = build_modelling_plan(vis)
    assert plan.object_name == "Test Character"
    assert plan.head_to_body_ratio == 0.45
    assert len(plan.hierarchy.children) >= 2

    # Identical image comparison should score very high across all quantitative metrics
    metrics = compute_quantitative_cv_metrics(ref_path, ref_path)
    assert metrics["silhouette_accuracy"] >= 90.0
    assert metrics["proportion_accuracy"] >= 90.0
    assert metrics["colour_accuracy"] >= 90.0
    assert metrics["structural_similarity"] >= 90.0
