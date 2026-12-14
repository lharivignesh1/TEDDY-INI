"""Validated structured schemas for TEDDY 2D, 3D, Vision, and Planning."""

from __future__ import annotations

import re
from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator

SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_\-\. ]{1,64}$")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def _validate_safe_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned or not SAFE_NAME_RE.match(cleaned):
        raise ValueError(f"Unsafe or invalid identifier: {value!r}")
    return cleaned


class MaterialSpec(BaseModel):
    name: str = "TeddyMaterial"
    color: str = "#8B5A2B"
    roughness: float = Field(default=0.5, ge=0.0, le=1.0)
    metallic: float = Field(default=0.0, ge=0.0, le=1.0)
    subsurface_weight: float = Field(default=0.0, ge=0.0, le=1.0)
    specular: float = Field(default=0.5, ge=0.0, le=1.0)
    procedural_texture: Optional[Literal["none", "noise", "fur_strands", "wood", "fabric"]] = "none"
    bump_strength: float = Field(default=0.0, ge=0.0, le=2.0)

    @field_validator("color", mode="before")
    @classmethod
    def normalize_color(cls, v: Any) -> str:
        if isinstance(v, int):
            return "#111111" if v == 0 else "__FROM_NAME__"
        if isinstance(v, (list, tuple)) and len(v) >= 3:
            rgb = [int(c * 255) if isinstance(c, float) and c <= 1.0 else int(c) for c in v[:3]]
            return f"#{max(0,min(255,rgb[0])):02X}{max(0,min(255,rgb[1])):02X}{max(0,min(255,rgb[2])):02X}"
        if isinstance(v, str):
            s = v.strip().lower()
            if s.startswith("#") and re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", s):
                return s.upper()
            if re.fullmatch(r"[0-9a-f]{6}", s):
                return f"#{s.upper()}"
            named = {
                "caramel": "#B56527",
                "caramel-brown": "#B56527",
                "brown": "#6B3A1E",
                "dark brown": "#4A2511",
                "cream": "#F2DEC0",
                "beige": "#E8CFAF",
                "black": "#111111",
                "white": "#F5F5F5",
                "red": "#D93829",
                "blue": "#2563EB",
                "green": "#16A34A",
                "tan": "#D2A679",
            }
            for k, hx in named.items():
                if k in s:
                    return hx
            return "__FROM_NAME__"
        return "__FROM_NAME__"

    def model_post_init(self, __context: Any) -> None:
        if self.color == "__FROM_NAME__":
            n = self.name.lower()
            if "cream" in n or "muzzle" in n or "paw" in n or "inner" in n:
                self.color = "#F2DEC0"
            elif "black" in n or "eye" in n:
                self.color = "#111111"
            elif "bow" in n or "nose" in n or "dark" in n:
                self.color = "#5C2E14"
            elif "red" in n:
                self.color = "#D93829"
            else:
                self.color = "#B56527"

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_safe_name(v)


class ModifierSpec(BaseModel):
    type: Literal["bevel", "subdivision", "mirror", "solidify", "array", "remesh"]
    width: Optional[float] = Field(default=0.05, ge=0.0, le=5.0)
    segments: Optional[int] = Field(default=3, ge=1, le=16)
    levels: Optional[int] = Field(default=2, ge=1, le=4)
    render_levels: Optional[int] = Field(default=2, ge=1, le=4)
    axis: Optional[Literal["X", "Y", "Z"]] = "X"
    thickness: Optional[float] = Field(default=0.05, ge=0.001, le=2.0)
    count: Optional[int] = Field(default=3, ge=1, le=50)
    offset: Optional[list[float]] = None


class FurSpec(BaseModel):
    enabled: bool = True
    length: float = Field(default=0.04, ge=0.002, le=0.5)
    density: int = Field(default=800, ge=50, le=10000)
    color_variation: float = Field(default=0.15, ge=0.0, le=1.0)
    facial_protection: bool = True


