"""Supporting Blender verification, material matching, and GLB/PNG export for Desktop Agent."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from shared.schemas.desktop_plan import ReferenceSpecification


def verify_and_export_blend(
    blender_exe: str,
    blend_path: Path,
    ref_spec: ReferenceSpecification,
    workspace: Path,
) -> dict[str, Any]:
    """Run supporting Blender Python inspection, material assignment, GLB/PNG export, and comparison report."""
    glb_path = (workspace / "exports" / f"{blend_path.stem}.glb").resolve()
    render_path = (workspace / "renders" / f"{blend_path.stem}_final.png").resolve()
    report_path = (workspace / "reports" / "comparison_report.json").resolve()
    helper_script = (workspace / "scripts" / "verify_and_export.py").resolve()

    glb_path.parent.mkdir(parents=True, exist_ok=True)
    render_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    helper_script.parent.mkdir(parents=True, exist_ok=True)

    ref_json = json.dumps(json.dumps(ref_spec.model_dump()))
    paths_json = json.dumps(
        json.dumps(
            {
                "blend_path": str(blend_path.resolve()),
                "glb_path": str(glb_path),
                "render_path": str(render_path),
                "report_path": str(report_path),
            }
        )
    )

    script = f'''import json
from pathlib import Path
import bpy
from mathutils import Vector

REF = json.loads({ref_json})
PATHS = json.loads({paths_json})

def hex_to_rgba(hex_str):
    h = hex_str.lstrip("#")
    if len(h) == 6:
        return (int(h[0:2], 16)/255.0, int(h[2:4], 16)/255.0, int(h[4:6], 16)/255.0, 1.0)
    return (0.6, 0.4, 0.25, 1.0)

mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
components = REF.get("components", [])

# Match materials to created mesh objects in creation order
for idx, obj in enumerate(mesh_objs):
    if idx < len(components):
        comp = components[idx]
        obj.name = comp["name"]
        mat = bpy.data.materials.new(name=f"{{comp['name']}}_Mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = hex_to_rgba(comp.get("color_hex", "#8B5A2B"))
            bsdf.inputs["Roughness"].default_value = float(comp.get("roughness", 0.6))
            bsdf.inputs["Metallic"].default_value = float(comp.get("metallic", 0.0))
        obj.data.materials.clear()
        obj.data.materials.append(mat)

# Ensure camera & light exist for final render verification
if not bpy.context.scene.camera:
    cdata = bpy.data.cameras.new("VerifyCam")
    cobj = bpy.data.objects.new("VerifyCam", cdata)
    cobj.location = (0.0, -5.5, 2.2)
    direction = Vector((0.0, 0.0, 0.8)) - cobj.location
    cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cobj)
    bpy.context.scene.camera = cobj

if not any(o.type == "LIGHT" for o in bpy.data.objects):
    ldata = bpy.data.lights.new("VerifyLight", type="AREA")
    ldata.energy = 350.0
    lobj = bpy.data.objects.new("VerifyLight", ldata)
    lobj.location = (4.0, -4.0, 5.0)
    direction = Vector((0.0, 0.0, 0.8)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lobj)

bpy.ops.wm.save_as_mainfile(filepath=PATHS["blend_path"])
bpy.ops.export_scene.gltf(filepath=PATHS["glb_path"], export_format="GLB")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.filepath = PATHS["render_path"]
bpy.ops.render.render(write_still=True)

report = {{
    "subject": REF.get("subject"),
    "reference_accurate": REF.get("reference_accurate", True),
    "mesh_objects": [
        {{"name": o.name, "vertices": len(o.data.vertices), "materials": [m.name for m in o.data.materials]}}
        for o in mesh_objs
    ],
    "expected_components": [c["name"] for c in components],
    "unintended_objects": [o.name for idx, o in enumerate(mesh_objs) if idx >= len(components)],
    "blend_path": PATHS["blend_path"],
    "glb_path": PATHS["glb_path"],
    "render_path": PATHS["render_path"],
}}
Path(PATHS["report_path"]).write_text(json.dumps(report, indent=2), encoding="utf-8")
'''
    helper_script.write_text(script, encoding="utf-8")

    subprocess.run(
        [blender_exe, "--background", str(blend_path), "--python", str(helper_script)],
        check=True,
        capture_output=True,
        text=True,
        timeout=90,
    )
    if report_path.exists():
        return json.loads(report_path.read_text(encoding="utf-8"))
    return {"blend_path": str(blend_path), "glb_path": str(glb_path), "render_path": str(render_path)}
