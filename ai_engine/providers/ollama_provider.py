"""Modular local Ollama provider for TEDDY."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any, AsyncIterator, Optional

import httpx
from PIL import Image


class OllamaError(Exception):
    def __init__(self, code: str, message: str, raw: Optional[str] = None):
        self.code = code
        self.message = message
        self.raw = raw
        super().__init__(message)


class OllamaProvider:
    def __init__(self, base_url: str = "http://127.0.0.1:11434"):
        self.base_url = base_url.rstrip("/")

    async def is_running(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> list[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                r.raise_for_status()
                data = r.json()
                models = []
                for m in data.get("models", []):
                    name = m.get("name", "")
                    details = m.get("details", {}) or {}
                    is_cloud = ":cloud" in name or m.get("size", 0) == 0
                    models.append(
                        {
                            "name": name,
                            "size_bytes": m.get("size", 0),
                            "size_gb": round(m.get("size", 0) / (1024**3), 2),
                            "quantization": details.get("quantization_level", "unknown"),
                            "family": details.get("family", "unknown"),
                            "parameter_size": details.get("parameter_size", "unknown"),
                            "is_local": not is_cloud,
                            "vision_supported": any(
                                k in name.lower() for k in ("vl", "vision", "llava", "gemma3", "gemma4", "minicpm-v")
                            ),
                            "modified_at": m.get("modified_at"),
                        }
                    )
                return models
        except httpx.ConnectError as exc:
            raise OllamaError("OLLAMA_UNAVAILABLE", "Ollama service is not running.", str(exc))
        except Exception as exc:
            raise OllamaError("OLLAMA_LIST_FAILED", f"Failed to list Ollama models: {exc}", str(exc))

    async def show_model(self, model_name: str) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(f"{self.base_url}/api/show", json={"name": model_name})
                r.raise_for_status()
                return r.json()
        except Exception as exc:
            raise OllamaError("OLLAMA_SHOW_FAILED", f"Could not inspect model {model_name}: {exc}", str(exc))

    async def pull_model_stream(self, model_name: str) -> AsyncIterator[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/pull",
                json={"name": model_name, "stream": True},
            ) as response:
                if response.status_code >= 400:
                    text = await response.aread()
                    raise OllamaError("OLLAMA_PULL_FAILED", f"Model pull failed: {text.decode(errors='ignore')}")
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue

    async def delete_model(self, model_name: str) -> None:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.request("DELETE", f"{self.base_url}/api/delete", json={"name": model_name})
                r.raise_for_status()
        except Exception as exc:
            raise OllamaError("OLLAMA_DELETE_FAILED", f"Failed to delete model {model_name}: {exc}", str(exc))

    async def chat(
        self,
        model: str,
        messages: list[dict[str, Any]],
        json_mode: bool = False,
        temperature: float = 0.2,
        image_paths: Optional[list[str]] = None,
        timeout_sec: float = 120.0,
    ) -> str:
        formatted_messages = []
        for idx, msg in enumerate(messages):
            entry = {"role": msg["role"], "content": msg["content"]}
            if image_paths and idx == len(messages) - 1 and msg["role"] == "user":
                encoded_images = []
                for img_path in image_paths:
                    with Image.open(img_path) as im:
                        rgb = im.convert("RGB")
                        rgb.thumbnail((1280, 1280))
                        buf = io.BytesIO()
                        rgb.save(buf, format="PNG")
                        encoded_images.append(base64.b64encode(buf.getvalue()).decode("ascii"))
                entry["images"] = encoded_images
            formatted_messages.append(entry)

        payload: dict[str, Any] = {
            "model": model,
            "messages": formatted_messages,
            "stream": False,
            "think": False,
            "options": {"temperature": temperature, "num_predict": 4096, "num_ctx": 8192},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=timeout_sec) as client:
                r = await client.post(f"{self.base_url}/api/chat", json=payload)
                if r.status_code == 404:
                    raise OllamaError("MODEL_MISSING", f"Model '{model}' is not installed in Ollama.")
                r.raise_for_status()
                data = r.json()
                return data.get("message", {}).get("content", "")
        except OllamaError:
            raise
        except httpx.ConnectError as exc:
            raise OllamaError("OLLAMA_UNAVAILABLE", "Ollama service is not reachable on localhost:11434.", str(exc))
        except httpx.ReadTimeout as exc:
            raise OllamaError("OLLAMA_TIMEOUT", f"Model '{model}' timed out after {timeout_sec}s.", str(exc))
        except Exception as exc:
            raise OllamaError("OLLAMA_CHAT_FAILED", f"Local AI inference failed: {exc}", str(exc))
