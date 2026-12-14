"""TEDDY Multi-Agent Implementations."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

from ai_engine.prompts.system_prompts import (
    AGENT_2D_PROMPT,
    AGENT_3D_PROMPT,
    DEBUG_AGENT_PROMPT,
    PLANNING_AGENT_PROMPT,
    VISION_AGENT_PROMPT,
)
from ai_engine.providers.ollama_provider import OllamaError, OllamaProvider
from ai_engine.skills.loader import select_skills_for_prompt
from shared.schemas.scene_spec import (
    Composition2DSpec,
    CreationPlan,
    SceneSpec,
    VisionAnalysisResult,
)


def _extract_json(raw: str) -> dict[str, Any]:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    # Remove trailing commas before } or ] and insert missing commas between adjacent objects/arrays
    text = re.sub(r",\s*([}\]])", r"\1", text)
    text = re.sub(r"}\s*{", "}, {", text)
    text = re.sub(r"]\s*\[", "], [", text)
    for _ in range(12):
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            if "Expecting ',' delimiter" in exc.msg and exc.pos > 0:
                idx = exc.pos - 1
                while idx > 0 and text[idx] in " \t\r\n":
                    idx -= 1
                text = text[: idx + 1] + "," + text[idx + 1 :]
                continue
            raise
    return json.loads(text)


class BaseTeddyAgent:
    def __init__(self, provider: OllamaProvider, model: str, fallback_model: Optional[str] = None):
        self.provider = provider
        self.model = model
        self.fallback_model = fallback_model

    async def _chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        image_paths: Optional[list[str]] = None,
    ) -> tuple[dict[str, Any], str]:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        models_to_try = [self.model]
        if self.fallback_model and self.fallback_model != self.model:
            models_to_try.append(self.fallback_model)

        last_err: Optional[Exception] = None
        for m in models_to_try:
            for attempt in range(2):
                try:
                    raw = await self.provider.chat(
                        model=m,
                        messages=messages,
                        json_mode=True,
                        temperature=0.2 if attempt == 0 else 0.1,
                        image_paths=image_paths,
                    )
                    return _extract_json(raw), m
                except (OllamaError, json.JSONDecodeError, ValueError) as exc:
                    last_err = exc
                    continue
        raise OllamaError(
            "AI_INFERENCE_FAILED",
            f"Local AI failed on model(s) {models_to_try}: {last_err}",
            str(last_err),
        )


class VisionAgent(BaseTeddyAgent):
    async def analyse(self, image_paths: list[str], prompt: str = "") -> tuple[VisionAnalysisResult, str]:
        user_msg = (
            f"Analyse these {len(image_paths)} reference image(s). "
            f"User context: {prompt or 'Extract object structure, colors, materials, and proportions.'}"
        )
        data, used_model = await self._chat_json(VISION_AGENT_PROMPT, user_msg, image_paths=image_paths)
        return VisionAnalysisResult.model_validate(data), used_model


class PlanningAgent(BaseTeddyAgent):
    async def plan(
        self,
        prompt: str,
        mode: str,
        style: str,
        vision_result: Optional[VisionAnalysisResult] = None,
    ) -> tuple[CreationPlan, str]:
        vision_ctx = f"\nVision analysis: {vision_result.model_dump_json()}" if vision_result else ""
        user_msg = f"Mode: {mode}\nStyle: {style}\nRequest: {prompt}{vision_ctx}"
        data, used_model = await self._chat_json(PLANNING_AGENT_PROMPT, user_msg)
        return CreationPlan.model_validate(data), used_model


class Agent3D(BaseTeddyAgent):
    async def generate_spec(
        self,
        prompt: str,
        project_name: str,
        style: str,
        detail_level: str,
        plan: Optional[CreationPlan] = None,
        vision_result: Optional[VisionAnalysisResult] = None,
    ) -> tuple[SceneSpec, str]:
        ctx_parts = [
            f"Project name: {project_name}",
            f"Style: {style}",
            f"Detail level: {detail_level}",
            f"User request: {prompt}",
        ]
        if plan:
            ctx_parts.append(f"Creation plan: {plan.model_dump_json()}")
        if vision_result:
            ctx_parts.append(f"Vision analysis: {vision_result.model_dump_json()}")
        skills_ctx = select_skills_for_prompt(prompt, style)
        if skills_ctx:
            ctx_parts.append(f"Relevant Blender Skills:\n{skills_ctx}")

        data, used_model = await self._chat_json(AGENT_3D_PROMPT, "\n".join(ctx_parts))
        data.setdefault("mode", "3d")
        data["project_name"] = project_name
        return SceneSpec.model_validate(data), used_model


class Agent2D(BaseTeddyAgent):
    async def generate_spec(
        self,
        prompt: str,
        width: int = 1024,
        height: int = 1024,
        background: str = "#0F172A",
        plan: Optional[CreationPlan] = None,
    ) -> tuple[Composition2DSpec, str]:
        ctx = (
            f"Canvas: {width}x{height}, Background: {background}\n"
            f"Request: {prompt}\n"
            + (f"Plan: {plan.model_dump_json()}" if plan else "")
        )
        data, used_model = await self._chat_json(AGENT_2D_PROMPT, ctx)
        data.setdefault("mode", "2d")
        data["width"] = width
        data["height"] = height
        return Composition2DSpec.model_validate(data), used_model


class DebugAgent(BaseTeddyAgent):
    async def repair_3d_spec(self, spec: SceneSpec, error_message: str) -> tuple[SceneSpec, str]:
        user_msg = f"Blender error:\n{error_message}\n\nFailed SceneSpec:\n{spec.model_dump_json()}"
        data, used_model = await self._chat_json(DEBUG_AGENT_PROMPT, user_msg)
        data.setdefault("mode", "3d")
        data["project_name"] = spec.project_name
        return SceneSpec.model_validate(data), used_model


class QualityAgent:
    """Deterministic quality verification of generated specs and output files."""

    def inspect_3d_outputs(self, spec: SceneSpec, output_files: list[Path]) -> dict[str, Any]:
        existing = [p for p in output_files if p.exists() and p.stat().st_size > 0]
        missing = [p.name for p in output_files if not p.exists() or p.stat().st_size == 0]
        objects_without_materials = [obj.name for obj in spec.objects if obj.material is None and obj.type != "empty"]
        return {
            "passed": len(existing) > 0 and len(missing) == 0,
            "object_count": len(spec.objects),
            "objects_without_materials": objects_without_materials,
            "verified_files": [str(p) for p in existing],
            "missing_files": missing,
        }

    def inspect_2d_outputs(self, spec: Composition2DSpec, output_files: list[Path]) -> dict[str, Any]:
        existing = [p for p in output_files if p.exists() and p.stat().st_size > 0]
        missing = [p.name for p in output_files if not p.exists() or p.stat().st_size == 0]
        return {
            "passed": len(existing) > 0 and len(missing) == 0,
            "element_count": len(spec.elements),
            "verified_files": [str(p) for p in existing],
            "missing_files": missing,
        }
