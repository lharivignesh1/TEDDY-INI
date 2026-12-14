"""Reference-Accurate Specification & Human-Like Desktop Modelling Planner."""

from __future__ import annotations

from typing import Optional

from ai_engine.agents.agents import BaseTeddyAgent, _extract_json
from ai_engine.skills.loader import select_skills_for_prompt
from shared.schemas.desktop_plan import (
    DesktopModellingPlan,
    DesktopModellingStep,
    ReferenceSpecification,
)
from shared.schemas.scene_spec import VisionAnalysisResult

REF_SPEC_PROMPT = """You are TEDDY's Reference-Accurate Specification Agent.
Analyse the user's request and any uploaded reference image analysis.
STRICT RULE:
- Only include the requested object and its necessary structural components.
- NEVER invent extra characters, furniture, trees, flowers, unrequested accessories, or backgrounds.
Return ONLY valid JSON:
{
  "subject": "Wooden Chair",
  "reference_accurate": true,
  "silhouette_summary": "concise silhouette description",
  "overall_proportions": "relative height/width/depth",
  "symmetry": "bilateral|radial|asymmetric|unknown",
  "components": [
    {
      "name": "Seat",
      "shape_hint": "cube",
      "relative_size": [0.9, 0.9, 0.08],
      "relative_position": [0.0, 0.0, 0.9],
      "color_hex": "#8B5A2B",
      "material_type": "wood",
      "roughness": 0.55,
      "metallic": 0.0
    }
  ]
}
Keep components <= 14 items, using shape_hint from: cube, uv_sphere, cylinder, cone, torus, plane."""


class DesktopModellingPlanner(BaseTeddyAgent):
    async def build_reference_spec(
        self,
        prompt: str,
        vision_result: Optional[VisionAnalysisResult] = None,
        reference_accurate: bool = True,
    ) -> tuple[ReferenceSpecification, str]:
        ctx = f"Reference-Accurate Mode: {reference_accurate}\nUser Request: {prompt}"
        if vision_result:
            ctx += f"\nVision Analysis: {vision_result.model_dump_json()}"
        skills_ctx = select_skills_for_prompt(prompt)
        if skills_ctx:
            ctx += f"\nBlender Skills:\n{skills_ctx}"
        data, used_model = await self._chat_json(REF_SPEC_PROMPT, ctx)
        data["reference_accurate"] = reference_accurate
        return ReferenceSpecification.model_validate(data), used_model

    def compile_desktop_steps(self, ref_spec: ReferenceSpecification) -> DesktopModellingPlan:
        """Compile ReferenceSpecification into visible human-like Blender keyboard & mouse steps."""
        steps: list[DesktopModellingStep] = []
        sid = 1

        def add_step(**kwargs) -> None:
            nonlocal sid
            steps.append(DesktopModellingStep(step_id=sid, **kwargs))
            sid += 1

        add_step(
            stage="Setup",
            tool="Selection / Delete",
            target_object="DefaultScene",
            action="clear_default_scene",
            description="Clear default Blender scene (A -> X -> Enter)",
        )
        add_step(
            stage="Viewport",
            tool="Viewport Shading",
            target_object="3DViewport",
            action="set_material_preview",
            description="Switch 3D Viewport to Material Preview (Z -> 2)",
        )

        shape_map = {
            "cube": "cube",
            "box": "cube",
            "sphere": "uv_sphere",
            "uv_sphere": "uv_sphere",
            "ball": "uv_sphere",
            "cylinder": "cylinder",
            "tube": "cylinder",
            "cone": "cone",
            "torus": "torus",
            "plane": "plane",
        }

        for comp in ref_spec.components:
            mesh_type = shape_map.get(comp.shape_hint.lower().strip(), "cube")
            add_step(
                stage="Modelling",
                tool=f"Add Mesh ({mesh_type})",
                target_object=comp.name,
                action="add_mesh",
                mesh_type=mesh_type,
                description=f"Add {mesh_type} for {comp.name} via Shift+A",
            )
            add_step(
                stage="Modelling",
                tool="Scale (S)",
                target_object=comp.name,
                action="scale",
                vector=comp.relative_size,
                description=f"Scale {comp.name} to {comp.relative_size}",
            )
            add_step(
                stage="Modelling",
                tool="Move (G)",
                target_object=comp.name,
                action="move",
                vector=comp.relative_position,
                description=f"Position {comp.name} at {comp.relative_position}",
            )
            if comp.material_type in ("plush", "fur", "clay") or mesh_type in ("uv_sphere", "cylinder"):
                add_step(
                    stage="Refinement",
                    tool="Shade Smooth",
                    target_object=comp.name,
                    action="shade_smooth",
                    description=f"Apply Shade Smooth to {comp.name}",
                )

        # Multi-view visual inspection
        for view in ("front", "side", "back", "three_quarter"):
            add_step(
                stage="Inspection",
                tool=f"Viewport Camera ({view})",
                target_object=ref_spec.subject,
                action="inspect_view",
                view_name=view,
                description=f"Inspect {view} view of {ref_spec.subject}",
            )

        add_step(
            stage="Saving",
            tool="Save File (Ctrl+S)",
            target_object=ref_spec.subject,
            action="save_blend",
            description=f"{ref_spec.subject.replace(' ', '_')}.blend",
        )

        return DesktopModellingPlan(
            subject=ref_spec.subject,
            reference_accurate=ref_spec.reference_accurate,
            steps=steps,
        )
