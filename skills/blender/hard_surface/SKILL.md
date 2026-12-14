# Hard-Surface Modelling Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Workflow (Furniture, Products, Mechanical Parts)
1. Block out primary silhouette using `cube` and `cylinder` primitives with exact relative proportions.
2. Enter Edit Mode (`Tab`) for structural edits: `Inset (I)`, `Extrude (E)`, `Loop Cut (Ctrl+R)`.
3. Add `Bevel` modifier (`width: 0.01–0.05`, `segments: 3`) on sharp edges to catch realistic specular highlights.
4. Use `Shade Smooth` with auto-smooth/weighted normals where curved and flat surfaces meet.
5. Keep all structural parts (e.g., `Seat`, `Backrest`, `Leg_FL`, `Leg_FR`, `Leg_BL`, `Leg_BR`) cleanly named.
