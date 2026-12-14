# Material & Procedural Texture Skill
*Attribution: Incorporates Blender domain skill patterns inspired by kakajan/blenderAI (MIT) and BlendRelay MCP.*

## Principled BSDF Guidelines
- **Plush / Fabric**: High roughness (`0.75–0.92`), `metallic = 0.0`, subtle `ShaderNodeTexNoise` bump (`0.08–0.18`).
- **Wood**: Warm brown base color, roughness `0.45–0.65`, subtle directional/noise grain bump.
- **Glossy Plastic / Eyes**: Low roughness (`0.05–0.15`), `metallic = 0.0`.
- **Metal**: `metallic = 0.85–1.0`, roughness `0.15–0.45`.
- **Rule**: Match only the materials visible in the uploaded reference; never add metallic or emissive effects absent from the reference.