class SceneObjectSpec(BaseModel):
    type: Literal["cube", "uv_sphere", "cylinder", "cone", "torus", "plane", "curve", "text", "empty"]
    name: str
    location: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    rotation: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    dimensions: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)
    scale: Optional[list[float]] = Field(default=None, min_length=3, max_length=3)
    parent: Optional[str] = None
    collection: Optional[str] = "SceneObjects"
    material: Optional[Union[str, MaterialSpec]] = None
    modifiers: list[ModifierSpec] = Field(default_factory=list, max_length=8)
    fur: Optional[FurSpec] = None
    text_body: Optional[str] = Field(default=None, max_length=256)

    @field_validator("type", mode="before")
    @classmethod
    def normalize_obj_type(cls, v: Any) -> Any:
        if not isinstance(v, str):
            return v
        u = v.lower().strip()
        aliases = {"sphere": "uv_sphere", "box": "cube", "rect": "plane"}
        return aliases.get(u, u)

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_safe_name(v)

    @field_validator("location")
    @classmethod
    def check_location(cls, v: list[float]) -> list[float]:
        for coord in v:
            if abs(coord) > 200.0:
                raise ValueError(f"Coordinate {coord} exceeds safe scene bounds (-200..200)")
        return v

    @field_validator("dimensions")
    @classmethod
    def check_dimensions(cls, v: list[float]) -> list[float]:
        for dim in v:
            if dim <= 0.0 or dim > 100.0:
                raise ValueError(f"Dimension {dim} must be in (0, 100]")
        return v


class BoneSpec(BaseModel):
    name: str
    head: list[float] = Field(min_length=3, max_length=3)
    tail: list[float] = Field(min_length=3, max_length=3)
    parent: Optional[str] = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_safe_name(v)


class ArmatureSpec(BaseModel):
    name: str = "TeddyArmature"
    bones: list[BoneSpec] = Field(default_factory=list, max_length=64)
    target_objects: list[str] = Field(default_factory=list)
    automatic_weights: bool = True


class AnimationKeyframeSpec(BaseModel):
    frame: int = Field(ge=1, le=2000)
    bone_name: Optional[str] = None
    location: Optional[list[float]] = Field(default=None, min_length=3, max_length=3)
    rotation_euler: Optional[list[float]] = Field(default=None, min_length=3, max_length=3)


class AnimationSpec(BaseModel):
    action_name: str = "TeddyAction"
    target_name: str = "TeddyArmature"
    fps: int = Field(default=24, ge=12, le=60)
    frame_start: int = Field(default=1, ge=1, le=1000)
    frame_end: int = Field(default=60, ge=2, le=2000)
    keyframes: list[AnimationKeyframeSpec] = Field(default_factory=list, max_length=200)


class LightSpec(BaseModel):
    name: str = "KeyLight"
    type: Literal["SUN", "POINT", "AREA", "SPOT"] = "AREA"
    location: list[float] = Field(default_factory=lambda: [4.0, -4.0, 5.0], min_length=3, max_length=3)
    energy: float = Field(default=250.0, ge=0.0, le=50000.0)
    color: str = "#FFF8EE"

    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v: Any) -> Any:
        if not isinstance(v, str):
            return v
        u = v.upper().strip()
        aliases = {"DIRECTIONAL": "SUN", "AMBIENT": "AREA", "HEMI": "AREA"}
        return aliases.get(u, u)

    @field_validator("color", mode="before")
    @classmethod
    def normalize_light_color(cls, v: Any) -> str:
        if isinstance(v, int):
            return f"#{max(0, min(0xFFFFFF, v)):06X}"
        return str(v) if v is not None else "#FFF8EE"


class LightingSpec(BaseModel):
    preset: Literal["studio", "soft", "dramatic", "outdoor"] = "studio"
    lights: list[LightSpec] = Field(default_factory=list, max_length=8)


class CameraSpec(BaseModel):
    name: str = "MainCamera"
    location: list[float] = Field(default_factory=lambda: [0.0, -5.5, 2.2], min_length=3, max_length=3)
    target: list[float] = Field(default_factory=lambda: [0.0, 0.0, 1.0], min_length=3, max_length=3)
    focal_length: float = Field(default=50.0, ge=15.0, le=200.0)


