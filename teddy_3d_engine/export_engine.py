"""Export Engine helpers embedded into Blender execution scripts (multi-view + GLB + BLEND)."""

EXPORT_HELPERS_PY = '''
def save_and_export_all(blend_path, glb_path, render_path, report_json_path, multiview_prefix=None, cam_target=(0.0, 0.0, 0.9), cam_dist=2.8):
    Path(blend_path).parent.mkdir(parents=True, exist_ok=True)
    Path(glb_path).parent.mkdir(parents=True, exist_ok=True)
    Path(render_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_json_path).parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    win = bpy.context.window_manager.windows[0] if bpy.context.window_manager and bpy.context.window_manager.windows else None
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None) if win else None
    if win and area:
        with bpy.context.temp_override(window=win, screen=win.screen, area=area):
            bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB")
    else:
        bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB")

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.filepath = str(render_path)
    bpy.ops.render.render(write_still=True)

    rendered_views = [str(render_path)]
    if multiview_prefix and scene.camera:
        cobj = scene.camera
        tgt = Vector(cam_target)
        views = {
            "front": (0.0, -cam_dist, tgt.z),
            "side": (cam_dist, 0.0, tgt.z),
            "three_quarter": (cam_dist * 0.65, -cam_dist * 0.78, tgt.z + cam_dist * 0.22),
        }
        for vname, vloc in views.items():
            cobj.location = Vector(vloc)
            cobj.rotation_euler = (tgt - cobj.location).to_track_quat("-Z", "Y").to_euler()
            out_v = f"{multiview_prefix}_{vname}.png"
            scene.render.filepath = out_v
            scene.render.resolution_x = 768
            scene.render.resolution_y = 768
            bpy.ops.render.render(write_still=True)
            rendered_views.append(out_v)

    mesh_report = []
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE"):
            vcount = len(o.data.vertices) if o.type == "MESH" else 32
            mesh_report.append({"name": o.name, "vertices": vcount, "materials": [m.name for m in o.data.materials]})

    Path(report_json_path).write_text(
        json.dumps({"success": True, "objects": mesh_report, "rendered_views": rendered_views}, indent=2),
        encoding="utf-8",
    )
'''
