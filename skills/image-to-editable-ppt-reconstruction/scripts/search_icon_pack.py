from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


def search_icons(
    manifest: dict[str, Any],
    query: str,
    *,
    topn: int = 12,
    domain: str | None = None,
    style: str | None = None,
    tier: str | None = None,
    prefer_themeable: bool = True,
) -> list[dict[str, Any]]:
    terms = tokenize(query)
    results = []
    for icon in manifest.get("icons", []):
        if str(icon.get("status", "active")).lower() != "active":
            continue
        if domain and str(icon.get("domain", "")).lower() != domain.lower():
            continue
        if style and str(icon.get("style", "")).lower() != style.lower():
            continue
        if tier and str(icon.get("tier", "temporary")).lower() != tier.lower():
            continue
        score = score_icon(icon, terms) + reuse_score(icon)
        if score <= 0:
            continue
        result = {**icon, "score": score}
        if prefer_themeable and icon.get("themeable_svg"):
            result["preferred_path"] = icon["themeable_svg"]
            result["preferred_format"] = "svg"
            result["recolorable"] = True
        else:
            result["preferred_path"] = icon.get("path")
            result["preferred_format"] = icon.get("format")
            result["recolorable"] = False
        results.append(result)
    results.sort(key=lambda item: (-item["score"], item.get("id", "")))
    return results[:topn]


def reuse_score(icon: dict[str, Any]) -> int:
    tier_bonus = {"temporary": 0, "reusable": 2, "core": 4}
    tier = str(icon.get("tier", "temporary")).lower()
    return tier_bonus.get(tier, 0) + min(int(icon.get("use_count", 0)), 5)


def score_icon(icon: dict[str, Any], terms: set[str]) -> int:
    icon_id = str(icon.get("id", "")).lower()
    name = str(icon.get("name", "")).lower()
    domain = str(icon.get("domain", "")).lower()
    style = str(icon.get("style", "")).lower()
    tags = {str(tag).lower() for tag in icon.get("tags", [])}
    score = 0
    for term in terms:
        if term == icon_id or term == name:
            score += 12
        if term in tags:
            score += 8
        if term == domain:
            score += 5
        if term == style:
            score += 3
        if term in icon_id or term in name:
            score += 3
        if any(term in tag or tag in term for tag in tags):
            score += 2
    return score


def tokenize(value: str) -> set[str]:
    return set(re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", value.lower()))


def main() -> int:
    parser = argparse.ArgumentParser(description="Search a local icon-pack manifest.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("query")
    parser.add_argument("--topn", type=int, default=12)
    parser.add_argument("--domain")
    parser.add_argument("--style")
    parser.add_argument("--tier", choices=["temporary", "reusable", "core"])
    parser.add_argument("--original-color", action="store_true", help="Prefer the fixed-color original instead of a themeable SVG variant.")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    results = search_icons(
        manifest,
        args.query,
        topn=max(1, args.topn),
        domain=args.domain,
        style=args.style,
        tier=args.tier,
        prefer_themeable=not args.original_color,
    )
    print(json.dumps(
        {
            "query": args.query,
            "count": len(results),
            "results": results,
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