class ResourceBudget(BaseModel):
    max_objects: int = Field(default=150, ge=1, le=500)
    max_subdivision_level: int = Field(default=3, ge=1, le=4)
    render_samples: int = Field(default=32, ge=4, le=256)
    resolution_x: int = Field(default=1024, ge=256, le=3840)
    resolution_y: int = Field(default=1024, ge=256, le=2160)


class SceneSpec(BaseModel):
    mode: Literal["3d"] = "3d"
    project_name: str = "TeddyProject"
    style: str = "stylized"
    detail_level: Literal["basic", "medium", "high", "ultra"] = "medium"
    objects: list[SceneObjectSpec] = Field(..., min_length=1, max_length=150)
    armature: Optional[ArmatureSpec] = None
    animations: list[AnimationSpec] = Field(default_factory=list, max_length=10)
    lighting: LightingSpec = Field(default_factory=LightingSpec)
    camera: CameraSpec = Field(default_factory=CameraSpec)
    exports: list[Literal["blend", "glb", "gltf", "obj", "fbx", "png"]] = Field(
        default_factory=lambda: ["blend", "glb", "png"]
    )
    budget: ResourceBudget = Field(default_factory=ResourceBudget)

    @field_validator("project_name")
    @classmethod
    def check_project_name(cls, v: str) -> str:
        return _validate_safe_name(v)


class Element2DSpec(BaseModel):
    type: Literal["rect", "circle", "ellipse", "polygon", "line", "text", "path"]
    id: str = "el"
    x: Optional[float] = 0.0
    y: Optional[float] = 0.0
    width: Optional[float] = 100.0
    height: Optional[float] = 100.0
    cx: Optional[float] = None
    cy: Optional[float] = None
    r: Optional[float] = None
    rx: Optional[float] = None
    ry: Optional[float] = None
    x1: Optional[float] = None
    y1: Optional[float] = None
    x2: Optional[float] = None
    y2: Optional[float] = None
    points: Optional[str] = None
    d: Optional[str] = None
    text: Optional[str] = None
    font_size: Optional[int] = Field(default=32, ge=6, le=400)
    font_family: Optional[str] = "Segoe UI, Arial, sans-serif"
    font_weight: Optional[str] = "normal"
    text_anchor: Optional[Literal["start", "middle", "end"]] = "start"
    fill: Optional[str] = "#3B82F6"
    stroke: Optional[str] = "none"
    stroke_width: Optional[float] = 0.0
    opacity: Optional[float] = Field(default=1.0, ge=0.0, le=1.0)
    border_radius: Optional[float] = 0.0


class Composition2DSpec(BaseModel):
    mode: Literal["2d"] = "2d"
    title: str = "Teddy 2D Design"
    width: int = Field(default=1024, ge=64, le=4096)
    height: int = Field(default=1024, ge=64, le=4096)
    background: str = "#0F172A"
    elements: list[Element2DSpec] = Field(..., min_length=1, max_length=300)
    exports: list[Literal["svg", "png", "jpg"]] = Field(default_factory=lambda: ["svg", "png"])


class VisionAnalysisResult(BaseModel):
    summary: str
    detected_objects: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    materials: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    proportions_notes: str = ""
    symmetry: str = "unknown"
    visible_vs_inferred: str = (
        "Visible features extracted from reference image(s); hidden back/side geometry is inferred."
    )
    reconstruction_confidence: float = Field(default=0.65, ge=0.0, le=1.0)
    raw_notes: dict[str, Any] = Field(default_factory=dict)


class CreationPlan(BaseModel):
    mode: Literal["2d", "3d"]
    summary: str
    technique: str
    components: list[str] = Field(default_factory=list)
    estimated_complexity: Literal["low", "medium", "high"] = "medium"
    notes: list[str] = Field(default_factory=list)
