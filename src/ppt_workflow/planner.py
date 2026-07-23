from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .asset_library import search_assets
from .fresh_design import build_fresh_design_system
from .narrative_engine import build_narrative_slide_content, build_narrative_system
from .source_reader import load_source_brief
from .template_selector import select_template_profile


CHINESE_CULTURE_WORDS = ["八字", "五行", "命理", "国风", "传统文化", "非遗", "书法", "陶瓷"]
CHINESE_CULTURE_VISUALS = {
    "bagua_mark",
    "five_element_marks",
    "four_pillars",
    "stamp",
    "cloud_corner",
    "cloud_divider",
    "seal_dot",
    "warning_seals",
    "thanks_stamp",
    "mountain_silhouette",
}


@dataclass(frozen=True)
class LayoutSpec:
    name: str
    best_for: str
    visual_object: str
    editable_units: list[str]
    max_bullets: int
    max_words_per_bullet: int
    required_visuals: list[str]


LAYOUTS: dict[str, LayoutSpec] = {
    "cover_hero": LayoutSpec(
        "cover_hero",
        "封面、项目定调",
        "主题主视觉 + 产品/手机界面占位",
        ["title", "subtitle", "tag", "hero_visual", "stamp", "background_shapes"],
        3,
        10,
        ["bagua_mark", "phone_result_wireframe", "mountain_silhouette", "stamp"],
    ),
    "roadmap_timeline": LayoutSpec(
        "roadmap_timeline",
        "目录、章节导航、汇报路径",
        "横向时间轴/阶梯图",
        ["title", "timeline_axis", "milestone", "icon", "page_number"],
        6,
        8,
        ["timeline_axis", "chapter_icons", "cloud_corner"],
    ),
    "split_problem_solution": LayoutSpec(
        "split_problem_solution",
        "背景、痛点、方案价值",
        "左右对比面板",
        ["title", "claim", "left_panel", "right_panel", "bullet", "divider"],
        3,
        12,
        ["split_panels", "pain_icon", "opportunity_icon", "cloud_divider"],
    ),
    "persona_cards": LayoutSpec(
        "persona_cards",
        "用户分析、人群分类",
        "三类用户卡片 + 线性图标",
        ["title", "card", "icon", "persona_name", "short_need"],
        3,
        12,
        ["persona_icons", "scroll_cards", "seal_dot"],
    ),
    "module_orbit": LayoutSpec(
        "module_orbit",
        "核心功能、模块闭环",
        "中心闭环图 + 环绕模块节点",
        ["title", "center_node", "module_node", "connector", "annotation"],
        6,
        8,
        ["module_orbit", "five_element_marks", "connector_ring"],
    ),
    "architecture_layers": LayoutSpec(
        "architecture_layers",
        "系统架构、技术分层",
        "三层架构图",
        ["title", "layer_block", "tech_label", "connector", "side_claim"],
        3,
        12,
        ["layer_diagram", "data_flow_lines", "architecture_badges"],
    ),
    "phone_flow": LayoutSpec(
        "phone_flow",
        "使用流程、交互路径",
        "手机线框 + 中央步骤流",
        ["title", "phone_wireframe", "step_card", "arrow", "highlight"],
        6,
        8,
        ["phone_home_wireframe", "phone_result_wireframe", "step_flow"],
    ),
    "ui_system": LayoutSpec(
        "ui_system",
        "视觉设计、UI规范",
        "手机界面线框 + 色板 + 设计要点",
        ["title", "phone_wireframe", "color_swatch", "design_rule", "callout"],
        4,
        12,
        ["phone_ui_wireframe", "color_swatches", "typography_callout", "cloud_corner"],
    ),
    "tech_stack_cards": LayoutSpec(
        "tech_stack_cards",
        "开发环境、技术栈、分工",
        "分组技术卡片",
        ["title", "tech_group", "tech_item", "icon", "caption"],
        4,
        8,
        ["tech_cards", "tool_icons", "divider_pattern"],
    ),
    "issue_resolution": LayoutSpec(
        "issue_resolution",
        "开发难点、问题解决",
        "问题-解决方案对照表",
        ["title", "issue_box", "solution_box", "connector", "keyword"],
        3,
        14,
        ["problem_solution_map", "arrow_connectors", "warning_seals"],
    ),
    "metric_wall": LayoutSpec(
        "metric_wall",
        "成果展示、关键数字",
        "大数字指标墙",
        ["title", "metric_number", "metric_label", "summary_claim", "stamp"],
        4,
        8,
        ["metric_wall", "result_phone_wireframe", "stamp"],
    ),
    "closing_next": LayoutSpec(
        "closing_next",
        "总结、展望、答谢",
        "总结要点 + 下一步路线",
        ["title", "summary_point", "next_step", "stamp", "footer"],
        3,
        14,
        ["next_step_path", "mountain_silhouette", "thanks_stamp"],
    ),
}


CHINESE_MINIMAL_STYLE = {
    "name": "chinese_minimal",
    "description": "国风简约：宣纸底、朱砂红、墨色、鎏金线、印章、山水轮廓",
    "colors": {
        "paper": "#F7F0E3",
        "ink": "#191714",
        "cinnabar": "#B23A2F",
        "gold": "#C6A04A",
        "jade": "#1F6E60",
        "line": "#D7C39C",
    },
    "typography": {
        "title": "SimSun / Songti style",
        "body": "Microsoft YaHei",
        "number": "Arial",
    },
    "motifs": ["印章", "山水轮廓", "云纹细线", "干支/五行符号", "手机线框"],
    "illustration_rules": [
        "封面必须出现八卦/四柱/手机界面中的至少两个视觉元素",
        "功能页必须出现五行或六模块闭环图",
        "流程页必须出现手机界面线框或真实截图",
        "系统设计页必须出现架构图，不允许纯文字解释",
        "成果页必须出现大数字和截图/线框佐证",
    ],
    "rules": [
        "不使用整页大段文字",
        "每页至少一个视觉对象",
        "朱砂红和鎏金只做强调，不大面积铺满",
        "留白优先，文字服务答辩口播",
    ],
}

