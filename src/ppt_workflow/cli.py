from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from .asset_library import build_asset_library, search_assets
from .ooxml_repair import repair_pptx_content_types
from .officecli_backend import OfficeCliError, audit_pptx
from .planner import build_deck_plan
from .reference_analyzer import analyze_reference_pptx
from .request_validation import RequestValidationError, resolve_request_paths, validate_request
from .runtime import (
    build_renderer_command,
    find_artifact_tool_hint,
    renderer_resource,
    required_checks_pass,
    resolve_node_executable,
    run_runtime_checks,
)
from .smart_assets import bind_reused_assets, execute_asset_pipeline, route_deck_assets
from .template_library import learn_template_library
from .visual_audit import audit_visual_discipline
from .web_image_search import search_web_images


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")


def run_plan_renderer(plan_path: Path, output_dir: Path, skip_previews: bool = False) -> Path:
    node = resolve_node_executable()
    if not node:
        raise RuntimeError(
            "未找到 Node.js。请先运行 `ppt-workflow doctor`，"
            "或通过 PPT_WORKFLOW_NODE 指定 Node 可执行文件。"
        )

    with renderer_resource() as renderer:
        command = build_renderer_command(node, renderer, plan_path, output_dir)
        if skip_previews:
            command.append("--skip-previews")
        env = os.environ.copy()
        artifact_tool = find_artifact_tool_hint()
        if artifact_tool:
            env.setdefault("PPT_WORKFLOW_ARTIFACT_TOOL", str(artifact_tool))
        completed = subprocess.run(
            command,
            check=False,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"PPT 渲染失败：\n{detail}")
    print(completed.stdout.strip())
    pptx_files = sorted((output_dir / "decks").glob("*.pptx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not pptx_files:
        raise RuntimeError(f"未找到生成的 PPTX: {output_dir / 'decks'}")
    repair_pptx_content_types(pptx_files[0])
    return pptx_files[0]


def plan_command(args: argparse.Namespace) -> None:
    request_path = Path(args.request).resolve()
    request = resolve_request_paths(validate_request(load_json(request_path)), request_path.parent)
    plan = build_deck_plan(request)
    if request.get("auto_asset_generation"):
        asset_plan = route_deck_assets(plan, request)
        bind_reused_assets(plan, asset_plan)
        plan["asset_plan"] = asset_plan
    output_dir = Path(request.get("output_dir", "outputs")).resolve()
    plan_path = output_dir / "plans" / args.output
    write_json(plan_path, plan)
    print(f"已生成页面计划: {plan_path}")
    print(f"QA: {'通过' if plan['qa']['passes'] else '需要调整'}")


def apply_asset_overrides(request: dict, args: argparse.Namespace) -> dict:
    overridden = dict(request)
    mappings = {
        "provider": "asset_generation_provider",
        "model": "asset_generation_model",
        "quality": "asset_generation_quality",
        "variants": "asset_generation_variants",
        "max_items": "asset_generation_max_items",
    }
    for argument, request_key in mappings.items():
        value = getattr(args, argument, None)
        if value is not None:
            overridden[request_key] = value
    max_items = overridden.get("asset_generation_max_items", 12)
    if not 0 <= int(max_items) <= 48:
        raise RequestValidationError("`asset_generation_max_items` 必须在 0 到 48 之间")
    return overridden


def asset_plan_command(args: argparse.Namespace) -> None:
    request_path = Path(args.request).resolve()
    request = resolve_request_paths(validate_request(load_json(request_path)), request_path.parent)
    request = apply_asset_overrides(request, args)
    plan = build_deck_plan(request)
    asset_plan = route_deck_assets(plan, request)
    bind_reused_assets(plan, asset_plan)
    output_dir = Path(args.output_dir or request.get("output_dir", "outputs")).resolve()
    output_path = output_dir / "asset-plan.json"
    write_json(output_path, asset_plan)
    write_json(output_dir / "deck-plan-with-reused-assets.json", plan)
    print(json.dumps({
        "asset_plan": str(output_path),
        "reused": sum(
            route.get("action") == "reuse"
            for slide in asset_plan["slides"]
            for route in slide["assets"]
        ),
        "generation_requests": len(asset_plan["generation_requests"]),
    }, ensure_ascii=False, indent=2))


def asset_pipeline_command(args: argparse.Namespace) -> None:
    request_path = Path(args.request).resolve()
    request = resolve_request_paths(validate_request(load_json(request_path)), request_path.parent)
    request = apply_asset_overrides(request, args)
    plan = build_deck_plan(request)
    output_dir = Path(args.output_dir or request.get("output_dir", "outputs")).resolve()
    result = execute_asset_pipeline(
        plan,
        request,
        output_dir,
        provider_name=request.get("asset_generation_provider", "none"),
        promote_to_library=not args.no_library_promotion,
    )
    plan_path = output_dir / "deck-plan-with-smart-assets.json"
    write_json(plan_path, result["plan"])
    print(json.dumps({
        "asset_plan": str(output_dir / "asset-plan.json"),
        "deck_plan": str(plan_path),
        "provider": result["generation_report"]["provider"],
        "approved": result["generation_report"]["approved_count"],
        "review_required": result["generation_report"]["review_required_count"],
        "library_imported": result["promotion"]["imported_count"],
        "bound": result["bindings"]["bound_count"],
    }, ensure_ascii=False, indent=2))


def audit_command(args: argparse.Namespace) -> None:
    plan = load_json(Path(args.plan).resolve())
    qa = plan.get("qa", {})
    print(json.dumps(qa, ensure_ascii=False, indent=2))
    if not qa.get("passes", False):
        sys.exit(1)


def visual_audit_command(args: argparse.Namespace) -> None:
    plan = load_json(Path(args.plan).resolve())
    audit = audit_visual_discipline(plan)
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    if not audit.get("passes", False):
        sys.exit(1)


def learn_reference_command(args: argparse.Namespace) -> None:
    output_dir = Path(args.output_dir).resolve()
    profile = analyze_reference_pptx(Path(args.reference).resolve(), output_dir, export_previews=not args.no_previews)
    print(json.dumps(
        {
            "profile": str(output_dir / "reference_profile.json"),
            "slide_count": profile["slide_count"],
            "style_archetype": profile["visual_lessons"]["style_archetype"],
            "media_count": profile["visual_lessons"]["media_count"],
        },
        ensure_ascii=False,
        indent=2,
    ))


def learn_template_library_command(args: argparse.Namespace) -> None:
    manifest = learn_template_library(Path(args.template_dir).resolve(), Path(args.output_dir).resolve(), max_templates=args.max_templates)
    print(json.dumps(
        {
            "manifest": str(Path(args.output_dir).resolve() / "template_library_manifest.json"),
            "candidate_count": manifest["candidate_count"],
            "learned_count": manifest["learned_count"],
            "skipped_count": manifest["skipped_count"],
        },
        ensure_ascii=False,
        indent=2,
    ))


def build_asset_library_command(args: argparse.Namespace) -> None:
    index = build_asset_library(
        Path(args.template_manifest).resolve(),
        Path(args.output_dir).resolve(),
        min_size=args.min_size,
        link=not args.copy,
    )
    print(json.dumps(
        {
            "manifest": str(Path(args.output_dir).resolve() / "asset_manifest.json"),
            "source_media_count": index["source_media_count"],
            "unique_asset_count": index["unique_asset_count"],
            "skipped_count": index["skipped_count"],
        },
        ensure_ascii=False,
        indent=2,
    ))


def search_assets_command(args: argparse.Namespace) -> None:
    result = search_assets(Path(args.asset_manifest).resolve(), args.query, topn=args.topn)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def web_image_search_command(args: argparse.Namespace) -> None:
    result = search_web_images(args.query, Path(args.output_dir).resolve(), topn=args.topn, download=args.download)
    print(json.dumps(
        {
            "query": result["query"],
            "results": len(result["results"]),
            "output_dir": str(Path(args.output_dir).resolve()),
        },
        ensure_ascii=False,
        indent=2,
    ))


def generate_command(args: argparse.Namespace) -> None:
    request_path = Path(args.request).resolve()
    request = resolve_request_paths(validate_request(load_json(request_path)), request_path.parent)
    request = apply_asset_overrides(request, args)
    plan = build_deck_plan(request)
    output_dir = Path(request.get("output_dir", "outputs")).resolve()
    if request.get("auto_asset_generation"):
        execute_asset_pipeline(
            plan,
            request,
            output_dir / "smart-assets",
            provider_name=request.get("asset_generation_provider", "none"),
            promote_to_library=not args.no_library_promotion,
        )
    plan_path = output_dir / "plans" / "deck_plan.json"
    write_json(plan_path, plan)
    visual_audit = audit_visual_discipline(plan)
    visual_audit_path = output_dir / "plans" / "visual_audit.json"
    write_json(visual_audit_path, visual_audit)
    token_audit_path = output_dir / "plans" / "token_audit.json"
    write_json(token_audit_path, plan.get("token_qa", {}))
    if not plan.get("qa", {}).get("passes", False):
        raise RuntimeError("页面计划 QA 未通过，已停止生成。")
    if not visual_audit.get("passes", False):
        raise RuntimeError(f"视觉纪律 QA 未通过，详见: {visual_audit_path}")
    pptx_path = run_plan_renderer(plan_path, output_dir, skip_previews=args.skip_previews)
    print(f"已生成可编辑 PPTX: {pptx_path}")
    run_officecli_qa_if_requested(args, pptx_path, output_dir)
    if not args.skip_previews:
        print(f"预览图目录: {output_dir / 'previews'}")


def export_command(args: argparse.Namespace) -> None:
    plan_path = Path(args.plan).resolve()
    output_dir = Path(args.output_dir).resolve()
    pptx_path = run_plan_renderer(plan_path, output_dir, skip_previews=args.skip_previews)
    print(f"已生成可编辑 PPTX: {pptx_path}")
    run_officecli_qa_if_requested(args, pptx_path, output_dir)
    if not args.skip_previews:
        print(f"预览图目录: {output_dir / 'previews'}")


def validate_request_command(args: argparse.Namespace) -> None:
    request_path = Path(args.request).resolve()
    request = validate_request(load_json(request_path))
    print(json.dumps(
        {
            "valid": True,
            "request": str(request_path),
            "topic": request["topic"],
            "audience": request["audience"],
            "slide_count": request.get("slide_count", 12),
        },
        ensure_ascii=False,
        indent=2,
    ))


def doctor_command(args: argparse.Namespace) -> None:
    checks = run_runtime_checks(
        skip_artifact_tool=args.skip_artifact_tool,
        require_officecli=args.require_officecli,
    )
    payload = {
        "passes": required_checks_pass(checks),
        "checks": [check.to_dict() for check in checks],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for check in checks:
            marker = "OK" if check.ok else "FAIL"
            requirement = "必需" if check.required else "可选"
            print(f"[{marker}] {check.name}（{requirement}）：{check.detail}")
    if not payload["passes"]:
        sys.exit(1)


def office_audit_command(args: argparse.Namespace) -> None:
    output_dir = Path(args.output_dir).resolve()
    result = audit_pptx(
        Path(args.pptx),
        output_dir=output_dir,
        render_contact_sheet=args.render_contact_sheet,
        render_mode=args.render_mode,
    )
    report_path = output_dir / "officecli-audit.json"
    write_json(report_path, result)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"OfficeCLI 审计报告: {report_path}")
        print(f"OpenXML/问题扫描: {'通过' if result['passes'] else '未通过'}")
        print(f"问题数量: {result['issue_count']}")
        if result.get("contact_sheet"):
            print(f"联系表: {result['contact_sheet']}")
    if not result["passes"]:
        sys.exit(1)


def run_officecli_qa_if_requested(
    args: argparse.Namespace,
    pptx_path: Path,
    output_dir: Path,
) -> None:
    if not (args.officecli_qa or args.officecli_render):
        return
    qa_dir = output_dir / "qa" / "officecli"
    result = audit_pptx(
        pptx_path,
        output_dir=qa_dir,
        render_contact_sheet=args.officecli_render,
        render_mode=args.officecli_render_mode,
    )
    report_path = qa_dir / "officecli-audit.json"
    write_json(report_path, result)
    print(f"OfficeCLI QA: {'通过' if result['passes'] else '未通过'} ({report_path})")
    if not result["passes"]:
        raise OfficeCliError(f"OfficeCLI QA 未通过，详见: {report_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ppt-workflow",
        description="生成可编辑 PPT 的工作流工具",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan_parser = subparsers.add_parser("plan", help="生成页面计划、版式策略和素材需求")
    plan_parser.add_argument("request", help="deck request JSON 文件路径")
    plan_parser.add_argument("--output", default="deck_plan.json", help="输出计划文件名")
    plan_parser.set_defaults(func=plan_command)

    audit_parser = subparsers.add_parser("audit", help="检查计划是否存在模板化风险")
    audit_parser.add_argument("plan", help="页面计划 JSON 文件路径")
    audit_parser.set_defaults(func=audit_command)

    visual_audit_parser = subparsers.add_parser("visual-audit", help="检查视觉纪律：装饰滥用、主题符号越界、图文逻辑缺失")
    visual_audit_parser.add_argument("plan", help="页面计划 JSON 文件路径")
    visual_audit_parser.set_defaults(func=visual_audit_command)

    validate_parser = subparsers.add_parser("validate-request", help="校验 deck request JSON")
    validate_parser.add_argument("request", help="deck request JSON 文件路径")
    validate_parser.set_defaults(func=validate_request_command)

    doctor_parser = subparsers.add_parser("doctor", help="检查 Node、渲染器和 artifact-tool 依赖")
    doctor_parser.add_argument("--json", action="store_true", help="以 JSON 输出检查结果")
    doctor_parser.add_argument(
        "--skip-artifact-tool",
        action="store_true",
        help="只检查 Python 包、Node 和渲染器语法",
    )
    doctor_parser.add_argument(
        "--require-officecli",
        action="store_true",
        help="把 OfficeCLI 作为必需依赖检查",
    )
    doctor_parser.set_defaults(func=doctor_command)

    office_audit_parser = subparsers.add_parser(
        "office-audit",
        help="用 OfficeCLI 校验 PPTX、扫描问题并可选渲染联系表",
    )
    office_audit_parser.add_argument("pptx", help="需要审计的 PPTX 文件")
    office_audit_parser.add_argument(
        "--output-dir",
        default="outputs/officecli-qa",
        help="审计报告和联系表输出目录",
    )
    office_audit_parser.add_argument(
        "--render-contact-sheet",
        action="store_true",
        help="渲染整套 PPT 的缩略图联系表",
    )
    office_audit_parser.add_argument(
        "--render-mode",
        choices=("auto", "html", "native"),
        default="html",
        help="OfficeCLI 截图渲染方式",
    )
    office_audit_parser.add_argument("--json", action="store_true", help="同时输出完整 JSON")
    office_audit_parser.set_defaults(func=office_audit_command)

    learn_parser = subparsers.add_parser("learn-reference", help="学习参考 PPT：导出预览、提取文字/素材、生成参考风格摘要")
    learn_parser.add_argument("reference", help="参考 PPTX 文件路径")
    learn_parser.add_argument("--output-dir", default="outputs/reference_profile", help="参考分析输出目录")
    learn_parser.add_argument("--no-previews", action="store_true", help="不调用 PowerPoint 导出预览图")
    learn_parser.set_defaults(func=learn_reference_command)

    library_parser = subparsers.add_parser("learn-template-library", help="批量学习模板目录：扫描 PPTX、提取风格档案、跳过未完成下载")
    library_parser.add_argument("template_dir", help="模板目录路径")
    library_parser.add_argument("--output-dir", default="outputs/template_library", help="模板库学习输出目录")
    library_parser.add_argument("--max-templates", type=int, default=24, help="本次最多学习的模板数量")
    library_parser.set_defaults(func=learn_template_library_command)

    asset_parser = subparsers.add_parser("build-asset-library", help="从模板学习结果构建去重插图资产库")
    asset_parser.add_argument("template_manifest", help="template_library_manifest.json 路径")
    asset_parser.add_argument("--output-dir", default="outputs/asset_library", help="资产库输出目录")
    asset_parser.add_argument("--min-size", type=int, default=1, help="最小图片字节数")
    asset_parser.add_argument("--copy", action="store_true", help="复制图片而不是优先硬链接")
    asset_parser.set_defaults(func=build_asset_library_command)

    asset_search_parser = subparsers.add_parser("search-assets", help="检索本地插图资产库")
    asset_search_parser.add_argument("asset_manifest", help="asset_manifest.json 路径")
    asset_search_parser.add_argument("query", help="检索词，例如 国风 封面 插图")
    asset_search_parser.add_argument("--topn", type=int, default=12, help="返回数量")
    asset_search_parser.set_defaults(func=search_assets_command)

    web_search_parser = subparsers.add_parser("web-image-search", help="联网搜索适配插图候选并记录来源")
    web_search_parser.add_argument("query", help="联网图片检索词")
    web_search_parser.add_argument("--output-dir", default="outputs/web_assets", help="联网候选输出目录")
    web_search_parser.add_argument("--topn", type=int, default=12, help="候选数量")
    web_search_parser.add_argument("--download", action="store_true", help="同时下载候选图片")
    web_search_parser.set_defaults(func=web_image_search_command)

    asset_plan_parser = subparsers.add_parser(
        "asset-plan",
        help="从 PPT 文本生成素材路由计划，并优先绑定本地图标",
    )
    asset_plan_parser.add_argument("request", help="deck request JSON 文件路径")
    asset_plan_parser.add_argument("--output-dir", help="素材计划输出目录；默认使用请求中的 output_dir")
    asset_plan_parser.add_argument("--max-items", type=int, help="本批最多生成的素材数量")
    asset_plan_parser.set_defaults(func=asset_plan_command)

    asset_pipeline_parser = subparsers.add_parser(
        "asset-pipeline",
        help="执行文本路由、本地复用、图片生成、自动 QA、SVG 化和入库",
    )
    asset_pipeline_parser.add_argument("request", help="deck request JSON 文件路径")
    asset_pipeline_parser.add_argument("--output-dir", help="生成候选、QA 报告和绑定计划输出目录")
    add_asset_generation_arguments(asset_pipeline_parser)
    asset_pipeline_parser.set_defaults(func=asset_pipeline_command)

    generate_parser = subparsers.add_parser("generate", help="从请求文件直接生成可编辑 PPTX")
    generate_parser.add_argument("request", help="deck request JSON 文件路径")
    generate_parser.add_argument("--skip-previews", action="store_true", help="跳过 PNG 预览导出")
    add_asset_generation_arguments(generate_parser)
    add_officecli_qa_arguments(generate_parser)
    generate_parser.set_defaults(func=generate_command)

    export_parser = subparsers.add_parser("export", help="从页面计划导出 PPTX")
    export_parser.add_argument("plan", help="页面计划 JSON 文件路径")
    export_parser.add_argument("--output-dir", default="outputs", help="输出目录")
    export_parser.add_argument("--skip-previews", action="store_true", help="跳过 PNG 预览导出")
    add_officecli_qa_arguments(export_parser)
    export_parser.set_defaults(func=export_command)

    return parser


def add_officecli_qa_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--officecli-qa",
        action="store_true",
        help="生成后使用 OfficeCLI 做 OpenXML 校验、问题扫描和结构统计",
    )
    parser.add_argument(
        "--officecli-render",
        action="store_true",
        help="OfficeCLI QA 时额外渲染整套 PPT 联系表",
    )
    parser.add_argument(
        "--officecli-render-mode",
        choices=("auto", "html", "native"),
        default="html",
        help="OfficeCLI 联系表渲染方式",
    )


def add_asset_generation_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--provider", choices=("none", "mock", "openai"), help="覆盖请求中的素材生成提供方")
    parser.add_argument("--model", help="覆盖图片生成模型；OpenAI 默认 gpt-image-2")
    parser.add_argument("--quality", choices=("low", "medium", "high"), help="图片生成质量")
    parser.add_argument("--variants", type=int, choices=(1, 2, 3), help="每个需求生成的候选数量")
    parser.add_argument("--max-items", type=int, help="本批最多生成的素材数量（0-48）")
    parser.add_argument(
        "--no-library-promotion",
        action="store_true",
        help="不把通过 QA 的图标写入可换色 SVG 图标库",
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (RequestValidationError, FileNotFoundError, json.JSONDecodeError, OfficeCliError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
