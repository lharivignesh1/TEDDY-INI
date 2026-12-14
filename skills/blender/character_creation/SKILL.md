# Character & Teddy Bear Modelling Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## When to Use
- Creating upright or seated characters, plush toys, and articulated figures (e.g., teddy bears).

## Reference Accuracy Rules
- Match the exact pose, silhouette, proportions, and color palette of the uploaded reference.
- Do NOT invent unrequested accessories, props, extra characters, or backgrounds.

## Component Structure (Teddy Bear)
1. **Torso**: Rounded capsule/UV sphere scaled slightly wider at the base.
2. **Head**: Slightly larger rounded sphere with subtle cheek fullness; seated cleanly on the torso neck junction.
3. **Ears**: Left & Right rounded spheres/flattened discs placed symmetrically on the upper sides of the head.
4. **Muzzle**: Lighter cream/beige sphere protruding slightly forward on the lower face.
5. **Nose & Mouth**: Small dark/brown triangular or oval nose at the top of the muzzle; subtle dark curve or recessed seam for the smile.
6. **Eyes**: Glossy black spheres (`roughness <= 0.1`) recessed slightly into the upper face.
7. **Arms & Legs**: Separate named limbs (`LeftArm`, `RightArm`, `LeftLeg`, `RightLeg`) with optional lighter paw pads if visible in the reference.

## Fur & Plush Finishing
- Apply `Shade Smooth` and `Subdivision Surface` (level 2) to organic parts.
- Apply `PARTICLE_SYSTEM` hair/fur to body parts only—enable `facial_protection` so eyes and nose remain uncovered.