CHINESE_NAVY_GOLD_STYLE = {
    "name": "chinese_navy_gold",
    "description": "深蓝鎏金国风：深色母版、金色书法标题、米金内容面板、少量朱印、主题插画优先",
    "colors": {
        "navy": "#101530",
        "gold": "#FBCF6E",
        "panel": "#E8BF64",
        "panel_light": "#FFF3D5",
        "ink": "#2B1608",
        "seal": "#B92424",
        "line": "#D6A979",
    },
    "typography": {
        "title": "方正新楷体 / SimSun",
        "body": "Microsoft YaHei",
        "number": "Arial",
    },
    "motifs": ["金色云纹", "朱红印章", "深蓝底纹", "主题插画", "米金内容区"],
    "illustration_rules": [
        "封面和收尾页优先使用大幅主题插画或参考素材中的主图",
        "信息页使用固定标题栏和大内容面板，避免元素漂浮",
        "功能页优先使用2x3或2x2网格，而不是散点环绕",
        "技术页只保留技术图标/分组，不混入无关传统符号",
        "国风纹样固定在页角、底部或标题区，不能穿插在正文之间",
    ],
    "rules": [
        "深蓝作为统一母版背景",
        "鎏金只用于标题、强调线和关键装饰",
        "正文优先放在米金内容面板内",
        "参考 PPT 只学习风格语法，不逐页复制低质量拥挤排版",
    ],
}

CHINESE_RED_GOLD_STYLE = {
    "name": "chinese_red_gold_template_db",
    "description": "红金国潮答辩风：参考国潮/非遗模板族，米色纸底、朱砂红标题区、鎏金线条、规整内容面板，技术页保持极简清晰",
    "colors": {
        "paper": "#F8EBD1",
        "panel": "#FFF7E5",
        "ink": "#2D160E",
        "seal": "#A31918",
        "gold": "#D4A64A",
        "jade": "#1F6E60",
        "line": "#D8B56A",
    },
    "typography": {
        "title": "SimSun / Chinese display",
        "body": "Microsoft YaHei",
        "number": "Arial",
    },
    "template_database_priority": ["113套国潮风PPT", "0红色-非遗陶瓷传承", "01 高级色", "50套高级极简风PPT"],
    "motifs": ["红金标题区", "非遗纹样边角", "鎏金细线", "印章", "可编辑图表组件"],
    "illustration_rules": [
        "封面使用国潮大图或主题插画建立视觉记忆",
        "内容页使用米色大面板承载正文，避免散落装饰",
        "流程、架构、功能页必须用可编辑图表重建",
        "传统纹样固定在页眉、页脚或边角，不进入正文区域",
    ],
    "rules": [
        "优先调用模板数据库中的国潮/非遗模板族",
        "正文和图表必须可编辑",
        "红色作为结构色，金色作为强调色",
        "技术页使用高级极简模板族的信息层级",
    ],
}

STYLE_PROFILES = {
    "chinese_minimal": CHINESE_MINIMAL_STYLE,
    "business_chinese": CHINESE_MINIMAL_STYLE,
    "chinese_navy_gold": CHINESE_NAVY_GOLD_STYLE,
    "chinese_red_gold_template_db": CHINESE_RED_GOLD_STYLE,
}


DEFENSE_FLOW = [
    ("cover_hero", "项目名称与答辩身份", "用项目名建立第一印象"),
    ("roadmap_timeline", "答辩结构", "让老师先看到汇报路径"),
    ("split_problem_solution", "项目背景", "说明为什么值得做"),
    ("persona_cards", "用户分析", "说明服务对象和需求差异"),
    ("module_orbit", "核心功能", "把功能讲成闭环而不是清单"),
    ("architecture_layers", "系统架构", "用分层图替代技术长文"),
    ("phone_flow", "用户流程", "展示从输入到结果的体验路径"),
    ("ui_system", "UI设计", "把国风落到配色、字体和界面结构"),
    ("tech_stack_cards", "技术栈", "分组说明前端、后端、工具"),
    ("issue_resolution", "开发难点", "用问题-解决方案体现技术思考"),
    ("metric_wall", "项目成果", "用数字和结论压缩成果展示"),
    ("closing_next", "总结展望", "收束学习收获与后续优化"),
]

REPORT_FLOW = [
    ("cover_hero", "报告主题", "建立主题与汇报对象"),
    ("roadmap_timeline", "报告结构", "说明阅读路径"),
    ("split_problem_solution", "背景与现状", "说明问题来源"),
    ("metric_wall", "关键结论", "先给核心数字和判断"),
    ("persona_cards", "对象与影响", "说明利益相关方"),
    ("architecture_layers", "分析框架", "展示分析层级"),
    ("phone_flow", "过程与方法", "展示执行路径"),
    ("issue_resolution", "问题与对策", "给出解决策略"),
    ("tech_stack_cards", "资源与工具", "说明支撑条件"),
    ("closing_next", "结论与行动", "收束建议和下一步"),
]

PRODUCT_DEMO_FLOW = [
    ("cover_hero", "产品名称", "建立产品识别"),
    ("split_problem_solution", "用户痛点", "说明为什么需要产品"),
    ("persona_cards", "目标用户", "定义使用人群"),
    ("phone_flow", "核心流程", "展示主路径"),
    ("module_orbit", "功能模块", "展示产品能力"),
    ("ui_system", "界面设计", "展示视觉与交互"),
    ("architecture_layers", "系统架构", "说明实现方式"),
    ("tech_stack_cards", "技术实现", "说明工程支撑"),
    ("metric_wall", "成果指标", "展示效果"),
    ("closing_next", "后续规划", "说明迭代方向"),
]

TEACHING_FLOW = [
    ("cover_hero", "课程主题", "建立学习主题"),
    ("roadmap_timeline", "学习路径", "说明课程结构"),
    ("split_problem_solution", "概念引入", "说明为什么学"),
    ("persona_cards", "核心概念", "拆解知识点"),
    ("phone_flow", "步骤演示", "展示操作顺序"),
    ("architecture_layers", "知识框架", "展示层级关系"),
    ("module_orbit", "关键机制", "展示关联"),
    ("issue_resolution", "易错点", "对照问题和解法"),
    ("metric_wall", "学习小结", "强化记忆点"),
    ("closing_next", "练习与拓展", "给出下一步"),
]

PITCH_FLOW = [
    ("cover_hero", "项目/方案名称", "建立第一印象"),
    ("split_problem_solution", "机会与痛点", "说明市场问题"),
    ("persona_cards", "目标客户", "明确服务对象"),
    ("module_orbit", "解决方案", "展示核心能力"),
    ("phone_flow", "使用流程", "说明落地路径"),
    ("architecture_layers", "商业/技术架构", "展示支撑系统"),
    ("metric_wall", "价值与指标", "展示收益"),
    ("issue_resolution", "风险与应对", "增强可信度"),
    ("closing_next", "计划与诉求", "明确下一步行动"),
]


