"""TEDDY application configuration."""

from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "TEDDY – Intelligent Creative AI Agent"
    host: str = os.getenv("TEDDY_HOST", "127.0.0.1")
    port: int = int(os.getenv("TEDDY_PORT", "8420"))

    projects_dir: Path = ROOT_DIR / "TEDDY_Projects"
    db_path: Path = ROOT_DIR / "teddy.db"

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    default_llm: str = os.getenv("TEDDY_DEFAULT_LLM", "teddy-creative:latest")
    default_vision_model: str = os.getenv("TEDDY_DEFAULT_VISION_MODEL", "teddy-creative:latest")
    fallback_llm: str = os.getenv("TEDDY_FALLBACK_LLM", "ornith-1.5:9b")

    blender_path: str = os.getenv("BLENDER_PATH", "")
    blender_visible: bool = os.getenv("BLENDER_VISIBLE", "true").lower() == "true"

    local_only: bool = os.getenv("TEDDY_LOCAL_ONLY", "true").lower() == "true"
    training_consent: bool = os.getenv("TEDDY_TRAINING_CONSENT", "false").lower() == "true"

    model_config = {"env_file": str(ROOT_DIR / ".env"), "extra": "ignore"}


settings = Settings()
settings.projects_dir.mkdir(parents=True, exist_ok=True)
