from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
GENERATABLE_ICON_LAYOUTS = {
    "roadmap_timeline",
    "split_problem_solution",
    "issue_resolution",
    "persona_cards",
    "tech_stack_cards",
    "module_orbit",
    "architecture_layers",
    "phone_flow",
}
NO_FAKE_SCREENSHOT_LAYOUTS = {"phone_flow", "ui_system"}
CANONICAL_CONCEPTS = {
    "artificial-intelligence": ["人工智能", "ai", "模型", "算法", "智能引擎", "machine learning"],
    "matching": ["匹配", "适配", "双向选择", "推荐", "撮合", "match", "recommendation"],
    "student": ["学生", "候选人", "求职者", "人才", "student", "candidate", "talent"],
    "job": ["岗位", "职位", "实习", "招聘", "job", "internship", "position"],
    "skills": ["技能", "能力", "标签", "画像", "skill", "profile", "competency"],
    "enterprise": ["企业", "公司", "雇主", "客户", "enterprise", "company", "employer"],
    "workflow": ["流程", "步骤", "链路", "审批", "workflow", "process", "pipeline"],
    "security": ["安全", "隐私", "权限", "合规", "security", "privacy", "shield"],
    "data": ["数据", "数据库", "指标", "分析", "data", "database", "analytics"],
    "cloud": ["云", "云端", "云平台", "cloud"],
    "network": ["网络", "连接", "无线", "network", "wifi", "connectivity"],
    "education": ["教育", "培训", "课程", "教学", "education", "training", "learning"],
    "research": ["研究", "调研", "实验", "科研", "research", "survey", "experiment"],
    "healthcare": ["医疗", "医院", "健康", "临床", "healthcare", "medical", "hospital"],
    "robotics": ["机器人", "机械臂", "自动化", "robot", "robotics", "automation"],
    "hardware": ["硬件", "芯片", "传感器", "控制器", "hardware", "chip", "sensor", "controller"],
    "growth": ["增长", "提升", "转化", "趋势", "growth", "increase", "trend"],
    "communication": ["沟通", "消息", "通知", "服务", "communication", "message", "service"],
}
STOP_PHRASES = {
    "页面", "内容", "视觉", "说明", "展示", "核心", "关键", "系统", "方案", "项目", "通过", "实现",
    "slide", "visual", "system", "solution", "project", "overview", "content",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(value: str) -> str:
    value = value.lower().replace("\\", "-").replace("/", "-")
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff-]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-") or "asset"


def stable_id(*parts: str) -> str:
    value = "|".join(parts)
    return f"asset-{slugify(parts[0])[:32]}-{hashlib.sha256(value.encode('utf-8')).hexdigest()[:10]}"


def tokenize(value: str) -> set[str]:
    raw = set(re.findall(r"[\u4e00-\u9fff]{2,}|[a-z0-9]+", value.lower()))
    expanded = set(raw)
    for canonical, aliases in CANONICAL_CONCEPTS.items():
        if canonical in raw or any(alias.lower() in value.lower() for alias in aliases):
            expanded.add(canonical)
            expanded.update(alias.lower() for alias in aliases)
    return {item for item in expanded if item and item not in STOP_PHRASES}


def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_icon_manifest() -> Path | None:
    candidate = repository_root() / "assets" / "icon-library" / "manifest.json"
    return candidate if candidate.exists() else None


def resolve_icon_manifest(request: dict[str, Any]) -> Path | None:
    configured = request.get("icon_library_manifest")
    if configured:
        path = Path(configured).expanduser().resolve()
        return path if path.exists() else None
    return default_icon_manifest()


def load_icon_manifest(path: Path | None) -> dict[str, Any]:
    if not path:
        return {"icons": []}
    return json.loads(path.read_text(encoding="utf-8"))