CITY_FLOW = [
    ("cover_hero", "上海名片", "建立这座城市的第一印象"),
    ("roadmap_timeline", "城市观察角度", "先看规划结构与汇报路径"),
    ("split_problem_solution", "海派传统与现代都市", "展示上海的双重气质"),
    ("persona_cards", "上海视角", "从游客、商务和文化角度理解城市"),
    ("module_orbit", "城市名片", "将几个核心地标和体验点组成密集图"),
    ("architecture_layers", "城市结构", "用层级图说明历史、产业和交通格局"),
    ("metric_wall", "城市量感", "以少量可记忆的数字概括上海"),
    ("closing_next", "结论与观察", "收束在对上海的概括上"),
]

def build_deck_plan(request: dict[str, Any]) -> dict[str, Any]:
    slide_count = int(request.get("slide_count", 12))
    topic = request["topic"]
    audience = request["audience"]
    tone = request.get("tone", "正式、清晰、有答辩表现力")
    style_profile = request.get("style_profile", "chinese_minimal")
    deck_type = request.get("deck_type", "final_exam_defense")
    design_system = build_fresh_design_system(request)
    template_selection = select_template_profile(request)
    source_brief = load_source_brief(request)
    narrative_system = build_narrative_system(request, source_brief, design_system)
    topic_reference_scan = load_topic_reference_scan(request)

    flow = choose_flow(deck_type, slide_count)
    slides = []
    for index, (layout_name, title, purpose) in enumerate(flow[:slide_count]):
        layout = LAYOUTS[layout_name]
        content = build_narrative_slide_content(index, layout.name, topic, request, narrative_system)
        if content is None:
            content = build_slide_content(index, topic, title, layout, request, source_brief)
        asset_choices = choose_slide_assets(layout.name, topic, title, request)
        slides.append(
            {
                "slide_number": index + 1,
                "title": content.get("title_override", title),
                "layout": layout.name,
                "layout_role": layout.best_for,
                "purpose": purpose,
                "claim": content["claim"],
                "bullets": enforce_bullet_budget(
                    content["bullets"],
                    layout.max_bullets,
                    layout.max_words_per_bullet,
                ),
                "visual_object": layout.visual_object,
                "editable_units": layout.editable_units,
                "asset_request": build_asset_request(layout.name, topic, request),
                "asset_choices": asset_choices,
                "visual_brief": build_visual_brief(layout, topic, request),
                "text_frame": content.get("text_frame", text_frame_for_layout(layout.name)),
                "detail_label": content.get("detail_label", ""),
                "detail": content.get("detail", ""),
                "speaker_note": content["speaker_note"],
                "anti_template_checks": [
                    "bullets_not_paragraphs",
                    "has_visual_object",
                    "has_theme_illustration_or_diagram",
                    "layout_not_repeated",
                    "claim_visible",
                    "has_narrative_angle",
                    "text_frame_varies_by_slide",
                ],
            }
        )

    qa = audit_plan(slides)
    token_qa = audit_token_budget(slides, template_selection, source_brief)

    return {
        "deck": {
            "topic": topic,
            "audience": audience,
            "tone": tone,
            "deck_type": deck_type,
            "slide_count": len(slides),
            "reference_deck": request.get("reference_deck"),
            "reference_profile": request.get("reference_profile"),
            "asset_library_manifest": request.get("asset_library_manifest"),
            "web_asset_policy": request.get("web_asset_policy", "local_first_web_when_needed"),
            "source_brief": source_brief,
            "topic_reference_scan": topic_reference_scan,
        },
        "style_system": STYLE_PROFILES.get(style_profile, CHINESE_MINIMAL_STYLE),
        "design_system": design_system,
        "narrative_system": narrative_system,
        "template_selection": template_selection,
        "content_rules": {
            "single_slide_word_budget": "标题 + 1句主张 + 3-6个短句 + 1条页面专属细节",
            "no_raw_paragraphs": True,
            "prefer_visual_explanation": True,
            "content_depth": "每页必须有不同文本功能，避免同一套文字框架复制到所有页面",
            "source_display": "不主动显示来源或证据标签，除非用户明确要求",
            "screenshot_policy": "有真实截图时优先使用；没有截图时生成可编辑手机线框占位",
            "illustration_policy": "每页必须使用主题插画、逻辑图、图标组、线框或数据视觉之一",
            "reference_learning_policy": "如提供 reference_deck/reference_profile，先学习母版配色、内容区、图像节奏和图表语法，再生成新页面",
        },
        "layout_policy": {
            "min_distinct_layouts": min(8, len(slides)),
            "max_same_layout_ratio": 0.25,
            "no_three_consecutive_same_layout": True,
            "must_include": ["流程图", "架构图", "成果数字页", "问题解决对照页", "四柱/五行主题图形"],
        },
        "slides": slides,
        "qa": qa,
        "token_qa": token_qa,
        "next_steps": [
            "把 Word/PDF 源文档抽成短句素材池，而不是整段搬运",
            "根据每页 purpose 选择视觉对象：截图、线框、架构图、流程图、指标墙",
            "生成 PPTX 后渲染缩略图，检查是否出现连续同版式和纯文字页",
            "若提供真实小程序截图，替换 phone_wireframe/image_placeholder",
        ],
    }


def choose_flow(deck_type: str, slide_count: int) -> list[tuple[str, str, str]]:
    flow_map = {
        "final_exam_defense": DEFENSE_FLOW,
        "defense": DEFENSE_FLOW,
        "report": REPORT_FLOW,
        "business_review": REPORT_FLOW,
        "product_demo": PRODUCT_DEMO_FLOW,
        "teaching": TEACHING_FLOW,
        "lesson": TEACHING_FLOW,
        "pitch": PITCH_FLOW,
        "proposal": PITCH_FLOW,
        "city_intro": CITY_FLOW,
    }
    flow = flow_map.get(deck_type, REPORT_FLOW)
    if slide_count <= len(flow):
        return flow[:slide_count]
    extra = [
        ("split_problem_solution", "补充分析", "补充说明项目价值"),
        ("metric_wall", "附录数据", "展示更多成果证据"),
    ]
    while len(flow) < slide_count:
        flow = [*flow, *extra]
    return flow[:slide_count]


