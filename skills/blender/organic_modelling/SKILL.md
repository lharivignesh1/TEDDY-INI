# Organic Sculpting & Realistic Fur Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Sculpting Workflow
1. Start from base primitive or subdivided mesh (`Ctrl+2` Subdivision).
2. Switch to Sculpt Mode (`Ctrl+Tab`) for organic volume adjustments (cheek puff, muzzle blend, limb taper).
3. Use `Remesh` or `Subdivision` before fine sculpting; keep polygon count within hardware budget (8 GB VRAM).

## Fur & Hair Curves
- Use `PARTICLE_SYSTEM` with `type = 'HAIR'` and `child_type = 'INTERPOLATED'`.
- Keep `hair_length` proportional to character scale (0.02–0.05m for plush toys).
- Set `roughness_1` (0.1–0.25) for natural plush tuft clumping.
- Never apply fur to glossy eyes, plastic noses, or fabric ribbons.
