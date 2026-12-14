---
name: visual-analysis
description: Extract measurable computer vision properties (foreground cutout, bounding box, aspect ratio, symmetry, vertical region colours) and structured semantic features from reference images before 3D modelling.
---

# Visual Analysis Skill

## When to Use
Always execute at Stage 1 before generating any 3D geometry.

## Procedure
1. Separate foreground subject from background using `briaai/RMBG-1.4` (or alpha/contrast fallback).
2. Compute bounding box, normalized aspect ratio (`width / height`), and horizontal symmetry score.
3. Sample median RGB hex colours across vertical bands (head, upper torso, lower torso, footwear).
4. Combine CV metrics with Vision-Language reasoning (`TeddyVisualIntelligenceAgent`) to populate `character_analysis.json`.
5. Never invent components or accessories not visible in the reference image.
