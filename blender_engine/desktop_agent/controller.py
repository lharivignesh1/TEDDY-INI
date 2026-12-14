"""Visible Windows Desktop Controller for human-like Blender modelling."""

from __future__ import annotations

import ctypes
import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

import pyautogui
import pygetwindow as gw
from PIL import ImageGrab

from shared.schemas.desktop_plan import DesktopModellingPlan, DesktopModellingStep

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.03

SW_MAXIMIZE = 3


class ControlAborted(Exception):
    """Raised when the user triggers Emergency Stop."""


class WindowsBlenderController:
    """Controls the visible Blender desktop window with real mouse & keyboard events."""

    def __init__(self) -> None:
        self._pause_event = threading.Event()
        self._pause_event.set()  # Not paused initially
        self._stop_requested = False
        self._proc: Optional[subprocess.Popen[str]] = None
        self._hwnd: Optional[int] = None
        self._win_rect: tuple[int, int, int, int] = (0, 0, 1920, 1080)

    def pause(self) -> None:
        self._pause_event.clear()

    def resume(self) -> None:
        self._pause_event.set()

    def is_paused(self) -> bool:
        return not self._pause_event.is_set()

    def emergency_stop(self) -> None:
        self._stop_requested = True
        self._pause_event.set()

    def _check_control(self) -> None:
        if self._stop_requested:
            raise ControlAborted("Emergency stop triggered by user.")
        while not self._pause_event.is_set():
            if self._stop_requested:
                raise ControlAborted("Emergency stop triggered by user.")
            time.sleep(0.2)

    def launch_and_maximize(self, blender_exe: str, timeout_sec: float = 25.0) -> dict[str, Any]:
        self._stop_requested = False
        self._pause_event.set()
        existing_titles = {w._hWnd for w in gw.getWindowsWithTitle("Blender")}
        self._proc = subprocess.Popen([blender_exe])

        deadline = time.monotonic() + timeout_sec
        target_win = None
        while time.monotonic() < deadline:
            self._check_control()
            for w in gw.getWindowsWithTitle("Blender"):
                if w._hWnd not in existing_titles:
                    target_win = w
                    break
            if target_win:
                break
            time.sleep(0.5)

        if not target_win:
            wins = gw.getWindowsWithTitle("Blender")
            target_win = wins[0] if wins else None
        if not target_win:
            raise RuntimeError("Blender window did not appear within timeout.")

        self._hwnd = target_win._hWnd
        ctypes.windll.user32.ShowWindow(self._hwnd, SW_MAXIMIZE)
        try:
            target_win.activate()
        except Exception:
            ctypes.windll.user32.SetForegroundWindow(self._hwnd)
        time.sleep(1.5)

        # Refresh dynamic window bounds
        self._win_rect = (
            max(0, target_win.left),
            max(0, target_win.top),
            max(400, target_win.width),
            max(300, target_win.height),
        )
        # Dismiss Blender splash screen
        time.sleep(1.5)
        self.click_viewport_center()
        time.sleep(0.3)
        return {"hwnd": self._hwnd, "rect": self._win_rect, "title": target_win.title}

    def _viewport_center(self) -> tuple[int, int]:
        left, top, width, height = self._win_rect
        return (left + int(width * 0.42), top + int(height * 0.52))

    def move_cursor(self, x: int, y: int, duration: float = 0.08) -> None:
        self._check_control()
        pyautogui.moveTo(x, y, duration=duration)

    def click_viewport_center(self) -> None:
        cx, cy = self._viewport_center()
        self.move_cursor(cx, cy, duration=0.08)
        self._check_control()
        pyautogui.click(cx, cy)

    def capture_screenshot(self, save_path: Path) -> Path:
        self._check_control()
        save_path.parent.mkdir(parents=True, exist_ok=True)
        left, top, width, height = self._win_rect
        img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
        img.save(save_path, format="PNG")
        return save_path

    def _press_blender_hotkey(self, *keys: str, delay: float = 0.2) -> None:
        self._check_control()
        pyautogui.hotkey(*keys)
        time.sleep(delay)

    def _type_value_and_confirm(self, val: float) -> None:
        self._check_control()
        pyautogui.write(f"{val:.3f}", interval=0.005)
        time.sleep(0.05)
        pyautogui.press("enter")
        time.sleep(0.08)

    def execute_step(self, step: DesktopModellingStep) -> None:
        self._check_control()
        vx, vy = self._viewport_center()

        if step.action == "clear_default_scene":
            self.click_viewport_center()
            pyautogui.press("a")
            time.sleep(0.15)
            pyautogui.press("x")
            time.sleep(0.2)
            pyautogui.press("enter")
            time.sleep(0.3)

        elif step.action == "set_material_preview":
            self.click_viewport_center()
            pyautogui.press("z")
            time.sleep(0.35)
            # In Blender's Z pie menu, Material Preview is at bottom-right / key '2'
            pyautogui.press("2")
            time.sleep(0.4)

        elif step.action == "add_mesh":
            self.click_viewport_center()
            self._press_blender_hotkey("shift", "a", delay=0.35)
            pyautogui.press("m")  # Mesh submenu
            time.sleep(0.25)
            mesh_key = {
                "plane": "p",
                "cube": "c",
                "uv_sphere": "u",
                "cylinder": "y",
                "cone": "o",
                "torus": "t",
            }.get(step.mesh_type or "cube", "c")
            pyautogui.press(mesh_key)
            time.sleep(0.35)
            # Subtle visible cursor motion showing placement
            self.move_cursor(vx + 30, vy - 20, duration=0.2)

        elif step.action in ("move", "scale", "rotate"):
            shortcut = {"move": "g", "scale": "s", "rotate": "r"}[step.action]
            self.click_viewport_center()
            if step.vector and len(step.vector) == 3:
                for axis_name, val in zip(("x", "y", "z"), step.vector):
                    if abs(val) < 1e-4 and step.action != "scale":
                        continue
                    if step.action == "scale" and abs(val - 1.0) < 1e-4:
                        continue
                    self._check_control()
                    pyautogui.press(shortcut)
                    time.sleep(0.12)
                    pyautogui.press(axis_name)
                    time.sleep(0.1)
                    self._type_value_and_confirm(val)
            elif step.value is not None:
                pyautogui.press(shortcut)
                time.sleep(0.12)
                if step.axis:
                    pyautogui.press(step.axis.lower())
                    time.sleep(0.1)
                self._type_value_and_confirm(step.value)

        elif step.action == "enter_edit_mode":
            self.click_viewport_center()
            pyautogui.press("tab")
            time.sleep(0.25)

        elif step.action == "exit_edit_mode":
            self.click_viewport_center()
            pyautogui.press("tab")
            time.sleep(0.25)

        elif step.action == "select_mode":
            self.click_viewport_center()
            mode_key = "3" if (step.description and "face" in step.description.lower()) else "1"
            pyautogui.press(mode_key)
            time.sleep(0.15)

        elif step.action == "extrude":
            self.click_viewport_center()
            pyautogui.press("e")
            time.sleep(0.15)
            if step.axis:
                pyautogui.press(step.axis.lower())
                time.sleep(0.1)
            self._type_value_and_confirm(step.value if step.value is not None else 0.3)

        elif step.action == "inset":
            self.click_viewport_center()
            pyautogui.press("i")
            time.sleep(0.15)
            self._type_value_and_confirm(step.value if step.value is not None else 0.1)

        elif step.action == "bevel":
            self.click_viewport_center()
            self._press_blender_hotkey("ctrl", "b", delay=0.2)
            self._type_value_and_confirm(step.value if step.value is not None else 0.05)

        elif step.action == "subdivide":
            self.click_viewport_center()
            self._press_blender_hotkey("ctrl", "2", delay=0.35)

        elif step.action == "shade_smooth":
            self.click_viewport_center()
            # Object context menu -> Shade Smooth
            pyautogui.rightClick(vx, vy)
            time.sleep(0.25)
            pyautogui.press("s")
            time.sleep(0.25)

        elif step.action == "inspect_view":
            self.click_viewport_center()
            view_map = {
                "front": ("num1",),
                "side": ("num3",),
                "top": ("num7",),
                "back": ("ctrl", "num1"),
            }
            keys = view_map.get(step.view_name or "front")
            if keys:
                if len(keys) == 1:
                    pyautogui.press(keys[0])
                else:
                    self._press_blender_hotkey(*keys)
            else:
                # Three-quarter orbit using numpad 4 & 8
                pyautogui.press("num4")
                time.sleep(0.15)
                pyautogui.press("num8")
            time.sleep(0.3)
            pyautogui.press("home")
            time.sleep(0.35)

        elif step.action == "save_blend":
            # Save handled via Ctrl+S dialog
            self._press_blender_hotkey("ctrl", "s", delay=0.5)
            if step.description and step.description.endswith(".blend"):
                pyautogui.write(step.description, interval=0.02)
                time.sleep(0.2)
                pyautogui.press("enter")
                time.sleep(0.4)
                pyautogui.press("enter")
                time.sleep(0.5)

    def run_plan(
        self,
        blender_exe: str,
        plan: DesktopModellingPlan,
        workspace: Path,
        on_progress: Optional[Callable[[dict[str, Any]], None]] = None,
    ) -> dict[str, Any]:
        """Execute a complete human-like desktop modelling plan in visible Blender."""
        win_info = self.launch_and_maximize(blender_exe)
        screenshots_dir = workspace / "previews"
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        blend_path = (workspace / "blender" / f"{plan.subject.replace(' ', '_')}.blend").resolve()
        blend_path.parent.mkdir(parents=True, exist_ok=True)

        completed_ops: list[str] = []
        screenshots: list[str] = []
        total = len(plan.steps)

        for idx, step in enumerate(plan.steps):
            self._check_control()
            next_op = plan.steps[idx + 1].description if idx + 1 < total else "Final inspection & export"
            if on_progress:
                on_progress(
                    {
                        "stage": step.stage,
                        "tool": step.tool,
                        "object": step.target_object,
                        "current_operation": step.description,
                        "completed_operations": list(completed_ops),
                        "next_operation": next_op,
                    }
                )

            if step.action == "save_blend":
                step = step.model_copy(update={"description": str(blend_path)})

            self.execute_step(step)
            completed_ops.append(step.description)

            # Visual screenshot feedback after major stages or view inspections
            if step.action in ("add_mesh", "bevel", "subdivide", "extrude", "inspect_view", "save_blend"):
                shot_path = screenshots_dir / f"step_{idx + 1:02d}_{step.action}.png"
                self.capture_screenshot(shot_path)
                screenshots.append(str(shot_path))
                if on_progress:
                    on_progress({"latest_screenshot": str(shot_path)})

        return {
            "window": win_info,
            "blend_path": str(blend_path) if blend_path.exists() else None,
            "completed_operations": completed_ops,
            "screenshots": screenshots,
        }