def load_topic_reference_scan(request: dict[str, Any]) -> dict[str, Any]:
    value = request.get("topic_reference_scan")
    if not value:
        return {
            "mode": "not_supplied",
            "policy": "Search same-topic PPT references before production when network access is available.",
        }
    path = Path(value)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        return {
            "mode": "missing",
            "path": str(path),
            "policy": "Reference scan path was supplied but not found.",
        }
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "mode": "invalid",
            "path": str(path),
            "error": str(exc),
        }


def build_source_driven_content(layout_name: str, project_name: str, source_brief: dict[str, Any]) -> dict[str, Any]:
    def source(key: str, fallback: list[str]) -> list[str]:
        values = source_brief.get(key) or []
        return values if values else fallback
    generic = source_brief.get("generic_points") or []
    sections = source_brief.get("section_titles") or []
    is_bazi_like = bool(source_brief.get("functional_needs") or source_brief.get("architecture") or source_brief.get("issues"))
    if not is_bazi_like:
        return build_generic_source_content(layout_name, project_name, generic, sections)

    content_map = {
        "cover_hero": {
            "claim": f"{project_name}：基于微信小程序的传统命理分析实践",
            "bullets": ["八字排盘", "五行分析", "喜用神推荐"],
            "speaker_note": "开场点明项目来自 Word 文档中的八字排盘助手，核心是传统文化与小程序开发结合。",
        },
        "roadmap_timeline": {
            "claim": "答辩按照项目概述、需求分析、系统设计、开发实现、结果展示和总结展开。",
            "bullets": ["项目概述", "需求分析", "系统设计", "开发实现", "结果展示", "总结展望"],
            "speaker_note": "目录与原文档目录保持一致，减少内容偏差。",
        },
        "split_problem_solution": {
            "claim": "传统命理服务存在门槛、时间与地域限制，小程序提供轻量化解决路径。",
            "bullets": ["传统服务依赖面对面咨询", "价格与等待成本较高", "小程序即用即走、便于传播"],
            "speaker_note": "引用文档 1.1 项目背景，说明选题动机。",
        },
        "persona_cards": {
            "claim": "目标用户包括传统文化爱好者、实用主义用户和好奇型用户。",
            "bullets": ["传统文化爱好者", "人生决策参考用户", "社交分享好奇用户"],
            "speaker_note": "引用文档 2.1 用户分析，强调不同用户动机。",
        },
        "module_orbit": {
            "claim": "核心功能从出生信息输入延伸到排盘、五行、旺衰、格局与喜用神推荐。",
            "bullets": ["出生信息输入", "四柱八字排盘", "五行力量分析", "日主旺衰判断", "命局格局判定", "喜用神推荐"],
            "speaker_note": "引用文档 2.2 功能需求，把功能从文字清单转为模块图。",
        },
        "architecture_layers": {
            "claim": "系统采用前后端分离架构，表现层、业务逻辑层和数据层职责清晰。",
            "bullets": ["表现层", "业务逻辑层", "数据层"],
            "speaker_note": "引用文档 3.1 整体架构设计，讲清三层职责和接口关系。",
        },
        "phone_flow": {
            "claim": "页面结构覆盖首页、信息输入页、测算结果页和历史记录页。",
            "bullets": ["首页入口", "信息输入页", "提交测算", "四柱结果", "分析卡片", "历史记录"],
            "speaker_note": "引用文档 3.3.1 页面结构设计，展示用户路径。",
        },
        "ui_system": {
            "claim": "UI 使用中国红、玄墨黑、素纸白与金色，兼顾传统气质和移动端可读性。",
            "bullets": ["中国红作为点缀色", "玄墨黑与素纸白承载内容", "金色用于强调", "8px 间距系统保证留白"],
            "speaker_note": "引用文档 3.3.2 UI设计，避免只说国风而没有设计依据。",
        },
        "tech_stack_cards": {
            "claim": "技术实现由微信小程序原生框架、Node.js/Express 后端和 MySQL/Redis 支撑。",
            "bullets": ["微信小程序原生框架", "WXML / WXSS / JavaScript", "Node.js + Express API", "MySQL / Redis", "Git / Postman"],
            "speaker_note": "引用文档 4.1 开发环境与工具，强调工程实现。",
        },
        "issue_resolution": {
            "claim": "开发难点集中在农历转换、真太阳时修正、图表渲染和页面性能优化。",
            "bullets": ["农历日期转换", "真太阳时修正", "小程序图表渲染", "结果页加载优化"],
            "speaker_note": "引用文档 4.5 开发问题与解决方法，用问题-方案体现技术思考。",
        },
        "metric_wall": {
            "claim": "项目已完成核心功能、关键页面、算法逻辑和用户体验闭环。",
            "bullets": ["6个核心功能", "4类关键页面", "3层系统架构", "3秒内响应目标"],
            "speaker_note": "引用文档 5.1 和 6.1，用数字概括项目成果。",
        },
        "closing_next": {
            "claim": "后续优化聚焦高级命理功能、算法验证、新手引导、性能和数据分析。",
            "bullets": ["扩展大运流年等高级功能", "持续验证算法准确性", "完善新手引导与术语解释", "优化缓存、渲染和数据分析"],
            "speaker_note": "引用文档 6.2 和 6.3，收束不足与收获。",
        },
    }
    return content_map.get(
        layout_name,
        {
            "claim": f"{project_name}内容来自源文档整理。",
            "bullets": ["提炼观点", "补充证据", "可视化表达"],
            "speaker_note": "根据源文档生成。",
        },
    )


