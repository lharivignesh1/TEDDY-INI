"""Project workspace directory manager for TEDDY_Projects."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from backend.app.core.config import settings

PROJECT_SUBDIRS = [
    "references",
    "specifications",
    "scripts",
    "blender",
    "textures",
    "renders",
    "exports",
    "previews",
    "logs",
    "reports",
]


def sanitize_folder_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_\- ]+", "", name).strip().replace(" ", "_")
    return cleaned or "Teddy_Project"


def create_project_workspace(project_name: str, project_id: str, metadata: dict[str, Any]) -> Path:
    slug = f"{sanitize_folder_name(project_name)}_{project_id[:8]}"
    root = settings.projects_dir / slug
    root.mkdir(parents=True, exist_ok=True)
    for sub in PROJECT_SUBDIRS:
        (root / sub).mkdir(parents=True, exist_ok=True)

    meta_path = root / "project.json"
    meta_path.write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")
    return root


def update_project_metadata(workspace: Path, metadata: dict[str, Any]) -> None:
    meta_path = workspace / "project.json"
    meta_path.write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")


def delete_project_workspace(workspace: Path) -> None:
    resolved = workspace.resolve()
    base = settings.projects_dir.resolve()
    if base in resolved.parents and resolved.exists():
        shutil.rmtree(resolved)
