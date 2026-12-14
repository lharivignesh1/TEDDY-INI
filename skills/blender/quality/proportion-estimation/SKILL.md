---
name: proportion-estimation
description: Convert normalized 2D reference image measurements into 3D Blender modelling proportions, head-to-body ratio, and component hierarchy.
---

# Proportion Estimation Skill

## When to Use
During Stage 2 (`TEDDY 3D Modelling Planner`) when converting `character_analysis.json` into `modelling_plan.json`.

## Procedure
1. Measure head-to-body ratio from reference analysis (e.g., chibi ~0.40-0.50, realistic ~0.14-0.18).
2. Compute torso, limb, and footwear heights relative to total character height.
3. Place facial features using normalized head coordinates (eyebrows, eyes, nose, mouth, ears).
4. Output a hierarchical `ModellingPlanSpec` with exact dimensions, positions, materials, and surface styles.