def build_generic_source_content(layout_name: str, project_name: str, points: list[str], sections: list[str]) -> dict[str, Any]:
    def take(start: int, count: int, fallback: list[str]) -> list[str]:
        values = points[start : start + count]
        return values if values else fallback

    agenda = sections[:6] or ["背景", "问题", "方案", "过程", "结果", "下一步"]
    content_map = {
        "cover_hero": {
            "claim": f"{project_name}：核心内容汇报",
            "bullets": take(0, 3, ["主题概述", "核心观点", "关键结论"]),
            "speaker_note": "根据源文档自动提炼封面关键词。",
        },
        "roadmap_timeline": {
            "claim": "本次汇报按主题脉络展开，先给结构，再讲证据和结论。",
            "bullets": agenda,
            "speaker_note": "优先使用源文档章节标题。",
        },
        "split_problem_solution": {
            "claim": take(0, 1, ["背景信息显示当前主题存在明确问题与改进空间。"])[0],
            "bullets": take(1, 3, ["现状需要梳理", "问题需要拆解", "方案需要落地"]),
            "speaker_note": "用源文档前部观点生成背景页。",
        },
        "persona_cards": {
            "claim": "相关对象可以分组理解，便于说明不同需求和影响。",
            "bullets": take(4, 3, ["对象一", "对象二", "对象三"]),
            "speaker_note": "用卡片展示对象、要素或概念。",
        },
        "module_orbit": {
            "claim": "核心内容可以拆成若干模块，并形成相互支撑的结构。",
            "bullets": take(7, 6, ["模块一", "模块二", "模块三", "模块四", "模块五", "模块六"]),
            "speaker_note": "把源文档中的关键点转为模块图。",
        },
        "architecture_layers": {
            "claim": "整体框架可分层表达，帮助观众快速理解逻辑关系。",
            "bullets": take(13, 3, ["上层目标", "中层机制", "底层支撑"]),
            "speaker_note": "通用分层页，用于框架、方法或架构。",
        },
        "phone_flow": {
            "claim": "执行过程需要用步骤串联，避免只罗列材料。",
            "bullets": take(16, 6, ["进入", "准备", "执行", "验证", "反馈", "沉淀"]),
            "speaker_note": "通用流程页。",
        },
        "ui_system": {
            "claim": "呈现风格应服务内容主题，保证清晰、统一和可读。",
            "bullets": take(2, 4, ["统一配色", "清晰层级", "重点突出", "留白充分"]),
            "speaker_note": "用于视觉、规范、界面或表达原则。",
        },
        "tech_stack_cards": {
            "claim": "实现或执行需要清晰的工具、资源和分工支撑。",
            "bullets": take(10, 4, ["工具", "方法", "资源", "协作"]),
            "speaker_note": "非技术题材也可改为资源与方法页。",
        },
        "issue_resolution": {
            "claim": "关键问题需要对应解决方法，体现分析深度和可执行性。",
            "bullets": take(18, 3, ["识别问题", "制定方案", "验证效果"]),
            "speaker_note": "问题-方案对照页。",
        },
        "metric_wall": {
            "claim": "用少量指标或关键词压缩最终成果，增强记忆点。",
            "bullets": ["3个重点", "5类证据", "1套方案", "持续优化"],
            "speaker_note": "通用成果页。",
        },
        "closing_next": {
            "claim": "总结应回到核心结论，并给出下一步行动。",
            "bullets": take(20, 4, ["总结收获", "补齐不足", "继续优化", "落地执行"]),
            "speaker_note": "结尾页。",
        },
    }
    return content_map.get(
        layout_name,
        {
            "claim": f"{project_name}内容来自源文档整理。",
            "bullets": take(0, 3, ["提炼观点", "补充证据", "可视化表达"]),
            "speaker_note": "根据源文档生成。",
        },
    )


def build_slide_content(
    index: int,
    topic: str,
    title: str,
    layout: LayoutSpec,
    request: dict[str, Any],
    source_brief: dict[str, Any] | None = None,
) -> dict[str, Any]:
    project_name = request.get("project_name", topic)
    if "上海" in topic or request.get("deck_type") == "city_intro":
        return build_city_intro_content(layout.name, project_name)
    if source_brief and source_brief.get("paragraph_count", 0) > 0:
        return build_source_driven_content(layout.name, project_name, source_brief)
    if not is_chinese_culture_topic(topic):
        return build_generic_project_content(layout.name, project_name, request.get("deck_type", "report"))
    content_map = {
        "cover_hero": {
            "claim": f"{project_name}：传统文化数字化的小程序实践",
            "bullets": ["传统文化数字化", "微信原生开发", "命理分析可视化"],
            "speaker_note": "开场说明项目主题、答辩身份和项目关键词。",
        },
        "roadmap_timeline": {
            "claim": "用六个模块完成从背景到成果的答辩叙事。",
            "bullets": ["项目背景", "需求分析", "系统设计", "开发实现", "结果展示", "总结展望"],
            "speaker_note": "先建立答辩路线，降低听众理解成本。",
        },
        "split_problem_solution": {
            "claim": "把复杂的八字排盘流程，转化为手机端的一次轻量交互。",
            "bullets": ["传统服务门槛高", "小程序即用即走", "适合分享传播"],
            "speaker_note": "用痛点和机会解释选题价值。",
        },
        "persona_cards": {
            "claim": "用户可分为文化兴趣、实用参考和好奇体验三类。",
            "bullets": ["文化爱好者", "实用参考者", "好奇体验者"],
            "speaker_note": "说明用户差异，连接后续功能设计。",
        },
        "module_orbit": {
            "claim": "六个核心模块组成从输入到分析报告的完整闭环。",
            "bullets": ["信息输入", "八字排盘", "五行分析", "旺衰判断", "格局判定", "喜用神推荐"],
            "speaker_note": "强调模块之间的顺序和依赖关系。",
        },
        "architecture_layers": {
            "claim": "前端负责体验，后端封装算法，数据层支撑记录与基础数据。",
            "bullets": ["表现层", "业务逻辑层", "数据层"],
            "speaker_note": "用三层图讲清楚系统职责。",
        },
        "phone_flow": {
            "claim": "用户只需一次表单输入，即可完成排盘、分析和结果查看。",
            "bullets": ["进入首页", "填写信息", "提交测算", "生成四柱", "查看分析", "保存分享"],
            "speaker_note": "讲交互路径，不念需求文档。",
        },
        "ui_system": {
            "claim": "国风不是贴图，而是配色、字体、符号和留白的统一系统。",
            "bullets": ["宣纸底", "朱砂红", "玄墨黑", "鎏金线"],
            "speaker_note": "说明视觉选择如何服务传统文化主题。",
        },
        "tech_stack_cards": {
            "claim": "技术实现分为小程序前端、后端接口和协作测试工具。",
            "bullets": ["微信原生框架", "Node.js + Express", "MySQL / Redis", "Git / Postman"],
            "speaker_note": "突出技术完整度和协作流程。",
        },
        "issue_resolution": {
            "claim": "主要难点集中在历法计算、术语解释和移动端信息密度。",
            "bullets": ["算法封装到后端", "结果页通俗解释", "卡片和图表降密度"],
            "speaker_note": "用问题和解决方案体现思考深度。",
        },
        "metric_wall": {
            "claim": "项目完成了核心模块、页面流程和系统架构的闭环设计。",
            "bullets": ["6个核心模块", "4个主要页面", "3层系统架构", "3秒内目标响应"],
            "speaker_note": "用数字强化成果，不铺长文。",
        },
        "closing_next": {
            "claim": "项目完成了传统文化主题小程序的设计与实现实践。",
            "bullets": ["完成完整流程", "掌握小程序开发", "后续优化算法与隐私"],
            "speaker_note": "收束项目成果和学习收获。",
        },
    }
    return content_map.get(
        layout.name,
        {
            "claim": f"{title}支撑{topic}的答辩表达。",
            "bullets": ["提炼观点", "补充证据", "可视化表达"],
            "speaker_note": "保持短句和可视化。",
        },
    )


