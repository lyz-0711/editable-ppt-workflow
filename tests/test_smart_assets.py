from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ppt_workflow.smart_assets import (
    bind_reused_assets,
    execute_asset_pipeline,
    route_deck_assets,
    search_icon_manifest,
)


def base_plan(layout: str = "tech_stack_cards", claim: str = "量子排班引擎") -> dict:
    return {
        "deck": {"topic": "智能实习匹配系统", "audience": "产品评审"},
        "style_system": {"accent": "#087F78", "accent2": "#6D5DFB"},
        "slides": [
            {
                "slide_number": 1,
                "layout": layout,
                "title": "核心能力",
                "claim": claim,
                "bullets": ["能力一", "能力二"],
                "asset_choices": [],
            }
        ],
    }


class SmartAssetRoutingTests(unittest.TestCase):
    def test_manifest_search_prefers_themeable_svg(self) -> None:
        manifest = {
            "icons": [
                {
                    "id": "ai-chip",
                    "name": "ai chip",
                    "category": "ai",
                    "tags": ["人工智能", "模型", "ai"],
                    "status": "active",
                    "tier": "core",
                    "use_count": 10,
                    "path": "images/ai-chip.png",
                    "themeable_svg": "themeable/ai-chip.svg",
                }
            ]
        }
        result = search_icon_manifest(manifest, "人工智能模型", topn=1)
        self.assertEqual(result[0]["preferred_path"], "themeable/ai-chip.svg")
        self.assertTrue(result[0]["recolorable"])

    def test_local_asset_is_bound_before_generation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "themeable").mkdir()
            (root / "themeable" / "matching.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><path fill="#087F78" d="M0 0h10v10H0z"/></svg>',
                encoding="utf-8",
            )
            manifest = {
                "icons": [
                    {
                        "id": "matching",
                        "name": "matching",
                        "category": "career",
                        "tags": ["匹配", "推荐", "matching"],
                        "status": "active",
                        "tier": "reusable",
                        "use_count": 3,
                        "path": "images/matching.png",
                        "themeable_svg": "themeable/matching.svg",
                    }
                ]
            }
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            plan = base_plan(claim="智能岗位匹配与推荐")
            request = {"topic": "智能实习匹配系统", "icon_library_manifest": str(manifest_path)}
            asset_plan = route_deck_assets(plan, request)
            bind_reused_assets(plan, asset_plan)
            self.assertTrue(any(item["action"] == "reuse" for item in asset_plan["slides"][0]["assets"]))
            self.assertEqual(Path(plan["slides"][0]["asset_choices"][0]["path"]).suffix, ".svg")

    def test_phone_flow_never_requests_fake_screenshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "manifest.json"
            manifest_path.write_text('{"icons": []}', encoding="utf-8")
            plan = base_plan(layout="phone_flow", claim="用户提交简历后查看匹配结果")
            request = {"topic": "智能实习匹配系统", "icon_library_manifest": str(manifest_path)}
            asset_plan = route_deck_assets(plan, request)
            actions = {item["action"] for item in asset_plan["slides"][0]["assets"]}
            self.assertEqual(actions, {"native_wireframe"})
            self.assertEqual(asset_plan["generation_requests"], [])


class SmartAssetPipelineTests(unittest.TestCase):
    def test_mock_generation_passes_qa_and_promotes_to_svg_library(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            library = root / "icon-library"
            library.mkdir()
            manifest_path = library / "manifest.json"
            manifest_path.write_text(
                json.dumps({"schema_version": 2, "root": ".", "icons": []}),
                encoding="utf-8",
            )
            plan = base_plan()
            request = {
                "topic": "智能实习匹配系统",
                "icon_library_manifest": str(manifest_path),
                "asset_generation_provider": "mock",
                "asset_generation_variants": 2,
                "asset_generation_max_items": 1,
                "asset_batch_id": "unit-test-smart-assets",
            }
            result = execute_asset_pipeline(plan, request, root / "run", provider_name="mock")
            self.assertEqual(result["generation_report"]["approved_count"], 1)
            self.assertEqual(result["promotion"]["imported_count"], 1)
            self.assertEqual(result["bindings"]["bound_count"], 1)
            choice = plan["slides"][0]["asset_choices"][0]
            self.assertTrue(choice["recolorable"])
            self.assertEqual(Path(choice["path"]).suffix, ".svg")
            self.assertTrue(Path(choice["path"]).exists())
            self.assertTrue((root / "run" / "generation-contact-sheet.png").exists())


if __name__ == "__main__":
    unittest.main()