def search_icon_manifest(manifest: dict[str, Any], query: str, topn: int = 3) -> list[dict[str, Any]]:
    terms = tokenize(query)
    results = []
    for icon in manifest.get("icons", []):
        if icon.get("status", "active") != "active":
            continue
        icon_text = " ".join(
            [
                str(icon.get("id", "")),
                str(icon.get("name", "")),
                str(icon.get("category", "")),
                " ".join(str(tag) for tag in icon.get("tags", [])),
            ]
        ).lower()
        icon_terms = tokenize(icon_text)
        score = 0
        for term in terms:
            if term in icon_terms:
                score += 8
            elif term in icon_text:
                score += 4
            elif any(term in candidate or candidate in term for candidate in icon_terms):
                score += 2
        score += {"temporary": 0, "reusable": 2, "core": 4}.get(icon.get("tier", "temporary"), 0)
        score += min(int(icon.get("use_count", 0)), 5)
        if score <= 0:
            continue
        preferred = icon.get("themeable_svg") or icon.get("path")
        results.append(
            {
                "id": icon["id"],
                "score": score,
                "preferred_path": preferred,
                "preferred_format": "svg" if icon.get("themeable_svg") else icon.get("format"),
                "recolorable": bool(icon.get("themeable_svg")),
                "category": icon.get("category"),
                "tags": icon.get("tags", []),
            }
        )
    return sorted(results, key=lambda item: (-item["score"], item["id"]))[:topn]


def extract_concepts(slide: dict[str, Any], topic: str, limit: int = 3) -> list[str]:
    text = " ".join(
        [
            topic,
            str(slide.get("title", "")),
            str(slide.get("claim", "")),
            " ".join(str(item) for item in slide.get("bullets", [])),
            str(slide.get("visual_object", "")),
        ]
    )
    lowered = text.lower()
    concepts = []
    for canonical, aliases in CANONICAL_CONCEPTS.items():
        if canonical in lowered or any(alias.lower() in lowered for alias in aliases):
            concepts.append(canonical)
    if not concepts:
        for phrase in re.split(r"[，。；、:：|/\n]", str(slide.get("claim") or slide.get("title") or topic)):
            phrase = phrase.strip()
            if 2 <= len(phrase) <= 24 and phrase.lower() not in STOP_PHRASES:
                concepts.append(phrase)
    if slide.get("layout") == "cover_hero":
        concepts.insert(0, topic)
    deduplicated = []
    for concept in concepts:
        if concept not in deduplicated:
            deduplicated.append(concept)
    return deduplicated[: max(1, limit)]


def asset_type_for_layout(layout: str) -> tuple[str, str, bool]:
    if layout in NO_FAKE_SCREENSHOT_LAYOUTS:
        return "native_wireframe", "structure", False
    if layout == "cover_hero":
        return "illustration", "context", True
    if layout in GENERATABLE_ICON_LAYOUTS:
        return "icon", "structure", True
    if layout in {"metric_wall", "architecture_layers"}:
        return "icon", "context", True
    return "illustration", "context", True


def theme_colors(plan: dict[str, Any], request: dict[str, Any]) -> list[str]:
    configured = request.get("asset_theme_colors")
    if isinstance(configured, list) and configured:
        return [str(color).upper() for color in configured[:4]]
    style = plan.get("style_system", {})
    candidates = []
    for key in ("accent", "accent2", "gold", "primary", "secondary"):
        value = style.get(key)
        if isinstance(value, str) and re.fullmatch(r"#?[0-9A-Fa-f]{6}", value):
            candidates.append(value if value.startswith("#") else f"#{value}")
    return candidates[:3] or ["#087F78", "#6D5DFB", "#FF6A00"]


def generation_prompt(
    *,
    concept: str,
    asset_type: str,
    slide: dict[str, Any],
    topic: str,
    colors: list[str],
    style: str,
) -> str:
    palette = ", ".join(colors)
    if asset_type == "icon":
        return (
            f"Create one standalone PowerPoint icon representing '{concept}' for a presentation about '{topic}'. "
            f"Visual style: {style}. Palette: {palette}. Transparent background, one centered object, 18 percent safe padding, "
            "clean silhouette, consistent stroke weight, high contrast, no scene, no border, no text, no letters, no numbers, "
            "no logo and no watermark. The icon must remain recognizable when converted to a single-color SVG."
        )
    return (
        f"Create a polished editorial PowerPoint illustration for the slide claim '{slide.get('claim', '')}' in a deck about '{topic}'. "
        f"Visual concept: {concept}. Visual style: {style}. Palette: {palette}. Keep a clear subject and intentional whitespace, "
        "avoid UI screenshots, charts, data values and readable text. No letters, no watermark and no presentation frame."
    )


