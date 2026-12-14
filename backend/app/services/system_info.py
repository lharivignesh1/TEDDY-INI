"""Hardware and software diagnostic service for TEDDY."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

from backend.app.core.config import settings


def get_ram_info() -> dict[str, float]:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(stat)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return {
        "total_gb": round(stat.ullTotalPhys / (1024**3), 2),
        "available_gb": round(stat.ullAvailPhys / (1024**3), 2),
        "percent_used": float(stat.dwMemoryLoad),
    }


def get_disk_info(path: str = "C:\\") -> dict[str, float]:
    usage = shutil.disk_usage(path)
    return {
        "total_gb": round(usage.total / (1024**3), 2),
        "free_gb": round(usage.free / (1024**3), 2),
    }


def get_gpu_info() -> dict[str, Any]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,driver_version",
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        if out:
            parts = [p.strip() for p in out.splitlines()[0].split(",")]
            return {
                "available": True,
                "name": parts[0],
                "vram_total_mb": int(float(parts[1])),
                "vram_free_mb": int(float(parts[2])),
                "driver_version": parts[3] if len(parts) > 3 else "unknown",
            }
    except Exception:
        pass
    return {"available": False, "name": "None detected", "vram_total_mb": 0, "vram_free_mb": 0}


def detect_blender_executable(custom_path: Optional[str] = None) -> dict[str, Any]:
    candidates: list[Path] = []
    if custom_path:
        candidates.append(Path(custom_path))
    if settings.blender_path:
        candidates.append(Path(settings.blender_path))

    which_blender = shutil.which("blender")
    if which_blender:
        candidates.append(Path(which_blender))

    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    if program_files.exists():
        for d in sorted(program_files.iterdir(), reverse=True):
            if d.is_dir():
                candidates.append(d / "blender.exe")

    local_app = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Blender Foundation"
    if local_app.exists():
        for d in sorted(local_app.iterdir(), reverse=True):
            if d.is_dir():
                candidates.append(d / "blender.exe")

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            version = "unknown"
            try:
                out = subprocess.check_output(
                    [str(candidate), "--version"],
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=8,
                )
                first_line = out.strip().splitlines()[0] if out.strip() else ""
                version = first_line
            except Exception:
                pass
            return {
                "installed": True,
                "path": str(candidate),
                "version": version,
                "compatible": True,
            }

    return {
        "installed": False,
        "path": None,
        "version": None,
        "compatible": False,
    }


def _cmd_version(cmd: list[str]) -> Optional[str]:
    try:
        return subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=4).strip().splitlines()[0]
    except Exception:
        return None


def get_system_info() -> dict[str, Any]:
    return {
        "os": platform.platform(),
        "architecture": platform.machine(),
        "cpu": platform.processor(),
        "threads": os.cpu_count() or 1,
        "ram": get_ram_info(),
        "disk": get_disk_info(),
        "gpu": get_gpu_info(),
        "software": {
            "python": platform.python_version(),
            "node": _cmd_version(["node", "--version"]),
            "git": _cmd_version(["git", "--version"]),
            "ollama": _cmd_version(["ollama", "--version"]),
            "rustc": _cmd_version(["rustc", "--version"]),
            "blender": detect_blender_executable(),
        },
    }
