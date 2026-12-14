"""Organic Modelling Engine (subdivision, remesh, and TripoSR hybrid integration)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from ai_engine.image_to_3d.triposr_engine import reconstruct_glb_from_image


def reconstruct_organic_mesh(
    image_path: Path,
    output_glb: Path,
    resolution: int = 256,
    log_cb: Optional[Callable[[str], None]] = None,
) -> Path:
    return reconstruct_glb_from_image(
        image_path=image_path,
        output_glb=output_glb,
        mc_resolution=resolution,
        log_cb=log_cb,
    )
