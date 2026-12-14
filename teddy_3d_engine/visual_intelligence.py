"""TEDDY Visual Intelligence Agent: combines CV measurements with Vision LLM reasoning."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, Optional

import numpy as np
from PIL import Image
from pydantic import BaseModel, Field

from ai_engine.agents.agents import BaseTeddyAgent
from ai_engine.image_to_3d.triposr_engine import _remove_background_ai
from ai_engine.providers.ollama_provider import OllamaProvider


class ComponentAnalysis(BaseModel):
    name: str
    shape: str
    position: str
    dimensions: dict[str, float] = Field(default_factory=dict)
    colour: str = "#CCCCCC"
    material: str = "Matte"
    details: list[str] = Field(default_factory=list)


class VisualAnalysisSpec(BaseModel):
    object_name: str = "Character"
    category: str = "Cartoon character"
    reference_views: list[str] = Field(default_factory=lambda: ["front"])
    overall_style: str = "Stylized cartoon"
    proportions: dict[str, float] = Field(default_factory=dict)
    cv_metrics: dict[str, Any] = Field(default_factory=dict)
    style_traits: dict[str, Any] = Field(default_factory=dict)
    components: list[ComponentAnalysis] = Field(default_factory=list)
    modelling_requirements: list[str] = Field(default_factory=list)
    uncertain_features: list[str] = Field(default_factory=list)
    quality_requirements: list[str] = Field(default_factory=list)


def _rgb_to_hex(rgb: np.ndarray) -> str:
    r, g, b = [int(max(0, min(255, c))) for c in rgb[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def extract_cv_visual_metrics(image_path: Path, cutout_save_path: Optional[Path] = None) -> dict[str, Any]:
    """Perform foreground segmentation, contour bounding box, symmetry, and vertical region colour analysis."""
    with Image.open(image_path) as raw_img:
        rgba = _remove_background_ai(raw_img)
        if cutout_save_path:
            cutout_save_path.parent.mkdir(parents=True, exist_ok=True)
            rgba.save(cutout_save_path, format="PNG")

    arr = np.array(rgba)
    alpha = arr[:, :, 3] > 128
    ys, xs = np.where(alpha)
    if len(ys) == 0:
        return {"aspect_ratio": 0.6, "region_colors": {}, "symmetry_score": 0.8}

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    fg_h = max(1, y1 - y0)
    fg_w = max(1, x1 - x0)

    # Symmetry check on foreground mask
    crop_mask = alpha[y0:y1, x0:x1].astype(np.float32)
    flipped = np.fliplr(crop_mask)
    inter = np.logical_and(crop_mask > 0.5, flipped > 0.5).sum()
    union = max(1, np.logical_or(crop_mask > 0.5, flipped > 0.5).sum())
    symmetry_score = round(float(inter / union), 3)

    # Sample median RGB in vertical bands of the foreground
    def _band_hex(f0: float, f1: float, fallback: str, ignore_dark: bool = False) -> str:
        by0 = y0 + int(fg_h * f0)
        by1 = y0 + max(int(fg_h * f0) + 1, int(fg_h * f1))
        band_alpha = alpha[by0:by1, x0:x1]
        band_rgb = arr[by0:by1, x0:x1, :3]
        pts = band_rgb[band_alpha]
        if ignore_dark and len(pts) >= 10:
            bright = pts[pts.mean(axis=1) > 105]
            if len(bright) >= 10:
                pts = bright
        if len(pts) < 10:
            return fallback
        return _rgb_to_hex(np.median(pts, axis=0))

    # Estimate head-to-body ratio from horizontal width profile (neck pinch detection)
    widths = crop_mask.sum(axis=1)
    search_start = int(fg_h * 0.28)
    search_end = int(fg_h * 0.58)
    if search_end > search_start:
        neck_rel = int(np.argmin(widths[search_start:search_end])) + search_start
        head_to_body_ratio = round(float(neck_rel / fg_h), 3)
    else:
        head_to_body_ratio = 0.40

    return {
        "bbox": [x0, y0, x1, y1],
        "foreground_width": fg_w,
        "foreground_height": fg_h,
        "aspect_ratio": round(float(fg_w / fg_h), 3),
        "head_to_body_ratio": head_to_body_ratio,
        "symmetry_score": symmetry_score,
        "region_colors": {
            "crown_hair": _band_hex(0.02, 0.14, "#1A1A1A"),
            "face_skin": _band_hex(0.18, 0.38, "#E8BDA2", ignore_dark=True),
            "upper_clothing": _band_hex(0.46, 0.66, "#C82824"),
            "lower_clothing": _band_hex(0.68, 0.84, "#F2C40F"),
            "footwear": _band_hex(0.88, 0.99, "#F09A1A"),
        },
    }


VISUAL_INTEL_PROMPT = """You are TEDDY's Visual Intelligence Agent.
Combine the uploaded reference image with the measured Computer Vision (CV) metrics below.
Return ONLY valid JSON matching this schema:
{
  "object_name": "name of character or object",
  "category": "Cartoon character | Architectural | Hard-surface | Animal | Organic",
  "overall_style": "Stylized cartoon | Realistic | Architectural",
  "style_traits": {
    "hair_style": "close_cropped | voluminous_swept | spiky | long | none",
    "eye_style": "black_with_white_highlight | iris_pupil | glossy_bead",
    "mouth_style": "open_oval | smiling | neutral",
    "cheek_fullness": "chubby | normal | slim",
    "upper_garment": "tshirt | hoodie | jacket | none",
    "has_vest": false,
    "lower_garment": "shorts | trousers | skirt | none",
    "has_socks": true,
    "has_backpack": false,
    "has_wristwatch": false
  },
  "components": [
    {"name": "head", "shape": "wide rounded chibi head with prominent chubby cheeks", "position": "top", "colour": "#DFB49D", "material": "Skin", "details": ["chubby cheek silhouette"]},
    {"name": "hair", "shape": "short close-cropped black hair cap", "position": "top and back of head", "colour": "#151515", "material": "Hair", "details": ["curved hairline"]},
    {"name": "eyes", "shape": "large oval black eyes with white circular pupils", "position": "upper-mid face", "colour": "#111111", "material": "Glossy plastic", "details": ["thin curved eyelid line", "thick curved black eyebrows above"]},
    {"name": "mouth", "shape": "open oval mouth cavity", "position": "lower cheek", "colour": "#D97E6A", "material": "Skin", "details": ["recessed oval opening"]},
    {"name": "upper_clothing", "shape": "red short/long-sleeve shirt", "position": "torso", "colour": "#C82824", "material": "Fabric", "details": []},
    {"name": "lower_clothing", "shape": "yellow shorts", "position": "hips and upper thighs", "colour": "#F2C40F", "material": "Fabric", "details": ["wide leg openings"]},
    {"name": "footwear", "shape": "orange-yellow slip-on shoes with white socks", "position": "feet", "colour": "#F09A1A", "material": "Rubber", "details": ["white socks above shoes"]}
  ],
  "modelling_requirements": ["accurate head-to-body ratio", "recessed oval mouth", "thick curved eyebrows"],
  "uncertain_features": ["back of head and back of shirt inferred conservatively"],
  "quality_requirements": ["clean silhouette", "exact colour match", "no invented accessories"]
}
STRICT: Only include features visible in the reference!"""


class TeddyVisualIntelligenceAgent(BaseTeddyAgent):
    def __init__(self, provider: OllamaProvider, model: str, fallback_model: Optional[str] = None):
        super().__init__(provider, model, fallback_model)

    async def analyse_image(
        self,
        image_path: Optional[Path],
        prompt: str,
        cutout_path: Optional[Path] = None,
    ) -> tuple[VisualAnalysisSpec, str]:
        cv_metrics: dict[str, Any] = {}
        if image_path and image_path.exists():
            cv_metrics = extract_cv_visual_metrics(image_path, cutout_save_path=cutout_path)

        user_msg = (
            f"User prompt: {prompt}\n"
            f"Measured CV metrics (ground-truth bounding box, proportions, and region colors): {json.dumps(cv_metrics)}"
        )
        data, used_model = await self._chat_json(
            VISUAL_INTEL_PROMPT,
            user_msg,
            image_paths=[str(image_path)] if (image_path and image_path.exists()) else None,
        )
        data["cv_metrics"] = cv_metrics
        data.setdefault("proportions", {})
        if cv_metrics:
            data["proportions"]["head_to_body_ratio"] = cv_metrics.get("head_to_body_ratio", 0.42)
            data["proportions"]["aspect_ratio"] = cv_metrics.get("aspect_ratio", 0.6)
            data["proportions"]["symmetry_score"] = cv_metrics.get("symmetry_score", 0.85)
        # Reconcile eye_style if component description specifies black oval eyes with white highlights
        traits = data.setdefault("style_traits", {})
        for comp in data.get("components", []):
            if str(comp.get("name", "")).lower() == "eyes":
                desc = f"{comp.get('shape', '')} {' '.join(comp.get('details', []))}".lower()
                if "black" in desc and ("white" in desc or "highlight" in desc or "pupil" in desc):
                    traits["eye_style"] = "black_with_white_highlight"
        return VisualAnalysisSpec.model_validate(data), used_model
