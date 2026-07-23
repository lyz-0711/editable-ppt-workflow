from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from .reference_analyzer import analyze_reference_pptx


PPT_EXTENSIONS = {".pptx", ".ppt"}


def learn_template_library(root: Path, output_dir: Path, max_templates: int = 24) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    candidates = find_ppt_like_files(root)
    learned = []
    skipped = []

    for candidate in candidates:
        status = inspect_pptx(candidate)
        item = {
            "path": str(candidate),
            "name": candidate.name,
            "size": candidate.stat().st_size,
            **status,
        }
        if not status["readable"]:
            skipped.append(item)
            continue
        if len(learned) >= max_templates:
            item["reason"] = "超过本次学习上限"
            skipped.append(item)
            continue
        target = output_dir / safe_name(candidate.stem)
        try:
            profile = analyze_reference_pptx(candidate, target, export_previews=False)
        except Exception as error:
            item["reason"] = f"{type(error).__name__}: {str(error)[:180]}"
            skipped.append(item)
            continue
        learned.append(
            {
                **item,
                "profile": str(target / "reference_profile.json"),
                "style_archetype": profile["visual_lessons"]["style_archetype"],
                "media_count": profile["visual_lessons"]["media_count"],
            }
        )

    manifest = {
        "source_dir": str(root),
        "candidate_count": len(candidates),
        "learned_count": len(learned),
        "skipped_count": len(skipped),
        "learned": learned,
        "skipped": skipped,
        "workflow_note": "下载中的 .baiduyun.p.downloading 文件通常不是稳定模板源；等待下载完成后重新运行 learn-template-library。",
    }
    (output_dir / "template_library_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def find_ppt_like_files(root: Path) -> list[Path]:
    files = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        lower = path.name.lower()
        if any(ext in lower for ext in PPT_EXTENSIONS):
            files.append(path)
    return sorted(files, key=lambda item: item.stat().st_size, reverse=True)


def inspect_pptx(path: Path) -> dict[str, Any]:
    if "downloading" in path.name.lower():
        return {"readable": False, "slide_count": 0, "reason": "文件仍在下载中，名称包含 downloading"}
    try:
        with zipfile.ZipFile(path) as package:
            names = package.namelist()
            slides = [name for name in names if name.startswith("ppt/slides/slide") and name.endswith(".xml")]
            readable = "[Content_Types].xml" in names and bool(slides)
            return {
                "readable": readable,
                "slide_count": len(slides),
                "reason": "" if readable else "不是完整 PPTX 包或缺少 slide XML",
            }
    except Exception as error:
        return {"readable": False, "slide_count": 0, "reason": f"{type(error).__name__}: {str(error)[:120]}"}


def safe_name(value: str) -> str:
    keep = []
    for char in value:
        if char.isalnum() or char in "-_":
            keep.append(char)
        else:
            keep.append("-")
    result = "".join(keep).strip("-")
    return result[:80] or "template"
