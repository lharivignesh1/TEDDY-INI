"""Intelligent Skill Discovery & Retrieval Engine for TEDDY."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "skills" / "blender" / "SKILL_REGISTRY.json"

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "blender-core": [],
    "blender-scene-setup": ["house", "building", "room", "architecture", "scene", "floor"],
    "blender-hardsurface-modeling": ["chair", "table", "house", "building", "mug", "cup", "shoe", "car", "product", "mechanical", "furniture"],
    "blender-environment-kits": ["house", "building", "architecture", "exterior", "storey"],
    "blender-sculpting": ["teddy", "bear", "character", "organic", "animal", "sculpt", "plush", "face", "creature"],
    "blender-facial-shapekeys": ["teddy", "bear", "face", "smile", "eye", "character", "expression"],
    "blender-retopology-uv": ["shoe", "character", "teddy", "mug", "uv", "texture", "organic"],
    "blender-pbr-materials": ["ceramic", "mug", "wood", "chair", "house", "glass", "metal", "shoe", "teddy", "plush", "material"],
    "blender-texturing": ["wood", "shoe", "fabric", "ceramic", "wear", "grain", "texture"],
    "blender-hair-grooming": ["teddy", "bear", "fur", "hair", "plush", "fluffy"],
    "blender-lighting-lookdev": ["realistic", "studio", "render", "house", "chair", "mug", "teddy"],
    "blender-camera-framing": ["house", "chair", "mug", "teddy", "render", "camera"],
    "blender-rendering": ["render", "realistic", "eevee", "cycles"],
    "blender-asset-qa": [],
    "blender-interchange-qa": ["glb", "export"],
    "blender-export-pipelines": ["glb", "export"],
    "concept-target-visual-gate": ["reference", "image", "realistic"],
    "blender-staged-scene-construction": ["house", "character", "teddy", "chair"],
}


def load_registry() -> list[dict[str, Any]]:
    if not REGISTRY_PATH.exists():
        return []
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return data.get("skills", [])


def discover_skills(prompt: str, geometry_type: str = "hard_surface", max_skills: int = 8) -> list[dict[str, Any]]:
    """Select and rank only the relevant Blender skills for the current task."""
    text = f"{prompt} {geometry_type}".lower()
    registry = load_registry()
    scored: list[tuple[int, dict[str, Any]]] = []

    always_include = {"blender-core", "blender-asset-qa", "blender-pbr-materials", "blender-lighting-lookdev"}
    for entry in registry:
        sid = entry["id"]
        score = 10 if sid in always_include else 0
        for kw in CATEGORY_KEYWORDS.get(sid, []):
            if kw in text:
                score += 5
        if geometry_type == "architectural" and sid in ("blender-scene-setup", "blender-hardsurface-modeling", "blender-environment-kits", "blender-camera-framing"):
            score += 8
        elif geometry_type == "character" and sid in ("blender-sculpting", "blender-hair-grooming", "blender-facial-shapekeys", "blender-retopology-uv"):
            score += 8
        elif geometry_type == "organic" and sid in ("blender-sculpting", "blender-retopology-uv", "concept-target-visual-gate"):
            score += 8
        elif geometry_type == "hard_surface" and sid in ("blender-hardsurface-modeling", "blender-texturing", "blender-camera-framing"):
            score += 8

        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:max_skills]]
