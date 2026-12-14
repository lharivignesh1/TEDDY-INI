# Model Optimisation & Export Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Optimisation
- Keep subdivision render levels <= 2–3 for responsive viewport and fast `.glb` export.
- Remove unused orphan meshes and materials before final save.

## Exports
- Always save native editable `.blend` first (`bpy.ops.wm.save_as_mainfile`).
- Export `.glb` (`bpy.ops.export_scene.gltf(export_format='GLB')`) for web/Three.js preview.
- Render `.png` preview (`1024x1024`) using `BLENDER_EEVEE_NEXT` / `BLENDER_EEVEE`.
