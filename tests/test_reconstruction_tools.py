from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "image-to-editable-ppt-reconstruction"


def load_script(name: str):
    path = SKILL / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validator = load_script("validate_reconstruction_plan")
icon_builder = load_script("build_icon_manifest")
icon_search = load_script("search_icon_pack")
image_compare = load_script("compare_reconstruction")


class ReconstructionPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        example = SKILL / "assets" / "reconstruction-plan.example.json"
        self.plan = json.loads(example.read_text(encoding="utf-8"))

    def test_example_plan_passes(self) -> None:
        self.assertEqual(validator.validate_plan(self.plan), [])

    def test_duplicate_id_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.plan)
        invalid["elements"][1]["id"] = invalid["elements"][0]["id"]
        issues = validator.validate_plan(invalid)
        self.assertTrue(any("duplicate id" in issue["message"] for issue in issues))

    def test_full_slide_bitmap_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.plan)
        invalid["elements"].append(
            {
                "id": "flattened-slide",
                "type": "image",
                "role": "slide",
                "bbox": {"x": 0, "y": 0, "width": 1600, "height": 900},
                "z_index": 99,
                "editable": False,
                "confidence": 1.0,
                "status": "resolved",
                "reconstruction": "source_asset",
            }
        )
        issues = validator.validate_plan(invalid)
        self.assertTrue(any("full-slide bitmap" in issue["message"] for issue in issues))


class IconManifestTests(unittest.TestCase):
    def test_manifest_and_search_reuse_local_icon(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            icon_root = Path(temp_dir) / "icons"
            industrial = icon_root / "industrial"
            industrial.mkdir(parents=True)
            (industrial / "ai-chip-outline.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"></svg>',
                encoding="utf-8",
            )
            manifest = icon_builder.build_manifest(
                icon_root,
                source="user-owned",
                license_name="internal-use",
                default_domain="general",
            )
            results = icon_search.search_icons(manifest, "AI chip", topn=3)

        self.assertEqual(manifest["icon_count"], 1)
        self.assertEqual(results[0]["path"], "industrial/ai-chip-outline.svg")
        self.assertEqual(results[0]["style"], "outline")

    def test_search_skips_quarantined_icons(self) -> None:
        manifest = {
            "icons": [
                {"id": "active-shield", "name": "shield", "tags": ["security"], "status": "active"},
                {"id": "bad-shield", "name": "shield", "tags": ["security"], "status": "quarantined"},
            ]
        }
        results = icon_search.search_icons(manifest, "security shield", topn=5)

        self.assertEqual([item["id"] for item in results], ["active-shield"])

    def test_search_prefers_themeable_svg(self) -> None:
        manifest = {
            "icons": [
                {
                    "id": "theme-shield",
                    "name": "shield",
                    "path": "images/shield.png",
                    "format": "png",
                    "themeable_svg": "themeable/shield.svg",
                    "tags": ["security"],
                }
            ]
        }
        result = icon_search.search_icons(manifest, "security", topn=1)[0]

        self.assertEqual(result["preferred_path"], "themeable/shield.svg")
        self.assertEqual(result["preferred_format"], "svg")
        self.assertTrue(result["recolorable"])


class ReconstructionComparisonTests(unittest.TestCase):
    def test_identical_images_score_one(self) -> None:
        from PIL import Image

        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "source.png"
            preview = Path(temp_dir) / "preview.png"
            image = Image.new("RGB", (64, 36), "#315EAA")
            image.save(source)
            image.save(preview)
            result = image_compare.compare_images(source, preview)

        self.assertTrue(result["size_match"])
        self.assertEqual(result["pixel_similarity"], 1.0)
        self.assertEqual(result["edge_similarity"], 1.0)


if __name__ == "__main__":
    unittest.main()
