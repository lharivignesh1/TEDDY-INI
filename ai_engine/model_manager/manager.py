"""Hardware-aware Model Manager for TEDDY."""

from __future__ import annotations

from typing import Any

from ai_engine.providers.ollama_provider import OllamaError, OllamaProvider
from backend.app.core.config import settings
from backend.app.services.system_info import get_disk_info, get_gpu_info, get_ram_info

RECOMMENDED_CATALOG: list[dict[str, Any]] = [
    {
        "name": "teddy-creative:latest",
        "type": "vision",
        "quantization": "Q4_K_M",
        "estimated_size_gb": 6.6,
        "min_ram_gb": 12.0,
        "min_vram_gb": 6.0,
        "vision_supported": True,
        "context_length": 8192,
        "notes": "TEDDY-CREATIVE specialized 3D Blender & vision model (built on ornith-1.5:9b).",
    },
    {
        "name": "ornith-1.5:9b",
        "type": "language",
        "quantization": "Q4_K_M",
        "estimated_size_gb": 6.6,
        "min_ram_gb": 12.0,
        "min_vram_gb": 6.0,
        "vision_supported": False,
        "context_length": 32768,
        "notes": "Already installed local 9B model; fits RTX 5050 8GB VRAM.",
    },
    {
        "name": "qwen2.5-coder:7b",
        "type": "language",
        "quantization": "Q4_K_M",
        "estimated_size_gb": 4.7,
        "min_ram_gb": 8.0,
        "min_vram_gb": 5.0,
        "vision_supported": False,
        "context_length": 32768,
        "notes": "Fast, structured JSON and Python/Blender planning model.",
    },
    {
        "name": "qwen2.5vl:7b",
        "type": "vision",
        "quantization": "Q4_K_M",
        "estimated_size_gb": 6.0,
        "min_ram_gb": 12.0,
        "min_vram_gb": 6.0,
        "vision_supported": True,
        "context_length": 32768,
        "notes": "Recommended local vision-language model for reference image analysis.",
    },
    {
        "name": "qwen3:8b",
        "type": "language",
        "quantization": "Q4_K_M",
        "estimated_size_gb": 5.2,
        "min_ram_gb": 10.0,
        "min_vram_gb": 5.5,
        "vision_supported": False,
        "context_length": 32768,
        "notes": "General reasoning and creative planning model.",
    },
]


class ModelManager:
    def __init__(self, provider: OllamaProvider | None = None):
        self.provider = provider or OllamaProvider(settings.ollama_base_url)

    def check_hardware_fit(self, estimated_size_gb: float) -> dict[str, Any]:
        ram = get_ram_info()
        disk = get_disk_info()
        gpu = get_gpu_info()
        vram_gb = round(gpu.get("vram_total_mb", 0) / 1024, 2)

        disk_ok = disk["free_gb"] >= (estimated_size_gb + 5.0)
        ram_ok = ram["total_gb"] >= (estimated_size_gb + 3.0)
        vram_ok = vram_gb >= estimated_size_gb if gpu.get("available") else False

        warnings = []
        if not disk_ok:
            warnings.append(f"Insufficient disk space: {disk['free_gb']} GB free, need {estimated_size_gb + 5} GB.")
        if not ram_ok:
            warnings.append(f"Model ({estimated_size_gb} GB) may exceed system RAM ({ram['total_gb']} GB).")
        if gpu.get("available") and not vram_ok:
            warnings.append(f"Model ({estimated_size_gb} GB) exceeds GPU VRAM ({vram_gb} GB) and will offload to RAM.")

        return {
            "fits_disk": disk_ok,
            "fits_ram": ram_ok,
            "fits_vram": vram_ok,
            "allowed": disk_ok and ram_ok,
            "warnings": warnings,
        }

    async def get_inventory(self, active_llm: str, active_vision: str, fallback_llm: str) -> dict[str, Any]:
        running = await self.provider.is_running()
        installed: list[dict[str, Any]] = []
        error_msg = None
        if running:
            try:
                installed = await self.provider.list_models()
            except OllamaError as exc:
                error_msg = exc.message
        else:
            error_msg = "Ollama service is not running. Start Ollama to use local AI models."

        installed_names = {m["name"]: m for m in installed}
        catalog = []
        for item in RECOMMENDED_CATALOG:
            inst = installed_names.get(item["name"])
            fit = self.check_hardware_fit(item["estimated_size_gb"])
            catalog.append(
                {
                    **item,
                    "installed": inst is not None,
                    "actual_size_gb": inst["size_gb"] if inst else item["estimated_size_gb"],
                    "hardware_fit": fit,
                    "is_active": item["name"] == active_llm,
                    "is_vision_active": item["name"] == active_vision,
                    "is_fallback": item["name"] == fallback_llm,
                }
            )

        # Include any extra local installed models not in catalog
        catalog_names = {c["name"] for c in catalog}
        for name, inst in installed_names.items():
            if name not in catalog_names and inst["is_local"]:
                fit = self.check_hardware_fit(inst["size_gb"])
                catalog.append(
                    {
                        "name": name,
                        "type": "vision" if inst["vision_supported"] else "language",
                        "quantization": inst["quantization"],
                        "estimated_size_gb": inst["size_gb"],
                        "actual_size_gb": inst["size_gb"],
                        "vision_supported": inst["vision_supported"],
                        "installed": True,
                        "hardware_fit": fit,
                        "is_active": name == active_llm,
                        "is_vision_active": name == active_vision,
                        "is_fallback": name == fallback_llm,
                        "notes": "Locally installed Ollama model.",
                    }
                )

        return {
            "ollama_running": running,
            "error": error_msg,
            "active_llm": active_llm,
            "active_vision": active_vision,
            "fallback_llm": fallback_llm,
            "models": catalog,
        }
