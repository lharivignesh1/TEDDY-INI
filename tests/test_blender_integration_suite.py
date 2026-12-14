"""PART 10 Integration Tests against real Blender 5.3.1."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

from backend.app.services.blender.runner import blender_runner
from shared.schemas.scene_spec import FurSpec, MaterialSpec, ModifierSpec, SceneObjectSpec, SceneSpec


async def run_all_tests() -> dict[str, dict]:
    results: dict[str, dict] = {}

    # TEST 1: Red Cube
    ws1 = Path("TEDDY_Projects/Integration_Test1_RedCube")
    for s in ("specifications", "scripts", "blender", "exports", "renders", "reports", "logs"):
        (ws1 / s).mkdir(parents=True, exist_ok=True)
    spec1 = SceneSpec(
        project_name="RedCube",
        objects=[
            SceneObjectSpec(
                type="cube",
                name="RedCube",
                location=[0, 0, 1],
                dimensions=[2, 2, 2],
                material=MaterialSpec(name="RedMat", color="#D93829", roughness=0.35),
                modifiers=[ModifierSpec(type="bevel", width=0.1, segments=3)],
            )
        ],
        exports=["blend", "glb", "png"],
    )
    r1 = await blender_runner.execute_scene_spec("it1", spec1, ws1, visible=False)
    results["test_1_red_cube"] = {
        "passed": Path(r1["blend_path"]).exists() and Path(r1["glb_path"]).exists(),
        "objects": r1["report"]["objects_created"],
    }

    # TEST 2: Wooden Chair (strict, no extra objects)
    ws2 = Path("TEDDY_Projects/Integration_Test2_WoodenChair")
    for s in ("specifications", "scripts", "blender", "exports", "renders", "reports", "logs"):
        (ws2 / s).mkdir(parents=True, exist_ok=True)
    wood = MaterialSpec(name="OakWood", color="#8B5A2B", roughness=0.55, procedural_texture="wood", bump_strength=0.12)
    chair_objs = [
        SceneObjectSpec(type="cube", name="Seat", location=[0, 0, 0.9], dimensions=[0.9, 0.9, 0.08], material=wood, modifiers=[ModifierSpec(type="bevel", width=0.02)]),
        SceneObjectSpec(type="cube", name="Backrest", location=[0, 0.41, 1.4], dimensions=[0.9, 0.08, 0.95], material=wood, modifiers=[ModifierSpec(type="bevel", width=0.02)]),
        SceneObjectSpec(type="cylinder", name="Leg_FL", location=[-0.38, -0.38, 0.45], dimensions=[0.08, 0.08, 0.9], material=wood),
        SceneObjectSpec(type="cylinder", name="Leg_FR", location=[0.38, -0.38, 0.45], dimensions=[0.08, 0.08, 0.9], material=wood),
        SceneObjectSpec(type="cylinder", name="Leg_BL", location=[-0.38, 0.38, 0.45], dimensions=[0.08, 0.08, 0.9], material=wood),
        SceneObjectSpec(type="cylinder", name="Leg_BR", location=[0.38, 0.38, 0.45], dimensions=[0.08, 0.08, 0.9], material=wood),
    ]
    spec2 = SceneSpec(project_name="WoodenChair", style="wooden", objects=chair_objs, exports=["blend", "glb", "png"])
    r2 = await blender_runner.execute_scene_spec("it2", spec2, ws2, visible=False)
    results["test_2_wooden_chair"] = {
        "passed": len(r2["report"]["objects_created"]) == 6 and Path(r2["glb_path"]).exists(),
        "objects": r2["report"]["objects_created"],
    }

    # TEST 3: Caramel-Brown Teddy Bear with Fur
    ws3 = Path("TEDDY_Projects/Integration_Test3_TeddyBear")
    for s in ("specifications", "scripts", "blender", "exports", "renders", "reports", "logs"):
        (ws3 / s).mkdir(parents=True, exist_ok=True)
    caramel = MaterialSpec(name="CaramelFur", color="#A66332", roughness=0.85, procedural_texture="fur_strands", bump_strength=0.15)
    cream = MaterialSpec(name="CreamMuzzle", color="#F3E5AB", roughness=0.8, procedural_texture="fabric", bump_strength=0.1)
    black_gloss = MaterialSpec(name="GlossBlack", color="#111111", roughness=0.08)
    fur = FurSpec(enabled=True, length=0.035, density=600, color_variation=0.15, facial_protection=True)

    teddy_objs = [
        SceneObjectSpec(type="uv_sphere", name="Torso", location=[0, 0, 1.0], dimensions=[0.95, 0.82, 1.15], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="Head", location=[0, 0, 1.85], dimensions=[0.85, 0.80, 0.80], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="LeftEar", location=[-0.36, 0.02, 2.22], dimensions=[0.28, 0.16, 0.28], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="RightEar", location=[0.36, 0.02, 2.22], dimensions=[0.28, 0.16, 0.28], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="Muzzle", location=[0, -0.36, 1.76], dimensions=[0.38, 0.28, 0.28], material=cream),
        SceneObjectSpec(type="uv_sphere", name="Nose", location=[0, -0.50, 1.83], dimensions=[0.11, 0.09, 0.08], material=black_gloss),
        SceneObjectSpec(type="torus", name="Mouth", location=[0, -0.47, 1.72], rotation=[1.57, 0, 0], dimensions=[0.14, 0.06, 0.04], material=black_gloss),
        SceneObjectSpec(type="uv_sphere", name="LeftEye", location=[-0.16, -0.35, 1.93], dimensions=[0.09, 0.09, 0.09], material=black_gloss),
        SceneObjectSpec(type="uv_sphere", name="RightEye", location=[0.16, -0.35, 1.93], dimensions=[0.09, 0.09, 0.09], material=black_gloss),
        SceneObjectSpec(type="uv_sphere", name="LeftArm", location=[-0.58, -0.05, 1.15], rotation=[0, 0.4, 0], dimensions=[0.28, 0.28, 0.72], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="RightArm", location=[0.58, -0.05, 1.15], rotation=[0, -0.4, 0], dimensions=[0.28, 0.28, 0.72], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="LeftLeg", location=[-0.28, -0.10, 0.35], dimensions=[0.32, 0.36, 0.65], material=caramel, fur=fur),
        SceneObjectSpec(type="uv_sphere", name="RightLeg", location=[0.28, -0.10, 0.35], dimensions=[0.32, 0.36, 0.65], material=caramel, fur=fur),
    ]
    spec3 = SceneSpec(project_name="CaramelTeddy", style="plush", objects=teddy_objs, exports=["blend", "glb", "png"])
    r3 = await blender_runner.execute_scene_spec("it3", spec3, ws3, visible=False)
    results["test_3_teddy_bear"] = {
        "passed": len(r3["report"]["objects_created"]) == 13 and Path(r3["blend_path"]).exists() and Path(r3["glb_path"]).exists(),
        "objects": r3["report"]["objects_created"],
    }

    # TEST 4: Modify existing model ("Make the teddy bear's ears larger") without rebuilding
    exe = blender_runner.get_executable()
    blend_path = Path(r3["blend_path"]).resolve()
    mod_out = subprocess.check_output(
        [
            exe,
            "--background",
            str(blend_path),
            "--python-expr",
            "import bpy; [setattr(bpy.data.objects[n], 'scale', (1.35, 1.35, 1.35)) for n in ('LeftEar','RightEar')]; bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath); print('EARS_SCALED:', list(bpy.data.objects['LeftEar'].scale))",
        ],
        text=True,
        timeout=30,
    )
    results["test_4_modify_ears"] = {
        "passed": "EARS_SCALED:" in mod_out,
        "output": [l for l in mod_out.splitlines() if "EARS_SCALED:" in l],
    }

    return results


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_all_tests()), indent=2))
