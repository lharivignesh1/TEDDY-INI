"""End-to-end Shinchan Benchmark Test for TEDDY Reference-to-3D Pipeline."""

from __future__ import annotations

import asyncio
from pathlib import Path

from teddy_3d_engine.scene_assembler import run_teddy_3d_pipeline


def test_shinchan_reference_to_3d_benchmark(tmp_path: Path):
    ref_img = Path(
        r"C:\Users\lhari\OneDrive\Apps\Desktop\Teddy INI\TEDDY_Projects\Shinchan_b406beda\references\41LkycW2LLL._AC_UF894,1000_QL80_.jpg"
    )
    assert ref_img.exists(), f"Reference image missing: {ref_img}"

    project_dir = tmp_path / "Shinchan_Benchmark"
    result = asyncio.run(
        run_teddy_3d_pipeline(
            project_name="Shinchan_Benchmark",
            prompt="Create a realistic 3D model matching the uploaded reference image.",
            image_paths=[str(ref_img)],
            detail_level="Professional",
            workspace=project_dir,
            active_llm="teddy-creative:latest",
            vision_model="teddy-creative:latest",
            fallback_llm="ornith-1.5:9b",
            visible_blender=False,
        )
    )

    assert Path(result["blend_path"]).exists()
    assert Path(result["glb_path"]).exists()
    assert Path(result["render_path"]).exists()

    expected_files = [
        project_dir / "blender" / "teddy_final.blend",
        project_dir / "exports" / "teddy_final.glb",
        project_dir / "renders" / "teddy_final.png",
        project_dir / "renders" / "teddy_front.png",
        project_dir / "renders" / "teddy_side.png",
        project_dir / "renders" / "teddy_three_quarter.png",
        project_dir / "specifications" / "character_analysis.json",
        project_dir / "specifications" / "modelling_plan.json",
        project_dir / "reports" / "quality_report.json",
        project_dir / "logs" / "modelling_log.txt",
    ]
    for f in expected_files:
        assert f.exists(), f"Missing deliverable: {f}"
        assert f.stat().st_size > 0, f"Empty deliverable: {f}"
