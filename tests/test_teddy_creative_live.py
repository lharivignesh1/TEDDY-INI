"""Live test of teddy-creative:latest on the uploaded teddy bear reference image."""

from __future__ import annotations

import asyncio
from pathlib import Path

from ai_engine.agents.agents import Agent3D, VisionAgent
from ai_engine.providers.ollama_provider import OllamaProvider
from backend.app.services.blender.runner import blender_runner


async def run() -> None:
    p = OllamaProvider()
    img = r"C:\Users\lhari\.gemini\antigravity\brain\48d752eb-417b-4efa-926c-a4fce2daf3c7\.user_uploaded\media_1797239019404_91118a5b.jpg"
    v, _ = await VisionAgent(p, "teddy-creative:latest").analyse([img], "Seated caramel teddy bear")
    print("Vision:", v.colors, v.components)

    s, _ = await Agent3D(p, "teddy-creative:latest").generate_spec(
        "Create an accurate seated caramel-brown plush teddy bear matching the uploaded reference image.",
        "TeddyTrainedTest",
        "plush",
        "medium",
        vision_result=v,
    )
    print("Objects:", [(o.name, o.location) for o in s.objects])

    ws = Path("TEDDY_Projects/Test_TeddyCreative_Trained")
    for d in ("specifications", "scripts", "blender", "exports", "renders", "reports", "logs"):
        (ws / d).mkdir(parents=True, exist_ok=True)

    res = await blender_runner.execute_scene_spec("tr1", s, ws, visible=False)
    print("Render:", res["render_path"])


if __name__ == "__main__":
    asyncio.run(run())
