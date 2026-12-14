"""Blender Process Controller for TEDDY 3D Engine."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, Optional

from backend.app.services.blender.runner import blender_runner


def execute_blender_python_file(
    script_path: Path,
    report_json_path: Path,
    visible: bool = True,
    log_cb: Optional[Callable[[str], None]] = None,
    timeout_sec: float = 120.0,
) -> dict[str, Any]:
    exe = blender_runner.get_executable()
    if report_json_path.exists():
        report_json_path.unlink()

    cmd = [exe] + ([] if visible else ["--background"]) + ["--python", str(script_path)]
    if log_cb:
        log_cb(f"Launching Blender ({'visible' if visible else 'background'})...")

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")

    if visible:
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            if report_json_path.exists() and report_json_path.stat().st_size > 0:
                time.sleep(0.3)
                break
            if proc.poll() is not None:
                break
            time.sleep(0.4)
    else:
        assert proc.stdout is not None
        for line in proc.stdout:
            s = line.strip()
            if log_cb and s:
                log_cb(f"[Blender] {s}")
        proc.wait(timeout=timeout_sec)

    if not report_json_path.exists():
        raise RuntimeError("Blender did not produce a quality/execution report.")
    return json.loads(report_json_path.read_text(encoding="utf-8"))
