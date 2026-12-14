# TEDDY Environment Diagnostic Report

Generated: 2026-12-13  
Workspace: `c:\Users\lhari\OneDrive\Apps\Desktop\Teddy INI`

## 1. Hardware Summary

| Component | Detected Value | Notes |
|---|---|---|
| **Operating System** | Windows 11 (`Windows-11-10.0.26300-SP0`, AMD64) | Supported |
| **CPU** | 13th Gen Intel(R) Core(TM) i7-13700HX (24 logical threads) | High multi-core performance |
| **System RAM** | 15.71 GB total (~6.22 GB free at inspection) | Constrained for >14B LLMs + Blender simultaneously; prefer 7B–9B Q4 models |
| **GPU** | NVIDIA GeForce RTX 5050 Laptop GPU | 8,151 MiB (~8 GB) VRAM, 7,110 MiB free |
| **NVIDIA Driver / CUDA** | Driver 621.47 / CUDA 13.5 | CUDA acceleration available |
| **Storage (C:)** | 951.65 GB total, 487.17 GB free | Ample space for models, Blender, and projects |

## 2. Software & Toolchain Status

| Tool | Status | Version / Path | Compatibility Notes |
|---|---|---|---|
| **Python** | Installed | `3.14.2` (`C:\Program Files\Python314\python.exe`), `pip 25.3` | Very new Python version; verify wheel availability for C-extension packages (e.g., `cairosvg`/`pycairo`, `torch`) |
| **Node.js** | Installed | `v24.14.1` (`C:\Program Files\nodejs\node.exe`) | Supported for Vite + React + TypeScript |
| **npm** | Installed | `11.11.0` (`npm.cmd`) | PowerShell execution policy blocks `npm.ps1`; use `npm.cmd` in PowerShell |
| **Git** | Installed | `2.54.0.windows.1` (`C:\Program Files\Git\cmd\git.exe`) | Supported |
| **Ollama** | Installed | `0.40.2` (`C:\Users\lhari\AppData\Local\Programs\Ollama\ollama.exe`) | Service starts on demand; local models detected: `ornith-1.5:9b` (6.6 GB), `gemma4:26b` (17 GB) |
| **Blender** | **Missing** | Not found in `PATH` or standard directories | Required for 3D engine. Install official Blender 4.x LTS/stable via `winget install BlenderFoundation.Blender` or blender.org |
| **Rust / Cargo** | **Missing** | Not found in `PATH` or `%USERPROFILE%\.cargo\bin` | Required for Tauri 2 desktop shell. Install via `winget install Rustlang.Rustup` or rustup.rs |
| **VS Build Tools** | Partial | `vswhere.exe` present | Verify MSVC C++ Desktop Development workload when building Tauri |

## 3. AI Model Recommendations (8 GB VRAM / 16 GB RAM)

- **Primary Local LLM**: Models in the **7B–9B Q4_K_M** range (~4.5–6.6 GB) fit within the RTX 5050's 8 GB VRAM while leaving headroom for Windows and Blender.
  - Already installed: `ornith-1.5:9b` (6.6 GB).
  - Recommended additions (if approved/needed): `qwen2.5-coder:7b` or `qwen3:8b` for structured JSON planning, and `qwen2.5vl:7b` (~6 GB) for local vision-language image analysis.
  - Note: `gemma4:26b` (17 GB) exceeds both 8 GB VRAM and 16 GB RAM and will heavily swap to disk; avoid as default.

## 4. Recommendations & Next Steps

1. Install **Blender** from official source (`BlenderFoundation.Blender` via `winget` or `blender.org`).
2. Install **Rust** (`rustup`) for Tauri 2 desktop packaging.
3. Create an isolated Python virtual environment (`.venv`) for TEDDY's FastAPI backend and 2D/AI engines.
4. Keep `ornith-1.5:9b` as an available local model and optionally pull `qwen2.5vl:7b` / `qwen3:8b` for vision and structured 3D planning.
