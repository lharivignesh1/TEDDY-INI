"""Live local Ollama integration test (requires Ollama running with ornith-1.5:9b)."""

from __future__ import annotations

import asyncio
from ai_engine.agents.agents import Agent2D, Agent3D, PlanningAgent
from ai_engine.providers.ollama_provider import OllamaProvider


async def run_live_check() -> None:
    p = OllamaProvider()
    ok = await p.is_running()
    print("Ollama running:", ok)
    assert ok, "Ollama is not running on 127.0.0.1:11434"

    pa = PlanningAgent(p, "ornith-1.5:9b")
    plan, m = await pa.plan("Create a red cube with rounded edges", "3d", "stylized")
    print("Plan OK:", m, plan.technique, plan.components)

    a3 = Agent3D(p, "ornith-1.5:9b")
    spec, _ = await a3.generate_spec("Create a red cube with rounded edges", "RedCube", "stylized", "basic", plan)
    print("SceneSpec OK, objects:", [o.name for o in spec.objects])

    a2 = Agent2D(p, "ornith-1.5:9b")
    spec2d, _ = await a2.generate_spec("Create a simple energy conservation poster")
    print("2D Spec OK, elements:", len(spec2d.elements))


if __name__ == "__main__":
    asyncio.run(run_live_check())
