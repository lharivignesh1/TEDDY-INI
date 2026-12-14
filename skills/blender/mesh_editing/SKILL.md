# Mesh Topology, UV Mapping & Scene Inspection Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Mesh Quality & Cleanup
- Verify manifold geometry, consistent outward normals, and zero-area faces.
- Apply object scale before UV unwrapping or beveling.
- Unwrap UVs (`Smart UV Project` or seam-based unwrap) when applying image textures.

## Scene Inspection Checklist
- Inspect `front`, `side`, `back`, and `three_quarter` views (`Numpad 1`, `Numpad 3`, `Ctrl+Numpad 1`).
- Check for floating/disconnected parts, z-fighting, or unintended leftover default objects (`Cube`, `Light` duplicates).