def route_deck_assets(plan: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
    manifest_path = resolve_icon_manifest(request)
    manifest = load_icon_manifest(manifest_path)
    topic = str(plan.get("deck", {}).get("topic") or request.get("topic", ""))
    colors = theme_colors(plan, request)
    style = str(request.get("asset_style") or request.get("design_direction") or "clean modern editorial")
    max_items = max(0, min(int(request.get("asset_generation_max_items", 12)), 48))
    routes = []
    generation_requests: dict[str, dict[str, Any]] = {}

    for slide in plan.get("slides", []):
        asset_type, role, generatable = asset_type_for_layout(str(slide.get("layout", "")))
        concepts = extract_concepts(slide, topic, limit=3 if asset_type == "icon" else 1)
        slide_routes = []
        for concept in concepts:
            query = f"{topic} {slide.get('title', '')} {concept}"
            matches = search_icon_manifest(manifest, query, topn=3) if asset_type == "icon" else []
            best = matches[0] if matches and matches[0]["score"] >= 8 else None
            if best:
                action = "reuse"
                request_id = None
            elif not generatable:
                action = "native_wireframe"
                request_id = None
            elif len(generation_requests) >= max_items:
                action = "placeholder"
                request_id = None
            else:
                action = "generate"
                request_id = stable_id(concept, asset_type, style, " ".join(colors))
                generation_requests.setdefault(
                    request_id,
                    {
                        "id": request_id,
                        "concept": concept,
                        "asset_type": asset_type,
                        "role": role,
                        "category": f"generated-{slugify(topic)[:40]}",
                        "slide_numbers": [],
                        "prompt": generation_prompt(
                            concept=concept,
                            asset_type=asset_type,
                            slide=slide,
                            topic=topic,
                            colors=colors,
                            style=style,
                        ),
                        "size": "1024x1024",
                        "background": "transparent" if asset_type == "icon" else "auto",
                        "status": "planned",
                    },
                )
                if slide["slide_number"] not in generation_requests[request_id]["slide_numbers"]:
                    generation_requests[request_id]["slide_numbers"].append(slide["slide_number"])
            route = {
                "concept": concept,
                "asset_type": asset_type,
                "role": role,
                "action": action,
                "query": query,
                "match": best,
                "generation_request_id": request_id,
            }
            slide_routes.append(route)
        routes.append({"slide_number": slide["slide_number"], "layout": slide.get("layout"), "assets": slide_routes})

    return {
        "schema_version": 1,
        "created_at": utc_now(),
        "topic": topic,
        "icon_manifest": str(manifest_path) if manifest_path else None,
        "policy": {
            "local_first": True,
            "generated_assets_are_replaceable": True,
            "fake_screenshots_forbidden": True,
            "max_generation_items": max_items,
            "theme_colors": colors,
            "style": style,
        },
        "slides": routes,
        "generation_requests": list(generation_requests.values()),
    }


def bind_reused_assets(plan: dict[str, Any], asset_plan: dict[str, Any]) -> None:
    manifest_path = asset_plan.get("icon_manifest")
    library_root = Path(manifest_path).parent if manifest_path else None
    slide_by_number = {slide["slide_number"]: slide for slide in plan.get("slides", [])}
    for slide_route in asset_plan.get("slides", []):
        slide = slide_by_number.get(slide_route["slide_number"])
        if not slide:
            continue
        choices = slide.setdefault("asset_choices", [])
        for route in slide_route.get("assets", []):
            match = route.get("match")
            if route.get("action") != "reuse" or not match or not library_root:
                continue
            path = (library_root / match["preferred_path"]).resolve()
            choice = {
                "id": match["id"],
                "path": str(path),
                "library_path": str(path),
                "source": "local_icon_library",
                "query": route["query"],
                "usage_hint": route["role"],
                "recolorable": match["recolorable"],
            }
            if not any(item.get("id") == choice["id"] for item in choices):
                choices.insert(0, choice)


class ImageProvider(Protocol):
    name: str

    def generate(self, request: dict[str, Any], output: Path, variant: int) -> None: ...


@dataclass
class OpenAIImageProvider:
    api_key: str
    model: str = "gpt-image-2"
    base_url: str = "https://api.openai.com/v1"
    quality: str = "medium"
    timeout: int = 240
    name: str = "openai"

    def generate(self, request: dict[str, Any], output: Path, variant: int) -> None:
        prompt = f"{request['prompt']} Produce visual variant {variant + 1}; keep the same design system but vary the metaphor or silhouette."
        payload = {
            "model": self.model,
            "prompt": prompt,
            "size": request.get("size", "1024x1024"),
            "quality": self.quality,
            "background": request.get("background", "auto"),
            "output_format": "png",
        }
        api_request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/images/generations",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(api_request, timeout=self.timeout) as response:
                    result = json.loads(response.read().decode("utf-8"))
                encoded = result.get("data", [{}])[0].get("b64_json")
                if not encoded:
                    raise RuntimeError("image response did not contain b64_json")
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(base64.b64decode(encoded))
                return
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(f"OpenAI image generation failed ({error.code}): {detail[:800]}")
                if error.code not in {429, 500, 502, 503, 504}:
                    break
            except Exception as error:
                last_error = error
            if attempt < 2:
                time.sleep(2 ** attempt)
        raise RuntimeError(str(last_error or "image generation failed"))


@dataclass
class MockImageProvider:
    name: str = "mock"

    def generate(self, request: dict[str, Any], output: Path, variant: int) -> None:
        from PIL import Image, ImageDraw

        size = 1024
        digest = hashlib.sha256(f"{request['id']}:{variant}".encode("utf-8")).digest()
        color = (32 + digest[0] % 170, 32 + digest[1] % 170, 32 + digest[2] % 170, 255)
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        offset = 190 + variant * 12
        draw.rounded_rectangle((offset, offset, size - offset, size - offset), radius=120, fill=color)
        draw.ellipse((350, 350, 674, 674), fill=(255, 255, 255, 255))
        draw.rectangle((460, 250, 564, 774), fill=color)
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output)


