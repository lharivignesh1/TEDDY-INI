"""Self-Improving Skill Learning Loop (persistent workflow evaluation & regression logging)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

LEARNING_LOG = Path(__file__).resolve().parents[1] / "skills" / "blender" / "learning_history.jsonl"


def record_learning_entry(
    project_name: str,
    strategy: str,
    selected_skills: list[str],
    quality_report: dict[str, Any],
    techniques_used: list[str],
) -> Path:
    """Persist evaluation metrics, mistakes, and successful techniques after every modelling task."""
    visual = quality_report.get("visual_evaluation") or {}
    entry = {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "project_name": project_name,
        "strategy": strategy,
        "selected_skills": selected_skills,
        "techniques_used": techniques_used,
        "passed": quality_report.get("passed", False),
        "object_count": quality_report.get("object_count", 0),
        "total_vertices": quality_report.get("total_vertices", 0),
        "visual_verdict": visual.get("overall_verdict", "n/a"),
        "missing_features": visual.get("missing_features", []),
        "recommended_corrections": visual.get("recommended_corrections", []),
    }
    LEARNING_LOG.parent.mkdir(parents=True, exist_ok=True)
    with LEARNING_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return LEARNING_LOG
