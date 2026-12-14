"""TEDDY Blender Skills Loader & Selector."""

from __future__ import annotations

from pathlib import Path

SKILLS_ROOT = Path(__file__).resolve().parents[2] / "skills" / "blender"


def list_blender_skills() -> list[dict[str, str]]:
    skills: list[dict[str, str]] = []
    if not SKILLS_ROOT.exists():
        return skills
    for skill_file in sorted(SKILLS_ROOT.glob("*/SKILL.md")):
        cat = skill_file.parent.name
        text = skill_file.read_text(encoding="utf-8")
        first_line = text.splitlines()[0].lstrip("# ").strip() if text else cat
        skills.append({"category": cat, "title": first_line, "path": str(skill_file)})
    return skills


def select_skills_for_prompt(prompt: str, mode: str = "3d_object") -> str:
    """Return concise skill guidance relevant to the user prompt and creation mode."""
    p = prompt.lower()
    selected: list[str] = []

    def _add(cat: str) -> None:
        f = SKILLS_ROOT / cat / "SKILL.md"
        if f.exists() and cat not in selected:
            selected.append(cat)

    if any(k in p for k in ("teddy", "bear", "character", "plush", "animal", "creature")) or "character" in mode:
        _add("character_creation")
        _add("organic_modelling")
    if any(k in p for k in ("chair", "table", "product", "box", "cube", "car", "lamp", "desk")) or "product" in mode:
        _add("hard_surface")
    if any(k in p for k in ("wave", "walk", "rig", "bone", "animat")) or "animation" in mode:
        _add("rigging")

    _add("materials")
    _add("mesh_editing")
    _add("optimisation")

    blocks = []
    for cat in selected[:4]:
        content = (SKILLS_ROOT / cat / "SKILL.md").read_text(encoding="utf-8")
        blocks.append(f"### Skill: {cat}\n{content[:700]}")
    return "\n\n".join(blocks)
