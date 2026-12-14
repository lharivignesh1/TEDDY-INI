"""Specialised Scene Planner selecting strategy by geometry_type."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

from teddy_3d_engine.reference_analyser import ObjectSpecification


class ModellingStrategyPlan(BaseModel):
    object_name: str
    strategy: Literal["architectural", "hard_surface", "character", "organic"]
    detail_level: Literal["basic", "advanced", "professional", "ultra"] = "professional"
    stages: list[str] = Field(
        default_factory=lambda: [
            "Image Analysis",
            "Object Planning",
            "Geometry Blockout",
            "Detailed Modelling",
            "Surface Refinement",
            "Materials",
            "Textures",
            "Lighting & Camera",
            "Quality Inspection",
            "Save & Export",
        ]
    )
    techniques: list[str] = Field(default_factory=list)


def plan_modelling_strategy(
    spec: ObjectSpecification,
    prompt: str,
    detail_level: str = "professional",
) -> ModellingStrategyPlan:
    p = f"{spec.object_name} {prompt}".lower()
    if spec.geometry_type == "architectural" or any(k in p for k in ("house", "building", "room", "villa", "tower", "storey", "story")):
        strategy: Literal["architectural", "hard_surface", "character", "organic"] = "architectural"
        techniques = ["bmesh_walls", "boolean_openings", "bevel", "recessed_balcony", "railings", "procedural_plaster_wood_glass"]
    elif spec.geometry_type == "character" or any(k in p for k in ("teddy", "bear", "character", "plush", "figure")):
        strategy = "character"
        techniques = ["subdivision_surface", "organic_sculpt_profile", "hair_fur_particles", "facial_protection", "pbr_plush"]
    elif spec.geometry_type == "organic":
        strategy = "organic"
        techniques = ["subdivision_surface", "sculpt_displacement", "triposr_hybrid", "pbr_organic"]
    else:
        strategy = "hard_surface"
        techniques = ["bmesh_precision", "extrude", "inset", "solidify", "bevel", "lathe_or_curve_sweep"]

    dl = detail_level.lower()
    if dl not in ("basic", "advanced", "professional", "ultra"):
        dl = "professional"

    return ModellingStrategyPlan(
        object_name=spec.object_name,
        strategy=strategy,
        detail_level=dl,  # type: ignore[arg-type]
        techniques=techniques,
    )
