from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from importlib.resources import as_file, files
from pathlib import Path
from typing import Iterator

from .officecli_backend import resolve_officecli_executable, officecli_version


NODE_ENV = "PPT_WORKFLOW_NODE"
ARTIFACT_TOOL_ENV = "PPT_WORKFLOW_ARTIFACT_TOOL"


@dataclass(frozen=True)
class RuntimeCheck:
    name: str
    ok: bool
    detail: str
    required: bool = True

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "ok": self.ok,
            "detail": self.detail,
            "required": self.required,
        }


def resolve_node_executable() -> Path | None:
    explicit = os.environ.get(NODE_ENV)
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return candidate.resolve()

    discovered = shutil.which("node")
    if discovered:
        return Path(discovered).resolve()

    cache_root = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "node"
    candidates = [
        cache_root / "bin" / "node.exe",
        cache_root / "bin" / "node",
    ]
    return next((candidate.resolve() for candidate in candidates if candidate.is_file()), None)


def renderer_resource() -> Iterator[Path]:
    resource = files("ppt_workflow").joinpath("render_plan_deck.mjs")
    return as_file(resource)


def build_renderer_command(node: Path, renderer: Path, plan_path: Path, output_dir: Path) -> list[str]:
    return [
        str(node),
        str(renderer),
        "--plan",
        str(plan_path),
        "--out-dir",
        str(output_dir),
    ]


def find_artifact_tool_hint() -> Path | None:
    explicit = os.environ.get(ARTIFACT_TOOL_ENV)
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return candidate.resolve()

    project_root = Path(__file__).resolve().parents[2]
    search_roots = [Path.cwd(), project_root]
    local_candidates = [
        root / "node_modules" / "@oai" / "artifact-tool" / "dist" / filename
        for root in search_roots
        for filename in ("artifact_tool.mjs", "index.mjs")
    ]
    return next((candidate.resolve() for candidate in local_candidates if candidate.is_file()), None)


def run_runtime_checks(
    skip_artifact_tool: bool = False,
    require_officecli: bool = False,
) -> list[RuntimeCheck]:
    checks: list[RuntimeCheck] = []
    node = resolve_node_executable()
    if not node:
        checks.append(
            RuntimeCheck(
                "node",
                False,
                f"未找到 Node.js；请安装 Node.js，或设置 {NODE_ENV}。",
            )
        )
    else:
        completed = subprocess.run(
            [str(node), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        detail = completed.stdout.strip() or completed.stderr.strip() or str(node)
        checks.append(RuntimeCheck("node", completed.returncode == 0, detail))

    with renderer_resource() as renderer:
        checks.append(RuntimeCheck("renderer", renderer.is_file(), str(renderer)))
        if node and renderer.is_file():
            completed = subprocess.run(
                [str(node), "--check", str(renderer)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            detail = completed.stderr.strip() or "JavaScript 语法检查通过"
            checks.append(RuntimeCheck("renderer-syntax", completed.returncode == 0, detail))

    artifact_hint = find_artifact_tool_hint()
    if skip_artifact_tool:
        checks.append(RuntimeCheck("artifact-tool", True, "已跳过依赖检查", required=False))
    else:
        checks.append(
            RuntimeCheck(
                "artifact-tool",
                artifact_hint is not None,
                str(artifact_hint)
                if artifact_hint
                else (
                    "未找到 @oai/artifact-tool。请在当前项目的 node_modules 中安装/链接它，"
                    f"或把 artifact_tool.mjs 的路径写入 {ARTIFACT_TOOL_ENV}。"
                ),
            )
        )

    officecli = resolve_officecli_executable()
    if officecli:
        try:
            detail = f"{officecli_version(officecli)} ({officecli})"
            checks.append(RuntimeCheck("officecli", True, detail, required=require_officecli))
        except (RuntimeError, subprocess.SubprocessError) as exc:
            checks.append(RuntimeCheck("officecli", False, str(exc), required=require_officecli))
    else:
        checks.append(
            RuntimeCheck(
                "officecli",
                False,
                "未找到 OfficeCLI；可选安装后用于 PPTX 结构审计、问题扫描和无 Office 预览。",
                required=require_officecli,
            )
        )
    return checks


def required_checks_pass(checks: list[RuntimeCheck]) -> bool:
    return all(check.ok for check in checks if check.required)
