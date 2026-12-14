# Character Rigging & Animation Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Armature Setup
- Build hierarchical bone chains (`Root` -> `Spine` -> `Head`, `Shoulder_L/R` -> `Arm_L/R`, `Hip_L/R` -> `Leg_L/R`).
- Parent mesh parts with `ARMATURE_AUTO` automatic weights and validate deformation.

## Animation Actions
- Name actions clearly (e.g., `TeddyWave`, `IdleBreathing`).
- Set `fps = 24`, insert clean `rotation_euler` / `location` keyframes with smooth easing.