def build_generic_project_content(layout_name: str, project_name: str, deck_type: str) -> dict[str, Any]:
    is_product = deck_type in {"product_demo", "pitch", "proposal"}
    content_map = {
        "cover_hero": {
            "claim": f"{project_name}：从真实需求出发的可交付方案",
            "bullets": ["问题定义", "方案设计", "结果验证"],
            "speaker_note": "开场说明项目服务的对象、解决的问题和本次汇报范围。",
        },
        "roadmap_timeline": {
            "claim": "汇报从问题、方案、实现、验证到下一步逐层展开。",
            "bullets": ["背景与目标", "用户与场景", "核心方案", "实现路径", "成果验证", "后续计划"],
            "speaker_note": "先建立阅读路线，帮助听众理解后续内容之间的关系。",
        },
        "split_problem_solution": {
            "claim": f"{project_name}把分散的信息和复杂判断整理成清晰、可执行的流程。",
            "bullets": ["信息分散难比较", "判断过程不透明", "结果缺少行动指引", "统一输入标准", "解释关键依据", "输出下一步建议"],
            "speaker_note": "左侧讲清问题，右侧说明方案如何逐一回应。",
        },
        "persona_cards": {
            "claim": "方案需要同时照顾直接使用者、业务协作者和决策者的信息需求。",
            "bullets": ["直接使用者", "业务协作者", "评审与决策者"],
            "speaker_note": "说明不同角色关注的信息、效率和可信度并不相同。",
        },
        "module_orbit": {
            "claim": f"{project_name}由输入、处理、判断、解释、反馈和复核组成完整闭环。",
            "bullets": ["资料输入", "信息解析", "规则或模型判断", "结果解释", "筛选反馈", "人工复核"],
            "speaker_note": "强调模块之间的数据流和前后依赖，而不是只念功能清单。",
        },
        "architecture_layers": {
            "claim": "输入层负责接收资料，服务层完成核心处理，结果层负责解释与交付。",
            "bullets": ["输入与数据层", "核心服务与规则层", "结果展示与反馈层"],
            "speaker_note": "用分层图说明职责边界和数据如何流动。",
        },
        "phone_flow": {
            "claim": "用户从提交资料到获得可解释结果，应当经过一条短而清晰的主路径。",
            "bullets": ["进入任务", "提交资料", "检查完整性", "执行分析", "查看依据", "确认或反馈"],
            "speaker_note": "展示核心流程，并指出异常输入和人工复核的入口。",
        },
        "ui_system": {
            "claim": "界面应优先呈现任务状态、关键依据和下一步操作，而不是堆叠装饰。",
            "bullets": ["输入状态清晰", "关键依据可追溯", "结果层级明确", "反馈入口可见"],
            "speaker_note": "如果有真实截图应替换线框；没有截图时保留可编辑占位。",
        },
        "tech_stack_cards": {
            "claim": "工程实现可拆为数据处理、核心逻辑、接口服务和质量保障四部分。",
            "bullets": ["数据读取与清洗", "规则或模型服务", "接口与结果输出", "测试、日志与部署"],
            "speaker_note": "只写已确认的技术；未提供技术栈时不要虚构具体框架。",
        },
        "issue_resolution": {
            "claim": "可用性取决于数据质量、判断透明度和异常情况处理能力。",
            "bullets": ["输入不完整 → 先校验再处理", "结果难理解 → 展示关键依据", "边界情况复杂 → 保留人工复核"],
            "speaker_note": "用问题—处理机制的对应关系体现方案的可靠性。",
        },
        "metric_wall": {
            "claim": "成果页只展示已经验证的指标，并明确仍需补充的数据。",
            "bullets": ["功能覆盖：按验收结果填写", "结果质量：按测试集填写", "处理效率：按实测填写", "用户反馈：按调研填写"],
            "speaker_note": "当前请求没有提供数字时保留待验证说明，不编造准确率、用户量或性能数据。",
        },
        "closing_next": {
            "claim": f"{project_name}下一步应围绕真实数据验证、体验优化和稳定交付继续迭代。",
            "bullets": ["补齐验证数据", "优化关键流程", "沉淀可复用能力"],
            "speaker_note": "回收开场的问题，并给出清晰的下一步行动。",
        },
    }
    fallback = {
        "claim": f"{project_name}需要用清晰观点、可靠证据和可执行结论完成表达。",
        "bullets": ["说明当前状态", "展示关键依据", "给出下一步行动"],
        "speaker_note": "保持内容与主题相关；没有证据时明确标记待补充。",
    }
    content = content_map.get(layout_name, fallback)
    if not is_product and layout_name == "module_orbit":
        content = {
            "claim": f"{project_name}可以拆成背景、分析、发现、建议和行动五个相互衔接的部分。",
            "bullets": ["背景", "方法", "发现", "建议", "行动"],
            "speaker_note": "用结构图展示报告各部分之间的逻辑关系。",
        }
    return content


def text_frame_for_layout(layout_name: str) -> str:
    return {
        "cover_hero": "opening_hook",
        "roadmap_timeline": "reading_route",
        "split_problem_solution": "problem_solution_contrast",
        "persona_cards": "role_grid",
        "module_orbit": "capability_system",
        "architecture_layers": "layer_explanation",
        "phone_flow": "process_sequence",
        "ui_system": "interface_evidence",
        "tech_stack_cards": "implementation_groups",
        "issue_resolution": "issue_response_map",
        "metric_wall": "validated_metrics",
        "closing_next": "action_close",
    }.get(layout_name, "claim_support")


