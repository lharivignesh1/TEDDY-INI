"""Local Ollama Blender Benchmark Runner (PART 5)."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from ai_engine.agents.agents import Agent3D, PlanningAgent
from ai_engine.agents.desktop_planner import DesktopModellingPlanner
from ai_engine.providers.ollama_provider import OllamaProvider


async def run_blender_benchmark(model_name: str = "ornith-1.5:9b") -> dict[str, Any]:
    provider = OllamaProvider()
    results: dict[str, Any] = {"model": model_name, "tasks": []}

    # Task 1: Scene Planning
    t0 = time.monotonic()
    pa = PlanningAgent(provider, model_name)
    plan, _ = await pa.plan("Create a red cube with bevelled edges", "3d", "stylized")
    results["tasks"].append({"task": "scene_planning", "passed": len(plan.components) > 0, "seconds": round(time.monotonic() - t0, 2)})

    # Task 2: Structured 3D SceneSpec
    t0 = time.monotonic()
    a3 = Agent3D(provider, model_name)
    spec, _ = await a3.generate_spec("Create a red cube with rounded edges", "BenchCube", "stylized", "basic", plan)
    results["tasks"].append({"task": "structured_scenespec", "passed": len(spec.objects) >= 1, "objects": [o.name for o in spec.objects], "seconds": round(time.monotonic() - t0, 2)})

    # Task 3: Reference-Accurate Desktop Spec (Wooden Chair)
    t0 = time.monotonic()
    dp = DesktopModellingPlanner(provider, model_name)
    ref, _ = await dp.build_reference_spec("Create a simple wooden chair with 4 legs, a seat, and a backrest", reference_accurate=True)
    d_plan = dp.compile_desktop_steps(ref)
    results["tasks"].append({"task": "reference_accurate_chair", "passed": len(ref.components) >= 3, "components": [c.name for c in ref.components], "desktop_steps": len(d_plan.steps), "seconds": round(time.monotonic() - t0, 2)})

    results["all_passed"] = all(t["passed"] for t in results["tasks"])
    return results


if __name__ == "__main__":
    import json
    print(json.dumps(asyncio.run(run_blender_benchmark()), indent=2))
