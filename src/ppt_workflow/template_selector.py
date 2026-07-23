from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def select_template_profile(request: dict[str, Any]) -> dict[str, Any]:
    summary_path = request.get("template_library_summary")
    if not summary_path:
        return fallback_selection(request, "未提供模板库摘要")

    path = Path(summary_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        return fallback_selection(request, f"模板库摘要不存在: {path}")

    summary = json.loads(path.read_text(encoding="utf-8"))
    categories = [
        {"name": name, "count": count}
        for name, count in summary.get("category_distribution", [])
    ]
    selected = rank_categories(categories, request)
    representatives = pick_representatives(summary, selected, limit=int(request.get("template_representative_limit", 4)))

    return {
        "mode": "template_database",
        "summary_path": str(path),
        "learned_count": summary.get("learned_count", 0),
        "coverage_ratio": summary.get("coverage_ratio", 0),
        "selected_families": selected[:5],
        "representative_templates": representatives,
        "dominant_colors": summary.get("dominant_colors", [])[:8],
        "dominant_fonts": summary.get("dominant_fonts", [])[:6],
        "token_policy": {
            "compact": True,
            "representative_limit": int(request.get("template_representative_limit", 4)),
            "reason": "Keep deck plans small; use template profiles as retrieval pointers, not copied context.",
        },
        "usage_policy": [
            "只迁移模板族的版式语法，不直接整页套用",
            "封面、章节、图文分栏、流程、架构、数据卡片均重建为可编辑元素",
            "图片和纹理可作为素材，正文、标题、线条、图表必须可编辑",
        ],
    }


def rank_categories(categories: list[dict[str, Any]], request: dict[str, Any]) -> list[dict[str, Any]]:
    text = " ".join(
        str(request.get(key, ""))
        for key in ["topic", "project_name", "audience", "deck_type", "style_profile", "tone"]
    )
    scores = []
    for category in categories:
        name = category["name"]
        score = min(category["count"], 80) / 20
        if str(request.get("style_profile", "")) in {"chinese_navy_gold", "chinese_minimal", "business_chinese", "chinese_red_gold_template_db"}:
            if any(word in name for word in ["国潮", "红色", "非遗"]):
                score += 10 if str(request.get("style_profile", "")) == "chinese_red_gold_template_db" else 8
            if any(word in name for word in ["高级色", "高级简约"]):
                score += 3
        if any(word in text for word in ["八字", "中国风", "国风", "传统", "文化", "非遗"]):
            if any(word in name for word in ["国潮", "红色", "非遗", "日系", "和风"]):
                score += 8
        if any(word in text for word in ["答辩", "期末", "考试", "汇报", "报告"]):
            if any(word in name for word in ["高级色", "高级极简", "高级简约", "纯粹简致", "欧美简约"]):
                score += 6
        if any(word in text for word in ["小程序", "系统", "技术", "架构", "工程"]):
            if any(word in name for word in ["高级极简", "高级简约", "黑白灰", "蓝白医学", "芯片工科"]):
                score += 5
        if any(word in text for word in ["产品", "展示", "作品", "界面"]):
            if any(word in name for word in ["画册", "INS", "北欧", "详情展示"]):
                score += 4
        scores.append({**category, "score": round(score, 2), "reason": explain_reason(name, text)})
    return sorted(scores, key=lambda item: (-item["score"], -item["count"], item["name"]))


def explain_reason(name: str, text: str) -> str:
    if "国潮" in name and any(word in text for word in ["八字", "传统", "文化", "国风"]):
        return "主题含传统文化/国风，优先调用国潮模板族"
    if "高级色" in name and any(word in text for word in ["答辩", "汇报", "考试"]):
        return "答辩汇报场景，需要克制且稳定的配色系统"
    if "高级极简" in name and any(word in text for word in ["系统", "技术", "架构", "小程序"]):
        return "技术与架构页面需要清晰信息层级"
    if "画册" in name:
        return "可借鉴图文分栏、封面大图和作品展示节奏"
    return "作为备选模板族参与风格评分"


def pick_representatives(summary: dict[str, Any], selected: list[dict[str, Any]], limit: int = 4) -> list[dict[str, Any]]:
    selected_names = {item["name"] for item in selected[:5]}
    result = []
    for item in summary.get("representative_templates_by_media", []):
        if item.get("category") in selected_names:
            result.append(
                {
                    "name": item.get("name"),
                    "category": item.get("category"),
                    "slides": item.get("slides"),
                    "media": item.get("media"),
                    "path": item.get("path"),
                    "profile": item.get("profile"),
                }
            )
        if len(result) >= limit:
            break
    return result


def fallback_selection(request: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "mode": "fallback",
        "reason": reason,
        "selected_families": [
            {"name": "国潮风", "score": 10, "reason": "传统文化主题默认模板族"},
            {"name": "高级极简", "score": 8, "reason": "答辩和技术说明默认模板族"},
        ],
        "representative_templates": [],
        "usage_policy": [
            "未连接模板数据库时，使用内置国风答辩布局",
        ],
    }
