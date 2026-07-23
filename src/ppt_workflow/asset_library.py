from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
from pathlib import Path
from typing import Any


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def build_asset_library(template_manifest: Path, output_dir: Path, min_size: int = 1, link: bool = True) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    image_dir = output_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(template_manifest.read_text(encoding="utf-8"))
    assets: dict[str, dict[str, Any]] = {}
    source_count = 0
    skipped = []

    for template in manifest.get("learned", []):
        profile_path = Path(template.get("profile", ""))
        if not profile_path.exists():
            continue
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        category = infer_category(template.get("path", ""))
        for media in profile.get("media_files", []):
            source_path = Path(media.get("path", ""))
            source_count += 1
            if not is_usable_image(source_path, min_size):
                skipped.append({"path": str(source_path), "reason": "not usable image or below min size"})
                continue
            digest = file_sha1(source_path)
            ext = source_path.suffix.lower() or ".png"
            target_dir = image_dir / digest[:2]
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / f"{digest}{ext}"
            if not target.exists():
                materialize(source_path, target, link=link)
            width, height = image_size(source_path)
            entry = assets.setdefault(
                digest,
                {
                    "id": digest,
                    "library_path": str(target),
                    "extension": ext,
                    "size": source_path.stat().st_size,
                    "width": width,
                    "height": height,
                    "aspect_ratio": round(width / height, 4) if width and height else None,
                    "categories": [],
                    "sources": [],
                    "tags": [],
                    "usage_hint": usage_hint(width, height, source_path.stat().st_size),
                },
            )
            if category and category not in entry["categories"]:
                entry["categories"].append(category)
            entry["sources"].append(
                {
                    "template_name": template.get("name"),
                    "template_path": template.get("path"),
                    "profile": str(profile_path),
                    "media_path": str(source_path),
                }
            )
            entry["tags"] = sorted(set(entry.get("tags", []) + tags_for(category, source_path.name, width, height)))

    asset_list = sorted(assets.values(), key=lambda item: (-item["size"], item["id"]))
    index = {
        "source_manifest": str(template_manifest),
        "output_dir": str(output_dir),
        "source_media_count": source_count,
        "unique_asset_count": len(asset_list),
        "skipped_count": len(skipped),
        "assets": asset_list,
        "token_policy": {
            "store_manifest_once": True,
            "retrieve_topn_only": True,
            "reason": "Use asset IDs and paths in deck plans instead of embedding large asset metadata.",
        },
    }
    (output_dir / "asset_manifest.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "asset_skipped.json").write_text(json.dumps(skipped[:2000], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_category_index(output_dir, asset_list)
    return index


def search_assets(asset_manifest: Path, query: str, topn: int = 12) -> dict[str, Any]:
    manifest = json.loads(asset_manifest.read_text(encoding="utf-8"))
    terms = expand_terms(query)
    scored = []
    for asset in manifest.get("assets", []):
        haystack = " ".join(
            [
                " ".join(asset.get("categories", [])),
                " ".join(asset.get("tags", [])),
                asset.get("usage_hint", ""),
                " ".join(src.get("template_name", "") for src in asset.get("sources", [])[:3]),
            ]
        ).lower()
        score = sum(3 for term in terms if term in haystack)
        score += semantic_score(query, asset)
        if "国风" in query or "中国风" in query or "传统" in query:
            score += sum(2 for cat in asset.get("categories", []) if any(word in cat for word in ["国潮", "非遗", "日系", "红色"]))
        if "封面" in query:
            score += 2 if asset.get("usage_hint") == "hero_or_cover" else 0
        if "图标" in query:
            score += 2 if asset.get("usage_hint") == "icon_or_small_illustration" else 0
        if score:
            scored.append((score, asset))
    results = [asset for _, asset in sorted(scored, key=lambda pair: (-pair[0], -pair[1].get("size", 0)))[:topn]]
    return {"query": query, "topn": topn, "results": results}


def expand_terms(query: str) -> list[str]:
    base = [term.lower() for term in query.replace("/", " ").replace("\\", " ").split() if term.strip()]
    synonyms = {
        "技术": ["高级极简", "高级简约", "黑白灰", "芯片", "科技", "blue", "business"],
        "架构": ["高级极简", "高级简约", "芯片", "流程", "系统"],
        "商务": ["高级色", "欧美简约", "高级简约", "business"],
        "医学": ["医学", "蓝白医学"],
        "教学": ["治愈", "莫兰迪", "日系", "简约"],
        "国风": ["国潮", "非遗", "红色", "日系"],
        "中国风": ["国潮", "非遗", "红色", "日系"],
        "封面": ["hero_or_cover"],
        "图标": ["icon_or_small_illustration"],
        "插图": ["card_illustration", "supporting_visual", "hero_or_cover"],
    }
    expanded = list(base)
    for term in base:
        expanded.extend(synonyms.get(term, []))
    return [item.lower() for item in dict.fromkeys(expanded)]


def semantic_score(query: str, asset: dict[str, Any]) -> int:
    categories = " ".join(asset.get("categories", []))
    score = 0
    if any(word in query for word in ["技术", "架构", "系统", "芯片", "工程"]):
        if any(word in categories for word in ["高级极简", "高级简约", "黑白灰", "芯片", "蓝白医学"]):
            score += 6
    if any(word in query for word in ["商务", "汇报", "报告"]):
        if any(word in categories for word in ["高级色", "欧美简约", "高级简约", "纯粹简致"]):
            score += 5
    if any(word in query for word in ["教学", "课程", "教育"]):
        if any(word in categories for word in ["治愈", "日系", "莫兰迪", "纯粹简致"]):
            score += 5
    return score


def is_usable_image(path: Path, min_size: int) -> bool:
    return path.exists() and path.suffix.lower() in IMAGE_EXTENSIONS and path.stat().st_size >= min_size


def file_sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def materialize(source: Path, target: Path, link: bool) -> None:
    if link:
        try:
            os.link(source, target)
            return
        except OSError:
            pass
    shutil.copy2(source, target)


def infer_category(template_path: str) -> str:
    parts = Path(template_path).parts
    try:
        index = parts.index("999+PPT模板")
        return parts[index + 1] if index + 1 < len(parts) else "(root)"
    except ValueError:
        return "(unknown)"


def image_size(path: Path) -> tuple[int | None, int | None]:
    try:
        with path.open("rb") as file:
            header = file.read(32)
            if header.startswith(b"\x89PNG\r\n\x1a\n"):
                width, height = struct.unpack(">II", header[16:24])
                return int(width), int(height)
            if header[:2] == b"\xff\xd8":
                return jpeg_size(path)
    except Exception:
        return None, None
    return None, None


def jpeg_size(path: Path) -> tuple[int | None, int | None]:
    with path.open("rb") as file:
        file.read(2)
        while True:
            marker_start = file.read(1)
            if marker_start != b"\xff":
                return None, None
            marker = file.read(1)
            while marker == b"\xff":
                marker = file.read(1)
            size_bytes = file.read(2)
            if len(size_bytes) != 2:
                return None, None
            size = struct.unpack(">H", size_bytes)[0]
            if marker in [b"\xc0", b"\xc1", b"\xc2", b"\xc3"]:
                data = file.read(5)
                height, width = struct.unpack(">HH", data[1:5])
                return int(width), int(height)
            file.seek(size - 2, os.SEEK_CUR)


def usage_hint(width: int | None, height: int | None, size: int) -> str:
    if not width or not height:
        return "unknown"
    area = width * height
    ratio = width / height if height else 1
    if area >= 500_000 or ratio > 2.0:
        return "hero_or_cover"
    if area <= 40_000:
        return "icon_or_small_illustration"
    if 0.65 <= ratio <= 1.55:
        return "card_illustration"
    return "supporting_visual"


def tags_for(category: str, name: str, width: int | None, height: int | None) -> list[str]:
    tags = []
    text = f"{category} {name}"
    for key in ["国潮", "非遗", "红色", "高级", "极简", "画册", "INS", "日系", "莫兰迪", "北欧", "黑白灰", "大理石", "医学", "芯片"]:
        if key in text:
            tags.append(key)
    hint = usage_hint(width, height, 0)
    tags.append(hint)
    return tags


def write_category_index(output_dir: Path, assets: list[dict[str, Any]]) -> None:
    categories: dict[str, list[str]] = {}
    for asset in assets:
        for category in asset.get("categories", []):
            categories.setdefault(category, []).append(asset["id"])
    (output_dir / "category_index.json").write_text(json.dumps(categories, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
