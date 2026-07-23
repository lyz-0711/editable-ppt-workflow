from __future__ import annotations

from collections import Counter
from typing import Any


DECORATIVE_MOTIFS = {
    "bagua_mark",
    "five_element_marks",
    "four_pillars",
    "stamp",
    "cloud_corner",
    "seal_dot",
    "warning_seals",
    "thanks_stamp",
}

TECH_FORBIDDEN_MOTIFS = {
    "bagua_mark",
    "five_element_marks",
    "four_pillars",
    "stamp",
}

THEME_ALLOWED_LAYOUTS = {
    "cover_hero",
    "module_orbit",
    "ui_system",
    "phone_flow",
    "metric_wall",
    "closing_next",
}


def audit_visual_discipline(plan: dict[str, Any]) -> dict[str, Any]:
    """Audit reusable visual-grammar problems before rendering a PPT."""

    violations: list[dict[str, Any]] = []
    motif_counter: Counter[str] = Counter()

    for slide in plan.get("slides", []):
        layout = slide.get("layout", "")
        number = slide.get("slide_number")
        title = slide.get("title", "")
        visual_brief = slide.get("visual_brief", {})
        required = set(visual_brief.get("required_visuals") or [])
        units = set(slide.get("editable_units") or [])

        for motif in required & DECORATIVE_MOTIFS:
            motif_counter[motif] += 1

        if not required:
            violations.append(issue(number, title, "missing_visual_brief", "页面没有定义 required_visuals，无法约束视觉生产。"))

        if not (required - DECORATIVE_MOTIFS):
            violations.append(issue(number, title, "decorative_only", "页面只有装饰元素，没有流程图、架构图、截图、指标或主体图形。"))

        if layout == "tech_stack_cards":
            forbidden = required & TECH_FORBIDDEN_MOTIFS
            if forbidden:
                violations.append(issue(number, title, "theme_motif_on_tech_slide", f"技术栈页混入无关主题符号：{', '.join(sorted(forbidden))}。"))

        if layout not in THEME_ALLOWED_LAYOUTS:
            overused = required & {"bagua_mark", "five_element_marks", "four_pillars"}
            if overused:
                violations.append(issue(number, title, "theme_motif_out_of_role", f"主题符号出现在不承载主题概念的页面：{', '.join(sorted(overused))}。"))

        if layout in {"architecture_layers", "phone_flow", "issue_resolution"}:
            has_structure = required & {"layer_diagram", "data_flow_lines", "step_flow", "problem_solution_map", "arrow_connectors"}
            if not has_structure:
                violations.append(issue(number, title, "missing_structural_diagram", "结构/流程/问题页必须有真正的图表对象，不能只靠文字或装饰。"))

        if layout == "ui_system" and "color_swatch" not in units:
            violations.append(issue(number, title, "missing_ui_system_units", "UI 设计页必须包含配色卡、界面线框或截图位。"))

    for motif, count in motif_counter.items():
        if motif in {"bagua_mark", "five_element_marks", "four_pillars"} and count > 2:
            violations.append(issue(None, "全局", "motif_overuse", f"{motif} 出现 {count} 次，超过主题符号建议上限 2 次。"))

    return {
        "passes": not violations,
        "violation_count": len(violations),
        "violations": violations,
        "motif_counts": dict(motif_counter),
    }


def issue(slide_number: int | None, title: str, code: str, message: str) -> dict[str, Any]:
    return {
        "slide_number": slide_number,
        "title": title,
        "code": code,
        "message": message,
    }
