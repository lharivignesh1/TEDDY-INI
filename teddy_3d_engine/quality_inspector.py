"""TEDDY Quality Inspection Agent: Quantitative CV metrics (IoU, Proportions, Colour, SSIM) + Vision comparison."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

import numpy as np
from PIL import Image

from ai_engine.agents.agents import _extract_json
from ai_engine.image_to_3d.triposr_engine import _remove_background_ai
from ai_engine.providers.ollama_provider import OllamaProvider

VISUAL_COMPARE_PROMPT = """You are TEDDY's Quality Inspection Agent.
Image 1 is the uploaded reference. Image 2 is the Blender 3D render.
Evaluate visual differences and return ONLY valid JSON:
{
  "missing_features": ["list any missing visible features, empty if none"],
  "recommended_corrections": ["specific actionable Blender corrections if needed"],
  "overall_verdict": "pass|needs_refinement"
}"""


def _foreground_mask_and_rgb(img_path: Path, size: int = 128) -> tuple[np.ndarray, np.ndarray]:
    with Image.open(img_path) as im:
        rgba = _remove_background_ai(im).resize((size, size), Image.Resampling.BILINEAR)
    arr = np.array(rgba)
    mask = arr[:, :, 3] > 96
    return mask, arr[:, :, :3].astype(np.float32)


def compute_quantitative_cv_metrics(reference_image: Path, render_image: Path) -> dict[str, Any]:
    """Compute Silhouette IoU, Proportion Accuracy, Colour Distribution Accuracy, and Structural Similarity."""
    if not reference_image.exists() or not render_image.exists():
        return {}

    ref_mask, ref_rgb = _foreground_mask_and_rgb(reference_image, 128)
    ren_mask, ren_rgb = _foreground_mask_and_rgb(render_image, 128)

    def _bbox_aspect(mask: np.ndarray) -> tuple[float, np.ndarray]:
        ys, xs = np.where(mask)
        if len(ys) == 0:
            return 1.0, mask
        y0, y1 = ys.min(), ys.max() + 1
        x0, x1 = xs.min(), xs.max() + 1
        crop = Image.fromarray((mask[y0:y1, x0:x1].astype(np.uint8) * 255)).resize((96, 96))
        return float((x1 - x0) / max(1, y1 - y0)), (np.array(crop) > 128)

    ref_ar, ref_norm = _bbox_aspect(ref_mask)
    ren_ar, ren_norm = _bbox_aspect(ren_mask)

    # 1. Silhouette IoU (normalized to centered bounding box)
    inter = np.logical_and(ref_norm, ren_norm).sum()
    union = max(1, np.logical_or(ref_norm, ren_norm).sum())
    silhouette_accuracy = round(float(inter / union) * 100.0, 1)

    # 2. Proportion Accuracy (aspect ratio similarity)
    ar_diff = abs(ref_ar - ren_ar) / max(ref_ar, ren_ar, 1e-4)
    proportion_accuracy = round(max(0.0, (1.0 - ar_diff) * 100.0), 1)

    # 3. Colour Distribution Accuracy (RGB histogram intersection on foreground)
    ref_pts = ref_rgb[ref_mask]
    ren_pts = ren_rgb[ren_mask]
    if len(ref_pts) > 20 and len(ren_pts) > 20:
        sims = []
        for c in range(3):
            h1, _ = np.histogram(ref_pts[:, c], bins=16, range=(0, 255), density=True)
            h2, _ = np.histogram(ren_pts[:, c], bins=16, range=(0, 255), density=True)
            h1 /= max(h1.sum(), 1e-6)
            h2 /= max(h2.sum(), 1e-6)
            sims.append(float(np.minimum(h1, h2).sum()))
        colour_accuracy = round((sum(sims) / 3.0) * 100.0, 1)
    else:
        colour_accuracy = 50.0

    # 4. Structural Similarity (normalized luminance correlation)
    ref_gray = ref_rgb.mean(axis=2) / 255.0
    ren_gray = ren_rgb.mean(axis=2) / 255.0
    r1 = ref_gray - ref_gray.mean()
    r2 = ren_gray - ren_gray.mean()
    denom = float(np.sqrt((r1**2).sum() * (r2**2).sum()))
    ncc = float((r1 * r2).sum() / denom) if denom > 1e-6 else 0.0
    structural_similarity = round(max(0.0, min(100.0, (ncc + 1.0) * 50.0)), 1)

    return {
        "silhouette_accuracy": silhouette_accuracy,
        "proportion_accuracy": proportion_accuracy,
        "colour_accuracy": colour_accuracy,
        "structural_similarity": structural_similarity,
    }


async def compare_render_with_reference(
    provider: OllamaProvider,
    vision_model: str,
    reference_image: Path,
    render_image: Path,
) -> dict[str, Any]:
    cv_scores = compute_quantitative_cv_metrics(reference_image, render_image)
    if not reference_image.exists() or not render_image.exists():
        return {"overall_verdict": "skipped", **cv_scores}
    try:
        raw = await provider.chat(
            model=vision_model,
            messages=[
                {"role": "system", "content": VISUAL_COMPARE_PROMPT},
                {"role": "user", "content": "Compare Image 1 (reference) and Image 2 (Blender render)."},
            ],
            json_mode=True,
            temperature=0.1,
            image_paths=[str(reference_image), str(render_image)],
            timeout_sec=60.0,
        )
        vis_json = _extract_json(raw)
        if isinstance(vis_json, dict):
            return {**cv_scores, **vis_json}
    except Exception as exc:
        return {**cv_scores, "overall_verdict": "cv_only", "reason": f"Vision comparison error: {exc}"}
    return {**cv_scores, "overall_verdict": "cv_only"}


def generate_quality_report(
    project_name: str,
    strategy: str,
    blender_report: dict[str, Any],
    blend_path: Path,
    glb_path: Path,
    render_path: Path,
    report_md_path: Path,
    elapsed_sec: float,
    visual_eval: Optional[dict[str, Any]] = None,
    report_json_path: Optional[Path] = None,
) -> dict[str, Any]:
    if not isinstance(visual_eval, dict):
        visual_eval = None
    objects = [o for o in blender_report.get("objects", []) if isinstance(o, dict)]
    total_verts = sum(o.get("vertices", 0) for o in objects)
    missing_materials = [o["name"] for o in objects if not o.get("materials")]
    exports_ok = blend_path.exists() and glb_path.exists() and render_path.exists()
    passed = len(objects) > 0 and exports_ok and len(missing_materials) == 0

    lines = [
        f"# Quality Inspection Report: {project_name}",
        "",
        f"- **Modelling Strategy**: `{strategy}`",
        f"- **Elapsed Time**: `{elapsed_sec:.2f}s`",
        f"- **Objects Created**: `{len(objects)}`",
        f"- **Total Vertices**: `{total_verts}`",
        f"- **Objects Missing Materials**: `{len(missing_materials)}` ({', '.join(missing_materials) if missing_materials else 'None'})",
        f"- **Verification Status**: `{'PASSED' if passed else 'FAILED'}`",
    ]
    if visual_eval:
        lines.extend(
            [
                "",
                "## Quantitative & Visual Comparison",
                f"- **Silhouette Accuracy (IoU)**: `{visual_eval.get('silhouette_accuracy', 'n/a')}%`",
                f"- **Proportion Accuracy**: `{visual_eval.get('proportion_accuracy', 'n/a')}%`",
                f"- **Colour Accuracy**: `{visual_eval.get('colour_accuracy', 'n/a')}%`",
                f"- **Structural Similarity**: `{visual_eval.get('structural_similarity', 'n/a')}%`",
                f"- **Verdict**: `{visual_eval.get('overall_verdict', 'n/a')}`",
                f"- **Missing Features**: {', '.join(visual_eval.get('missing_features', []) or ['None'])}",
                f"- **Corrections**: {', '.join(visual_eval.get('recommended_corrections', []) or ['None'])}",
            ]
        )

    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text("\n".join(lines), encoding="utf-8")

    result = {
        "passed": passed,
        "object_count": len(objects),
        "total_vertices": total_verts,
        "missing_materials": missing_materials,
        **(visual_eval or {}),
        "report_path": str(report_md_path),
    }
    if report_json_path:
        report_json_path.parent.mkdir(parents=True, exist_ok=True)
        report_json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
