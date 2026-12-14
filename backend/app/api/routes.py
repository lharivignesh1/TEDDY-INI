"""FastAPI routes for TEDDY backend."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ai_engine.agents.agents import Agent2D, Agent3D, PlanningAgent, VisionAgent
from ai_engine.model_manager.manager import ModelManager
from ai_engine.providers.ollama_provider import OllamaError, OllamaProvider
from backend.app.core.config import settings
from backend.app.core.errors import TeddyException
from backend.app.database.db import (
    ExportedAsset,
    GenerationJob,
    Project,
    ReferenceImage,
    TrainingDatasetRecord,
    UserSetting,
    get_db,
)
from backend.app.services.blender.runner import blender_runner
from backend.app.services.creation_2d.engine import export_2d_composition
from backend.app.services.project_manager import create_project_workspace, delete_project_workspace
from backend.app.services.system_info import detect_blender_executable, get_system_info
from backend.app.workers.job_manager import job_manager
from shared.schemas.scene_spec import Composition2DSpec, SceneSpec

router = APIRouter(prefix="/api")


def _get_setting(db: Session, key: str, default: str) -> str:
    row = db.query(UserSetting).filter(UserSetting.key == key).first()
    return row.value if row else default


def _set_setting(db: Session, key: str, value: str) -> None:
    row = db.query(UserSetting).filter(UserSetting.key == key).first()
    if row:
        row.value = value
    else:
        db.add(UserSetting(key=key, value=value))
    db.commit()


@router.get("/health")
async def health_check() -> dict[str, Any]:
    ollama_ok = await OllamaProvider(settings.ollama_base_url).is_running()
    blender_info = detect_blender_executable()
    return {
        "status": "ok",
        "ollama_running": ollama_ok,
        "blender_installed": blender_info["installed"],
        "blender_version": blender_info["version"],
    }


@router.get("/system/info")
def system_info() -> dict[str, Any]:
    return get_system_info()


@router.get("/ai/models")
async def list_ai_models(db: Session = Depends(get_db)) -> dict[str, Any]:
    active_llm = _get_setting(db, "active_llm", settings.default_llm)
    active_vision = _get_setting(db, "active_vision", settings.default_vision_model)
    fallback_llm = _get_setting(db, "fallback_llm", settings.fallback_llm)
    mgr = ModelManager()
    return await mgr.get_inventory(active_llm, active_vision, fallback_llm)


class ModelSelectRequest(BaseModel):
    model_name: str
    role: str = "language"  # language | vision | fallback


@router.post("/ai/models/select")
def select_ai_model(req: ModelSelectRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    key_map = {"language": "active_llm", "vision": "active_vision", "fallback": "fallback_llm"}
    key = key_map.get(req.role, "active_llm")
    _set_setting(db, key, req.model_name)
    return {"status": "updated", "role": req.role, "model_name": req.model_name}


class ModelDownloadRequest(BaseModel):
    model_name: str
    estimated_size_gb: float = 5.0


@router.post("/ai/models/download")
async def download_ai_model(req: ModelDownloadRequest) -> StreamingResponse:
    mgr = ModelManager()
    fit = mgr.check_hardware_fit(req.estimated_size_gb)
    if not fit["allowed"]:
        raise HTTPException(status_code=400, detail={"message": "Insufficient disk or RAM", "warnings": fit["warnings"]})

    async def event_stream():
        try:
            async for chunk in mgr.provider.pull_model_stream(req.model_name):
                yield f"data: {json.dumps(chunk)}\n\n"
            yield f"data: {json.dumps({'status': 'completed'})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'status': 'error', 'error': str(exc)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


class AITestRequest(BaseModel):
    model_name: Optional[str] = None
    prompt: str = "Respond with JSON: {\"status\": \"ready\", \"agent\": \"TEDDY\"}"


@router.post("/ai/test")
async def test_ai_model(req: AITestRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    model = req.model_name or _get_setting(db, "active_llm", settings.default_llm)
    provider = OllamaProvider(settings.ollama_base_url)
    try:
        reply = await provider.chat(model=model, messages=[{"role": "user", "content": req.prompt}], json_mode=True)
        return {"ok": True, "model": model, "reply": reply}
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message, "raw": exc.raw})


class ProjectCreateRequest(BaseModel):
    name: str
    mode: str = "3d_object"
    style: str = "stylized"
    detail_level: str = "medium"
    prompt: str = ""


@router.post("/projects")
def create_project(req: ProjectCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    proj = Project(
        name=req.name,
        mode=req.mode,
        style=req.style,
        detail_level=req.detail_level,
        prompt=req.prompt,
        workspace_path="",
        status="created",
    )
    db.add(proj)
    db.flush()
    workspace = create_project_workspace(
        req.name,
        proj.id,
        {
            "id": proj.id,
            "name": req.name,
            "mode": req.mode,
            "style": req.style,
            "detail_level": req.detail_level,
            "prompt": req.prompt,
        },
    )
    proj.workspace_path = str(workspace)
    db.commit()
    db.refresh(proj)
    return {
        "id": proj.id,
        "name": proj.name,
        "mode": proj.mode,
        "style": proj.style,
        "detail_level": proj.detail_level,
        "prompt": proj.prompt,
        "workspace_path": proj.workspace_path,
        "status": proj.status,
    }


@router.get("/projects")
def list_projects(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.query(Project).order_by(Project.updated_at.desc()).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "mode": p.mode,
            "style": p.style,
            "detail_level": p.detail_level,
            "prompt": p.prompt,
            "status": p.status,
            "blend_file": p.blend_file,
            "preview_image": p.preview_image,
            "workspace_path": p.workspace_path,
            "created_at": p.created_at,
            "updated_at": p.updated_at,
        }
        for p in rows
    ]


@router.get("/projects/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    assets = db.query(ExportedAsset).filter(ExportedAsset.project_id == project_id).all()
    refs = db.query(ReferenceImage).filter(ReferenceImage.project_id == project_id).all()
    jobs = db.query(GenerationJob).filter(GenerationJob.project_id == project_id).order_by(GenerationJob.started_at.desc()).all()
    return {
        "id": p.id,
        "name": p.name,
        "mode": p.mode,
        "style": p.style,
        "detail_level": p.detail_level,
        "prompt": p.prompt,
        "status": p.status,
        "blend_file": p.blend_file,
        "preview_image": p.preview_image,
        "workspace_path": p.workspace_path,
        "assets": [{"id": a.id, "type": a.asset_type, "file_path": a.file_path, "size_bytes": a.size_bytes} for a in assets],
        "references": [{"id": r.id, "filename": r.filename, "view_angle": r.view_angle, "file_path": r.file_path} for r in refs],
        "jobs": [{"id": j.id, "status": j.status, "current_operation": j.current_operation, "started_at": j.started_at} for j in jobs],
    }


@router.delete("/projects/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    if p.workspace_path:
        delete_project_workspace(Path(p.workspace_path))
    db.delete(p)
    db.commit()
    return {"status": "deleted"}


@router.post("/projects/{project_id}/references")
async def upload_reference_image(
    project_id: str,
    view_angle: str = "front",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    ref_dir = Path(p.workspace_path) / "references"
    ref_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "reference.png").name
    dest = ref_dir / safe_name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    rec = ReferenceImage(project_id=project_id, filename=safe_name, file_path=str(dest), view_angle=view_angle)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "filename": rec.filename, "file_path": rec.file_path, "view_angle": rec.view_angle}


@router.get("/assets/{asset_id}/file")
def serve_asset_file(asset_id: str, db: Session = Depends(get_db)) -> FileResponse:
    asset = db.query(ExportedAsset).filter(ExportedAsset.id == asset_id).first()
    if not asset or not Path(asset.file_path).exists():
        raise HTTPException(status_code=404, detail="Asset file not found")
    return FileResponse(asset.file_path)


class PlanRequest(BaseModel):
    prompt: str
    mode: str = "3d"
    style: str = "stylized"


@router.post("/creation/plan")
async def create_plan(req: PlanRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    active_llm = _get_setting(db, "active_llm", settings.default_llm)
    fallback_llm = _get_setting(db, "fallback_llm", settings.fallback_llm)
    agent = PlanningAgent(OllamaProvider(settings.ollama_base_url), active_llm, fallback_llm)
    try:
        plan, used = await agent.plan(req.prompt, "2d" if req.mode.startswith("2d") else "3d", req.style)
        return {"model": used, "plan": plan.model_dump()}
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})


class GenerateRequest(BaseModel):
    project_id: str
    prompt: str
    mode: str = "3d_object"
    style: str = "stylized"
    detail_level: str = "medium"
    visible_blender: bool = True
    human_desktop: bool = True
    reference_accurate: bool = True


@router.post("/creation/generate")
async def start_creation(req: GenerateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    proj = db.query(Project).filter(Project.id == req.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    job = GenerationJob(
        project_id=proj.id,
        status="queued",
        current_operation="Queued",
        prompt=req.prompt,
        mode=req.mode,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    active_llm = _get_setting(db, "active_llm", settings.default_llm)
    vision_model = _get_setting(db, "active_vision", settings.default_vision_model)
    fallback_llm = _get_setting(db, "fallback_llm", settings.fallback_llm)

    job_manager.start_generation_job(
        job_id=job.id,
        project_id=proj.id,
        prompt=req.prompt,
        mode=req.mode,
        style=req.style,
        detail_level=req.detail_level,
        active_llm=active_llm,
        vision_model=vision_model,
        fallback_llm=fallback_llm,
        visible_blender=req.visible_blender,
        human_desktop=req.human_desktop,
        reference_accurate=req.reference_accurate,
    )
    return {"job_id": job.id, "status": job.status}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "project_id": job.project_id,
        "status": job.status,
        "current_operation": job.current_operation,
        "plan": json.loads(job.plan_json) if job.plan_json else None,
        "spec": json.loads(job.spec_json) if job.spec_json else None,
        "error": json.loads(job.error_json) if job.error_json else None,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
    }


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> dict[str, bool]:
    return {"cancelled": job_manager.cancel_job(job_id)}


@router.post("/jobs/{job_id}/pause")
def pause_job(job_id: str) -> dict[str, bool]:
    return {"paused": job_manager.pause_job(job_id)}


@router.post("/jobs/{job_id}/resume")
def resume_job(job_id: str) -> dict[str, bool]:
    return {"resumed": job_manager.resume_job(job_id)}


@router.post("/jobs/{job_id}/stop")
def emergency_stop_job(job_id: str) -> dict[str, bool]:
    return {"stopped": job_manager.emergency_stop_job(job_id)}


@router.get("/jobs/{job_id}/state")
def get_job_live_state(job_id: str) -> dict[str, Any]:
    return job_manager.get_live_state(job_id)


@router.get("/jobs/{job_id}/screenshot")
def get_job_latest_screenshot(job_id: str) -> FileResponse:
    state = job_manager.get_live_state(job_id)
    shot = state.get("latest_screenshot")
    if not shot or not Path(shot).exists():
        raise HTTPException(status_code=404, detail="No screenshot captured yet")
    return FileResponse(shot)


@router.get("/jobs/{job_id}/logs")
def get_job_logs(job_id: str) -> dict[str, Any]:
    return {"job_id": job_id, "logs": job_manager.get_logs(job_id)}


@router.get("/jobs/{job_id}/stream")
async def stream_job_events(job_id: str) -> StreamingResponse:
    q = job_manager.subscribe(job_id)

    async def event_gen():
        try:
            while True:
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(ev)}\n\n"
                    if ev.get("status") in ("completed", "failed", "cancelled"):
                        break
                except asyncio.TimeoutError:
                    yield f"data: {json.dumps({'keepalive': True})}\n\n"
        finally:
            job_manager.unsubscribe(job_id, q)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


class BlenderDetectRequest(BaseModel):
    custom_path: Optional[str] = None


@router.post("/blender/detect")
def detect_blender(req: BlenderDetectRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    info = detect_blender_executable(req.custom_path)
    if info["installed"] and req.custom_path:
        _set_setting(db, "blender_path", info["path"])
    return info


class BlenderOpenRequest(BaseModel):
    project_id: str


@router.post("/blender/open")
def open_in_blender(req: BlenderOpenRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    proj = db.query(Project).filter(Project.id == req.project_id).first()
    if not proj or not proj.blend_file:
        raise HTTPException(status_code=404, detail="No .blend file found for this project")
    custom = _get_setting(db, "blender_path", settings.blender_path)
    try:
        pid = blender_runner.open_blend_file(Path(proj.blend_file), custom)
        return {"opened": True, "pid": pid, "blend_file": proj.blend_file}
    except TeddyException as exc:
        raise HTTPException(status_code=400, detail=exc.detail.model_dump())


class Direct3DRequest(BaseModel):
    project_id: str
    spec: SceneSpec
    visible: bool = True


@router.post("/3d/generate")
async def direct_3d_generate(req: Direct3DRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    proj = db.query(Project).filter(Project.id == req.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        res = await blender_runner.execute_scene_spec(
            job_id=f"direct_{proj.id[:8]}",
            spec=req.spec,
            workspace=Path(proj.workspace_path),
            visible=req.visible,
        )
        return res
    except TeddyException as exc:
        raise HTTPException(status_code=400, detail=exc.detail.model_dump())


class Direct2DRequest(BaseModel):
    project_id: str
    spec: Composition2DSpec


@router.post("/2d/generate")
def direct_2d_generate(req: Direct2DRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    proj = db.query(Project).filter(Project.id == req.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    outputs = export_2d_composition(req.spec, Path(proj.workspace_path) / "exports", stem=proj.name.replace(" ", "_"))
    return {"files": [str(p) for p in outputs]}


class TrainingRecordRequest(BaseModel):
    project_id: Optional[str] = None
    prompt: str
    structured_output: dict[str, Any]
    approved_by_user: bool = False


@router.post("/training/dataset")
def add_training_example(req: TrainingRecordRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not req.approved_by_user:
        raise HTTPException(status_code=400, detail="Explicit user consent (approved_by_user=true) is required.")
    rec = TrainingDatasetRecord(
        project_id=req.project_id,
        prompt=req.prompt,
        structured_output_json=json.dumps(req.structured_output),
        approved_by_user=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "saved": True}


@router.get("/training/status")
def training_status(db: Session = Depends(get_db)) -> dict[str, Any]:
    count = db.query(TrainingDatasetRecord).filter(TrainingDatasetRecord.approved_by_user.is_(True)).count()
    sys_info = get_system_info()
    vram_mb = sys_info["gpu"].get("vram_total_mb", 0)
    return {
        "approved_examples": count,
        "qlora_capable": vram_mb >= 8000,
        "vram_mb": vram_mb,
        "note": "8 GB VRAM supports 4-bit QLoRA on 3B–7B models; 9B+ models may require cloud/offload.",
    }
