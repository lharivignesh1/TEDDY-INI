# TEDDY Blender AI Integration & Benchmark Test Results

Date: 2026-12-14  
Blender: Blender 5.3.1  
Local LLM: `ornith-1.5:9b` via Ollama 0.40.2 (RTX 5050 8 GB VRAM)

## 1. BlendRelay MCP Diagnostics (`blendrelay-mcp doctor`)
- **BlendRelay MCP Version**: `1.0.0`
- **Blender 5.3 Extension**: `bl_ext.user_default.blendrelay_mcp` installed & enabled in `userpref.blend`
- **Result**: `PASS (0 error(s), 0 warning(s))`

## 2. Core Unit & API Tests (`pytest tests/test_core.py`)
- `8 passed` (Schema validation, 2D SVG/PNG export, Blender script generation, consent-gated training dataset export, JSON comma repair, Desktop wooden chair planner, FastAPI project lifecycle).

## 3. Real Blender 5.3.1 Integration Tests (`tests/test_blender_integration_suite.py`)
- **Test 1 (Red Cube)**: `PASSED` — created `RedCube`, saved `.blend`, exported `.glb` & `.png`.
- **Test 2 (Wooden Chair)**: `PASSED` — created 6 structural objects (`Seat`, `Backrest`, `Leg_FL`, `Leg_FR`, `Leg_BL`, `Leg_BR`), zero unintended objects, exported `.glb`.
- **Test 3 (Caramel-Brown Teddy Bear)**: `PASSED` — created 13 components (`Torso`, `Head`, `LeftEar`, `RightEar`, `Muzzle`, `Nose`, `Mouth`, `LeftEye`, `RightEye`, `LeftArm`, `RightArm`, `LeftLeg`, `RightLeg`) with fur particle systems & materials, saved `.blend` & `.glb`.
- **Test 4 (Modify Existing Model)**: `PASSED` — scaled `LeftEar` & `RightEar` (`[1.35, 1.35, 1.35]`) directly on the existing `CaramelTeddy.blend` without rebuilding.

## 4. Local Ollama Blender Benchmark (`ai_engine/evaluation/model_benchmark.py`)
- `scene_planning`: `PASSED` (15.04s)
- `structured_scenespec`: `PASSED` (10.61s)
- `reference_accurate_chair`: `PASSED` (21.97s, 6 chair components, 29 desktop steps)
- **Overall**: `all_passed: true`
