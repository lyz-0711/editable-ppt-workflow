from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


DECORATIVE = {
    "bagua_mark",
    "five_element_marks",
    "four_pillars",
    "stamp",
    "cloud_corner",
    "seal_dot",
    "warning_seals",
    "thanks_stamp",
}

TECH_FORBIDDEN = {"bagua_mark", "five_element_marks", "four_pillars", "stamp"}
THEME_ALLOWED = {"cover_hero", "module_orbit", "ui_system", "phone_flow", "metric_wall", "closing_next"}


def audit(plan: dict) -> dict:
    violations = []
    motif_counts = Counter()

    for slide in plan.get("slides", []):
        layout = slide.get("layout", "")
        number = slide.get("slide_number")
        title = slide.get("title", "")
        required = set((slide.get("visual_brief") or {}).get("required_visuals") or [])

        for motif in required & DECORATIVE:
            motif_counts[motif] += 1

        if not required:
            violations.append(problem(number, title, "missing_visuals", "No required_visuals in visual_brief."))
        if required and not (required - DECORATIVE):
            violations.append(problem(number, title, "decorative_only", "Slide has decoration but no proof object."))
        if layout == "tech_stack_cards" and (required & TECH_FORBIDDEN):
            violations.append(problem(number, title, "theme_on_tech_slide", "Tech slide contains unrelated theme motifs."))
        if layout not in THEME_ALLOWED and (required & {"bagua_mark", "five_element_marks", "four_pillars"}):
            violations.append(problem(number, title, "theme_out_of_role", "Theme motif appears outside a concept/product slide."))

    for motif, count in motif_counts.items():
        if motif in {"bagua_mark", "five_element_marks", "four_pillars"} and count > 2:
            violations.append(problem(None, "global", "motif_overuse", f"{motif} appears {count} times."))

    return {"passes": not violations, "violations": violations, "motif_counts": dict(motif_counts)}


def problem(number, title, code, message):
    return {"slide_number": number, "title": title, "code": code, "message": message}


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: visual_audit.py deck_plan.json", file=sys.stderr)
        return 2
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    result = audit(plan)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
