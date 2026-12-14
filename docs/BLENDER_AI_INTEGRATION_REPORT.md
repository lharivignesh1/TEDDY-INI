# TEDDY Blender AI Integration Report

Date: 2026-12-14  
Blender Version: Blender 5.3.1 (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`)  
Local AI Runtime: Ollama 0.40.2 (`ornith-1.5:9b`, RTX 5050 8 GB VRAM)

## 1. Installed Blender Add-on & MCP Server
- **Package**: `blendrelay-mcp 1.0.0` (installed in `.venv` via `pip install blendrelay-mcp`).
- **Blender Extension**: Installed via `blendrelay-mcp setup` to `C:\Users\lhari\AppData\Roaming\Blender Foundation\Blender\5.3\extensions\user_default\blendrelay_mcp` and enabled in `userpref.blend` (`bl_ext.user_default.blendrelay_mcp`).
- **Diagnostics**: `blendrelay-mcp doctor` -> `RESULT: PASS (0 error(s), 0 warning(s))`.
- **Antigravity MCP Configuration**: Written to `C:\Users\lhari\.gemini\antigravity\mcp_config.json` and `.mcp.json` using localhost stdio gateway `blendrelay-mcp.exe mcp`.

## 2. Dual Control Modes in TEDDY
- **MODE A — Direct Blender Control**: `blender_engine/blendrelay_bridge.py` (`BlendRelayBridge`) communicates with BlendRelay's localhost runtime (`get_scene_info`, `build_scene_batch`, `mesh_edit`, `capture_viewport`).
- **MODE B — Visible Desktop Control**: `blender_engine/desktop_agent/controller.py` (`WindowsBlenderController`) drives the maximized Blender window using real mouse cursor movement, keyboard shortcuts, screenshot capture, and Pause / Resume / Emergency Stop controls.

## 3. Blender Skills Library
Created `skills/blender/` with 8 domain skill modules (covering character/teddy modelling, organic sculpting & fur, hard-surface modelling, mesh topology & inspection, materials, lighting & camera, rigging & animation, and optimisation & export), dynamically selected by `ai_engine/skills/loader.py`.

## 4. Reference-Accurate Mode & Quality Evaluation
- `shared/schemas/desktop_plan.py` + `ai_engine/agents/desktop_planner.py` enforce `reference_accurate = True`, forbidding unrequested props, extra characters, furniture, or backgrounds.
- `blender_engine/desktop_agent/verify_blend.py` inspects the saved `.blend`, verifies expected vs. unintended objects, applies reference-matched Principled BSDF materials, exports `.glb` + `.png`, and writes `reports/comparison_report.json`.

## 5. Attribution & Licensing
- **BlendRelay MCP** (`shefq/blendrelay-mcp`): `MIT` (MCP server) + `GPL-3.0-or-later` (Blender extension).
- **BlenderAI** (`kakajan/blenderAI`): `MIT` (skill patterns & Ollama-first concepts).

## 6. Troubleshooting Guide
1. **BlendRelay not connecting**: Open Blender -> `N` sidebar -> `BlendRelay` tab -> click `Connect`, or run `.\.venv\Scripts\blendrelay-mcp.exe doctor`.
2. **Ollama unreachable**: Ensure `ollama serve` is running on `127.0.0.1:11434` (automatically started by `start_teddy.bat`).
3. **Desktop Control interrupted**: Use **Pause** or **Emergency Stop** in TEDDY's Live Modelling Monitor.
