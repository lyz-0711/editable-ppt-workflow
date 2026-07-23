from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


TEXT_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"


def analyze_reference_pptx(pptx_path: Path, output_dir: Path, export_previews: bool = True) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(pptx_path) as package:
        slides = sorted(
            [name for name in package.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml")],
            key=lambda value: int(re.search(r"slide(\d+)", value).group(1)),
        )
        slide_texts = extract_slide_texts(package, slides)
        color_counts = collect_attribute_counts(package, slides, "srgbClr", "val")
        font_counts = collect_attribute_counts(package, slides, "latin", "typeface")
        media_files = extract_media(package, assets_dir)

    profile = {
        "reference_pptx": str(pptx_path),
        "slide_count": len(slides),
        "slide_texts": slide_texts,
        "top_colors": color_counts.most_common(16),
        "top_fonts": font_counts.most_common(12),
        "media_files": media_files,
        "visual_lessons": infer_visual_lessons(color_counts, font_counts, media_files),
        "workflow_actions": [
            "先渲染参考 PPT 接触表，再决定是否继承其母版节奏。",
            "把参考中的大图、纹样、色带和内容区拆成风格语法，而不是逐页硬抄。",
            "生成前运行 visual-audit，防止符号贴纸、装饰越界和图文逻辑断裂。",
            "若参考包含真实插画或产品截图，优先建立 asset_manifest，再进入 PPTX 渲染。",
        ],
    }

    write_json(output_dir / "reference_profile.json", profile)
    (output_dir / "reference_text.txt").write_text(format_slide_texts(slide_texts), encoding="utf-8")

    if export_previews:
        try_export_previews(pptx_path, output_dir / "previews")

    return profile


def extract_slide_texts(package: zipfile.ZipFile, slides: list[str]) -> list[dict[str, Any]]:
    results = []
    for index, name in enumerate(slides, 1):
        root = ET.fromstring(package.read(name))
        texts = [node.text.strip() for node in root.iter(TEXT_NS) if node.text and node.text.strip()]
        results.append(
            {
                "slide_number": index,
                "text": texts,
                "compact": " | ".join(texts)[:600],
            }
        )
    return results


def collect_attribute_counts(package: zipfile.ZipFile, slides: list[str], tag_suffix: str, attr: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for name in slides:
        root = ET.fromstring(package.read(name))
        for node in root.iter():
            if node.tag.endswith(tag_suffix) and attr in node.attrib:
                counts[node.attrib[attr].upper()] += 1
    return counts


def extract_media(package: zipfile.ZipFile, assets_dir: Path) -> list[dict[str, Any]]:
    media = []
    for name in package.namelist():
        if not name.startswith("ppt/media/"):
            continue
        target = assets_dir / Path(name).name
        try:
            target.write_bytes(package.read(name))
        except zipfile.BadZipFile as error:
            media.append({"path": str(target), "size": 0, "error": f"BadZipFile: {error}"})
            continue
        media.append({"path": str(target), "size": target.stat().st_size})
    return sorted(media, key=lambda item: item["size"], reverse=True)


def infer_visual_lessons(colors: Counter[str], fonts: Counter[str], media_files: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "style_archetype": "深蓝鎏金国风母版" if colors["FBCF6E"] >= 10 else "参考型国风母版",
        "color_strategy": [
            "深色背景负责统一气质和留白",
            "鎏金/米金内容区承载正文",
            "红色印章只做少量身份标记",
        ],
        "layout_strategy": [
            "封面/结尾使用大幅主题插画建立记忆点",
            "信息页使用固定标题栏 + 大内容面板",
            "功能页优先使用 2x3、2x2、三段流程，而不是散点装饰",
            "架构页和流程页使用大节点、连线和方向箭头表达关系",
        ],
        "asset_strategy": [
            "优先复用用户/参考资料中的主题插画和纹样",
            "图标必须服务模块含义，不作为空白填充",
            "没有真实截图时用可编辑线框明确标记为占位",
        ],
        "font_strategy": [font for font, _ in fonts.most_common(4)],
        "media_count": len(media_files),
    }


def format_slide_texts(slide_texts: list[dict[str, Any]]) -> str:
    return "\n".join(f"{item['slide_number']:02d}: {item['compact']}" for item in slide_texts) + "\n"


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def try_export_previews(pptx_path: Path, preview_dir: Path) -> None:
    preview_dir.mkdir(parents=True, exist_ok=True)
    script = (
        "$ErrorActionPreference='Stop'; "
        f"$src={quote_ps(str(pptx_path))}; $out={quote_ps(str(preview_dir))}; "
        "New-Item -ItemType Directory -Force -Path $out | Out-Null; "
        "$app=New-Object -ComObject PowerPoint.Application; "
        "$pres=$app.Presentations.Open($src, $true, $false, $false); "
        "$pres.Export($out,'PNG',1280,720); "
        "$pres.Close(); $app.Quit(); "
        "Write-Output $out"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, text=True, encoding="utf-8")
    except Exception as error:
        (preview_dir / "preview_export_error.txt").write_text(str(error), encoding="utf-8")


def quote_ps(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        print("Usage: reference_analyzer.py reference.pptx output_dir", file=sys.stderr)
        return 2
    analyze_reference_pptx(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