def build_city_intro_content(layout_name: str, project_name: str) -> dict[str, Any]:
    content_map = {
        "cover_hero": {
            "claim": f"{project_name}：海派文化与国际都市并行的城市样本",
            "bullets": ["黄浦江两岸", "历史与现代共存", "文化与产业并进"],
            "speaker_note": "封面直接点明上海的双重气质。",
        },
        "roadmap_timeline": {
            "claim": "这份介绍按城市面貌、历史脉络、文化体验、产业活力和交通骨架展开。",
            "bullets": ["城市概览", "历史沿革", "文化地标", "产业结构", "交通网络", "旅行体验"],
            "speaker_note": "先给出观察路线，便于后续讲解。",
        },
        "split_problem_solution": {
            "claim": "上海既保留海派历史肌理，也持续向国际化、现代化城市演进。",
            "bullets": ["外滩和老城厢", "陆家嘴与高密度天际线", "传统与现代并置"],
            "speaker_note": "用对照方式讲出上海的城市性格。",
        },
        "persona_cards": {
            "claim": "游客、商务人群和城市文化爱好者，看到的上海重点各不相同。",
            "bullets": ["看城市地标", "看商业活力", "看文化体验"],
            "speaker_note": "从不同人群视角理解上海。",
        },
        "module_orbit": {
            "claim": "外滩、陆家嘴、豫园、南京路、武康路、滨江，共同组成上海的高频记忆点。",
            "bullets": ["外滩", "陆家嘴", "豫园", "南京路", "武康路", "滨江"],
            "speaker_note": "把城市名片组织成一个闭环。",
        },
        "architecture_layers": {
            "claim": "上海的城市结构可以理解为历史核心、现代商务核心和多中心生活圈三层。",
            "bullets": ["历史城区", "核心商务区", "新城与生活圈"],
            "speaker_note": "用分层图帮助理解城市扩张逻辑。",
        },
        "metric_wall": {
            "claim": "用少量标志性数字概括上海的城市气质：高密度、强连接、强能级。",
            "bullets": ["3个关键词", "4张城市名片", "5类体验场景", "1条黄浦江主线"],
            "speaker_note": "避免堆砌硬数据，改用记忆点数字。",
        },
        "closing_next": {
            "claim": "上海是一座把历史、开放、商业与生活质感融在一起的城市。",
            "bullets": ["适合短途旅行", "适合城市观察", "适合反复再访"],
            "speaker_note": "结尾回收主题，留下城市印象。",
        },
    }
    return content_map.get(
        layout_name,
        {
            "claim": f"{project_name}是一个兼具现代感与历史感的城市主题。",
            "bullets": ["城市空间", "文化体验", "现代活力"],
            "speaker_note": "通用城市介绍页。",
        },
    )


def enforce_bullet_budget(items: list[str], max_bullets: int, max_words: int) -> list[str]:
    cleaned = []
    for item in items[:max_bullets]:
        item = item.strip().replace("。", "").replace("；", "")
        if len(item) > max_words * 2:
            item = item[: max_words * 2 - 1] + "…"
        cleaned.append(item)
    return cleaned


def build_asset_request(layout_name: str, topic: str, request: dict[str, Any]) -> dict[str, Any]:
    screenshots_dir = request.get("screenshots_dir") or request.get("user_images_dir")
    uses_screenshot = layout_name in {"cover_hero", "phone_flow", "ui_system"}
    culture_topic = is_chinese_culture_topic(topic)
    search_keywords = [topic, "产品界面", "用户流程"] if not culture_topic else [topic, "国风 UI", "传统文化 插图"]
    return {
        "first_choice": "real_screenshot" if uses_screenshot else "editable_vector_elements",
        "fallback": "editable_phone_wireframe" if uses_screenshot else "shape_based_diagram",
        "search_keywords": [] if screenshots_dir else search_keywords,
        "source_required": uses_screenshot,
        "notes": "真实截图优先；没有截图时使用可编辑线框，避免无关配图。",
    }


def choose_slide_assets(layout_name: str, topic: str, title: str, request: dict[str, Any]) -> list[dict[str, Any]]:
    user_assets = collect_local_image_assets(request)
    if user_assets:
        local_choices = choose_local_assets(layout_name, topic, title, user_assets)
        if local_choices:
            return local_choices
    manifest = request.get("asset_library_manifest")
    if not manifest:
        return []
    culture_topic = is_chinese_culture_topic(topic)
    queries = {
        "cover_hero": f"{topic} {'国风 ' if culture_topic else ''}封面 插图",
        "split_problem_solution": f"{topic} 背景 插图",
        "persona_cards": f"{topic} 用户 人物 插图",
        "module_orbit": f"{topic} {'国风 ' if culture_topic else ''}功能 图标",
        "architecture_layers": "技术 架构 插图",
        "phone_flow": f"{topic} 产品 流程 插图",
        "ui_system": f"{topic} UI {'国风 ' if culture_topic else ''}插图",
        "tech_stack_cards": "技术 极简 插图",
        "issue_resolution": "问题 解决方案 插图",
        "metric_wall": "数据 成果 插图",
        "closing_next": f"{topic} {'国风 ' if culture_topic else ''}结尾 插图",
    }
    query = queries.get(layout_name, f"{topic} {title} 插图")
    try:
        result = search_assets(PathLike(manifest), query, topn=2)
    except Exception:
        return []
    choices = []
    for asset in result.get("results", [])[:2]:
        choices.append(
            {
                "id": asset.get("id"),
                "library_path": asset.get("library_path"),
                "usage_hint": asset.get("usage_hint"),
                "categories": asset.get("categories", [])[:3],
                "query": query,
            }
        )
    return choices


def collect_local_image_assets(request: dict[str, Any]) -> list[Path]:
    roots = []
    for key in ("user_images_dir", "screenshots_dir"):
        value = request.get(key)
        if not value:
            continue
        path = Path(value)
        if not path.is_absolute():
            path = Path.cwd() / path
        if path.exists():
            roots.append(path)
    files: list[Path] = []
    for root in roots:
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                files.append(path)
    return files


def choose_local_assets(layout_name: str, topic: str, title: str, local_files: list[Path]) -> list[dict[str, Any]]:
    if not local_files:
        return []
    ordered = local_files[:]
    if layout_name in {"cover_hero", "closing_next"}:
        selected = ordered[:2]
    elif layout_name in {"split_problem_solution", "persona_cards", "metric_wall"}:
        selected = ordered[1:3] or ordered[:2]
    elif layout_name in {"phone_flow", "ui_system"}:
        selected = ordered[:3]
    elif layout_name in {"architecture_layers", "module_orbit", "tech_stack_cards"}:
        selected = ordered[2:4] or ordered[:2]
    else:
        selected = ordered[:2]
    choices = []
    for path in selected:
        choices.append(
            {
                "id": path.stem,
                "library_path": str(path),
                "usage_hint": infer_local_usage_hint(layout_name),
                "categories": ["user_images"],
                "query": f"{topic} {title}",
            }
        )
    return choices


