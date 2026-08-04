from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from ppt_workflow import officecli_backend


class OfficeCliBackendTests(unittest.TestCase):
    def test_official_windows_binary_is_preferred_over_npm_wrapper(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            local_app_data = Path(temp_dir) / "local"
            app_data = Path(temp_dir) / "roaming"
            executable = local_app_data / "OfficeCli" / "officecli.exe"
            wrapper = app_data / "npm" / "officecli.cmd"
            executable.parent.mkdir(parents=True)
            wrapper.parent.mkdir(parents=True)
            executable.write_bytes(b"")
            wrapper.write_bytes(b"")
            with (
                patch.dict(
                    os.environ,
                    {"LOCALAPPDATA": str(local_app_data), "APPDATA": str(app_data)},
                    clear=False,
                ),
                patch.object(officecli_backend.shutil, "which", return_value=str(wrapper)),
            ):
                resolved = officecli_backend.resolve_officecli_executable()

        self.assertEqual(resolved, executable.resolve())

    def test_windows_cmd_wrapper_uses_command_shell(self) -> None:
        executable = Path("C:/tools/officecli.cmd")
        command = officecli_backend.build_officecli_command(executable, "--version")
        self.assertEqual(command[1:4], ["/d", "/s", "/c"])
        self.assertEqual(command[-2:], [str(executable), "--version"])

    def test_clean_pptx_passes_and_renders_contact_sheet(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pptx = root / "deck.pptx"
            pptx.write_bytes(b"pptx")
            executable = root / "officecli.exe"
            executable.write_bytes(b"")
            responses = [
                {"success": True, "data": "Validation passed"},
                {"success": True, "data": {"count": 0, "issues": []}},
                {"success": True, "data": {"slides": 3, "totalShapes": 21}},
                {"success": True, "data": str(root / "qa" / "officecli-contact-sheet.png")},
            ]
            with (
                patch.object(officecli_backend, "resolve_officecli_executable", return_value=executable),
                patch.object(officecli_backend, "officecli_version", return_value="1.0.143"),
                patch.object(officecli_backend, "run_officecli_json", side_effect=responses) as runner,
            ):
                result = officecli_backend.audit_pptx(
                    pptx,
                    output_dir=root / "qa",
                    render_contact_sheet=True,
                )

        self.assertTrue(result["passes"])
        self.assertEqual(result["issue_count"], 0)
        self.assertEqual(result["stats"]["data"]["slides"], 3)
        self.assertTrue(str(result["contact_sheet"]).endswith("officecli-contact-sheet.png"))
        self.assertEqual(runner.call_count, 4)

    def test_reported_issues_fail_the_audit(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            pptx = root / "deck.pptx"
            pptx.write_bytes(b"pptx")
            executable = root / "officecli.exe"
            executable.write_bytes(b"")
            responses = [
                {"success": True, "data": "Validation passed"},
                {
                    "success": True,
                    "data": {"count": 1, "issues": [{"type": "low_contrast"}]},
                },
                {"success": True, "data": {"slides": 1}},
            ]
            with (
                patch.object(officecli_backend, "resolve_officecli_executable", return_value=executable),
                patch.object(officecli_backend, "officecli_version", return_value="1.0.143"),
                patch.object(officecli_backend, "run_officecli_json", side_effect=responses),
            ):
                result = officecli_backend.audit_pptx(pptx)

        self.assertFalse(result["passes"])
        self.assertEqual(result["issue_count"], 1)

    def test_non_pptx_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            docx = Path(temp_dir) / "report.docx"
            docx.write_bytes(b"docx")
            with self.assertRaises(officecli_backend.OfficeCliError):
                officecli_backend.audit_pptx(docx)

    def test_screenshot_accepts_plain_path_compatibility_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            screenshot = Path(temp_dir) / "preview.png"
            screenshot.write_bytes(b"png")
            executable = Path(temp_dir) / "officecli.cmd"
            executable.write_bytes(b"")
            completed = CompletedProcess(
                args=[],
                returncode=0,
                stdout=str(screenshot),
                stderr="",
            )
            with patch.object(officecli_backend, "_run", return_value=completed):
                result = officecli_backend.run_officecli_json(
                    executable,
                    "view",
                    "deck.pptx",
                    "screenshot",
                    "--json",
                    allow_plain_path=True,
                )

        self.assertTrue(result["success"])
        self.assertEqual(result["compatibility"], "plain-path-output")


if __name__ == "__main__":
    unittest.main()
