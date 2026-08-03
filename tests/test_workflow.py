from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ppt_workflow.planner import build_deck_plan
from ppt_workflow.request_validation import RequestValidationError, resolve_request_paths, validate_request
from ppt_workflow.officecli_backend import OFFICECLI_ENV, resolve_officecli_executable
from ppt_workflow.runtime import renderer_resource, resolve_node_executable


ROOT = Path(__file__).resolve().parents[1]


class RequestValidationTests(unittest.TestCase):
    def test_example_request_is_valid(self) -> None:
        request = json.loads((ROOT / "examples" / "deck_request.example.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_request(request), request)

    def test_invalid_slide_count_is_rejected(self) -> None:
        with self.assertRaises(RequestValidationError):
            validate_request({"topic": "测试", "audience": "评委", "slide_count": 2})

    def test_unknown_deck_type_is_rejected(self) -> None:
        with self.assertRaises(RequestValidationError):
            validate_request({"topic": "测试", "audience": "评委", "deck_type": "unknown"})

    def test_relative_paths_are_resolved_from_request_directory(self) -> None:
        base = ROOT / "examples"
        resolved = resolve_request_paths(
            {
                "topic": "测试",
                "audience": "评委",
                "output_dir": "../outputs/test",
                "sources": ["source.docx"],
            },
            base,
        )
        self.assertEqual(Path(resolved["output_dir"]), (ROOT / "outputs" / "test").resolve())
        self.assertEqual(Path(resolved["sources"][0]), (base / "source.docx").resolve())


class PlannerTests(unittest.TestCase):
    def test_generic_product_does_not_inherit_bazi_content(self) -> None:
        request = json.loads((ROOT / "examples" / "deck_request.example.json").read_text(encoding="utf-8"))
        plan = build_deck_plan(validate_request(request))
        serialized = json.dumps(plan, ensure_ascii=False)

        self.assertTrue(plan["qa"]["passes"])
        self.assertEqual(plan["deck"]["slide_count"], 10)
        self.assertNotIn("八字排盘", serialized)
        self.assertNotIn("喜用神", serialized)
        self.assertNotIn("bagua_mark", serialized)
        self.assertNotIn("five_element_marks", serialized)
        self.assertNotIn("国风 UI", serialized)
        self.assertEqual(plan["design_system"]["renderer"], "clean_system")
        self.assertGreaterEqual(plan["qa"]["distinct_text_frames"], 8)

    def test_culture_topic_keeps_specialized_content(self) -> None:
        plan = build_deck_plan(
            {
                "topic": "八字文化小程序",
                "audience": "课程评委",
                "deck_type": "final_exam_defense",
                "slide_count": 12,
            }
        )
        serialized = json.dumps(plan, ensure_ascii=False)
        self.assertIn("八字排盘", serialized)
        self.assertEqual(plan["design_system"]["renderer"], "chinese_culture")


class RuntimeTests(unittest.TestCase):
    def test_explicit_node_path_wins(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            fake_node = Path(temp_dir) / "node.exe"
            fake_node.write_bytes(b"")
            with patch.dict(os.environ, {"PPT_WORKFLOW_NODE": str(fake_node)}, clear=False):
                self.assertEqual(resolve_node_executable(), fake_node.resolve())

    def test_renderer_is_packaged(self) -> None:
        with renderer_resource() as renderer:
            self.assertTrue(renderer.is_file())
            self.assertGreater(renderer.stat().st_size, 1000)

    def test_explicit_officecli_path_wins(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            fake_officecli = Path(temp_dir) / "officecli.exe"
            fake_officecli.write_bytes(b"")
            with patch.dict(os.environ, {OFFICECLI_ENV: str(fake_officecli)}, clear=False):
                self.assertEqual(resolve_officecli_executable(), fake_officecli.resolve())


class SchemaTests(unittest.TestCase):
    def test_schema_is_valid_json_and_matches_supported_examples(self) -> None:
        schema = json.loads((ROOT / "schemas" / "deck_request.schema.json").read_text(encoding="utf-8"))
        deck_types = schema["properties"]["deck_type"]["enum"]
        styles = schema["properties"]["style_profile"]["enum"]
        self.assertIn("product_demo", deck_types)
        self.assertIn("chinese_red_gold_template_db", styles)


if __name__ == "__main__":
    unittest.main()