def infer_local_usage_hint(layout_name: str) -> str:
    return {
        "cover_hero": "hero_or_cover",
        "closing_next": "closing_or_summary",
        "split_problem_solution": "split_or_problem_solution",
        "persona_cards": "persona_or_feature_card",
        "metric_wall": "metrics_or_result",
        "phone_flow": "phone_or_flow",
        "ui_system": "ui_or_visual_reference",
        "architecture_layers": "architecture_or_diagram_reference",
        "module_orbit": "module_orbit_or_feature_reference",
        "tech_stack_cards": "tech_or_stack_reference",
    }.get(layout_name, "supporting_visual")


def PathLike(value: str) -> Any:
    from pathlib import Path

    path = Path(value)
    return path if path.is_absolute() else Path.cwd() / path


def build_visual_brief(layout: LayoutSpec, topic: str, request: dict[str, Any]) -> dict[str, Any]:
    uses_screenshot = layout.name in {"cover_hero", "phone_flow", "ui_system", "metric_wall"}
    culture_topic = is_chinese_culture_topic(topic)
    required_visuals = list(layout.required_visuals)
    if not culture_topic:
        required_visuals = [item for item in required_visuals if item not in CHINESE_CULTURE_VISUALS]
        generic_additions = {
            "cover_hero": ["identity_visual"],
            "module_orbit": ["module_nodes"],
            "metric_wall": ["metric_cards"],
            "closing_next": ["next_step_path"],
        }
        required_visuals.extend(
            item for item in generic_additions.get(layout.name, []) if item not in required_visuals
        )
    return {
        "visual_density": "high" if layout.name in {"cover_hero", "module_orbit", "phone_flow", "metric_wall"} else "medium",
        "required_visuals": required_visuals,
        "theme_motifs": ["八卦", "五行", "四柱", "祥云", "印章"] if culture_topic else [],
        "diagram_intent": layout.visual_object,
        "screenshot_slot": uses_screenshot,
        "fallback_visual": "editable_phone_wireframe" if uses_screenshot else "editable_vector_diagram",
        "image_search_brief": {
            "enabled": bool(request.get("web_image_search", True)) and uses_screenshot,
            "keywords": [topic, "产品界面", "用户流程"] if not culture_topic else [topic, "国风 UI", "八字 五行 图标"],
            "license_note": "仅使用来源明确的截图或插图；正式提交优先使用自有截图。",
        },
    }


def is_chinese_culture_topic(topic: str) -> bool:
    return any(word in topic for word in CHINESE_CULTURE_WORDS)


def audit_plan(slides: list[dict[str, Any]]) -> dict[str, Any]:
    layout_counts = Counter(slide["layout"] for slide in slides)
    text_frame_counts = Counter(slide.get("text_frame", "unknown") for slide in slides)
    pure_text_slides = [
        slide["slide_number"]
        for slide in slides
        if slide["visual_object"] in {"无", "", None}
    ]
    missing_text_frames = [
        slide["slide_number"]
        for slide in slides
        if not slide.get("text_frame")
    ]
    repeated_text_frame_runs = []
    repeated_runs = []
    missing_required_visuals = [
        slide["slide_number"]
        for slide in slides
        if not slide.get("visual_brief", {}).get("required_visuals")
    ]
    low_visual_density = [
        slide["slide_number"]
        for slide in slides
        if slide.get("visual_brief", {}).get("visual_density") not in {"medium", "high"}
    ]
    for i in range(len(slides) - 2):
        trio = slides[i : i + 3]
        if len({slide["layout"] for slide in trio}) == 1:
            repeated_runs.append([slide["slide_number"] for slide in trio])
        if len({slide.get("text_frame") for slide in trio}) == 1:
            repeated_text_frame_runs.append([slide["slide_number"] for slide in trio])
    max_text_frame_ratio = (
        max(text_frame_counts.values(), default=0) / max(len(slides), 1)
    )
    return {
        "layout_counts": dict(layout_counts),
        "distinct_layouts": len(layout_counts),
        "text_frame_counts": dict(text_frame_counts),
        "distinct_text_frames": len(text_frame_counts),
        "max_text_frame_ratio": round(max_text_frame_ratio, 3),
        "pure_text_slides": pure_text_slides,
        "missing_text_frames": missing_text_frames,
        "missing_required_visuals": missing_required_visuals,
        "low_visual_density": low_visual_density,
        "three_consecutive_repeats": repeated_runs,
        "three_consecutive_text_frame_repeats": repeated_text_frame_runs,
        "passes": (
            not pure_text_slides
            and not repeated_runs
            and not repeated_text_frame_runs
            and not missing_text_frames
            and not missing_required_visuals
            and not low_visual_density
            and len(layout_counts) >= min(8, len(slides))
            and len(text_frame_counts) >= min(5, len(slides))
            and max_text_frame_ratio <= 0.35
        ),
    }


def audit_token_budget(slides: list[dict[str, Any]], template_selection: dict[str, Any], source_brief: dict[str, Any]) -> dict[str, Any]:
    slide_text_chars = sum(
        len(slide.get("claim", "")) + sum(len(item) for item in slide.get("bullets", []))
        for slide in slides
    )
    max_bullets = max((len(slide.get("bullets", [])) for slide in slides), default=0)
    representative_count = len(template_selection.get("representative_templates", []))
    generic_points_count = len(source_brief.get("generic_points", []))
    warnings = []
    if slide_text_chars > len(slides) * 180:
        warnings.append("slide_text_too_dense")
    if max_bullets > 6:
        warnings.append("too_many_bullets_on_a_slide")
    if representative_count > 4:
        warnings.append("template_selection_not_compact")
    if generic_points_count > 32:
        warnings.append("source_brief_not_compact")
    return {
        "passes": not warnings,
        "warnings": warnings,
        "slide_text_chars": slide_text_chars,
        "max_bullets": max_bullets,
        "template_representative_count": representative_count,
        "generic_points_count": generic_points_count,
        "policy": "Keep plans compact: extracted points only, max 4 representative templates, no raw source paragraphs.",
    }
