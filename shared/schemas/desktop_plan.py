"""Schemas for TEDDY's Reference-Accurate Human-Like Desktop Blender Agent."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class ReferenceComponentSpec(BaseModel):
    name: str
    shape_hint: str
    relative_size: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)
    relative_position: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    color_hex: str = "#8B5A2B"
    material_type: Literal["plush", "fur", "wood", "plastic", "metal", "fabric", "glass", "clay", "matte"] = "matte"
    roughness: float = Field(default=0.6, ge=0.0, le=1.0)
    metallic: float = Field(default=0.0, ge=0.0, le=1.0)

    @field_validator("material_type", mode="before")
    @classmethod
    def normalize_material_type(cls, v: Any) -> str:
        if not isinstance(v, str):
            return "matte"
        m = v.lower().strip()
        allowed = {"plush", "fur", "wood", "plastic", "metal", "fabric", "glass", "clay", "matte"}
        if m in allowed:
            return m
        aliases = {"satin": "fabric", "silk": "fabric", "cloth": "fabric", "cotton": "fabric", "felt": "fabric", "glossy": "plastic", "ceramic": "clay", "leather": "matte"}
        return aliases.get(m, "matte")

    @field_validator("color_hex", mode="before")
    @classmethod
    def normalize_color_hex(cls, v: Any) -> str:
        if isinstance(v, int):
            return f"#{max(0, min(0xFFFFFF, v)):06X}"
        return str(v) if v is not None else "#8B5A2B"


class ReferenceSpecification(BaseModel):
    subject: str
    reference_accurate: bool = True
    silhouette_summary: str
    overall_proportions: str
    symmetry: Literal["bilateral", "radial", "asymmetric", "unknown"] = "bilateral"
    components: list[ReferenceComponentSpec] = Field(default_factory=list, min_length=1, max_length=24)
    forbidden_additions: list[str] = Field(
        default_factory=lambda: [
            "extra characters",
            "furniture",
            "trees",
            "flowers",
            "unrequested accessories",
            "unrequested backgrounds",
            "decorative props",
        ]
    )


DesktopActionType = Literal[
    "clear_default_scene",
    "add_mesh",
    "move",
    "scale",
    "rotate",
    "enter_edit_mode",
    "exit_edit_mode",
    "enter_sculpt_mode",
    "select_mode",
    "extrude",
    "inset",
    "bevel",
    "subdivide",
    "shade_smooth",
    "set_material_preview",
    "inspect_view",
    "apply_color_via_ui",
    "save_blend",
]


class DesktopModellingStep(BaseModel):
    step_id: int
    stage: str
    tool: str
    target_object: str
    action: DesktopActionType
    mesh_type: Optional[Literal["cube", "uv_sphere", "cylinder", "cone", "torus", "plane"]] = None
    axis: Optional[Literal["X", "Y", "Z"]] = None
    value: Optional[float] = None
    vector: Optional[list[float]] = None
    view_name: Optional[Literal["front", "side", "back", "top", "three_quarter"]] = None
    color_hex: Optional[str] = None
    roughness: Optional[float] = None
    description: str


class DesktopModellingPlan(BaseModel):
    subject: str
    reference_accurate: bool = True
    steps: list[DesktopModellingStep] = Field(..., min_length=1, max_length=120)
