from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SUPPORTED_EXTENSIONS = {".svg", ".png", ".jpg", ".jpeg", ".webp"}
DEFAULT_EXCLUDE_PATTERNS = (
    r"(?i)(^|[-_.])raw($|[-_.])",
    r"(?i)(^|[-_.])src($|[-_.])",
    r"(?i)(icons?[-_ ]?)?contact([-_ ]?sheet)?",
    r"(?i)icon[-_ ]?sheet",
    r"(?i)(^|[-_.])chroma($|[-_.])",
    r"(?i)(^|[-_.])alpha($|[-_.])",
    r"(?i)(^|[-_.])preview($|[-_.])",
)
TIER_RANK = {"temporary": 0, "reusable": 1, "core": 2}
DEFAULT_POLICY = {
    "schema_version": 1,
    "promotion": {"reusable_use_count": 3, "core_use_count": 8},
    "cleanup": {
        "temporary_unused_days": 90,
        "reusable_unused_days": 365,
        "core_unused_days": None,
        "action": "move_to_quarantine",
        "default_mode": "dry_run",
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slugify(value: str) -> str:
    value = value.lower().replace("\\", "-").replace("/", "-")
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff-]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-") or "icon"


def tokenize(value: str) -> set[str]:
    normalized = value.lower().replace("\\", " ").replace("/", " ")
    tokens = set(re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", normalized))
    expanded = set(tokens)
    for token in tokens:
        expanded.update(part for part in re.split(r"[-_]+", token) if part)
    return {token for token in expanded if token}


def infer_style(tokens: set[str], requested: str | None) -> str:
    if requested:
        return requested
    for style in ("outline", "filled", "duotone", "flat", "line", "solid", "3d"):
        if style in tokens:
            return style
    return "unspecified"


def image_metadata(path: Path) -> tuple[int | None, int | None, bool | None]:
    try:
        from PIL import Image

        with Image.open(path) as image:
            has_alpha = image.mode in {"RGBA", "LA"} or "transparency" in image.info
            return int(image.width), int(image.height), has_alpha
    except Exception:
        pass

    if path.suffix.lower() == ".png":
        try:
            with path.open("rb") as file:
                header = file.read(32)
            if header.startswith(b"\x89PNG\r\n\x1a\n"):
                width, height = struct.unpack(">II", header[16:24])
                color_type = header[25]
                return int(width), int(height), color_type in {4, 6}
        except Exception:
            return None, None, None
    return None, None, None


def library_paths(library_root: Path) -> dict[str, Path]:
    root = library_root.resolve()
    return {
        "root": root,
        "images": root / "images",
        "themeable": root / "themeable",
        "manifest": root / "manifest.json",
        "categories": root / "category-index.json",
        "themeable_index": root / "themeable-index.json",
        "duplicates": root / "duplicates.json",
        "policy": root / "retention-policy.json",
        "quarantine": root / "quarantine",
        "previews": root / "previews",
    }


def load_manifest(path: Path) -> dict[str, Any]:
    if path.exists():
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest.setdefault("icons", [])
        return manifest
    return {
        "schema_version": 2,
        "root": ".",
        "icon_count": 0,
        "active_icon_count": 0,
        "icons": [],
    }


def load_policy(path: Path) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return DEFAULT_POLICY


def save_library(paths: dict[str, Path], manifest: dict[str, Any]) -> None:
    icons = sorted(manifest.get("icons", []), key=lambda item: item.get("id", ""))
    manifest["icons"] = icons
    manifest["icon_count"] = len(icons)
    manifest["active_icon_count"] = sum(item.get("status", "active") == "active" for item in icons)
    manifest["themeable_icon_count"] = sum(
        item.get("status", "active") == "active" and bool(item.get("themeable_svg"))
        for item in icons
    )
    manifest["updated_at"] = utc_now()
    paths["root"].mkdir(parents=True, exist_ok=True)
    paths["manifest"].write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    categories: dict[str, list[str]] = {}
    tiers: dict[str, list[str]] = {tier: [] for tier in TIER_RANK}
    for icon in icons:
        if icon.get("status", "active") != "active":
            continue
        categories.setdefault(icon.get("category", "general"), []).append(icon["id"])
        tiers.setdefault(icon.get("tier", "temporary"), []).append(icon["id"])
    category_index = {
        "schema_version": 1,
        "categories": dict(sorted(categories.items())),
        "tiers": tiers,
    }
    paths["categories"].write_text(
        json.dumps(category_index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    themeable = {
        icon["id"]: {
            "svg": icon["themeable_svg"],
            "default_color": icon.get("theme_default_color"),
            "recolor_scope": icon.get("recolor_scope", "overall"),
            "category": icon.get("category", "general"),
        }
        for icon in icons
        if icon.get("status", "active") == "active" and icon.get("themeable_svg")
    }
    paths["themeable_index"].write_text(
        json.dumps({"schema_version": 1, "icon_count": len(themeable), "icons": themeable}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def should_exclude(path: Path) -> bool:
    stem = path.stem
    return any(re.search(pattern, stem) for pattern in DEFAULT_EXCLUDE_PATTERNS)


def unique_target(directory: Path, stem: str, digest: str, suffix: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{slugify(stem)}--{digest[:10]}{suffix.lower()}"


def validate_hex_color(value: str) -> str:
    normalized = value.upper()
    if not re.fullmatch(r"#[0-9A-F]{6}", normalized):
        raise ValueError(f"color must use #RRGGBB: {value}")
    return normalized


def raster_foreground_mask(path: Path, max_dimension: int = 256) -> tuple[list[list[bool]], dict[str, Any]]:
    try:
        from PIL import Image
    except ImportError as error:
        raise RuntimeError("Pillow is required to create themeable SVG variants") from error

    with Image.open(path) as opened:
        image = opened.convert("RGBA")
        original_width, original_height = image.size
        longest = max(image.size)
        if longest > max_dimension:
            scale = max_dimension / longest
            image = image.resize(
                (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                Image.Resampling.LANCZOS,
            )
        width, height = image.size
        flattened = getattr(image, "get_flattened_data", None)
        pixels = list(flattened() if flattened else image.getdata())

    mask = [[False] * width for _ in range(height)]
    foreground = 0
    for y in range(height):
        row = mask[y]
        offset = y * width
        for x in range(width):
            red, green, blue, alpha = pixels[offset + x]
            near_white = red >= 248 and green >= 248 and blue >= 248 and max(red, green, blue) - min(red, green, blue) <= 7
            visible = alpha >= 24 and not near_white
            row[x] = visible
            foreground += int(visible)

    minimum_component = max(2, round(width * height * 0.00003))
    removed_pixels = remove_small_components(mask, minimum_component)
    foreground -= removed_pixels
    ratio = foreground / max(1, width * height)
    if foreground == 0:
        raise ValueError(f"no traceable foreground found: {path}")
    if ratio > 0.92:
        raise ValueError(f"foreground covers too much of the canvas ({ratio:.3f}): {path}")
    return mask, {
        "original_width": original_width,
        "original_height": original_height,
        "trace_width": width,
        "trace_height": height,
        "foreground_ratio": round(ratio, 5),
        "removed_noise_pixels": removed_pixels,
    }


def remove_small_components(mask: list[list[bool]], minimum_area: int) -> int:
    height = len(mask)
    width = len(mask[0]) if height else 0
    seen: set[tuple[int, int]] = set()
    removed = 0
    for y in range(height):
        for x in range(width):
            if not mask[y][x] or (x, y) in seen:
                continue
            queue = deque([(x, y)])
            seen.add((x, y))
            component = []
            while queue:
                cx, cy = queue.popleft()
                component.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < width and 0 <= ny < height and mask[ny][nx] and (nx, ny) not in seen:
                        seen.add((nx, ny))
                        queue.append((nx, ny))
            if len(component) >= minimum_area:
                continue
            for cx, cy in component:
                mask[cy][cx] = False
            removed += len(component)
    return removed


def boundary_loops(mask: list[list[bool]]) -> list[list[tuple[int, int]]]:
    height = len(mask)
    width = len(mask[0]) if height else 0
    edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()

    def filled(x: int, y: int) -> bool:
        return 0 <= x < width and 0 <= y < height and mask[y][x]

    for y in range(height):
        for x in range(width):
            if not mask[y][x]:
                continue
            if not filled(x, y - 1):
                edges.add(((x, y), (x + 1, y)))
            if not filled(x + 1, y):
                edges.add(((x + 1, y), (x + 1, y + 1)))
            if not filled(x, y + 1):
                edges.add(((x + 1, y + 1), (x, y + 1)))
            if not filled(x - 1, y):
                edges.add(((x, y + 1), (x, y)))

    outgoing: dict[tuple[int, int], list[tuple[tuple[int, int], tuple[int, int]]]] = defaultdict(list)
    for edge in edges:
        outgoing[edge[0]].append(edge)
    unused = set(edges)
    loops = []
    direction_index = {(1, 0): 0, (0, 1): 1, (-1, 0): 2, (0, -1): 3}
    turn_preference = {1: 0, 0: 1, 3: 2, 2: 3}

    while unused:
        first = min(unused)
        unused.remove(first)
        start, current = first
        previous = start
        points = [start, current]
        closed = current == start
        safety = 0
        while not closed and safety <= len(edges):
            safety += 1
            candidates = [edge for edge in outgoing.get(current, []) if edge in unused]
            if not candidates:
                break
            previous_direction = direction_index[(current[0] - previous[0], current[1] - previous[1])]

            def turn_key(edge: tuple[tuple[int, int], tuple[int, int]]) -> tuple[int, tuple[int, int]]:
                target = edge[1]
                next_direction = direction_index[(target[0] - current[0], target[1] - current[1])]
                delta = (next_direction - previous_direction) % 4
                return turn_preference[delta], target

            selected = min(candidates, key=turn_key)
            unused.remove(selected)
            previous, current = current, selected[1]
            points.append(current)
            closed = current == start
        if closed and len(points) >= 5:
            loops.append(points[:-1])
    return loops


def point_segment_distance_squared(point: tuple[int, int], start: tuple[int, int], end: tuple[int, int]) -> float:
    px, py = point
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return float((px - x1) ** 2 + (py - y1) ** 2)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    nx, ny = x1 + t * dx, y1 + t * dy
    return (px - nx) ** 2 + (py - ny) ** 2


def rdp(points: list[tuple[int, int]], epsilon: float) -> list[tuple[int, int]]:
    if len(points) <= 2:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    threshold = epsilon * epsilon
    while stack:
        start_index, end_index = stack.pop()
        largest = threshold
        largest_index = None
        for index in range(start_index + 1, end_index):
            distance = point_segment_distance_squared(points[index], points[start_index], points[end_index])
            if distance > largest:
                largest = distance
                largest_index = index
        if largest_index is not None:
            keep[largest_index] = True
            stack.append((start_index, largest_index))
            stack.append((largest_index, end_index))
    return [point for index, point in enumerate(points) if keep[index]]


def simplify_closed_loop(points: list[tuple[int, int]], epsilon: float) -> list[tuple[int, int]]:
    if len(points) < 6:
        return points
    anchor = points[0]
    split = max(range(1, len(points)), key=lambda index: (points[index][0] - anchor[0]) ** 2 + (points[index][1] - anchor[1]) ** 2)
    first = rdp(points[: split + 1], epsilon)
    second = rdp(points[split:] + [points[0]], epsilon)
    simplified = first[:-1] + second[:-1]
    return simplified if len(simplified) >= 3 else points


def svg_path_from_mask(mask: list[list[bool]], epsilon: float = 0.8) -> tuple[str, dict[str, int]]:
    loops = boundary_loops(mask)
    path_parts = []
    point_count = 0
    for loop in loops:
        simplified = simplify_closed_loop(loop, epsilon)
        if len(simplified) < 3:
            continue
        point_count += len(simplified)
        commands = [f"M {simplified[0][0]} {simplified[0][1]}"]
        commands.extend(f"L {x} {y}" for x, y in simplified[1:])
        commands.append("Z")
        path_parts.append(" ".join(commands))
    if not path_parts:
        raise ValueError("mask did not produce a closed SVG path")
    return " ".join(path_parts), {"loop_count": len(path_parts), "point_count": point_count}


def themeable_svg_text(
    path_data: str,
    *,
    width: int,
    height: int,
    color: str,
    title: str,
) -> str:
    safe_title = html.escape(title)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" data-color-mode="themeable-monochrome">\n'
        f'  <title>{safe_title}</title>\n'
        f'  <path d="{path_data}" fill="{color}" fill-rule="evenodd" clip-rule="evenodd"/>\n'
        '</svg>\n'
    )


def make_themeable_variants(
    library_root: Path,
    *,
    default_color: str = "#087F78",
    max_dimension: int = 256,
    epsilon: float = 0.8,
    force: bool = False,
) -> dict[str, Any]:
    default_color = validate_hex_color(default_color)
    if max_dimension < 64:
        raise ValueError("max_dimension must be at least 64")
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    generated = []
    skipped = []
    failed = []

    for icon in manifest.get("icons", []):
        if icon.get("status", "active") != "active":
            continue
        if icon.get("format") not in {"png", "jpg", "jpeg", "webp"}:
            skipped.append({"id": icon["id"], "reason": "non_raster_source"})
            continue
        existing_path = icon.get("themeable_svg")
        if existing_path and (paths["root"] / existing_path).exists() and not force:
            skipped.append({"id": icon["id"], "reason": "already_exists"})
            continue
        source = paths["root"] / icon["path"]
        try:
            mask, trace_stats = raster_foreground_mask(source, max_dimension=max_dimension)
            path_data, path_stats = svg_path_from_mask(mask, epsilon=epsilon)
            category = slugify(icon.get("category", "general"))
            target = paths["themeable"] / category / f"{slugify(icon['name'])}--{icon['sha256'][:10]}.svg"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                themeable_svg_text(
                    path_data,
                    width=trace_stats["trace_width"],
                    height=trace_stats["trace_height"],
                    color=default_color,
                    title=icon["name"],
                ),
                encoding="utf-8",
            )
            icon["color_mode"] = "themeable_monochrome_with_fixed_original"
            icon["themeable_svg"] = target.relative_to(paths["root"]).as_posix()
            icon["themeable_sha256"] = file_sha256(target)
            icon["theme_default_color"] = default_color
            icon["recolor_scope"] = "overall"
            icon["ppt_editability"] = "graphic_fill_or_convert_to_shape"
            icon["trace_method"] = "native_svg_path_from_raster_contours"
            icon["trace_stats"] = {**trace_stats, **path_stats, "epsilon": epsilon}
            icon["tags"] = sorted(set(icon.get("tags", [])) | {"themeable", "svg", "monochrome"})
            generated.append(icon["id"])
        except Exception as error:
            failed.append({"id": icon["id"], "error": str(error)})

    manifest["schema_version"] = max(3, int(manifest.get("schema_version", 1)))
    manifest["themeable_required_for_active_raster"] = True
    manifest["themeable_generation"] = {
        "default_color": default_color,
        "max_dimension": max_dimension,
        "epsilon": epsilon,
        "method": "native_svg_path_from_raster_contours",
        "embedded_raster_images": False,
    }
    save_library(paths, manifest)
    return {
        "generated_count": len(generated),
        "skipped_count": len(skipped),
        "failed_count": len(failed),
        "generated_ids": generated,
        "skipped": skipped,
        "failed": failed,
    }


def build_themeable_preview_html(
    library_root: Path,
    *,
    output: Path | None = None,
    colors: list[str] | None = None,
    columns: int = 5,
) -> dict[str, Any]:
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    colors = [validate_hex_color(color) for color in (colors or ["#087F78", "#6D5DFB", "#FF6A00"])]
    icons = [
        icon for icon in manifest.get("icons", [])
        if icon.get("status", "active") == "active" and icon.get("themeable_svg")
    ]
    cards = []
    for icon in icons:
        svg = (paths["root"] / icon["themeable_svg"]).read_text(encoding="utf-8")
        svg = re.sub(r"<\?xml[^>]*>\s*", "", svg, count=1)
        variants = []
        for color in colors:
            recolored = re.sub(r'fill="#[0-9A-Fa-f]{6}"', f'fill="{color}"', svg, count=1)
            variants.append(f'<div class="variant">{recolored}</div>')
        cards.append(
            '<article class="card">'
            f'<div class="variants">{"".join(variants)}</div>'
            f'<div class="name">{html.escape(icon["name"])}</div>'
            f'<div class="meta">{html.escape(icon.get("category", "general"))} · overall recolor</div>'
            '</article>'
        )
    output = output or paths["previews"] / "themeable-icon-contact-sheet.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        '<!doctype html><html><head><meta charset="utf-8"><style>'
        'html,body{margin:0;background:#f3f6fa;font-family:Arial,"Microsoft YaHei",sans-serif;color:#172033}'
        '.page{padding:24px}.header{display:flex;justify-content:space-between;align-items:end;margin-bottom:18px}'
        '.header h1{font-size:28px;margin:0}.header p{margin:0;color:#667085}'
        f'.grid{{display:grid;grid-template-columns:repeat({max(1, columns)},1fr);gap:12px}}'
        '.card{height:164px;background:white;border:1px solid #dfe5ee;border-radius:14px;padding:14px;box-sizing:border-box}'
        '.variants{height:92px;display:flex;gap:9px;align-items:center;justify-content:center}'
        '.variant{width:64px;height:64px;display:flex;align-items:center;justify-content:center}'
        '.variant svg{max-width:64px;max-height:64px;width:100%;height:100%}'
        '.name{font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
        '.meta{font-size:10px;color:#7a8494;margin-top:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
        '</style></head><body><main class="page">'
        '<div class="header"><h1>Themeable SVG icon library</h1>'
        f'<p>{len(icons)} icons · {html.escape(" / ".join(colors))}</p></div>'
        f'<section class="grid">{"".join(cards)}</section>'
        '</main></body></html>',
        encoding="utf-8",
    )
    return {"output": str(output.resolve()), "icon_count": len(icons), "colors": colors, "columns": max(1, columns)}


def ingest_icons(
    source_dir: Path,
    library_root: Path,
    *,
    category: str,
    source_label: str,
    license_name: str,
    style: str | None = None,
    tier: str = "temporary",
    tags: list[str] | None = None,
) -> dict[str, Any]:
    if tier not in TIER_RANK:
        raise ValueError(f"unsupported tier: {tier}")
    source_dir = source_dir.resolve()
    if not source_dir.is_dir():
        raise FileNotFoundError(f"source directory not found: {source_dir}")

    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    existing_by_hash = {item["sha256"]: item for item in manifest.get("icons", [])}
    duplicate_log = []
    if paths["duplicates"].exists():
        duplicate_log = json.loads(paths["duplicates"].read_text(encoding="utf-8"))

    imported: list[str] = []
    duplicates: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    requested_tags = set(tags or [])
    now = utc_now()

    for source in sorted(source_dir.rglob("*")):
        if not source.is_file() or source.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if should_exclude(source):
            skipped.append({"name": source.name, "reason": "intermediate_or_contact_sheet"})
            continue
        digest = file_sha256(source)
        tokens = tokenize(f"{category} {source.stem}")
        existing = existing_by_hash.get(digest)
        if existing:
            refs = existing.setdefault("source_refs", [])
            if source_label not in refs:
                refs.append(source_label)
            names = existing.setdefault("original_names", [])
            if source.name not in names:
                names.append(source.name)
            existing["tags"] = sorted(set(existing.get("tags", [])) | tokens | requested_tags)
            if TIER_RANK[tier] > TIER_RANK.get(existing.get("tier", "temporary"), 0):
                existing["tier"] = tier
            record = {
                "sha256": digest,
                "incoming_name": source.name,
                "source_label": source_label,
                "existing_id": existing["id"],
            }
            duplicates.append(record)
            duplicate_log.append({**record, "detected_at": now})
            continue

        category_slug = slugify(category)
        target = unique_target(paths["images"] / category_slug, source.stem, digest, source.suffix)
        shutil.copy2(source, target)
        width, height, transparent = image_metadata(target)
        icon_id = f"{category_slug}-{slugify(source.stem)}-{digest[:8]}"
        record = {
            "id": icon_id,
            "name": source.stem,
            "path": target.relative_to(paths["root"]).as_posix(),
            "format": source.suffix.lower().lstrip("."),
            "domain": category,
            "category": category,
            "style": infer_style(tokens, style),
            "tags": sorted(tokens | requested_tags),
            "source": "project_archive",
            "source_refs": [source_label],
            "original_names": [source.name],
            "license": license_name,
            "sha256": digest,
            "width": width,
            "height": height,
            "transparent": transparent,
            "tier": tier,
            "use_count": 0,
            "last_used": None,
            "imported_at": now,
            "status": "active",
        }
        manifest["icons"].append(record)
        existing_by_hash[digest] = record
        imported.append(icon_id)

    save_library(paths, manifest)
    paths["duplicates"].write_text(
        json.dumps(duplicate_log, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "source": source_label,
        "category": category,
        "imported_count": len(imported),
        "duplicate_count": len(duplicates),
        "skipped_count": len(skipped),
        "imported_ids": imported,
        "duplicates": duplicates,
        "skipped": skipped,
        "manifest": str(paths["manifest"]),
    }


def apply_usage(library_root: Path, icon_ids: list[str], count: int) -> dict[str, Any]:
    if count < 1:
        raise ValueError("count must be at least 1")
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    policy = load_policy(paths["policy"])
    reusable_at = int(policy["promotion"]["reusable_use_count"])
    core_at = int(policy["promotion"]["core_use_count"])
    wanted = set(icon_ids)
    updated = []
    now = utc_now()
    for icon in manifest.get("icons", []):
        if icon["id"] not in wanted or icon.get("status", "active") != "active":
            continue
        icon["use_count"] = int(icon.get("use_count", 0)) + count
        icon["last_used"] = now
        old_tier = icon.get("tier", "temporary")
        if icon["use_count"] >= core_at:
            icon["tier"] = "core"
        elif icon["use_count"] >= reusable_at and TIER_RANK.get(old_tier, 0) < TIER_RANK["reusable"]:
            icon["tier"] = "reusable"
        updated.append({"id": icon["id"], "use_count": icon["use_count"], "tier": icon["tier"]})
    missing = sorted(wanted - {item["id"] for item in manifest.get("icons", [])})
    save_library(paths, manifest)
    return {"updated": updated, "missing": missing}


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def cleanup_candidates(library_root: Path, *, apply: bool = False) -> dict[str, Any]:
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    policy = load_policy(paths["policy"])
    cleanup = policy["cleanup"]
    now = datetime.now(timezone.utc)
    candidates = []
    moved = []
    quarantine_stamp = now.strftime("%Y%m%d")

    for icon in manifest.get("icons", []):
        if icon.get("status", "active") != "active":
            continue
        tier = icon.get("tier", "temporary")
        days = cleanup.get(f"{tier}_unused_days")
        if days is None:
            continue
        reference = icon.get("last_used") or icon.get("imported_at")
        if not reference:
            continue
        age_days = (now - parse_utc(reference)).days
        if age_days < int(days):
            continue
        candidate = {"id": icon["id"], "tier": tier, "unused_days": age_days, "path": icon["path"]}
        candidates.append(candidate)
        if not apply:
            continue
        source = paths["root"] / icon["path"]
        target = paths["quarantine"] / quarantine_stamp / icon["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.exists():
            shutil.move(str(source), str(target))
        icon["status"] = "quarantined"
        icon["quarantined_at"] = utc_now()
        icon["quarantine_path"] = target.relative_to(paths["root"]).as_posix()
        moved.append(icon["id"])

    if apply:
        save_library(paths, manifest)
    return {"mode": "apply" if apply else "dry_run", "candidate_count": len(candidates), "candidates": candidates, "moved": moved}


def quarantine_icons(library_root: Path, icon_ids: list[str], reason: str) -> dict[str, Any]:
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    wanted = set(icon_ids)
    moved = []
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    now = utc_now()
    for icon in manifest.get("icons", []):
        if icon["id"] not in wanted or icon.get("status", "active") != "active":
            continue
        source = paths["root"] / icon["path"]
        target = paths["quarantine"] / stamp / icon["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.exists():
            shutil.move(str(source), str(target))
        icon["status"] = "quarantined"
        icon["quarantined_at"] = now
        icon["quarantine_reason"] = reason
        icon["quarantine_path"] = target.relative_to(paths["root"]).as_posix()
        moved.append(icon["id"])
    save_library(paths, manifest)
    return {"moved": moved, "missing_or_inactive": sorted(wanted - set(moved)), "reason": reason}


def validate_library(library_root: Path, *, verify_hashes: bool = True) -> dict[str, Any]:
    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    issues = []
    seen_ids = set()
    seen_hashes = set()
    themeable_count = 0
    require_themeable = bool(manifest.get("themeable_required_for_active_raster"))
    for icon in manifest.get("icons", []):
        if icon["id"] in seen_ids:
            issues.append({"id": icon["id"], "issue": "duplicate_id"})
        seen_ids.add(icon["id"])
        if icon["sha256"] in seen_hashes:
            issues.append({"id": icon["id"], "issue": "duplicate_hash"})
        seen_hashes.add(icon["sha256"])
        if icon.get("status", "active") != "active":
            continue
        path = paths["root"] / icon["path"]
        if not path.exists():
            issues.append({"id": icon["id"], "issue": "missing_file"})
        elif verify_hashes and file_sha256(path) != icon["sha256"]:
            issues.append({"id": icon["id"], "issue": "hash_mismatch"})
        themeable_relative = icon.get("themeable_svg")
        if not themeable_relative:
            if require_themeable and icon.get("format") in {"png", "jpg", "jpeg", "webp"}:
                issues.append({"id": icon["id"], "issue": "missing_themeable_variant"})
            continue
        themeable_count += 1
        themeable_path = paths["root"] / themeable_relative
        if not themeable_path.exists():
            issues.append({"id": icon["id"], "issue": "missing_themeable_file"})
            continue
        if verify_hashes and file_sha256(themeable_path) != icon.get("themeable_sha256"):
            issues.append({"id": icon["id"], "issue": "themeable_hash_mismatch"})
        try:
            root = ET.parse(themeable_path).getroot()
            tags = [element.tag.rsplit("}", 1)[-1] for element in root.iter()]
            if "path" not in tags:
                issues.append({"id": icon["id"], "issue": "themeable_svg_has_no_path"})
            if "image" in tags:
                issues.append({"id": icon["id"], "issue": "themeable_svg_embeds_raster"})
        except ET.ParseError:
            issues.append({"id": icon["id"], "issue": "invalid_themeable_svg"})
    return {
        "valid": not issues,
        "icon_count": len(manifest.get("icons", [])),
        "active_icon_count": sum(item.get("status", "active") == "active" for item in manifest.get("icons", [])),
        "themeable_icon_count": themeable_count,
        "issues": issues,
    }


def build_contact_sheet(library_root: Path, output: Path | None = None, columns: int = 5) -> dict[str, Any]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as error:
        raise RuntimeError("Pillow is required to build a contact sheet") from error

    paths = library_paths(library_root)
    manifest = load_manifest(paths["manifest"])
    icons = [
        icon for icon in manifest.get("icons", [])
        if icon.get("status", "active") == "active" and icon.get("format") != "svg"
    ]
    columns = max(1, columns)
    cell_width, cell_height = 220, 190
    rows = max(1, (len(icons) + columns - 1) // columns)
    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), "#F5F7FA")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for index, icon in enumerate(icons):
        x = (index % columns) * cell_width
        y = (index // columns) * cell_height
        source = paths["root"] / icon["path"]
        try:
            with Image.open(source) as opened:
                image = opened.convert("RGBA")
                image.thumbnail((132, 126))
                px = x + (cell_width - image.width) // 2
                py = y + 12 + (126 - image.height) // 2
                sheet.paste(image, (px, py), image)
        except Exception:
            draw.rectangle((x + 44, y + 24, x + 176, y + 136), outline="#AAB4C3", width=2)
        label = icon["name"][:26]
        draw.text((x + 10, y + 145), label, fill="#1D2733", font=font)
        draw.text((x + 10, y + 163), f"{icon['category']} | {icon['tier']}", fill="#637083", font=font)

    output = output or paths["previews"] / "icon-contact-sheet.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return {"output": str(output.resolve()), "rendered_icon_count": len(icons), "columns": columns, "rows": rows}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Manage a reusable, hash-deduplicated icon library.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest", help="Copy unique icons into the library.")
    ingest.add_argument("source_dir", type=Path)
    ingest.add_argument("library_root", type=Path)
    ingest.add_argument("--category", required=True)
    ingest.add_argument("--source-label", required=True)
    ingest.add_argument("--license", dest="license_name", default="project-generated-or-user-owned")
    ingest.add_argument("--style")
    ingest.add_argument("--tier", choices=sorted(TIER_RANK), default="temporary")
    ingest.add_argument("--tags", nargs="*", default=[])

    use = subparsers.add_parser("use", help="Record icon usage and promote frequently reused assets.")
    use.add_argument("library_root", type=Path)
    use.add_argument("icon_ids", nargs="+")
    use.add_argument("--count", type=int, default=1)

    cleanup = subparsers.add_parser("cleanup", help="List stale assets or move them to quarantine.")
    cleanup.add_argument("library_root", type=Path)
    cleanup.add_argument("--apply", action="store_true", help="Move candidates to quarantine; default is dry-run.")

    quarantine = subparsers.add_parser("quarantine", help="Move manually rejected assets out of the active library.")
    quarantine.add_argument("library_root", type=Path)
    quarantine.add_argument("icon_ids", nargs="+")
    quarantine.add_argument("--reason", required=True)

    themeable = subparsers.add_parser("make-themeable", help="Create real path-based monochrome SVG variants for active raster icons.")
    themeable.add_argument("library_root", type=Path)
    themeable.add_argument("--color", default="#087F78")
    themeable.add_argument("--max-dimension", type=int, default=256)
    themeable.add_argument("--epsilon", type=float, default=0.8)
    themeable.add_argument("--force", action="store_true")

    theme_preview = subparsers.add_parser("themeable-preview", help="Build an HTML contact sheet with several recolor variants.")
    theme_preview.add_argument("library_root", type=Path)
    theme_preview.add_argument("--output", type=Path)
    theme_preview.add_argument("--colors", nargs="*", default=["#087F78", "#6D5DFB", "#FF6A00"])
    theme_preview.add_argument("--columns", type=int, default=5)

    validate = subparsers.add_parser("validate", help="Validate paths, IDs, hashes, and uniqueness.")
    validate.add_argument("library_root", type=Path)
    validate.add_argument("--skip-hashes", action="store_true")

    sheet = subparsers.add_parser("contact-sheet", help="Render a visual index for raster icons.")
    sheet.add_argument("library_root", type=Path)
    sheet.add_argument("--output", type=Path)
    sheet.add_argument("--columns", type=int, default=5)

    args = parser.parse_args()
    if args.command == "ingest":
        result = ingest_icons(
            args.source_dir,
            args.library_root,
            category=args.category,
            source_label=args.source_label,
            license_name=args.license_name,
            style=args.style,
            tier=args.tier,
            tags=args.tags,
        )
    elif args.command == "use":
        result = apply_usage(args.library_root, args.icon_ids, args.count)
    elif args.command == "cleanup":
        result = cleanup_candidates(args.library_root, apply=args.apply)
    elif args.command == "quarantine":
        result = quarantine_icons(args.library_root, args.icon_ids, args.reason)
    elif args.command == "make-themeable":
        result = make_themeable_variants(
            args.library_root,
            default_color=args.color,
            max_dimension=args.max_dimension,
            epsilon=args.epsilon,
            force=args.force,
        )
    elif args.command == "themeable-preview":
        result = build_themeable_preview_html(
            args.library_root,
            output=args.output,
            colors=args.colors,
            columns=args.columns,
        )
    elif args.command == "validate":
        result = validate_library(args.library_root, verify_hashes=not args.skip_hashes)
    else:
        result = build_contact_sheet(args.library_root, output=args.output, columns=args.columns)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
