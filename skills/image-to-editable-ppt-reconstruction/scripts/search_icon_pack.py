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
) -> list[dict[str, Any]]:
    terms = tokenize(query)
    results = []
    for icon in manifest.get("icons", []):
        if domain and str(icon.get("domain", "")).lower() != domain.lower():
            continue
        if style and str(icon.get("style", "")).lower() != style.lower():
            continue
        score = score_icon(icon, terms)
        if score <= 0:
            continue
        results.append({**icon, "score": score})
    results.sort(key=lambda item: (-item["score"], item.get("id", "")))
    return results[:topn]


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
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    results = search_icons(
        manifest,
        args.query,
        topn=max(1, args.topn),
        domain=args.domain,
        style=args.style,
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
