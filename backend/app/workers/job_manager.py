"""Background job manager with real-time status & log streaming."""

from __future__ import annotations

import asyncio
import datetime as dt
import json
from pathlib import Path
from typing import Any, Optional

from ai_engine.agents.agents import Agent2D, Agent3D, DebugAgent, PlanningAgent, QualityAgent, VisionAgent
from ai_engine.agents.desktop_planner import DesktopModellingPlanner
from ai_engine.image_to_3d.triposr_engine import open_glb_in_blender_and_save, reconstruct_glb_from_image
from ai_engine.providers.ollama_provider import OllamaError, OllamaProvider
from backend.app.core.config import settings
from backend.app.core.errors import TeddyException, make_error
from backend.app.database.db import ExportedAsset, GenerationJob, Project, ReferenceImage, SessionLocal
from backend.app.services.blender.runner import blender_runner
from backend.app.services.creation_2d.engine import export_2d_composition
from blender_engine.desktop_agent.controller import ControlAborted, WindowsBlenderController
from blender_engine.desktop_agent.verify_blend import verify_and_export_blend
from shared.schemas.scene_spec import Composition2DSpec, SceneSpec, VisionAnalysisResult
from teddy_3d_engine.scene_assembler import run_teddy_3d_pipeline


class JobManager:
    def __init__(self) -> None:
        self._logs: dict[str, list[str]] = {}
        self._subscribers: dict[str, list[asyncio.Queue[dict[str, Any]]]] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._cancelled: set[str] = set()
        self._controllers: dict[str, WindowsBlenderController] = {}
        self._live_state: dict[str, dict[str, Any]] = {}

    def subscribe(self, job_id: str) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers.setdefault(job_id, []).append(q)
        return q

    def unsubscribe(self, job_id: str, q: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(job_id, [])
        if q in subs:
            subs.remove(q)

    def get_logs(self, job_id: str) -> list[str]:
        return list(self._logs.get(job_id, []))

    def _emit(self, job_id: str, status: str, operation: str, log_line: Optional[str] = None) -> None:
        ts = dt.datetime.now().strftime("%H:%M:%S")
        if log_line:
            entry = f"[{ts}] {log_line}"
            self._logs.setdefault(job_id, []).append(entry)
        event = {
            "job_id": job_id,
            "status": status,
            "current_operation": operation,
            "log": self._logs.get(job_id, [])[-1] if log_line else None,
        }
        for q in self._subscribers.get(job_id, []):
            q.put_nowait(event)

    def _update_db_job(self, job_id: str, **fields: Any) -> None:
        db = SessionLocal()
        try:
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
            if job:
                for k, v in fields.items():
                    setattr(job, k, v)
                db.commit()
        finally:
            db.close()

    def get_live_state(self, job_id: str) -> dict[str, Any]:
        ctrl = self._controllers.get(job_id)
        state = dict(self._live_state.get(job_id, {}))
        state["paused"] = ctrl.is_paused() if ctrl else False
        return state

    def pause_job(self, job_id: str) -> bool:
        ctrl = self._controllers.get(job_id)
        if ctrl:
            ctrl.pause()
            self._emit(job_id, "paused", "Paused by user", "Modelling paused by user.")
            return True
        return False

    def resume_job(self, job_id: str) -> bool:
        ctrl = self._controllers.get(job_id)
        if ctrl:
            ctrl.resume()
            self._emit(job_id, "modelling", "Resumed by user", "Modelling resumed by user.")
            return True
        return False

    def emergency_stop_job(self, job_id: str) -> bool:
        ctrl = self._controllers.get(job_id)
        if ctrl:
            ctrl.emergency_stop()
        return self.cancel_job(job_id)

    def start_generation_job(
        self,
        job_id: str,
        project_id: str,
        prompt: str,
        mode: str,
        style: str,
        detail_level: str,
        active_llm: str,
        vision_model: str,
        fallback_llm: str,
        visible_blender: bool = True,
        human_desktop: bool = True,
        reference_accurate: bool = True,
    ) -> None:
        self._logs[job_id] = []
        self._live_state[job_id] = {"stage": "Queued", "tool": "-", "object": "-", "completed_operations": [], "next_operation": "Starting"}
        self._cancelled.discard(job_id)
        task = asyncio.create_task(
            self._run_job(
                job_id=job_id,
                project_id=project_id,
                prompt=prompt,
                mode=mode,
                style=style,
                detail_level=detail_level,
                active_llm=active_llm,
                vision_model=vision_model,
                fallback_llm=fallback_llm,
                visible_blender=visible_blender,
                human_desktop=human_desktop,
                reference_accurate=reference_accurate,
            )
        )
        self._tasks[job_id] = task

    def cancel_job(self, job_id: str) -> bool:
        self._cancelled.add(job_id)
        blender_runner.cancel_job(job_id)
        task = self._tasks.get(job_id)
        if task and not task.done():
            task.cancel()
        self._update_db_job(
            job_id,
            status="cancelled",
            current_operation="Cancelled by user",
            finished_at=dt.datetime.now(dt.timezone.utc),
        )
        self._emit(job_id, "cancelled", "Cancelled by user", "Job cancelled by user.")
        return True

    async def _run_job(
        self,
        job_id: str,
        project_id: str,
        prompt: str,
        mode: str,
        style: str,
        detail_level: str,
        active_llm: str,
        vision_model: str,
        fallback_llm: str,
        visible_blender: bool,
        human_desktop: bool = True,
        reference_accurate: bool = True,
    ) -> None:
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise RuntimeError("Project not found in database.")
            workspace = Path(project.workspace_path)
            refs = db.query(ReferenceImage).filter(ReferenceImage.project_id == project_id).all()
            ref_paths = [r.file_path for r in refs if Path(r.file_path).exists()]
        finally:
            db.close()

        provider = OllamaProvider(settings.ollama_base_url)

        try:
            # 1. Vision Analysis (if reference images uploaded)
            vision_result: Optional[VisionAnalysisResult] = None
            if ref_paths:
                self._update_db_job(job_id, status="analysing", current_operation="Analysing reference images")
                self._emit(job_id, "analysing", "Analysing reference images", f"Analysing {len(ref_paths)} reference image(s) with {vision_model}...")
                v_agent = VisionAgent(provider, vision_model, fallback_llm)
                vision_result, used_v = await v_agent.analyse(ref_paths, prompt)
                self._emit(job_id, "analysing", "Reference analysis complete", f"Vision analysis completed using {used_v}.")

            # 2. Planning (skip extra LLM roundtrip in 3D mode for <60s generation)
            is_2d = mode.lower().startswith("2d")
            plan_mode = "2d" if is_2d else "3d"
            plan = None
            if is_2d:
                self._update_db_job(job_id, status="planning", current_operation="Creating structured plan")
                self._emit(job_id, "planning", "Creating structured plan", f"Planning 2D creation with {active_llm}...")
                p_agent = PlanningAgent(provider, active_llm, fallback_llm)
                plan, used_p = await p_agent.plan(prompt, plan_mode, style, vision_result)
                self._update_db_job(job_id, plan_json=plan.model_dump_json())
                self._emit(job_id, "planning", "Plan ready", f"Plan created ({plan.technique}, complexity={plan.estimated_complexity}) via {used_p}.")

            # 3. Generate Spec + Execute
            quality_agent = QualityAgent()
            if is_2d:
                self._update_db_job(job_id, status="validating", current_operation="Generating 2D composition spec")
                self._emit(job_id, "validating", "Generating 2D composition spec", "Generating validated SVG/raster composition...")
                a2d = Agent2D(provider, active_llm, fallback_llm)
                spec_2d, _ = await a2d.generate_spec(prompt=prompt, plan=plan)
                self._update_db_job(job_id, spec_json=spec_2d.model_dump_json(), status="exporting", current_operation="Rendering SVG & PNG")
                outputs = export_2d_composition(spec_2d, workspace / "exports", stem=project.name.replace(" ", "_"))
                q_report = quality_agent.inspect_2d_outputs(spec_2d, outputs)
                if not q_report["passed"]:
                    raise TeddyException(
                        make_error(
                            "EXPORT_2D_FAILED",
                            "2D export verification failed",
                            "One or more 2D output files were not created.",
                            "Disk write or Pillow rendering issue.",
                            "Check disk space and retry.",
                        )
                    )
                self._record_assets_and_complete(job_id, project_id, outputs, preview_path=next((p for p in outputs if p.suffix == ".png"), None))
                self._emit(job_id, "completed", "2D creation completed", f"Created {len(outputs)} 2D asset(s).")
            else:
                if not human_desktop:
                    def _stage_cb(st: str, msg: str) -> None:
                        self._update_db_job(job_id, status=st, current_operation=msg)
                        self._emit(job_id, st, msg, msg)

                    res_3d = await run_teddy_3d_pipeline(
                        project_name=project.name,
                        prompt=prompt,
                        image_paths=ref_paths,
                        detail_level=detail_level,
                        workspace=workspace,
                        active_llm=active_llm,
                        vision_model=vision_model,
                        fallback_llm=fallback_llm,
                        visible_blender=visible_blender,
                        ollama_base_url=settings.ollama_base_url,
                        stage_cb=_stage_cb,
                    )
                    blend_p = Path(res_3d["blend_path"])
                    glb_p = Path(res_3d["glb_path"])
                    render_p = Path(res_3d["render_path"])
                    outputs = [p for p in (blend_p, glb_p, render_p) if p.exists() and p.stat().st_size > 0]
                    if not outputs:
                        raise TeddyException(
                            make_error(
                                "QUALITY_CHECK_FAILED",
                                "3D output verification failed",
                                "Expected .blend/.glb/.png outputs were not created.",
                                "Blender execution or export error.",
                                "Inspect the generation logs and retry.",
                            )
                        )
                    self._record_assets_and_complete(
                        job_id,
                        project_id,
                        outputs,
                        blend_path=blend_p if blend_p.exists() else None,
                        preview_path=render_p if render_p.exists() else None,
                    )
                    self._emit(job_id, "completed", "3D creation completed", f"Completed in {res_3d['elapsed_sec']}s ({res_3d['quality_report']['object_count']} objects).")
                    return

                if human_desktop and visible_blender:
                    self._update_db_job(job_id, status="planning", current_operation="Creating Reference-Accurate Desktop Plan")
                    self._emit(job_id, "planning", "Building Reference Specification", "Building strict Reference-Accurate specification...")
                    d_planner = DesktopModellingPlanner(provider, active_llm, fallback_llm)
                    ref_spec, _ = await d_planner.build_reference_spec(prompt, vision_result, reference_accurate=reference_accurate)
                    d_plan = d_planner.compile_desktop_steps(ref_spec)
                    self._update_db_job(job_id, spec_json=d_plan.model_dump_json(), status="launching_blender", current_operation="Launching Blender Desktop")
                    self._emit(job_id, "launching_blender", "Opening Blender Desktop", f"Planned {len(d_plan.steps)} visible mouse/keyboard actions for '{ref_spec.subject}'.")

                    ctrl = WindowsBlenderController()
                    self._controllers[job_id] = ctrl
                    exe = blender_runner.get_executable()

                    def _on_prog(ev: dict[str, Any]) -> None:
                        st = self._live_state.setdefault(job_id, {})
                        st.update(ev)
                        op = ev.get("current_operation") or st.get("current_operation", "Modelling")
                        self._emit(job_id, "modelling", op, f"[{ev.get('stage', 'Blender')}] {op}" if "current_operation" in ev else None)

                    try:
                        d_res = await asyncio.to_thread(ctrl.run_plan, exe, d_plan, workspace, _on_prog)
                    except ControlAborted:
                        self._update_db_job(job_id, status="cancelled", current_operation="Emergency Stopped", finished_at=dt.datetime.now(dt.timezone.utc))
                        self._emit(job_id, "cancelled", "Emergency Stopped", "Emergency stop triggered.")
                        return
                    finally:
                        self._controllers.pop(job_id, None)

                    blend_p = Path(d_res["blend_path"]) if d_res.get("blend_path") else None
                    if not blend_p or not blend_p.exists():
                        raise TeddyException(
                            make_error(
                                "DESKTOP_SAVE_FAILED",
                                "Blender file was not saved",
                                "The visible desktop save step did not produce a .blend file.",
                                "Save dialog focus or path issue.",
                                "Ensure Blender remained focused during save and retry.",
                            )
                        )

                    self._update_db_job(job_id, status="quality_checking", current_operation="Verifying & exporting .glb")
                    self._emit(job_id, "quality_checking", "Verifying geometry & exporting GLB", "Running supporting Blender verification and reference comparison...")
                    v_res = await asyncio.to_thread(verify_and_export_blend, exe, blend_p, ref_spec, workspace)
                    output_paths = [Path(p) for p in [v_res.get("blend_path"), v_res.get("glb_path"), v_res.get("render_path")] if p and Path(p).exists()]
                    render_p = Path(v_res["render_path"]) if v_res.get("render_path") else None
                    self._record_assets_and_complete(job_id, project_id, output_paths, blend_path=blend_p, preview_path=render_p)
                    self._emit(job_id, "completed", "Desktop Modelling Completed", f"Completed {len(d_res['completed_operations'])} visible actions; verified {len(output_paths)} outputs.")
                    return

                self._update_db_job(job_id, status="validating", current_operation="Generating 3D scene specification")
                self._emit(job_id, "validating", "Generating 3D scene specification", "Generating validated Blender SceneSpec...")
                a3d = Agent3D(provider, active_llm, fallback_llm)
                spec_3d, _ = await a3d.generate_spec(
                    prompt=prompt,
                    project_name=project.name.replace(" ", "_"),
                    style=style,
                    detail_level=detail_level,
                    plan=plan,
                    vision_result=vision_result,
                )
                self._update_db_job(job_id, spec_json=spec_3d.model_dump_json(), status="preparing_blender", current_operation="Preparing Blender script")
                self._emit(job_id, "preparing_blender", "Preparing Blender script", f"Generated SceneSpec with {len(spec_3d.objects)} object(s).")

                self._update_db_job(job_id, status="launching_blender", current_operation="Launching Blender")
                try:
                    res = await blender_runner.execute_scene_spec(
                        job_id=job_id,
                        spec=spec_3d,
                        workspace=workspace,
                        visible=visible_blender,
                        log_cb=lambda msg: self._emit(job_id, "modelling", "Running Blender", msg),
                    )
                except TeddyException as exc:
                    if exc.detail.code in ("BLENDER_EXECUTION_FAILED", "BLENDER_SCRIPT_ERROR") and exc.detail.raw_error:
                        self._emit(job_id, "modelling", "Attempting Debug Agent repair", "Blender reported an error; invoking Debug Agent to repair SceneSpec...")
                        dbg = DebugAgent(provider, active_llm, fallback_llm)
                        repaired_spec, _ = await dbg.repair_3d_spec(spec_3d, exc.detail.raw_error)
                        self._update_db_job(job_id, spec_json=repaired_spec.model_dump_json())
                        res = await blender_runner.execute_scene_spec(
                            job_id=job_id,
                            spec=repaired_spec,
                            workspace=workspace,
                            visible=visible_blender,
                            log_cb=lambda msg: self._emit(job_id, "modelling", "Retrying Blender", msg),
                        )
                        spec_3d = repaired_spec
                    else:
                        raise

                self._update_db_job(job_id, status="quality_checking", current_operation="Verifying 3D outputs")
                output_paths = [Path(p) for p in [res.get("blend_path"), res.get("glb_path"), res.get("render_path")] if p]
                q_report = quality_agent.inspect_3d_outputs(spec_3d, output_paths)
                if not q_report["passed"]:
                    raise TeddyException(
                        make_error(
                            "QUALITY_CHECK_FAILED",
                            "3D output verification failed",
                            "Blender finished, but expected output files were missing or empty.",
                            "Export path or render engine error.",
                            "Inspect the Blender log and retry.",
                        )
                    )
                blend_p = Path(res["blend_path"]) if res.get("blend_path") else None
                render_p = Path(res["render_path"]) if res.get("render_path") else None
                self._record_assets_and_complete(job_id, project_id, output_paths, blend_path=blend_p, preview_path=render_p)
                self._emit(job_id, "completed", "3D creation completed", f"Verified {len(output_paths)} 3D output file(s).")

        except asyncio.CancelledError:
            self._update_db_job(job_id, status="cancelled", current_operation="Cancelled", finished_at=dt.datetime.now(dt.timezone.utc))
        except TeddyException as exc:
            err_json = exc.detail.model_dump_json()
            self._update_db_job(
                job_id,
                status="failed",
                current_operation=exc.detail.title,
                error_json=err_json,
                finished_at=dt.datetime.now(dt.timezone.utc),
            )
            self._emit(job_id, "failed", exc.detail.title, f"ERROR: {exc.detail.title} - {exc.detail.explanation}")
        except OllamaError as exc:
            err = make_error(
                code=exc.code,
                title="Local AI Error",
                explanation=exc.message,
                likely_cause="Ollama service is stopped or the selected model is missing/timed out.",
                suggested_fix="Ensure Ollama is running and the selected model is downloaded in Model Manager.",
                raw_error=exc.raw,
            )
            self._update_db_job(
                job_id,
                status="failed",
                current_operation=err.title,
                error_json=err.model_dump_json(),
                finished_at=dt.datetime.now(dt.timezone.utc),
            )
            self._emit(job_id, "failed", err.title, f"ERROR: {err.explanation}")
        except Exception as exc:
            err = make_error(
                code="UNEXPECTED_ERROR",
                title="Generation Failed",
                explanation=str(exc),
                likely_cause="Unexpected backend error.",
                suggested_fix="Check logs and retry.",
                raw_error=str(exc),
            )
            self._update_db_job(
                job_id,
                status="failed",
                current_operation=err.title,
                error_json=err.model_dump_json(),
                finished_at=dt.datetime.now(dt.timezone.utc),
            )
            self._emit(job_id, "failed", err.title, f"ERROR: {exc}")

    def _record_assets_and_complete(
        self,
        job_id: str,
        project_id: str,
        outputs: list[Path],
        blend_path: Optional[Path] = None,
        preview_path: Optional[Path] = None,
    ) -> None:
        db = SessionLocal()
        try:
            for p in outputs:
                if p.exists():
                    db.add(
                        ExportedAsset(
                            project_id=project_id,
                            asset_type=p.suffix.lstrip(".").lower(),
                            file_path=str(p),
                            size_bytes=p.stat().st_size,
                        )
                    )
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = "completed"
                if blend_path:
                    project.blend_file = str(blend_path)
                if preview_path:
                    project.preview_image = str(preview_path)
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
            if job:
                job.status = "completed"
                job.current_operation = "Completed"
                job.finished_at = dt.datetime.now(dt.timezone.utc)
            db.commit()
        finally:
            db.close()


job_manager = JobManager()
