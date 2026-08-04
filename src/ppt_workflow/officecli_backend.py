from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


OFFICECLI_ENV = "PPT_WORKFLOW_OFFICECLI"


class OfficeCliError(RuntimeError):
    """Raised when OfficeCLI is missing or returns an invalid result."""


def resolve_officecli_executable() -> Path | None:
    explicit = os.environ.get(OFFICECLI_ENV)
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return candidate.resolve()

    candidates: list[Path] = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    app_data = os.environ.get("APPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "OfficeCli" / "officecli.exe")
    if app_data:
        candidates.append(Path(app_data) / "npm" / "officecli.cmd")
    candidates.extend(
        [
            Path.home() / ".local" / "bin" / "officecli",
            Path.home() / "bin" / "officecli",
        ]
    )
    installed = next((candidate.resolve() for candidate in candidates if candidate.is_file()), None)
    if installed:
        return installed

    for name in ("officecli.exe", "officecli", "officecli.cmd"):
        discovered = shutil.which(name)
        if discovered:
            return Path(discovered).resolve()
    return None


def build_officecli_command(executable: Path, *args: str) -> list[str]:
    if os.name == "nt" and executable.suffix.lower() in {".cmd", ".bat"}:
        command_shell = os.environ.get("COMSPEC", "cmd.exe")
        return [command_shell, "/d", "/s", "/c", str(executable), *args]
    return [str(executable), *args]


def officecli_version(executable: Path) -> str:
    completed = _run(executable, "--version")
    return completed.stdout.strip() or completed.stderr.strip() or "unknown"


def run_officecli_json(
    executable: Path,
    *args: str,
    allow_plain_path: bool = False,
) -> dict[str, Any]:
    completed = _run(executable, *args)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raw_output = completed.stdout.strip()
        try:
            plain_path_exists = bool(raw_output) and Path(raw_output).is_file()
        except OSError:
            plain_path_exists = False
        if allow_plain_path and plain_path_exists:
            return {
                "success": True,
                "data": raw_output,
                "message": raw_output,
                "compatibility": "plain-path-output",
            }
        raise OfficeCliError(
            f"OfficeCLI 未返回有效 JSON：{raw_output or completed.stderr.strip()}"
        ) from exc
    if not isinstance(payload, dict):
        raise OfficeCliError("OfficeCLI JSON 输出必须是对象。")
    if payload.get("success") is False:
        detail = payload.get("message") or payload.get("error") or payload
        raise OfficeCliError(f"OfficeCLI 执行失败：{detail}")
    return payload


def audit_pptx(
    pptx_path: Path,
    *,
    output_dir: Path | None = None,
    render_contact_sheet: bool = False,
    render_mode: str = "html",
) -> dict[str, Any]:
    pptx_path = pptx_path.resolve()
    if not pptx_path.is_file():
        raise FileNotFoundError(pptx_path)
    if pptx_path.suffix.lower() != ".pptx":
        raise OfficeCliError(f"OfficeCLI PPT 审计只接受 .pptx：{pptx_path}")
    if render_mode not in {"auto", "html", "native"}:
        raise OfficeCliError("render_mode 必须是 auto、html 或 native。")

    executable = resolve_officecli_executable()
    if not executable:
        raise OfficeCliError(
            f"未找到 OfficeCLI。请安装后重试，或通过 {OFFICECLI_ENV} 指定可执行文件。"
        )

    validation = run_officecli_json(executable, "validate", str(pptx_path), "--json")
    issues = run_officecli_json(executable, "view", str(pptx_path), "issues", "--json")
    stats = run_officecli_json(executable, "view", str(pptx_path), "stats", "--json")
    issue_data = issues.get("data") if isinstance(issues.get("data"), dict) else {}
    issue_count = int(issue_data.get("count", 0))

    result: dict[str, Any] = {
        "schema_version": 1,
        "passes": bool(validation.get("success", True)) and issue_count == 0,
        "file": str(pptx_path),
        "officecli": {
            "path": str(executable),
            "version": officecli_version(executable),
        },
        "validation": validation,
        "issues": issues,
        "issue_count": issue_count,
        "stats": stats,
        "contact_sheet": None,
    }

    if render_contact_sheet:
        if output_dir is None:
            raise OfficeCliError("渲染联系表时必须提供 output_dir。")
        output_dir = output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        contact_sheet = output_dir / "officecli-contact-sheet.png"
        preview = run_officecli_json(
            executable,
            "view",
            str(pptx_path),
            "screenshot",
            "--grid",
            "auto",
            "--render",
            render_mode,
            "--out",
            str(contact_sheet),
            "--json",
            allow_plain_path=True,
        )
        result["contact_sheet"] = str(contact_sheet)
        result["preview"] = preview

    return result


def _run(executable: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.setdefault("OFFICECLI_NO_AUTO_RESIDENT", "1")
    try:
        completed = subprocess.run(
            build_officecli_command(executable, *args),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=env,
            timeout=120,
        )
    except subprocess.TimeoutExpired as exc:
        raise OfficeCliError("OfficeCLI 命令在 120 秒内未完成。") from exc
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or f"exit {completed.returncode}"
        raise OfficeCliError(f"OfficeCLI 命令失败：{detail}")
    return completed
