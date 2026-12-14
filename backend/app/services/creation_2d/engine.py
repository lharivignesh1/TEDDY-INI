"""2D Vector (SVG) and Raster (PNG/JPG) Creation Engine."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from shared.schemas.scene_spec import Composition2DSpec, Element2DSpec


def _hex_to_rgb(color: str, default: tuple[int, int, int] = (59, 130, 246)) -> tuple[int, int, int]:
    if not color or color == "none" or color == "transparent":
        return default
    c = color.lstrip("#")
    if len(c) == 6:
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    return default


def render_svg(spec: Composition2DSpec) -> str:
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec.width}" height="{spec.height}" viewBox="0 0 {spec.width} {spec.height}">',
        f'  <title>{html.escape(spec.title)}</title>',
    ]
    if spec.background and spec.background.lower() != "transparent":
        lines.append(f'  <rect width="100%" height="100%" fill="{html.escape(spec.background)}" />')

    for el in spec.elements:
        common = (
            f'id="{html.escape(el.id)}" '
            f'fill="{html.escape(el.fill or "none")}" '
            f'stroke="{html.escape(el.stroke or "none")}" '
            f'stroke-width="{el.stroke_width or 0}" '
            f'opacity="{el.opacity if el.opacity is not None else 1.0}"'
        )
        if el.type == "rect":
            rx = el.border_radius or 0
            lines.append(
                f'  <rect x="{el.x or 0}" y="{el.y or 0}" width="{el.width or 100}" height="{el.height or 100}" rx="{rx}" {common} />'
            )
        elif el.type == "circle":
            cx = el.cx if el.cx is not None else (el.x or 0)
            cy = el.cy if el.cy is not None else (el.y or 0)
            r = el.r if el.r is not None else ((el.width or 100) / 2)
            lines.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" {common} />')
        elif el.type == "ellipse":
            cx = el.cx if el.cx is not None else (el.x or 0)
            cy = el.cy if el.cy is not None else (el.y or 0)
            rx = el.rx if el.rx is not None else ((el.width or 100) / 2)
            ry = el.ry if el.ry is not None else ((el.height or 100) / 2)
            lines.append(f'  <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" {common} />')
        elif el.type == "line":
            lines.append(
                f'  <line x1="{el.x1 or 0}" y1="{el.y1 or 0}" x2="{el.x2 or 100}" y2="{el.y2 or 100}" {common} />'
            )
        elif el.type == "polygon" and el.points:
            lines.append(f'  <polygon points="{html.escape(el.points)}" {common} />')
        elif el.type == "path" and el.d:
            lines.append(f'  <path d="{html.escape(el.d)}" {common} />')
        elif el.type == "text":
            txt = html.escape(el.text or "")
            lines.append(
                f'  <text x="{el.x or 0}" y="{el.y or 0}" font-family="{html.escape(el.font_family or "sans-serif")}" '
                f'font-size="{el.font_size or 32}" font-weight="{html.escape(el.font_weight or "normal")}" '
                f'text-anchor="{el.text_anchor or "start"}" {common}>{txt}</text>'
            )

    lines.append("</svg>")
    return "\n".join(lines)


def render_raster_pillow(spec: Composition2DSpec, output_path: Path, fmt: str = "PNG") -> Path:
    transparent = spec.background.lower() == "transparent" and fmt.upper() == "PNG"
    mode = "RGBA" if transparent else "RGB"
    bg_color: Any = (0, 0, 0, 0) if transparent else _hex_to_rgb(spec.background, (15, 23, 42))
    img = Image.new(mode, (spec.width, spec.height), bg_color)
    draw = ImageDraw.Draw(img, mode)

    for el in spec.elements:
        fill = None if (not el.fill or el.fill == "none") else _hex_to_rgb(el.fill)
        outline = None if (not el.stroke or el.stroke == "none") else _hex_to_rgb(el.stroke)
        sw = int(el.stroke_width or 0)

        if el.type == "rect":
            x0, y0 = float(el.x or 0), float(el.y or 0)
            x1, y1 = x0 + float(el.width or 100), y0 + float(el.height or 100)
            r = int(el.border_radius or 0)
            if r > 0:
                draw.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=outline, width=sw)
            else:
                draw.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=sw)
        elif el.type == "circle":
            cx = float(el.cx if el.cx is not None else (el.x or 0))
            cy = float(el.cy if el.cy is not None else (el.y or 0))
            r = float(el.r if el.r is not None else ((el.width or 100) / 2))
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=outline, width=sw)
        elif el.type == "ellipse":
            cx = float(el.cx if el.cx is not None else (el.x or 0))
            cy = float(el.cy if el.cy is not None else (el.y or 0))
            rx = float(el.rx if el.rx is not None else ((el.width or 100) / 2))
            ry = float(el.ry if el.ry is not None else ((el.height or 100) / 2))
            draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=sw)
        elif el.type == "line":
            draw.line(
                [el.x1 or 0, el.y1 or 0, el.x2 or 100, el.y2 or 100],
                fill=outline or fill or (255, 255, 255),
                width=max(1, sw),
            )
        elif el.type == "text" and el.text:
            try:
                font = ImageFont.truetype("arial.ttf", el.font_size or 32)
            except Exception:
                font = ImageFont.load_default()
            anchor = "mm" if el.text_anchor == "middle" else ("rm" if el.text_anchor == "end" else "la")
            draw.text(
                (el.x or 0, el.y or 0),
                el.text,
                fill=fill or (255, 255, 255),
                font=font,
                anchor=anchor,
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format=fmt.upper())
    return output_path


def export_2d_composition(spec: Composition2DSpec, exports_dir: Path, stem: str = "design") -> list[Path]:
    exports_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []

    svg_text = render_svg(spec)
    svg_path = exports_dir / f"{stem}.svg"
    svg_path.write_text(svg_text, encoding="utf-8")
    outputs.append(svg_path)

    if "png" in spec.exports:
        png_path = exports_dir / f"{stem}.png"
        render_raster_pillow(spec, png_path, fmt="PNG")
        outputs.append(png_path)

    if "jpg" in spec.exports:
        jpg_path = exports_dir / f"{stem}.jpg"
        render_raster_pillow(spec, jpg_path, fmt="JPEG")
        outputs.append(jpg_path)

    return outputs
