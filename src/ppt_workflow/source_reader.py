from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


WORD_TEXT = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"


def load_source_brief(request: dict[str, Any]) -> dict[str, Any]:
    paragraphs: list[str] = []
    media_count = 0
    source_paths: list[Path] = []
    for value in request.get("sources", []):
        path = Path(value)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists() or path.suffix.lower() != ".docx":
            continue
        source_paths.append(path)

    cached = read_cache(source_paths, request)
    if cached:
        return cached

    for path in source_paths:
        extracted = extract_docx(path)
        paragraphs.extend(extracted["paragraphs"])
        media_count += extracted["media_count"]

    brief = {
        "paragraph_count": len(paragraphs),
        "media_count": media_count,
        "source_files": [str(path) for path in source_paths],
        "section_titles": extract_section_titles(paragraphs),
        "generic_points": generic_points(paragraphs, 24),
        "background": pick(paragraphs, ["项目背景", "传统的命理服务", "微信小程序作为"], 3),
        "project_intro": pick(paragraphs, ["本项目是一款", "核心模块", "技术实现"], 3),
        "meaning": pick(paragraphs, ["项目意义", "文化传承", "实用价值", "技术实践"], 4),
        "users": pick(paragraphs, ["传统文化爱好者", "实用主义用户", "好奇型用户", "用户行为特征"], 4),
        "functional_needs": pick(paragraphs, ["用户信息输入功能", "八字排盘功能", "五行分析功能", "旺衰判断功能", "格局判定功能", "喜用神推荐功能"], 6),
        "nonfunctional_needs": pick(paragraphs, ["性能需求", "易用性需求", "兼容性需求", "稳定性需求", "安全性需求"], 5),
        "architecture": pick(paragraphs, ["整体系统架构", "表现层", "业务逻辑层", "数据层", "wx.request"], 5),
        "modules": pick(paragraphs, ["信息输入模块", "八字排盘模块", "五行分析模块", "旺衰判断模块", "格局判定模块", "喜用神推荐模块"], 6),
        "pages": pick(paragraphs, ["首页", "信息输入页", "测算结果页", "历史记录页"], 4),
        "ui": pick(paragraphs, ["配色方案", "字体设计", "图标设计", "间距与留白", "交互设计"], 5),
        "tech": pick(paragraphs, ["微信小程序原生框架", "微信开发者工具", "WXML", "Node.js", "Express", "MySQL", "Redis", "Git", "Postman"], 5),
        "algorithm": pick(paragraphs, ["年柱计算", "月柱计算", "日柱计算", "时柱计算", "五行分析", "喜用神推荐"], 6),
        "issues": pick(paragraphs, ["农历日期转换问题", "真太阳时计算问题", "小程序图表渲染问题", "页面加载性能优化"], 4),
        "results": pick(paragraphs, ["核心功能已经全部实现", "八字排盘功能", "五行分析功能", "旺衰判断功能", "格局判定功能", "喜用神推荐功能"], 6),
        "shortcomings": pick(paragraphs, ["功能深度有待加强", "算法准确性需持续验证", "用户引导可以更完善", "性能优化空间", "数据分析功能缺失"], 5),
        "learning": pick(paragraphs, ["技术能力提升", "产品设计能力", "协作与沟通", "传统文化认知"], 4),
        "token_policy": {
            "compact": True,
            "max_generic_points": 24,
            "max_points_per_bucket": 6,
            "reason": "Use extracted short points instead of injecting full source text into the deck plan.",
        },
    }
    write_cache(source_paths, request, brief)
    return brief


def extract_docx(path: Path) -> dict[str, Any]:
    paragraphs: list[str] = []
    with zipfile.ZipFile(path) as package:
        root = ET.fromstring(package.read("word/document.xml"))
        for para in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
            text = "".join(node.text or "" for node in para.iter(WORD_TEXT)).strip()
            if text:
                paragraphs.append(text)
        media_count = len([name for name in package.namelist() if name.startswith("word/media/")])
    return {"paragraphs": paragraphs, "media_count": media_count}


def extract_section_titles(paragraphs: list[str], limit: int = 24) -> list[str]:
    titles = []
    for item in paragraphs:
        clean = item.strip()
        if re.match(r"^[一二三四五六七八九十]+、", clean) or re.match(r"^\d+(\.\d+)+\s*", clean):
            titles.append(shorten(clean, 28))
        if len(titles) >= limit:
            break
    return dedupe(titles)


def generic_points(paragraphs: list[str], limit: int = 24) -> list[str]:
    points = []
    for paragraph in paragraphs:
        if is_low_value(paragraph):
            continue
        points.extend(split_to_points(paragraph))
        if len(points) >= limit:
            break
    return dedupe(points)[:limit]


def is_low_value(text: str) -> bool:
    clean = text.strip()
    if len(clean) < 10:
        return True
    if clean in {"目录", "目  录"}:
        return True
    if re.match(r"^[一二三四五六七八九十]+、", clean) or re.match(r"^\d+(\.\d+)*\s*", clean):
        return len(clean) < 18
    if clean.startswith(("//", "/*", ".", "--")):
        return True
    return False


def cache_path(source_paths: list[Path], request: dict[str, Any]) -> Path | None:
    if not source_paths:
        return None
    output_dir = Path(request.get("output_dir", "outputs"))
    digest = hashlib.sha1()
    for path in source_paths:
        stat = path.stat()
        digest.update(str(path).encode("utf-8"))
        digest.update(str(stat.st_mtime_ns).encode("ascii"))
        digest.update(str(stat.st_size).encode("ascii"))
    return output_dir / "cache" / f"source_brief-{digest.hexdigest()[:16]}.json"


def read_cache(source_paths: list[Path], request: dict[str, Any]) -> dict[str, Any] | None:
    path = cache_path(source_paths, request)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_cache(source_paths: list[Path], request: dict[str, Any], brief: dict[str, Any]) -> None:
    path = cache_path(source_paths, request)
    if not path:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pick(paragraphs: list[str], keywords: list[str], limit: int) -> list[str]:
    matches: list[str] = []
    for paragraph in paragraphs:
        if any(keyword in paragraph for keyword in keywords):
            matches.extend(split_to_points(paragraph))
        if len(matches) >= limit:
            break
    return dedupe(matches)[:limit]


def split_to_points(text: str) -> list[str]:
    text = re.sub(r"^\(?（?\d+[）)]", "", text).strip()
    text = re.sub(r"^\d+(\.\d+)*\s*", "", text).strip()
    parts = re.split(r"[。；;]", text)
    result = []
    for part in parts:
        part = part.strip(" ：:，,")
        if not part or len(part) < 6:
            continue
        result.append(shorten(part))
    return result or [shorten(text)]


def shorten(value: str, max_len: int = 30) -> str:
    value = value.strip()
    return value if len(value) <= max_len else value[: max_len - 1] + "…"


def dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result
