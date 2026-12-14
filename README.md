# TEDDY – Intelligent Creative AI Agent

TEDDY is a local-first Windows desktop creative AI agent that turns natural language prompts and reference images into **real, editable 2D vector/raster designs and 3D Blender projects**.

## Key Capabilities
- **Local-First AI**: Powered by Ollama (no mandatory cloud APIs). Hardware-aware model selection and fallback.
- **Multi-Agent Orchestration**: Main, Vision, Planning, 2D, 3D, Material, Animation, Debug, and Quality agents communicating via validated JSON schemas.
- **Safe Blender Automation**: Controlled scene specification schema (`shared/schemas/`) translated into trusted `bpy` scripts—never executing raw AI-generated Python or shell commands. Launches Blender visibly, saves `.blend`, and exports `.glb`.
- **2D Creation Engine**: Structured SVG composition and Pillow/raster PNG/JPG export.
- **Project & Job Management**: SQLite metadata persistence, isolated `TEDDY_Projects/` workspaces, live SSE/WebSocket job logs, and error recovery.
- **Training Lab (`TEDDY-CREATIVE-LLM`)**: Consent-gated JSONL dataset curation and LoRA/QLoRA fine-tuning pipeline scaffolding.

## Quick Start
1. Run `.\scripts\setup_windows.ps1` to inspect your environment, set up `.venv`, and install dependencies.
2. Double-click `start_teddy.bat` (or run `.\scripts\start_teddy.ps1`) to launch the backend and desktop UI.

See [docs/ENVIRONMENT_REPORT.md](docs/ENVIRONMENT_REPORT.md) and [docs/DEVELOPMENT_PROGRESS.md](docs/DEVELOPMENT_PROGRESS.md) for current system status.