def provider_from_name(name: str, request: dict[str, Any]) -> ImageProvider | None:
    if name == "none":
        return None
    if name == "mock":
        return MockImageProvider()
    if name != "openai":
        raise ValueError(f"unsupported asset generation provider: {name}")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required for the OpenAI image provider")
    return OpenAIImageProvider(
        api_key=api_key,
        model=str(request.get("asset_generation_model") or os.environ.get("PPT_ASSET_IMAGE_MODEL") or "gpt-image-2"),
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        quality=str(request.get("asset_generation_quality", "medium")),
    )


def perceptual_hash(path: Path) -> int:
    from PIL import Image

    with Image.open(path) as image:
        gray = image.convert("L").resize((8, 8))
        pixels = list(gray.get_flattened_data() if hasattr(gray, "get_flattened_data") else gray.getdata())
    average = sum(pixels) / len(pixels)
    value = 0
    for pixel in pixels:
        value = (value << 1) | int(pixel >= average)
    return value


def inspect_candidate(path: Path, asset_type: str) -> dict[str, Any]:
    from PIL import Image

    issues = []
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        width, height = rgba.size
        alpha = rgba.getchannel("A")
        bbox = alpha.point(lambda value: 255 if value >= 24 else 0).getbbox()
        has_alpha = "A" in image.getbands() or "transparency" in image.info
        alpha_values = alpha.get_flattened_data() if hasattr(alpha, "get_flattened_data") else alpha.getdata()
        transparent_pixels = sum(1 for value in alpha_values if value < 250)
        transparent_ratio = transparent_pixels / max(1, width * height)
    if width < 512 or height < 512:
        issues.append("resolution_below_512")
    margin_ratio = 0.0
    foreground_ratio = 0.0
    if bbox:
        left, top, right, bottom = bbox
        margin_ratio = min(left / width, top / height, (width - right) / width, (height - bottom) / height)
        foreground_ratio = ((right - left) * (bottom - top)) / (width * height)
    else:
        issues.append("empty_foreground")
    if asset_type == "icon":
        if not has_alpha or transparent_ratio < 0.12:
            issues.append("icon_requires_transparent_background")
        if margin_ratio < 0.025:
            issues.append("foreground_touches_safe_margin")
        if foreground_ratio > 0.82:
            issues.append("icon_foreground_too_large")
    score = 100 - 24 * len(issues) + min(12, round(margin_ratio * 100))
    return {
        "path": str(path.resolve()),
        "passes": not issues,
        "score": score,
        "issues": issues,
        "width": width,
        "height": height,
        "has_alpha": has_alpha,
        "transparent_ratio": round(transparent_ratio, 4),
        "safe_margin_ratio": round(margin_ratio, 4),
        "foreground_bbox_ratio": round(foreground_ratio, 4),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "perceptual_hash": f"{perceptual_hash(path):016x}",
        "text_watermark_check": "prompt_guard_and_draft_pr_review",
    }


