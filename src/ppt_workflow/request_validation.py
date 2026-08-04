from __future__ import annotations

from pathlib import Path
from typing import Any


SUPPORTED_DECK_TYPES = {
    "final_exam_defense",
    "defense",
    "general_report",
    "report",
    "business_review",
    "product_demo",
    "teaching",
    "lesson",
    "pitch",
    "proposal",
    "city_intro",
}

SUPPORTED_STYLE_PROFILES = {
    "chinese_minimal",
    "business_chinese",
    "chinese_navy_gold",
    "chinese_red_gold_template_db",
}


class RequestValidationError(ValueError):
    pass


PATH_FIELDS = {
    "output_dir",
    "template_path",
    "reference_deck",
    "reference_profile",
    "topic_reference_scan",
    "template_library_summary",
    "asset_library_manifest",
    "icon_library_manifest",
    "screenshots_dir",
    "user_images_dir",
}


def validate_request(request: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []

    for key in ("topic", "audience"):
        value = request.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"`{key}` 必须是非空字符串")

    slide_count = request.get("slide_count", 12)
    if not isinstance(slide_count, int) or isinstance(slide_count, bool):
        errors.append("`slide_count` 必须是整数")
    elif not 6 <= slide_count <= 24:
        errors.append("`slide_count` 必须在 6 到 24 之间")

    deck_type = request.get("deck_type", "final_exam_defense")
    if deck_type not in SUPPORTED_DECK_TYPES:
        errors.append(
            f"`deck_type` 不受支持：{deck_type!r}；可选值为 {', '.join(sorted(SUPPORTED_DECK_TYPES))}"
        )

    style_profile = request.get("style_profile", "chinese_minimal")
    if style_profile not in SUPPORTED_STYLE_PROFILES:
        errors.append(
            f"`style_profile` 不受支持：{style_profile!r}；"
            f"可选值为 {', '.join(sorted(SUPPORTED_STYLE_PROFILES))}"
        )

    sources = request.get("sources", [])
    if not isinstance(sources, list) or any(not isinstance(item, str) for item in sources):
        errors.append("`sources` 必须是字符串数组")

    provider = request.get("asset_generation_provider", "none")
    if provider not in {"none", "mock", "openai"}:
        errors.append("`asset_generation_provider` 必须是 none、mock 或 openai")

    variants = request.get("asset_generation_variants", 2)
    if not isinstance(variants, int) or isinstance(variants, bool) or not 1 <= variants <= 3:
        errors.append("`asset_generation_variants` 必须是 1 到 3 的整数")

    max_items = request.get("asset_generation_max_items", 12)
    if not isinstance(max_items, int) or isinstance(max_items, bool) or not 0 <= max_items <= 48:
        errors.append("`asset_generation_max_items` 必须是 0 到 48 的整数")

    colors = request.get("asset_theme_colors")
    if colors is not None:
        if not isinstance(colors, list) or not 1 <= len(colors) <= 4:
            errors.append("`asset_theme_colors` 必须是包含 1 到 4 个颜色的数组")
        elif any(not isinstance(color, str) or not color.startswith("#") or len(color) != 7 for color in colors):
            errors.append("`asset_theme_colors` 必须使用 #RRGGBB 格式")

    if errors:
        raise RequestValidationError("请求文件校验失败：\n- " + "\n- ".join(errors))
    return request


def resolve_request_paths(request: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    resolved = dict(request)
    base_dir = base_dir.resolve()

    for key in PATH_FIELDS:
        value = resolved.get(key)
        if not isinstance(value, str) or not value:
            continue
        path = Path(value).expanduser()
        resolved[key] = str(path.resolve() if path.is_absolute() else (base_dir / path).resolve())

    sources = []
    for value in resolved.get("sources", []):
        path = Path(value).expanduser()
        sources.append(str(path.resolve() if path.is_absolute() else (base_dir / path).resolve()))
    resolved["sources"] = sources
    return resolved
