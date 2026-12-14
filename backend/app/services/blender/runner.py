"""Controlled Blender execution service."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
from typing import Any, Callable, Optional

from backend.app.core.config import settings
from backend.app.core.errors import TeddyException, make_error
from backend.app.services.system_info import detect_blender_executable
from blender_engine.core.script_generator import generate_blender_script
from shared.schemas.scene_spec import SceneSpec


class BlenderRunner:
    def __init__(self) -> None:
        self._active_processes: dict[str, subprocess.Popen[str]] = {}

    def get_executable(self, custom_path: Optional[str] = None) -> str:
        info = detect_blender_executable(custom_path or settings.blender_path)
        if not info["installed"] or not info["path"]:
            raise TeddyException(
                make_error(
                    code="BLENDER_MISSING",
                    title="Blender executable not found",
                    explanation="TEDDY could not locate Blender on this computer.",
                    likely_cause="Blender is not installed or is in a custom folder not yet configured.",
                    suggested_fix="Install Blender 4.x from blender.org (or via winget install BlenderFoundation.Blender) or set the Blender path in Settings.",
                    retryable=True,
                )
            )
        return str(info["path"])

    def open_blend_file(self, blend_path: Path, custom_blender_path: Optional[str] = None) -> int:
        exe = self.get_executable(custom_blender_path)
        if not blend_path.exists():
            raise TeddyException(
                make_error(
                    code="BLEND_NOT_FOUND",
                    title="Blender file missing",
                    explanation=f"Could not find {blend_path.name}.",
                    likely_cause="The project has not been generated yet or the file was moved.",
                    suggested_fix="Regenerate the 3D scene or check the project's blender/ folder.",
                    retryable=False,
                )
            )
        proc = subprocess.Popen([exe, str(blend_path)])
        return proc.pid

    async def execute_scene_spec(
        self,
        job_id: str,
        spec: SceneSpec,
        workspace: Path,
        visible: Optional[bool] = None,
        custom_blender_path: Optional[str] = None,
        log_cb: Optional[Callable[[str], None]] = None,
    ) -> dict[str, Any]:
        exe = self.get_executable(custom_blender_path)
        use_visible = settings.blender_visible if visible is None else visible

        spec_path = workspace / "specifications" / f"scene_spec_{job_id[:8]}.json"
        script_path = workspace / "scripts" / f"build_{job_id[:8]}.py"
        blend_path = workspace / "blender" / f"{spec.project_name}.blend"
        glb_path = workspace / "exports" / f"{spec.project_name}.glb"
        render_path = workspace / "renders" / f"{spec.project_name}_preview.png"
        report_path = workspace / "reports" / f"blender_report_{job_id[:8]}.json"
        log_path = workspace / "logs" / f"blender_{job_id[:8]}.log"

        spec_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
        script_src = generate_blender_script(
            spec=spec,
            blend_path=blend_path,
            glb_path=glb_path if "glb" in spec.exports else None,
            render_path=render_path if "png" in spec.exports else None,
            report_path=report_path,
        )
        script_path.write_text(script_src, encoding="utf-8")

        cmd = [exe]
        if not use_visible:
            cmd.append("--background")
        cmd.extend(["--python", str(script_path)])

        if log_cb:
            log_cb(f"Launching Blender ({'visible' if use_visible else 'background'}): {' '.join(cmd)}")

        if report_path.exists():
            report_path.unlink()

        def _run_sync() -> tuple[int, str]:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self._active_processes[job_id] = proc
            output_lines: list[str] = []
            if use_visible:
                import time

                deadline = time.monotonic() + 120.0
                while time.monotonic() < deadline:
                    if report_path.exists() and report_path.stat().st_size > 0:
                        time.sleep(0.3)
                        break
                    if proc.poll() is not None:
                        break
                    time.sleep(0.4)
                rc = proc.poll() if proc.poll() is not None else 0
                return rc, "\n".join(output_lines)
            else:
                assert proc.stdout is not None
                for line in proc.stdout:
                    stripped = line.rstrip()
                    output_lines.append(stripped)
                    if log_cb and stripped:
                        log_cb(f"[Blender] {stripped}")
                rc = proc.wait()
                self._active_processes.pop(job_id, None)
                return rc, "\n".join(output_lines)

        returncode, full_log = await asyncio.to_thread(_run_sync)
        log_path.write_text(full_log, encoding="utf-8")

        if not report_path.exists():
            raise TeddyException(
                make_error(
                    code="BLENDER_SCRIPT_ERROR",
                    title="Blender did not produce an execution report",
                    explanation=f"Blender exited with code {returncode} without writing {report_path.name}.",
                    likely_cause="Blender crashed, was closed prematurely, or encountered an import/API error.",
                    suggested_fix="Check the Blender log in the job details and verify Blender 4.x compatibility.",
                    retryable=True,
                    raw_error=full_log[-1500:],
                )
            )

        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not report.get("success"):
            err_text = "\n".join(report.get("errors", [])) or full_log[-1000:]
            raise TeddyException(
                make_error(
                    code="BLENDER_EXECUTION_FAILED",
                    title="Blender scene build failed",
                    explanation="Blender encountered an error while building the 3D scene.",
                    likely_cause="Invalid modifier, geometry parameter, or export issue.",
                    suggested_fix="Review the error details or click Retry to let TEDDY's Debug Agent repair the specification.",
                    retryable=True,
                    raw_error=err_text,
                )
            )

        return {
            "returncode": returncode,
            "blend_path": str(blend_path) if blend_path.exists() else None,
            "glb_path": str(glb_path) if glb_path.exists() else None,
            "render_path": str(render_path) if render_path.exists() else None,
            "report": report,
            "log_path": str(log_path),
        }

    def cancel_job(self, job_id: str) -> bool:
        proc = self._active_processes.get(job_id)
        if proc and proc.poll() is None:
            proc.terminate()
            return True
        return False


blender_runner = BlenderRunner()
