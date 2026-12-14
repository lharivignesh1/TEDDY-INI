"""Local GPU Image-to-3D reconstruction using Stability AI / TripoSR (MIT License)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
from PIL import Image

TRIPOSR_DIR = Path(__file__).resolve().parent / "TripoSR"


def _remove_background_ai(img: Image.Image, log_cb: Optional[Callable[[str], None]] = None) -> Image.Image:
    """Remove background using local GPU briaai/RMBG-1.4, falling back to border heuristic."""
    try:
        from transformers import PreTrainedModel, pipeline
        import torch

        orig_prop = getattr(PreTrainedModel, "all_tied_weights_keys", None)
        if orig_prop is None or not isinstance(orig_prop, property):
            PreTrainedModel.all_tied_weights_keys = property(
                lambda self: getattr(self, "_teddy_tied", {}),
                lambda self, v: setattr(self, "_teddy_tied", v),
            )
        try:
            dev = 0 if torch.cuda.is_available() else -1
            if log_cb:
                log_cb("Removing background with briaai/RMBG-1.4...")
            pipe = pipeline("image-segmentation", model="briaai/RMBG-1.4", trust_remote_code=True, device=dev)
            out = pipe(img.convert("RGB"))
            if isinstance(out, Image.Image):
                return out.convert("RGBA")
        finally:
            if orig_prop is not None:
                PreTrainedModel.all_tied_weights_keys = orig_prop
    except Exception as exc:
        if log_cb:
            log_cb(f"RMBG-1.4 fallback to border removal ({exc})")

    rgba = img.convert("RGBA")
    arr = np.array(rgba)
    corners = np.array([arr[0, 0, :3], arr[0, -1, :3], arr[-1, 0, :3], arr[-1, -1, :3]], dtype=np.float32)
    bg = corners.mean(axis=0)
    if np.std(corners) < 18.0:
        dist = np.linalg.norm(arr[:, :, :3].astype(np.float32) - bg, axis=2)
        mask = dist > 26.0
        arr[:, :, 3] = np.where(mask, 255, 0)
        return Image.fromarray(arr, mode="RGBA")
    return rgba


def reconstruct_glb_from_image(
    image_path: Path,
    output_glb: Path,
    mc_resolution: int = 256,
    log_cb: Optional[Callable[[str], None]] = None,
) -> Path:
    """Reconstruct a textured 3D .glb mesh from a single reference image using TripoSR on CUDA."""
    import torch

    if str(TRIPOSR_DIR) not in sys.path:
        sys.path.insert(0, str(TRIPOSR_DIR))

    # Provide skimage marching_cubes shim if torchmcubes is not compiled
    if "torchmcubes" not in sys.modules:
        import types
        from skimage.measure import marching_cubes as sk_mc

        shim = types.ModuleType("torchmcubes")

        def _marching_cubes(volume: torch.Tensor, level: float):
            vol_np = volume.detach().cpu().numpy()
            verts, faces, _, _ = sk_mc(vol_np, level=float(level))
            return torch.from_numpy(verts.copy()).float(), torch.from_numpy(faces.copy()).long()

        shim.marching_cubes = _marching_cubes  # type: ignore[attr-defined]
        sys.modules["torchmcubes"] = shim

    if "rembg" not in sys.modules:
        import types

        rembg_shim = types.ModuleType("rembg")
        rembg_shim.remove = lambda im, *a, **kw: _remove_background_ai(im, log_cb)  # type: ignore[attr-defined]
        sys.modules["rembg"] = rembg_shim

    from huggingface_hub import hf_hub_download
    from omegaconf import OmegaConf
    from tsr.system import TSR
    from tsr.utils import resize_foreground

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    if log_cb:
        log_cb(f"Loading TripoSR Image-to-3D model on {device}...")

    config_path = hf_hub_download(repo_id="stabilityai/TripoSR", filename="config.yaml")
    weight_path = hf_hub_download(repo_id="stabilityai/TripoSR", filename="model.ckpt")
    cfg = OmegaConf.load(config_path)
    OmegaConf.resolve(cfg)
    model = TSR(cfg)
    ckpt = torch.load(weight_path, map_location="cpu")

    # Remap transformers 4.x ViT keys to transformers 5.x ViT keys
    remapped: dict[str, Any] = {}
    for k, v in ckpt.items():
        nk = k
        if nk.startswith("image_tokenizer.model.encoder.layer."):
            nk = nk.replace("image_tokenizer.model.encoder.layer.", "image_tokenizer.model.layers.")
            nk = nk.replace(".attention.attention.query.", ".attention.q_proj.")
            nk = nk.replace(".attention.attention.key.", ".attention.k_proj.")
            nk = nk.replace(".attention.attention.value.", ".attention.v_proj.")
            nk = nk.replace(".attention.output.dense.", ".attention.o_proj.")
            nk = nk.replace(".intermediate.dense.", ".mlp.fc1.")
            nk = nk.replace(".output.dense.", ".mlp.fc2.")
        remapped[nk] = v
    model.load_state_dict(remapped, strict=True)
    model.renderer.set_chunk_size(8192)
    model.to(device)

    with Image.open(image_path) as raw_img:
        fg = _remove_background_ai(raw_img, log_cb)
        fg_path = image_path.parent / f"{image_path.stem}_nobg.png"
        fg.save(fg_path, format="PNG")
        image = resize_foreground(fg, 0.85)
        img_np = np.array(image).astype(np.float32) / 255.0
        img_np = img_np[:, :, :3] * img_np[:, :, 3:4] + (1.0 - img_np[:, :, 3:4]) * 0.5
        proc_img = Image.fromarray((img_np * 255.0).astype(np.uint8))

    if log_cb:
        log_cb("Reconstructing 3D geometry & vertex colors from reference image...")

    with torch.no_grad():
        scene_codes = model([proc_img], device=device)
        meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=mc_resolution)

    output_glb.parent.mkdir(parents=True, exist_ok=True)
    meshes[0].export(str(output_glb))
    if log_cb:
        log_cb(f"Exported 3D mesh: {output_glb.name}")
    return output_glb


def open_glb_in_blender_and_save(
    blender_exe: str,
    glb_path: Path,
    blend_path: Path,
    render_path: Path,
    report_path: Path,
    visible: bool = True,
) -> dict[str, Any]:
    """Import reconstructed GLB into Blender, orient Z-up, set vertex-color material, save .blend, and render."""
    import time

    script_path = blend_path.parent.parent / "scripts" / "import_triposr.py"
    script_path.parent.mkdir(parents=True, exist_ok=True)
    if report_path.exists():
        report_path.unlink()

    paths_json = json.dumps(
        json.dumps(
            {
                "glb_path": str(glb_path.resolve()),
                "blend_path": str(blend_path.resolve()),
                "render_path": str(render_path.resolve()),
                "report_path": str(report_path.resolve()),
            }
        )
    )

    script = f'''import json, math
from pathlib import Path
import bpy
from mathutils import Euler, Vector

PATHS = json.loads({paths_json})
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.import_scene.gltf(filepath=PATHS["glb_path"])
mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
for o in mesh_objs:
    for poly in o.data.polygons:
        poly.use_smooth = True
    # Ensure vertex colors + micro-surface bump are wired to Principled BSDF
    if o.data.color_attributes:
        mat = bpy.data.materials.new("TripoSR_Realistic_Material")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        vcol = nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = o.data.color_attributes[0].name
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 45.0
        noise.inputs["Detail"].default_value = 6.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.48
            links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        o.data.materials.clear()
        o.data.materials.append(mat)

# 3-Point Studio Lighting & World
for lname, ltype, loc, energy in [
    ("KeyLight", "AREA", (2.8, -3.2, 3.6), 160.0),
    ("FillLight", "AREA", (-2.6, -2.4, 2.0), 80.0),
    ("RimLight", "SPOT", (0.4, 3.0, 2.8), 140.0),
]:
    ldata = bpy.data.lights.new(lname, type=ltype)
    ldata.energy = energy
    lobj = bpy.data.objects.new(lname, ldata)
    lobj.location = loc
    lobj.rotation_euler = (Vector((0,0,0)) - lobj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lobj)

if bpy.context.scene.world is None:
    bpy.context.scene.world = bpy.data.worlds.new("TeddyWorld")
bpy.context.scene.world.use_nodes = True
bg = bpy.context.scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    bg.inputs["Strength"].default_value = 0.6

cdata = bpy.data.cameras.new("MainCamera")
cdata.lens = 50.0
cobj = bpy.data.objects.new("MainCamera", cdata)
cobj.location = (0.0, -2.4, 0.75)
cobj.rotation_euler = (Vector((0,0,0)) - cobj.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.scene.collection.objects.link(cobj)
bpy.context.scene.camera = cobj

bpy.ops.wm.save_as_mainfile(filepath=PATHS["blend_path"])
bpy.ops.export_scene.gltf(filepath=PATHS["glb_path"], export_format="GLB")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.filepath = PATHS["render_path"]
bpy.ops.render.render(write_still=True)

if not bpy.app.background and bpy.context.window_manager.windows:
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

obj_report = [
    {{"name": o.name, "vertices": len(o.data.vertices), "materials": [m.name for m in o.data.materials]}}
    for o in mesh_objs
]
Path(PATHS["report_path"]).write_text(json.dumps({{"success": True, "objects": obj_report}}), encoding="utf-8")
'''
    script_path.write_text(script, encoding="utf-8")
    cmd = [blender_exe] + ([] if visible else ["--background"]) + ["--python", str(script_path)]
    proc = subprocess.Popen(cmd)
    deadline = time.monotonic() + 90.0
    while time.monotonic() < deadline:
        if report_path.exists() and report_path.stat().st_size > 0:
            break
        if proc.poll() is not None:
            break
        time.sleep(0.4)
    return json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {"success": False}