def generate_and_review(
    asset_plan: dict[str, Any],
    provider: ImageProvider,
    output_dir: Path,
    variants: int,
) -> dict[str, Any]:
    variants = max(1, min(variants, 3))
    candidates_dir = output_dir / "candidates"
    approved_dir = output_dir / "approved"
    results = []
    seen_hashes: set[str] = set()
    seen_phashes: set[str] = set()

    for request in asset_plan.get("generation_requests", []):
        candidates = []
        for variant in range(variants):
            output = candidates_dir / request["id"] / f"variant-{variant + 1}.png"
            provider.generate(request, output, variant)
            qa = inspect_candidate(output, request["asset_type"])
            if qa["sha256"] in seen_hashes or qa["perceptual_hash"] in seen_phashes:
                qa["passes"] = False
                qa["issues"].append("duplicate_candidate")
                qa["score"] -= 30
            seen_hashes.add(qa["sha256"])
            seen_phashes.add(qa["perceptual_hash"])
            candidates.append(qa)
        passing = [candidate for candidate in candidates if candidate["passes"]]
        selected = max(passing, key=lambda item: item["score"], default=None)
        approved_path = None
        if selected:
            approved_path = approved_dir / request["asset_type"] / f"{request['id']}.png"
            approved_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(selected["path"], approved_path)
        results.append(
            {
                "request_id": request["id"],
                "asset_type": request["asset_type"],
                "concept": request["concept"],
                "candidates": candidates,
                "selected": str(approved_path.resolve()) if approved_path else None,
                "status": "approved" if approved_path else "review_required",
            }
        )
    return {
        "schema_version": 1,
        "provider": provider.name,
        "variants_per_request": variants,
        "results": results,
        "approved_count": sum(item["status"] == "approved" for item in results),
        "review_required_count": sum(item["status"] != "approved" for item in results),
    }


