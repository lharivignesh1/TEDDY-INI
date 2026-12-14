"""Skill Loader: loads bounded SKILL.md instructions and references on demand."""

from __future__ import annotations

from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]


def load_skill_context(selected_skills: list[dict[str, Any]], max_chars_per_skill: int = 1200) -> str:
    """Load SKILL.md summaries for only the selected skills (retrieval-based context)."""
    chunks: list[str] = []
    for entry in selected_skills:
        skill_dir = ROOT_DIR / entry["path"]
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        text = skill_md.read_text(encoding="utf-8", errors="replace").strip()
        if len(text) > max_chars_per_skill:
            text = text[:max_chars_per_skill] + "\n...[truncated]"
        refs = [p.name for p in (skill_dir / "references").glob("*.md")] if (skill_dir / "references").exists() else []
        ref_note = f"\nAvailable references: {', '.join(refs[:5])}" if refs else ""
        chunks.append(f"## Skill: {entry['id']} (source: {entry['source_repo']}, license: {entry['license']})\n{text}{ref_note}")
    return "\n\n".join(chunks)
