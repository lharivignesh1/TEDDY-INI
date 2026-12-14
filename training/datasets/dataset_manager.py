"""TEDDY-CREATIVE-LLM dataset preparation and QLoRA pipeline scaffolding."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any


def export_jsonl_dataset(
    records: list[dict[str, Any]],
    output_dir: Path,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> dict[str, Any]:
    """Deduplicate, clean, and split approved records into train/val JSONL files."""
    seen_prompts: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for rec in records:
        if not rec.get("approved_by_user"):
            continue
        prompt = str(rec.get("prompt", "")).strip()
        if not prompt or prompt.lower() in seen_prompts:
            continue
        seen_prompts.add(prompt.lower())
        cleaned.append(
            {
                "messages": [
                    {"role": "system", "content": "Generate a validated TEDDY SceneSpec JSON."},
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": json.dumps(rec["structured_output"])},
                ]
            }
        )

    rng = random.Random(seed)
    rng.shuffle(cleaned)
    split_idx = max(1, int(len(cleaned) * (1.0 - val_ratio))) if len(cleaned) > 1 else len(cleaned)
    train_data = cleaned[:split_idx]
    val_data = cleaned[split_idx:]

    output_dir.mkdir(parents=True, exist_ok=True)
    train_path = output_dir / "train.jsonl"
    val_path = output_dir / "val.jsonl"

    train_path.write_text("\n".join(json.dumps(x) for x in train_data), encoding="utf-8")
    val_path.write_text("\n".join(json.dumps(x) for x in val_data), encoding="utf-8")

    return {
        "total_cleaned": len(cleaned),
        "train_count": len(train_data),
        "val_count": len(val_data),
        "train_path": str(train_path),
        "val_path": str(val_path),
    }
