"""Reference Image & Description Analyser for TEDDY 3D Engine."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

from ai_engine.agents.agents import BaseTeddyAgent
from ai_engine.providers.ollama_provider import OllamaProvider


class ObjectSpecification(BaseModel):
    object_name: str = "TeddyObject"
    geometry_type: Literal["organic", "architectural", "hard_surface", "character"] = "hard_surface"
    silhouette_summary: str = ""
    proportions: str = ""
    components: list[str] = Field(default_factory=list)
    materials: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    symmetry: str = "bilateral"
    orientation: str = "upright_front_-Y"
    detail_notes: list[str] = Field(default_factory=list)


class CharacterFaceSpec(BaseModel):
    eye_color: str = "#5A3820"
    eyebrow_color: str = "#4A2C18"
    expression: str = "smiling"
    has_visible_teeth: bool = True
    skin_tone: str = "#F2B892"


class CharacterHairSpec(BaseModel):
    color: str = "#5C351E"
    style: str = "voluminous_swept"
    volume: Literal["low", "medium", "high"] = "high"


class CharacterClothingSpec(BaseModel):
    inner_top_type: str = "hoodie"
    inner_top_color: str = "#F2C12E"
    outer_vest_type: Optional[str] = "denim_vest"
    outer_vest_color: Optional[str] = "#2B5B8C"
    trousers_color: str = "#22446B"
    footwear_type: str = "sneakers"
    footwear_primary_color: str = "#255894"
    footwear_secondary_color: str = "#F4F4F4"


class CharacterSpecification(BaseModel):
    character_name: str = "CartoonCharacter"
    character_type: str = "cartoon_boy"
    head_to_body_ratio: float = Field(default=0.38, ge=0.15, le=0.6)
    face: CharacterFaceSpec = Field(default_factory=CharacterFaceSpec)
    hair: CharacterHairSpec = Field(default_factory=CharacterHairSpec)
    clothing: CharacterClothingSpec = Field(default_factory=CharacterClothingSpec)
    has_backpack: bool = False
    backpack_color: str = "#24548A"
    has_wristwatch: bool = False
    wristwatch_color: str = "#22262B"
    uncertain_hidden_features: list[str] = Field(default_factory=list)


ANALYSER_PROMPT = """You are TEDDY's Reference Analyser.
Analyse the uploaded reference image(s) and user description.
STRICT RULE: Only include elements visible in the reference or explicitly requested. Never invent extra scenery or props.
Return ONLY valid JSON:
{
  "object_name": "Modern Two-Storey House",
  "geometry_type": "architectural|hard_surface|character|organic",
  "silhouette_summary": "concise 3D form description",
  "proportions": "height/width/depth ratios",
  "components": ["ground_floor", "upper_floor", "walls", "balcony", "railings", "windows", "door", "steps"],
  "materials": ["cream_plaster", "brown_wood", "glass", "dark_metal"],
  "colors": ["#F5EBDC", "#7A4B3A", "#5A3318", "#3B4248"],
  "symmetry": "bilateral|asymmetric|radial",
  "orientation": "upright_front_-Y",
  "detail_notes": ["recessed upper balcony", "horizontal cladding grooves on right tower"]
}"""

CHARACTER_ANALYSER_PROMPT = """You are TEDDY's Character Reference Analyser.
Analyse the uploaded cartoon character image and description carefully.
Only include accessories/clothing that are actually visible or explicitly requested.
Return ONLY valid JSON:
{
  "character_name": "CartoonBoy",
  "character_type": "cartoon_boy",
  "head_to_body_ratio": 0.38,
  "face": {
    "eye_color": "#5A3820",
    "eyebrow_color": "#4A2C18",
    "expression": "smiling",
    "has_visible_teeth": true,
    "skin_tone": "#F2B892"
  },
  "hair": {
    "color": "#5C351E",
    "style": "voluminous_swept",
    "volume": "high"
  },
  "clothing": {
    "inner_top_type": "hoodie",
    "inner_top_color": "#F2C12E",
    "outer_vest_type": "denim_vest",
    "outer_vest_color": "#2B5B8C",
    "trousers_color": "#22446B",
    "footwear_type": "sneakers",
    "footwear_primary_color": "#255894",
    "footwear_secondary_color": "#F4F4F4"
  },
  "has_backpack": true,
  "backpack_color": "#24548A",
  "has_wristwatch": true,
  "wristwatch_color": "#22262B",
  "uncertain_hidden_features": ["back of backpack inferred conservatively"]
}"""


class ReferenceAnalyser(BaseTeddyAgent):
    def __init__(self, provider: OllamaProvider, model: str, fallback_model: Optional[str] = None):
        super().__init__(provider, model, fallback_model)

    async def analyse(self, prompt: str, image_paths: list[str]) -> tuple[ObjectSpecification, str]:
        user_msg = f"User description: {prompt}\nImages attached: {len(image_paths)}"
        data, used_model = await self._chat_json(
            ANALYSER_PROMPT,
            user_msg,
            image_paths=image_paths if image_paths else None,
        )
        return ObjectSpecification.model_validate(data), used_model

    async def analyse_character(self, prompt: str, image_paths: list[str]) -> tuple[CharacterSpecification, str]:
        user_msg = f"User description: {prompt}\nImages attached: {len(image_paths)}"
        data, used_model = await self._chat_json(
            CHARACTER_ANALYSER_PROMPT,
            user_msg,
            image_paths=image_paths if image_paths else None,
        )
        return CharacterSpecification.model_validate(data), used_model
