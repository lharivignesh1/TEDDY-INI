"""TEDDY 3D Modelling Planner: converts VisualAnalysisSpec into hierarchical modelling_plan.json."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field

from teddy_3d_engine.visual_intelligence import VisualAnalysisSpec


class HierarchyNode(BaseModel):
    name: str
    technique: str
    material: str
    colour: str
    children: list["HierarchyNode"] = Field(default_factory=list)


class ModellingPlanSpec(BaseModel):
    object_name: str
    strategy: str
    head_to_body_ratio: float
    region_colors: dict[str, str] = Field(default_factory=dict)
    style_traits: dict[str, Any] = Field(default_factory=dict)
    hierarchy: HierarchyNode
    stage_a_tasks: list[str] = Field(default_factory=list)
    stage_b_tasks: list[str] = Field(default_factory=list)


def build_modelling_plan(vis: VisualAnalysisSpec) -> ModellingPlanSpec:
    rc = vis.cv_metrics.get("region_colors", {})
    traits = vis.style_traits or {}
    ratio = float(vis.proportions.get("head_to_body_ratio", 0.42))

    # Resolve component colors from Vision components or measured CV region colors
    comp_colors = {c.name.lower(): c.colour for c in vis.components}
    skin_col = comp_colors.get("head") or comp_colors.get("face") or rc.get("face_skin", "#E8BDA2")
    hair_col = comp_colors.get("hair") or rc.get("crown_hair", "#151515")
    upper_col = comp_colors.get("upper_clothing") or comp_colors.get("clothing") or rc.get("upper_clothing", "#C82824")
    lower_col = comp_colors.get("lower_clothing") or rc.get("lower_clothing", "#F2C40F")
    shoe_col = comp_colors.get("footwear") or comp_colors.get("shoes") or rc.get("footwear", "#F09A1A")

    hierarchy = HierarchyNode(
        name=vis.object_name,
        technique="two_stage_character_modelling",
        material="MultiMaterial",
        colour=upper_col,
        children=[
            HierarchyNode(
                name="Head",
                technique="subdivision_and_cheek_sculpt",
                material="Skin",
                colour=skin_col,
                children=[
                    HierarchyNode(name="Eyes", technique="layered_eyeballs_and_eyelids", material="Glossy", colour="#111111"),
                    HierarchyNode(name="Eyebrows", technique="tapered_bezier_curves", material="Hair", colour=hair_col),
                    HierarchyNode(name="Mouth", technique="recessed_oral_cavity_or_lips", material="Skin", colour="#D97E6A"),
                    HierarchyNode(name="Ears", technique="subsurf_with_inner_recess", material="Skin", colour=skin_col),
                ],
            ),
            HierarchyNode(name="Hair", technique=f"hair_{traits.get('hair_style', 'close_cropped')}", material="Hair", colour=hair_col),
            HierarchyNode(name="UpperClothing", technique=f"clothing_{traits.get('upper_garment', 'tshirt')}", material="Fabric", colour=upper_col),
            HierarchyNode(name="LowerClothing", technique=f"clothing_{traits.get('lower_garment', 'shorts')}", material="Fabric", colour=lower_col),
            HierarchyNode(name="Hands", technique="anatomical_palm_thumb_fingers", material="Skin", colour=skin_col),
            HierarchyNode(name="Footwear", technique="multipart_shoes_and_socks", material="Rubber", colour=shoe_col),
        ],
    )

    return ModellingPlanSpec(
        object_name=vis.object_name,
        strategy="character" if "character" in vis.category.lower() or "cartoon" in vis.overall_style.lower() else "general",
        head_to_body_ratio=ratio,
        region_colors={
            "skin": skin_col,
            "hair": hair_col,
            "upper": upper_col,
            "lower": lower_col,
            "shoe": shoe_col,
        },
        style_traits=traits,
        hierarchy=hierarchy,
        stage_a_tasks=[
            "Block out calibrated head-to-body ratio and chibi/cartoon torso silhouette",
            "Position legs, arms, and cheek volume",
            "Render Stage A shape check",
        ],
        stage_b_tasks=[
            "Refine eye sockets, layered eyeballs, thick curved eyebrows, and mouth geometry",
            "Build reference-matched hair style (cropped cap vs swept strands)",
            "Model clothing layers, anatomical hands, socks, and shoes",
            "Apply Principled BSDF materials with reference-extracted colours",
        ],
    )
