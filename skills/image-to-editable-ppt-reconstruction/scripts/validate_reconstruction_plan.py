from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


MODES = {"fast", "hybrid", "fidelity"}
ELEMENT_TYPES = {
    "text",
    "shape",
    "connector",
    "table",
    "chart",
    "icon",
    "image",
    "group",
    "background",
}
STRATEGIES = {
    "native_text",
    "native_shape",
    "native_table",
    "native_chart",
    "icon_pack",
    "source_asset",
    "generated_asset",
    "group",
}


def validate_plan(plan: dict[str, Any]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    if plan.get("schema_version") != 1:
        add(issues, "schema_version", "schema_version must be 1")
    if plan.get("mode") not in MODES:
        add(issues, "mode", f"mode must be one of {sorted(MODES)}")

    source = plan.get("source")
    target = plan.get("target")
    source_size = validate_canvas(source, "source", issues)
    validate_canvas(target, "target", issues)

    elements = plan.get("elements")
    if not isinstance(elements, list):
        add(issues, "elements", "elements must be an array")
        return issues

    seen_ids: set[str] = set()
    for index, element in enumerate(elements):
        location = f"elements[{index}]"
        if not isinstance(element, dict):
            add(issues, location, "element must be an object")
            continue

        element_id = element.get("id")
        if not isinstance(element_id, str) or not element_id.strip():
            add(issues, f"{location}.id", "id must be a non-empty string")
        elif element_id in seen_ids:
            add(issues, f"{location}.id", f"duplicate id: {element_id}")
        else:
            seen_ids.add(element_id)

        element_type = element.get("type")
        if element_type not in ELEMENT_TYPES:
            add(issues, f"{location}.type", f"unsupported type: {element_type!r}")

        strategy = element.get("reconstruction")
        if strategy not in STRATEGIES:
            add(issues, f"{location}.reconstruction", f"unsupported strategy: {strategy!r}")

        bbox = validate_bbox(element.get("bbox"), f"{location}.bbox", issues)
        if bbox and source_size:
            x, y, width, height = bbox
            source_width, source_height = source_size
            if x + width > source_width + 0.001 or y + height > source_height + 0.001:
                add(issues, f"{location}.bbox", "bbox extends outside the source canvas")

            coverage = width * height / (source_width * source_height)
            role = element.get("role")
            if (
                coverage >= 0.90
                and element_type in {"image", "background"}
                and strategy in {"source_asset", "generated_asset"}
                and role != "photo_background_with_editable_overlay"
            ):
                add(
                    issues,
                    location,
                    "full-slide bitmap is not allowed unless it is an intentional photo background with editable overlay",
                )

        if not isinstance(element.get("z_index"), int):
            add(issues, f"{location}.z_index", "z_index must be an integer")
        if not isinstance(element.get("editable"), bool):
            add(issues, f"{location}.editable", "editable must be boolean")

        confidence = element.get("confidence")
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
            add(issues, f"{location}.confidence", "confidence must be between 0 and 1")
        elif confidence < 0.70 and element.get("status") == "resolved":
            add(issues, f"{location}.status", "confidence below 0.70 must be review_required or pending")

        if element.get("status") not in {"resolved", "review_required", "pending"}:
            add(issues, f"{location}.status", "invalid status")

        if element_type == "text":
            if not element.get("editable"):
                add(issues, f"{location}.editable", "readable text must be editable")
            if element.get("status") == "resolved" and not str(element.get("content", "")).strip():
                add(issues, f"{location}.content", "resolved text requires content")
            if strategy != "native_text":
                add(issues, f"{location}.reconstruction", "text must use native_text")

        if element_type == "table" and strategy not in {"native_table", "source_asset"}:
            add(issues, f"{location}.reconstruction", "table must use native_table or source_asset")
        if element_type == "chart" and strategy not in {"native_chart", "source_asset"}:
            add(issues, f"{location}.reconstruction", "chart must use native_chart or source_asset")

    return issues


def validate_canvas(value: Any, location: str, issues: list[dict[str, str]]) -> tuple[float, float] | None:
    if not isinstance(value, dict):
        add(issues, location, f"{location} must be an object")
        return None
    width = value.get("width")
    height = value.get("height")
    if not positive_number(width) or not positive_number(height):
        add(issues, location, "width and height must be positive numbers")
        return None
    return float(width), float(height)


def validate_bbox(
    value: Any,
    location: str,
    issues: list[dict[str, str]],
) -> tuple[float, float, float, float] | None:
    if not isinstance(value, dict):
        add(issues, location, "bbox must be an object")
        return None
    values = [value.get(key) for key in ("x", "y", "width", "height")]
    if not all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in values):
        add(issues, location, "bbox coordinates must be numbers")
        return None
    x, y, width, height = (float(item) for item in values)
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        add(issues, location, "bbox requires x/y >= 0 and width/height > 0")
        return None
    return x, y, width, height


def positive_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def add(issues: list[dict[str, str]], location: str, message: str) -> None:
    issues.append({"location": location, "message": message})


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an editable-PPT reconstruction plan.")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    issues = validate_plan(plan)
    result = {"passes": not issues, "issue_count": len(issues), "issues": issues}
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    sys.stdout.write(payload)
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
