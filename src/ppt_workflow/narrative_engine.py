from __future__ import annotations

import hashlib
from typing import Any


def build_narrative_system(
    request: dict[str, Any],
    source_brief: dict[str, Any],
    design_system: dict[str, Any],
) -> dict[str, Any]:
    topic = str(request.get("topic", ""))
    deck_type = str(request.get("deck_type", "report"))
    explicit = request.get("narrative_angle")
    seed = hashlib.sha1(f"{topic}|{deck_type}|{explicit or ''}".encode("utf-8")).hexdigest()[:10]

    if explicit:
        angle = str(explicit)
        name = "user_directed_narrative"
    elif deck_type == "city_intro" or "上海" in topic:
        angle = "沿黄浦江读懂上海：用水岸、两岸、街区和夜景组织城市印象。"
        name = "river_axis_city_story"
    elif source_brief.get("paragraph_count", 0) > 0:
        angle = "从用户材料中提炼一个中心判断，再按不同页面功能展开。"
        name = "source_driven_argument"
    else:
        angle = f"围绕“{topic}”建立一个独立叙事角度，而不是做栏目罗列。"
        name = "fresh_argument"

    return {
        "name": name,
        "seed": seed,
        "angle": angle,
        "content_depth": "varied_text_frames",
        "source_display": "none",
        "rules": CONTENT_RULES,
        "frame_policy": {
            "no_single_template": True,
            "use_varied_slide_text_roles": True,
            "avoid_evidence_label": True,
            "avoid_source_footnotes_unless_requested": True,
        },
    }


CONTENT_RULES = [
    "Do not force every slide into claim plus evidence.",
    "Give each slide a distinct text role: hook, route, contrast, map, role card, structure, number impression, or closing idea.",
    "Use concrete places, actions, scenes, and numbers where useful, but do not show sources unless requested.",
    "Avoid generic phrases such as rich culture, long history, convenient transport, broad prospects, or good experience.",
    "Speaker notes should explain how to present the slide, not repeat the visible text.",
]


def build_narrative_slide_content(
    index: int,
    layout_name: str,
    topic: str,
    request: dict[str, Any],
    narrative_system: dict[str, Any],
) -> dict[str, Any] | None:
    deck_type = request.get("deck_type")
    if deck_type == "city_intro" or "上海" in topic:
        return build_shanghai_city_content(layout_name)
    return None


def build_shanghai_city_content(layout_name: str) -> dict[str, Any]:
    content_map: dict[str, dict[str, Any]] = {
        "cover_hero": {
            "title_override": "上海：一条江上的城市剧场",
            "text_frame": "hook",
            "claim": "看上海，不必先背景点清单；先站到黄浦江边，就能同时看到开埠记忆、摩天金融、商业街景和日常生活。",
            "bullets": ["外滩留下城市旧立面", "陆家嘴把金融写成天际线", "豫园、街区与滨江接住日常"],
            "detail_label": "读法",
            "detail": "这套 PPT 从“一条江”切入，把上海讲成一组可被阅读的城市场景。",
            "speaker_note": "开场要抛出观看方法，而不是直接说上海很国际化。",
        },
        "roadmap_timeline": {
            "title_override": "不是景点清单，而是城市读法",
            "text_frame": "route",
            "claim": "这份介绍按“一条江、两岸对照、三种身份、四类体验”展开，让城市结构比景点数量更先被看见。",
            "bullets": ["一条江：黄浦江主轴", "两岸：浦西与浦东", "三种身份：港口、金融、文化旅游", "四类体验：建筑、街区、夜景、展演"],
            "detail_label": "路线",
            "detail": "先给观众一条理解路线，后面的地标和数字才不会散。",
            "speaker_note": "目录页不要像目录，要像一张阅读地图。",
        },
        "split_problem_solution": {
            "title_override": "上海的张力：旧建筑与新天际线同框",
            "text_frame": "contrast",
            "claim": "上海的辨识度来自高强度并置：百年外滩不是怀旧背景，陆家嘴也不只是摩天楼，它们共同制造城市第一印象。",
            "bullets": ["外滩：万国建筑群形成历史立面", "陆家嘴：金融区把城市能级可视化", "老城厢与豫园：保留江南生活底色"],
            "detail_label": "张力",
            "detail": "上海好看的地方不是新旧分开，而是新旧隔江相望、同框出现。",
            "speaker_note": "这一页讲城市性格：不是传统或现代二选一，而是同框共存。",
        },
        "persona_cards": {
            "title_override": "不同人看到不同上海",
            "text_frame": "perspective_cards",
            "claim": "上海不是一种单一体验：初访者看地标，学生看城市更新，文化爱好者看街区肌理，商务人群看开放效率。",
            "bullets": ["初访者：外滩、东方明珠、南京路形成快速记忆", "学生：从浦东开发看城市更新与产业跃迁", "文化爱好者：武康路、豫园、展馆构成深度路线"],
            "detail_label": "视角",
            "detail": "同一座城市，因为观看目的不同，会呈现出完全不同的重点。",
            "speaker_note": "这一页把受众带入，让内容不再像百科。",
        },
        "module_orbit": {
            "title_override": "六个地点，拼出上海的空间叙事",
            "text_frame": "role_grid",
            "claim": "地标不应只是罗列，它们分别承担不同叙事功能：记忆、高度、商业、生活、传统和公共空间。",
            "bullets": ["外滩：开埠记忆", "陆家嘴：金融高度", "豫园：江南底色", "南京路：消费街景", "武康路：海派生活", "滨江：公共空间"],
            "detail_label": "角色",
            "detail": "把地标写成角色，观众会记住关系，而不是只记住名单。",
            "speaker_note": "每个地标只讲一个角色，这样比景点清单更有结构。",
        },
        "architecture_layers": {
            "title_override": "上海不是圆心扩散，而是多轴并行",
            "text_frame": "structure",
            "claim": "上海可以看成三层叠加：历史核心留下城市记忆，金融商务区形成全球接口，轨交与新城把日常生活铺开。",
            "bullets": ["历史核心：外滩、老城厢、传统街区", "全球接口：陆家嘴、会展、港口与商务网络", "日常网络：轨交、新城、滨江公共空间"],
            "detail_label": "结构",
            "detail": "这一页把上海从“好看的地方”推进到“城市怎样运转”。",
            "speaker_note": "用结构感替代景点堆叠，让介绍更像分析。",
        },
        "metric_wall": {
            "title_override": "把上海拆成四段漫游体验",
            "text_frame": "experience_route",
            "claim": "介绍型 PPT 不一定要靠数据证明；对上海这样的城市，用一天的游览节奏更容易让观众形成画面感。",
            "bullets": ["晨间外滩", "午后豫园", "傍晚武康路", "夜游滨江"],
            "detail_label": "印象",
            "detail": "从江岸、园林、街区到夜景，路线本身就是上海的视觉叙事。",
            "speaker_note": "这里示范不用数据页，也能把内容讲得具体、有层次。",
        },
        "closing_next": {
            "title_override": "结论：上海适合被反复阅读",
            "text_frame": "closing_reflection",
            "claim": "上海不是一次打卡就能讲完的城市；它更像一本可以从江岸、街区、展馆和夜景反复翻读的城市文本。",
            "bullets": ["第一次看地标，建立城市轮廓", "第二次进街区，理解海派生活", "第三次看展演和滨江，感受当代更新"],
            "detail_label": "余味",
            "detail": "好的城市介绍不只告诉观众去哪，更让观众知道为什么值得再来。",
            "speaker_note": "结尾回到叙事角度，留下“可反复阅读”的城市印象。",
        },
    }
    return content_map.get(layout_name)
