"""Live Blender 5.3 integration test (Test 4: Red Cube with Rounded Edges)."""

from __future__ import annotations

import asyncio
from pathlib import Path

from backend.app.services.blender.runner import blender_runner
from shared.schemas.scene_spec import MaterialSpec, ModifierSpec, SceneObjectSpec, SceneSpec


async def run_blender_test() -> None:
    workspace = Path("TEDDY_Projects/Test_RedCube_Live")
    for sub in ("specifications", "scripts", "blender", "exports", "renders", "reports", "logs"):
        (workspace / sub).mkdir(parents=True, exist_ok=True)

    spec = SceneSpec(
        project_name="RedCube",
        style="stylized",
        detail_level="basic",
        objects=[
            SceneObjectSpec(
                type="cube",
                name="RedCube",
                location=[0.0, 0.0, 1.0],
                dimensions=[2.0, 2.0, 2.0],
                material=MaterialSpec(name="RedMat", color="#D93829", roughness=0.35),
                modifiers=[ModifierSpec(type="bevel", width=0.12, segments=4)],
            )
        ],
        exports=["blend", "glb", "png"],
    )

    res = await blender_runner.execute_scene_spec(
        job_id="live_test_01",
        spec=spec,
        workspace=workspace,
        visible=False,
        log_cb=print,
    )
    print("Blender Result:", res)
    assert res["blend_path"] and Path(res["blend_path"]).exists()
    assert res["glb_path"] and Path(res["glb_path"]).exists()
    assert res["render_path"] and Path(res["render_path"]).exists()
    print("ALL BLENDER OUTPUTS VERIFIED!")


if __name__ == "__main__":
    asyncio.run(run_blender_test())
