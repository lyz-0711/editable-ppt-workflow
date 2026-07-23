from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .planner import build_deck_plan


RUNTIME_ROOT = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies"
NODE_EXE = RUNTIME_ROOT / "node" / "bin" / "node.exe"
NODE_MODULES = RUNTIME_ROOT / "node" / "node_modules"
PRESENTATIONS_SKILL = (
    Path.home()
    / ".codex"
    / "plugins"
    / "cache"
    / "openai-primary-runtime"
    / "presentations"
    / "26.601.10930"
    / "skills"
    / "presentations"
)
BUILD_SCRIPT = PRESENTATIONS_SKILL / "scripts" / "build_artifact_deck.mjs"

THEME = {
    "bg": "#F7F4EE",
    "ink": "#1D2630",
    "muted": "#67717E",
    "accent": "#176B87",
    "accent2": "#C06C3E",
    "line": "#D8D0C4",
    "panel": "#FFFFFF",
    "soft": "#E9F1F3",
}


def build_deck_workspace(request: dict[str, Any]) -> dict[str, Any]:
    plan = build_deck_plan(request)
    return build_deck_workspace_from_plan(plan, request.get("output_dir", "outputs"))


def build_deck_workspace_from_plan(plan: dict[str, Any], output_dir_value: str | Path = "outputs") -> dict[str, Any]:
    output_dir = Path(output_dir_value).resolve()
    workspace = output_dir / "artifact_workspace"
    slides_dir = workspace / "slides"
    preview_dir = output_dir / "previews"
    layout_dir = output_dir / "layout"
    decks_dir = output_dir / "decks"
    manifests_dir = output_dir / "manifests"

    for path in [slides_dir, preview_dir, layout_dir, decks_dir, manifests_dir]:
        path.mkdir(parents=True, exist_ok=True)

    write_json(output_dir / "plans" / "deck_plan.json", plan)
    write_slide_modules(slides_dir, plan)

    slug = slugify(plan["deck"]["topic"])
    return {
        "node": str(NODE_EXE),
        "node_modules": str(NODE_MODULES),
        "builder": str(BUILD_SCRIPT),
        "workspace": str(workspace),
        "slides_dir": str(slides_dir),
        "preview_dir": str(preview_dir),
        "layout_dir": str(layout_dir),
        "pptx_path": str(decks_dir / f"{slug}.pptx"),
        "manifest_path": str(manifests_dir / "artifact-build-manifest.json"),
        "slide_count": len(plan["slides"]),
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_slide_modules(slides_dir: Path, plan: dict[str, Any]) -> None:
    for old in slides_dir.glob("slide-*.mjs"):
        old.unlink()
    for slide in plan["slides"]:
        path = slides_dir / f"slide-{slide['slide_number']:02d}.mjs"
        path.write_text(render_slide_module(slide, plan["deck"]), encoding="utf-8")


def render_slide_module(slide: dict[str, Any], deck: dict[str, Any]) -> str:
    payload = {"deck": deck, "slide": slide, "theme": THEME}
    function_name = f"slide{slide['slide_number']:02d}"
    return f"""const ELEMENT = Symbol.for("@oai/granola/presentation-jsx.element");

const payload = {json.dumps(payload, ensure_ascii=False, indent=2)};

function node(type, props) {{
  return {{ $$type: ELEMENT, type, props }};
}}

function text(slide, value, frame, style = "") {{
  const [shape] = slide.compose(node("text", {{
    frame: {{ left: 0, top: 0, width: frame.width, height: frame.height }},
    style,
    children: value,
  }}));
  shape.position = frame;
  return shape;
}}

function rect(slide, frame, fill, line = undefined) {{
  return slide.shapes.add({{
    geometry: "rect",
    position: frame,
    fill,
    line,
  }});
}}

function pill(slide, frame, fill) {{
  return slide.shapes.add({{
    geometry: "roundRect",
    position: frame,
    fill,
    line: {{ fill, width: 0 }},
  }});
}}

function chrome(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 56, top: 674, width: 1168, height: 1 }}, t.line);
  text(slide, `PPT workflow · ${{p.deck.topic}}`, {{ left: 56, top: 688, width: 760, height: 18 }},
    `font-size: 11px; color: ${{t.muted}}; family: Microsoft YaHei;`);
  text(slide, String(p.slide.slide_number).padStart(2, "0"), {{ left: 1176, top: 686, width: 48, height: 20 }},
    `font-size: 12px; color: ${{t.muted}}; align: right; family: Arial;`);
}}

function title(slide, p, value) {{
  text(slide, value, {{ left: 72, top: 56, width: 900, height: 62 }},
    `font-size: 34px; color: ${{p.theme.ink}}; weight: bold; family: Microsoft YaHei;`);
}}

function claim(slide, p, value, top = 132, width = 720) {{
  text(slide, value, {{ left: 74, top, width, height: 92 }},
    `font-size: 23px; color: ${{p.theme.ink}}; leading: 1.12; family: Microsoft YaHei;`);
}}

function cover(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.bg);
  rect(slide, {{ left: 782, top: 0, width: 498, height: 720 }}, t.accent);
  rect(slide, {{ left: 846, top: 94, width: 304, height: 426 }}, "#FFFFFF22", {{ fill: "#FFFFFF55", width: 1 }});
  pill(slide, {{ left: 72, top: 70, width: 178, height: 34 }}, t.soft);
  text(slide, "EDITABLE PPT WORKFLOW", {{ left: 92, top: 79, width: 240, height: 18 }},
    `font-size: 12px; color: ${{t.accent}}; weight: bold; family: Arial;`);
  text(slide, p.deck.topic, {{ left: 72, top: 188, width: 660, height: 136 }},
    `font-size: 48px; color: ${{t.ink}}; weight: bold; leading: 1.05; family: Microsoft YaHei;`);
  text(slide, `面向${{p.deck.audience}} · ${{p.deck.tone}}`, {{ left: 76, top: 350, width: 610, height: 32 }},
    `font-size: 20px; color: ${{t.muted}}; family: Microsoft YaHei;`);
  text(slide, "模板风格扩展 / 素材检索 / 可编辑元素组合", {{ left: 76, top: 610, width: 620, height: 28 }},
    `font-size: 17px; color: ${{t.ink}}; family: Microsoft YaHei;`);
  ["用户素材", "联网找图", "Image2草图", "PPT重组"].forEach((label, i) => {{
    const y = 146 + i * 90;
    pill(slide, {{ left: 906, top: y, width: 184, height: 42 }}, "#FFFFFF");
    text(slide, label, {{ left: 930, top: y + 11, width: 142, height: 20 }},
      `font-size: 16px; color: ${{t.accent}}; weight: bold; align: center; family: Microsoft YaHei;`);
  }});
}}

function section(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.ink);
  rect(slide, {{ left: 74, top: 118, width: 7, height: 382 }}, t.accent2);
  text(slide, `0${{p.slide.slide_number}}`, {{ left: 104, top: 118, width: 120, height: 46 }},
    `font-size: 28px; color: ${{t.accent2}}; weight: bold; family: Arial;`);
  text(slide, p.slide.layout_role, {{ left: 104, top: 188, width: 650, height: 58 }},
    `font-size: 36px; color: #FFFFFF; weight: bold; family: Microsoft YaHei;`);
  text(slide, p.slide.claim, {{ left: 108, top: 292, width: 760, height: 90 }},
    `font-size: 24px; color: #DDE4EA; leading: 1.15; family: Microsoft YaHei;`);
  rect(slide, {{ left: 900, top: 104, width: 230, height: 420 }}, "#FFFFFF12", {{ fill: "#FFFFFF33", width: 1 }});
}}

function claimImage(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.bg);
  title(slide, p, "观点与相关插图");
  claim(slide, p, p.slide.claim, 138, 570);
  rect(slide, {{ left: 760, top: 112, width: 404, height: 396 }}, t.soft, {{ fill: t.accent, width: 2 }});
  text(slide, "图片占位符", {{ left: 872, top: 274, width: 180, height: 34 }},
    `font-size: 24px; color: ${{t.accent}}; weight: bold; align: center; family: Microsoft YaHei;`);
  text(slide, p.slide.visual_need, {{ left: 780, top: 328, width: 364, height: 54 }},
    `font-size: 15px; color: ${{t.muted}}; align: center; family: Microsoft YaHei;`);
  chrome(slide, p);
}}

function cards(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, "#FFFFFF");
  title(slide, p, "三组可编辑内容单元");
  ["场景一", "场景二", "场景三"].forEach((label, i) => {{
    const x = 80 + i * 390;
    rect(slide, {{ left: x, top: 182, width: 326, height: 322 }}, i === 1 ? t.soft : t.panel, {{ fill: t.line, width: 1 }});
    pill(slide, {{ left: x + 28, top: 214, width: 64, height: 64 }}, i === 2 ? t.accent2 : t.accent);
    text(slide, label, {{ left: x + 28, top: 302, width: 220, height: 28 }},
      `font-size: 22px; color: ${{t.ink}}; weight: bold; family: Microsoft YaHei;`);
    text(slide, "这里由真实资料生成要点，保留为 PPT 文本框，可继续编辑。", {{ left: x + 28, top: 352, width: 258, height: 90 }},
      `font-size: 17px; color: ${{t.muted}}; leading: 1.18; family: Microsoft YaHei;`);
  }});
  chrome(slide, p);
}}

function data(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.bg);
  title(slide, p, "数据页：用可编辑形状模拟图表");
  const labels = ["现状", "试点", "规模化", "优化"];
  const values = [38, 54, 76, 88];
  labels.forEach((label, i) => {{
    const x = 138 + i * 220;
    const h = values[i] * 3.2;
    rect(slide, {{ left: x, top: 500 - h, width: 118, height: h }}, i === 3 ? t.accent2 : t.accent);
    text(slide, `${{values[i]}}%`, {{ left: x, top: 462 - h, width: 118, height: 28 }},
      `font-size: 20px; color: ${{t.ink}}; weight: bold; align: center; family: Arial;`);
    text(slide, label, {{ left: x - 16, top: 520, width: 150, height: 24 }},
      `font-size: 16px; color: ${{t.muted}}; align: center; family: Microsoft YaHei;`);
  }});
  text(slide, "数据源占位：后续接入 Excel/CSV 后替换为真实指标", {{ left: 760, top: 210, width: 360, height: 88 }},
    `font-size: 22px; color: ${{t.ink}}; leading: 1.15; family: Microsoft YaHei;`);
  chrome(slide, p);
}}

function flow(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, "#FFFFFF");
  title(slide, p, "工作流：从内容到可编辑 PPT");
  ["需求", "规划", "选图", "重组", "QA"].forEach((label, i) => {{
    const x = 84 + i * 232;
    pill(slide, {{ left: x, top: 280, width: 142, height: 72 }}, i === 4 ? t.accent2 : t.soft);
    text(slide, label, {{ left: x, top: 303, width: 142, height: 26 }},
      `font-size: 22px; color: ${{i === 4 ? "#FFFFFF" : t.accent}}; weight: bold; align: center; family: Microsoft YaHei;`);
    if (i < 4) rect(slide, {{ left: x + 156, top: 314, width: 52, height: 3 }}, t.line);
  }});
  claim(slide, p, p.slide.claim, 420, 920);
  chrome(slide, p);
}}

function comparison(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.bg);
  title(slide, p, "对比页：图片草图 vs 可编辑重组");
  rect(slide, {{ left: 88, top: 174, width: 496, height: 330 }}, "#FFFFFF", {{ fill: t.line, width: 1 }});
  rect(slide, {{ left: 696, top: 174, width: 496, height: 330 }}, "#FFFFFF", {{ fill: t.line, width: 1 }});
  text(slide, "整页图片", {{ left: 116, top: 206, width: 200, height: 30 }},
    `font-size: 24px; color: ${{t.ink}}; weight: bold; family: Microsoft YaHei;`);
  text(slide, "不可直接改字、改数据、改图形结构", {{ left: 116, top: 268, width: 380, height: 72 }},
    `font-size: 22px; color: ${{t.muted}}; family: Microsoft YaHei;`);
  text(slide, "PPT 元素组合", {{ left: 724, top: 206, width: 260, height: 30 }},
    `font-size: 24px; color: ${{t.accent}}; weight: bold; family: Microsoft YaHei;`);
  text(slide, "文字、图表、形状、图片占位符均可编辑", {{ left: 724, top: 268, width: 384, height: 72 }},
    `font-size: 22px; color: ${{t.ink}}; family: Microsoft YaHei;`);
  chrome(slide, p);
}}

function timeline(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, "#FFFFFF");
  title(slide, p, "路线图：分阶段接入能力");
  rect(slide, {{ left: 118, top: 340, width: 1010, height: 3 }}, t.line);
  ["MVP", "模板解析", "联网素材", "自动 QA"].forEach((label, i) => {{
    const x = 140 + i * 310;
    pill(slide, {{ left: x, top: 304, width: 78, height: 78 }}, i === 0 ? t.accent : t.soft);
    text(slide, String(i + 1), {{ left: x, top: 328, width: 78, height: 26 }},
      `font-size: 22px; color: ${{i === 0 ? "#FFFFFF" : t.accent}}; weight: bold; align: center; family: Arial;`);
    text(slide, label, {{ left: x - 64, top: 410, width: 206, height: 28 }},
      `font-size: 18px; color: ${{t.ink}}; weight: bold; align: center; family: Microsoft YaHei;`);
  }});
  chrome(slide, p);
}}

function matrix(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.bg);
  title(slide, p, "矩阵页：素材相关性与可编辑性");
  rect(slide, {{ left: 240, top: 172, width: 660, height: 390 }}, "#FFFFFF", {{ fill: t.line, width: 1 }});
  rect(slide, {{ left: 570, top: 172, width: 2, height: 390 }}, t.line);
  rect(slide, {{ left: 240, top: 367, width: 660, height: 2 }}, t.line);
  [["用户图片", 450, 240], ["官方素材", 670, 260], ["Image2草图", 430, 460], ["无关图库", 690, 470]].forEach(([label, x, y]) => {{
    pill(slide, {{ left: x, top: y, width: 116, height: 36 }}, label === "无关图库" ? "#EEE7DF" : t.soft);
    text(slide, label, {{ left: x, top: y + 8, width: 116, height: 18 }},
      `font-size: 14px; color: ${{t.ink}}; align: center; family: Microsoft YaHei;`);
  }});
  text(slide, "高相关", {{ left: 916, top: 188, width: 80, height: 22 }}, `font-size: 15px; color: ${{t.muted}}; family: Microsoft YaHei;`);
  text(slide, "高可编辑", {{ left: 250, top: 576, width: 90, height: 22 }}, `font-size: 15px; color: ${{t.muted}}; family: Microsoft YaHei;`);
  chrome(slide, p);
}}

function closing(slide, p) {{
  const t = p.theme;
  rect(slide, {{ left: 0, top: 0, width: 1280, height: 720 }}, t.ink);
  text(slide, "下一步", {{ left: 82, top: 92, width: 300, height: 58 }},
    `font-size: 44px; color: #FFFFFF; weight: bold; family: Microsoft YaHei;`);
  ["接入真实模板解析", "根据页面观点联网找图", "把图片草图拆回可编辑元素", "生成预览并自动检查"].forEach((label, i) => {{
    const y = 204 + i * 86;
    pill(slide, {{ left: 88, top: y, width: 42, height: 42 }}, t.accent2);
    text(slide, String(i + 1), {{ left: 88, top: y + 10, width: 42, height: 20 }},
      `font-size: 18px; color: #FFFFFF; weight: bold; align: center; family: Arial;`);
    text(slide, label, {{ left: 158, top: y + 6, width: 760, height: 34 }},
      `font-size: 26px; color: #FFFFFF; family: Microsoft YaHei;`);
  }});
  text(slide, p.slide.claim, {{ left: 84, top: 604, width: 820, height: 52 }},
    `font-size: 20px; color: #C7D1DB; family: Microsoft YaHei;`);
}}

export async function {function_name}(presentation, ctx) {{
  const slide = presentation.slides.add();
  const p = payload;
  switch (p.slide.layout) {{
    case "cover_visual": cover(slide, p); break;
    case "section_statement": section(slide, p); break;
    case "claim_with_image": claimImage(slide, p); break;
    case "three_column_cards": cards(slide, p); break;
    case "data_chart_focus": data(slide, p); break;
    case "process_flow": flow(slide, p); break;
    case "comparison_split": comparison(slide, p); break;
    case "timeline": timeline(slide, p); break;
    case "matrix_2x2": matrix(slide, p); break;
    case "closing_summary": closing(slide, p); break;
    default: claimImage(slide, p); break;
  }}
  slide.speakerNotes.setText(`Layout: ${{p.slide.layout}}\\nEditable units: ${{p.slide.editable_units.join(", ")}}\\nVisual need: ${{p.slide.visual_need}}`);
  return slide;
}}
"""


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", "-", value, flags=re.UNICODE).strip("-")
    return cleaned[:48] or "editable-ppt"
