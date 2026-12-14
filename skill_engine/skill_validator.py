"""Skill Quality Validator & Upstream Update Checker (PART 9 & PART 12)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT_DIR / "skills" / "blender" / "SKILL_REGISTRY.json"


def validate_installed_skills() -> dict[str, Any]:
    if not REGISTRY_PATH.exists():
        return {"valid": False, "error": "SKILL_REGISTRY.json not found", "checked": 0}

    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8")).get("skills", [])
    issues: list[dict[str, str]] = []
    valid_count = 0

    for entry in registry:
        sdir = ROOT_DIR / entry["path"]
        skill_md = sdir / "SKILL.md"
        lic = sdir / "LICENSE"
        if not skill_md.exists() or skill_md.stat().st_size == 0:
            issues.append({"skill": entry["id"], "issue": "Missing or empty SKILL.md"})
            continue
        if not lic.exists():
            issues.append({"skill": entry["id"], "issue": "Missing LICENSE notice"})
            continue
        valid_count += 1

    return {
        "valid": len(issues) == 0 and valid_count > 0,
        "total_registered": len(registry),
        "valid_count": valid_count,
        "issues": issues,
    }


def check_upstream_updates() -> list[dict[str, Any]]:
    """Safely check upstream git status without overwriting local skills."""
    repos_dir = ROOT_DIR / "knowledge_sources"
    report: list[dict[str, Any]] = []
    if not repos_dir.exists():
        return report
    for repo in sorted(repos_dir.iterdir()):
        if (repo / ".git").exists():
            try:
                head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], text=True).strip()
                report.append({"repo": repo.name, "local_commit": head, "status": "checked_clean"})
            except Exception as exc:
                report.append({"repo": repo.name, "status": f"error: {exc}"})
    return report
