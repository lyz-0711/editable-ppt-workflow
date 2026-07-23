from __future__ import annotations

import hashlib
from typing import Any


def _contains_any(text: str, words: list[str]) -> bool:
    return any(word in text for word in words)


def build_fresh_design_system(request: dict[str, Any]) -> dict[str, Any]:
    topic = str(request.get("topic", ""))
    deck_type = str(request.get("deck_type", "report"))
    explicit = request.get("design_direction")
    seed = hashlib.sha1(f"{topic}|{deck_type}|{explicit or ''}".encode("utf-8")).hexdigest()[:10]

    if explicit:
        return {
            **EDITORIAL_REPORT,
            "name": str(explicit),
            "seed": seed,
            "reason": "User supplied an explicit design direction.",
        }

    city_words = ["上海", "城市", "旅行", "旅游", "地理"]
    tech_words = ["小程序", "系统", "平台", "技术", "算法", "数据", "AI", "软件"]
    culture_words = ["八字", "五行", "国风", "传统文化", "非遗", "书法", "陶瓷"]

    if deck_type == "city_intro" or _contains_any(topic, city_words):
        return {
            **CITY_EDITORIAL,
            "seed": seed,
            "reason": "City and travel decks need photographic identity, maps, landmark rhythm, and no inherited cultural-product motifs.",
        }

    if _contains_any(topic, culture_words):
        return {
            **CHINESE_CULTURE,
            "seed": seed,
            "reason": "Traditional-culture decks can use Chinese motifs, but only as structured visual grammar.",
        }

    if _contains_any(topic, tech_words):
        return {
            **TECH_PRODUCT,
            "seed": seed,
            "reason": "Technical decks need clean diagrams, product proof, and restrained decoration.",
        }

    return {
        **EDITORIAL_REPORT,
        "seed": seed,
        "reason": "General report decks need a fresh editorial system selected by topic, not a reused template.",
    }


CITY_EDITORIAL: dict[str, Any] = {
    "name": "city_editorial",
    "renderer": "city_editorial",
    "visual_language": "urban editorial photography, map lines, skyline rhythm, magazine-like titles",
    "palette": {
        "bg": "#F4F0E8",
        "ink": "#172331",
        "muted": "#607080",
        "accent": "#D3452F",
        "accent2": "#0C7C8C",
        "panel": "#FFFFFF",
        "line": "#D5CEC1",
        "dark": "#0E1A2B",
        "gold": "#C99A4A",
    },
    "font": {
        "title": "Microsoft YaHei",
        "body": "Microsoft YaHei",
        "latin": "Arial",
    },
    "asset_policy": "topic_photos_first",
    "layout_bias": ["full_bleed_cover", "photo_split", "map_cards", "landmark_grid", "metric_wall"],
    "required_proof_objects": ["photo", "timeline", "landmark_grid", "structure_diagram", "metric_wall"],
    "forbidden_motifs": ["bagua", "five_elements", "four_pillars", "seal_stamp", "phone_wireframe"],
}


TECH_PRODUCT: dict[str, Any] = {
    "name": "tech_product",
    "renderer": "clean_system",
    "visual_language": "product screenshots, architecture diagrams, system cards, precise grids",
    "palette": {
        "bg": "#F7F8FA",
        "ink": "#17202A",
        "muted": "#667085",
        "accent": "#2563EB",
        "accent2": "#10B981",
        "panel": "#FFFFFF",
        "line": "#DDE3EA",
        "dark": "#111827",
        "gold": "#D9A441",
    },
    "asset_policy": "screenshots_and_diagrams_first",
    "forbidden_motifs": ["bagua", "five_elements", "four_pillars", "seal_stamp"],
}


CHINESE_CULTURE: dict[str, Any] = {
    "name": "chinese_culture",
    "renderer": "chinese_culture",
    "visual_language": "structured Chinese cultural motifs, restrained red and gold, editable diagrams",
    "palette": {
        "bg": "#F8EBD1",
        "ink": "#2D160E",
        "muted": "#6D4A2F",
        "accent": "#A31918",
        "accent2": "#1F6E60",
        "panel": "#FFF7E5",
        "line": "#D8B56A",
        "dark": "#7E1212",
        "gold": "#D4A64A",
    },
    "asset_policy": "culture_assets_and_diagrams_first",
    "forbidden_motifs": [],
}


EDITORIAL_REPORT: dict[str, Any] = {
    "name": "editorial_report",
    "renderer": "clean_system",
    "visual_language": "fresh report identity, strong cover image, varied grids, clear evidence objects",
    "palette": {
        "bg": "#F6F1E8",
        "ink": "#1C2430",
        "muted": "#65717F",
        "accent": "#B6422D",
        "accent2": "#246B73",
        "panel": "#FFFFFF",
        "line": "#D8D0C3",
        "dark": "#14202E",
        "gold": "#C79745",
    },
    "asset_policy": "topic_assets_first",
    "forbidden_motifs": ["bagua", "five_elements", "four_pillars", "seal_stamp"],
}
