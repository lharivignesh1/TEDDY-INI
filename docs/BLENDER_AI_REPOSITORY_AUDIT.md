# Blender AI Repository Audit

Date: 2026-12-14  
Target Environment: Windows 11, Blender 5.3.1, Python 3.14.2, Ollama 0.40.2 (`ornith-1.5:9b`)

## 1. Repository Comparison

| Feature / Aspect | `shefq/blendrelay-mcp` | `kakajan/blenderAI` | `bringfire/blender-mcp` |
|---|---|---|---|
| **URL** | https://github.com/shefq/blendrelay-mcp | https://github.com/kakajan/blenderAI | https://github.com/bringfire/blender-mcp |
| **License** | `MIT` (MCP server) + `GPL-3.0-or-later` (Blender extension) | `MIT` | `MIT` |
| **Blender Compatibility** | Blender 4.5+ (Compatible with Blender 5.3.1) | Blender 4.2+ | Blender 3.x / 4.x |
| **Python Requirement** | Python 3.11+ (`Pillow>=10`) | Python 3.11+ (sidecar) | Python 3.10+ |
| **Antigravity Support** | **Explicitly supported** (native Antigravity MCP & CLI integration) | Cursor MCP + internal N-panel WebUI | Generic MCP (`mcpServers`) |
| **Reference Image & Sketching** | **Yes** (multi-image references, viewport sketches, target boxes, 6-view inspection) | Viewport snapshot capture | Basic viewport screenshot |
| **Edit Mode / Selection** | **Yes** (object-level & vertex/edge/face Edit Mode targeting) | Scene/chat tools | Raw Python execution + basic tools |
| **Local AI (Ollama)** | Works via MCP client (Antigravity / local orchestrator) | Built-in Ollama + cloud providers | Works via MCP client |
| **Skills System** | Generation profiles & typed tools | Domain Skills (modelling, materials, lighting) | None |
| **Security Posture** | Typed Blender tools, localhost socket, workspace checkpoints, `mcp(blendrelay/*)` scoping | Localhost sidecar (`127.0.0.1:8765`), Ask/Auto-safe/Auto-full autonomy | Arbitrary `execute_blender_code` (higher risk if unvalidated) |

## 2. Security & Licensing Considerations
- **BlendRelay MCP**: Dual-licensed (`MIT` for the Python MCP server, `GPL-3.0-or-later` for the Blender extension, consistent with Blender's `bpy` GPL requirement). Restricts communication to localhost and exposes typed Blender operations rather than relying solely on arbitrary shell execution.
- **BlenderAI**: `MIT` licensed. Its skill definitions and Ollama-first patterns can be safely adapted into TEDDY's `skills/blender/` library with attribution.
- **Conflict Avoidance**: Running two Blender MCP/sidecar extensions simultaneously on the same Blender instance can cause port/context conflicts and duplicate UI panels. Therefore, **only BlendRelay MCP** is installed as the live Blender extension/bridge.

## 3. Integration Recommendation
1. **Primary Blender MCP Bridge**: Install and configure **`blendrelay-mcp`** (`pip install blendrelay-mcp` + `blendrelay-mcp setup`) for Antigravity-to-Blender communication and typed scene inspection/editing.
2. **Skills & Local AI Knowledge**: Build TEDDY's `skills/blender/` library combining TEDDY's modelling workflows with MIT-attributed domain skill patterns from `kakajan/blenderAI`.
3. **Skip Installing**: Do not install `bringfire/blender-mcp` or `kakajan/blenderAI`'s competing Blender add-on/sidecar to keep Blender 5.3.1 clean and conflict-free.