def load_icon_manager():
    script = repository_root() / "skills" / "image-to-editable-ppt-reconstruction" / "scripts" / "manage_icon_library.py"
    if not script.exists():
        raise FileNotFoundError(f"icon library manager not found: {script}")
    spec = importlib.util.spec_from_file_location("ppt_workflow_icon_manager", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load icon library manager: {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def promote_generated_icons(
    report: dict[str, Any],
    asset_plan: dict[str, Any],
    request: dict[str, Any],
    batch_id: str,
) -> dict[str, Any]:
    manifest_path = resolve_icon_manifest(request)
    if not manifest_path:
        raise FileNotFoundError("icon_library_manifest is required to promote generated icons")
    icon_results = [item for item in report.get("results", []) if item["asset_type"] == "icon" and item.get("selected")]
    if not icon_results:
        return {"imported_count": 0, "bindings": {}}
    selected_dir = Path(icon_results[0]["selected"]).parents[1] / "library-import"
    selected_dir.mkdir(parents=True, exist_ok=True)
    for item in icon_results:
        shutil.copy2(item["selected"], selected_dir / f"{item['request_id']}.png")
    manager = load_icon_manager()
    category = f"generated-{slugify(asset_plan['topic'])[:40]}"
    ingest = manager.ingest_icons(
        selected_dir,
        manifest_path.parent,
        category=category,
        source_label=batch_id,
        license_name="openai-generated-or-project-generated",
        style=str(request.get("asset_style") or "deck-matched"),
        tier="temporary",
        tags=["generated", "smart-asset", slugify(asset_plan["topic"])],
    )
    manager.make_themeable_variants(manifest_path.parent, default_color=asset_plan["policy"]["theme_colors"][0])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bindings = {}
    for icon in manifest.get("icons", []):
        if batch_id not in icon.get("source_refs", []):
            continue
        for name in icon.get("original_names", []):
            request_id = Path(name).stem
            bindings[request_id] = {
                "id": icon["id"],
                "path": str((manifest_path.parent / (icon.get("themeable_svg") or icon["path"])).resolve()),
                "source": "generated_icon_library",
                "recolorable": bool(icon.get("themeable_svg")),
            }
    return {"imported_count": ingest["imported_count"], "bindings": bindings}


def bind_generated_assets(
    plan: dict[str, Any],
    asset_plan: dict[str, Any],
    report: dict[str, Any],
    icon_bindings: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    selected = {item["request_id"]: item for item in report.get("results", []) if item.get("selected")}
    request_by_id = {item["id"]: item for item in asset_plan.get("generation_requests", [])}
    slide_by_number = {slide["slide_number"]: slide for slide in plan.get("slides", [])}
    bindings = []
    for request_id, result in selected.items():
        generation_request = request_by_id[request_id]
        if result["asset_type"] == "icon" and request_id in icon_bindings:
            binding = icon_bindings[request_id]
        elif result["asset_type"] == "icon":
            binding = {
                "id": request_id,
                "path": result["selected"],
                "source": "generated_icon_candidate",
                "recolorable": False,
            }
        else:
            binding = {
                "id": request_id,
                "path": result["selected"],
                "source": "generated_illustration",
                "recolorable": False,
            }
        for slide_number in generation_request.get("slide_numbers", []):
            slide = slide_by_number.get(slide_number)
            if not slide:
                continue
            choice = {
                **binding,
                "library_path": binding["path"],
                "usage_hint": generation_request["role"],
                "query": generation_request["concept"],
            }
            choices = slide.setdefault("asset_choices", [])
            if not any(item.get("id") == choice["id"] for item in choices):
                choices.insert(0, choice)
            bindings.append({"slide_number": slide_number, "request_id": request_id, **binding})
    return {"bindings": bindings, "bound_count": len(bindings)}


def build_generation_contact_sheet(report: dict[str, Any], output: Path, columns: int = 4) -> Path:
    from PIL import Image, ImageDraw, ImageFont

    items = []
    for result in report.get("results", []):
        for candidate in result.get("candidates", []):
            items.append((result, candidate))
    columns = max(1, columns)
    cell_width, cell_height = 260, 240
    rows = max(1, (len(items) + columns - 1) // columns)
    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), "#F4F7FA")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, (result, candidate) in enumerate(items):
        x = (index % columns) * cell_width
        y = (index // columns) * cell_height
        with Image.open(candidate["path"]) as opened:
            image = opened.convert("RGBA")
            image.thumbnail((180, 168))
            px = x + (cell_width - image.width) // 2
            py = y + 10 + (168 - image.height) // 2
            sheet.paste(image, (px, py), image)
        draw.text((x + 10, y + 184), result["concept"][:30], fill="#172033", font=font)
        marker = "PASS" if candidate["passes"] else "REVIEW"
        draw.text((x + 10, y + 204), f"{marker} | score {candidate['score']} | margin {candidate['safe_margin_ratio']}", fill="#667085", font=font)
        draw.text((x + 10, y + 220), ",".join(candidate["issues"])[:38], fill="#A04444", font=font)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return output


def execute_asset_pipeline(
    plan: dict[str, Any],
    request: dict[str, Any],
    output_dir: Path,
    *,
    provider_name: str | None = None,
    promote_to_library: bool = True,
) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    asset_plan = route_deck_assets(plan, request)
    bind_reused_assets(plan, asset_plan)
    batch_id = str(request.get("asset_batch_id") or f"smart-assets-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}")
    provider_name = provider_name or str(request.get("asset_generation_provider", "none"))
    provider = provider_from_name(provider_name, request)
    report = {
        "schema_version": 1,
        "provider": provider_name,
        "variants_per_request": 0,
        "results": [],
        "approved_count": 0,
        "review_required_count": 0,
    }
    promotion = {"imported_count": 0, "bindings": {}}
    binding_report = {"bindings": [], "bound_count": 0}
    if provider and asset_plan.get("generation_requests"):
        report = generate_and_review(
            asset_plan,
            provider,
            output_dir,
            variants=int(request.get("asset_generation_variants", 2)),
        )
        if promote_to_library:
            promotion = promote_generated_icons(report, asset_plan, request, batch_id)
        binding_report = bind_generated_assets(plan, asset_plan, report, promotion.get("bindings", {}))
        build_generation_contact_sheet(report, output_dir / "generation-contact-sheet.png")

    asset_plan["batch_id"] = batch_id
    asset_plan["provider"] = provider_name
    (output_dir / "asset-plan.json").write_text(json.dumps(asset_plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "generation-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "asset-bindings.json").write_text(json.dumps(binding_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plan["smart_asset_pipeline"] = {
        "asset_plan": str((output_dir / "asset-plan.json").resolve()),
        "generation_report": str((output_dir / "generation-report.json").resolve()),
        "asset_bindings": str((output_dir / "asset-bindings.json").resolve()),
        "provider": provider_name,
        "generated": report["approved_count"],
        "review_required": report["review_required_count"],
        "library_imported": promotion["imported_count"],
    }
    return {"plan": plan, "asset_plan": asset_plan, "generation_report": report, "promotion": promotion, "bindings": binding_report}
