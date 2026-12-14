"""MODE A: Direct Blender Control via BlendRelay local runtime bridge."""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any, Optional

from blendrelay_runtime.protocol import Client


class BlendRelayBridge:
    """Typed client for BlendRelay's local Blender bridge runtime."""

    def __init__(self) -> None:
        self.client = Client()

    def list_sessions(self) -> list[dict[str, Any]]:
        try:
            res = self.client.call("blender.sessions", {})
            return res.get("sessions", []) if isinstance(res, dict) else []
        except Exception:
            return []

    def submit_and_wait(
        self,
        instance_id: str,
        action: str,
        payload: dict[str, Any],
        wait_seconds: float = 25.0,
    ) -> dict[str, Any]:
        op_id = f"teddy_{uuid.uuid4().hex[:10]}"
        req = {
            "instance_id": instance_id,
            "operation_id": op_id,
            "action": action,
            "wait_seconds": wait_seconds,
            **payload,
        }
        return self.client.call("blender.submit", req)

    def get_scene_info(self, instance_id: str) -> dict[str, Any]:
        return self.submit_and_wait(instance_id, "get_scene_info", {})

    def build_scene_batch(
        self,
        instance_id: str,
        label: str,
        operations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return self.submit_and_wait(
            instance_id,
            "build_scene_batch",
            {"label": label, "operations": operations},
        )

    def mesh_edit(
        self,
        instance_id: str,
        operation: str,
        distance: float = 0.05,
        segments: int = 3,
        material: Optional[str] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"operation": operation, "distance": distance, "segments": segments}
        if material:
            payload["material"] = material
        return self.submit_and_wait(instance_id, "mesh_edit", payload)

    def capture_viewport(
        self,
        instance_id: str,
        view: str = "around",
        max_dimension: int = 1024,
    ) -> dict[str, Any]:
        return self.submit_and_wait(
            instance_id,
            "capture_viewport",
            {"view": view, "max_dimension": max_dimension},
        )

    def wait_for_session(self, timeout_sec: float = 20.0) -> Optional[str]:
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            sessions = self.list_sessions()
            if sessions:
                return sessions[0].get("instance_id")
            time.sleep(0.5)
        return None
