from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "image-to-editable-ppt-reconstruction" / "scripts" / "manage_icon_library.py"


def load_manager():
    spec = importlib.util.spec_from_file_location("manage_icon_library", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


manager = load_manager()


class IconLibraryManagerTests(unittest.TestCase):
    def test_ingest_deduplicates_and_usage_promotes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            first = root / "first"
            second = root / "second"
            library = root / "library"
            first.mkdir()
            second.mkdir()
            svg = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"></svg>'
            (first / "ai-chip-outline.svg").write_text(svg, encoding="utf-8")
            (second / "chip-copy.svg").write_text(svg, encoding="utf-8")

            one = manager.ingest_icons(
                first,
                library,
                category="ai-hardware",
                source_label="batch-one",
                license_name="user-owned",
            )
            two = manager.ingest_icons(
                second,
                library,
                category="ai-hardware",
                source_label="batch-two",
                license_name="user-owned",
            )
            icon_id = one["imported_ids"][0]
            reusable = manager.apply_usage(library, [icon_id], 3)
            core = manager.apply_usage(library, [icon_id], 5)
            validation = manager.validate_library(library)

            self.assertEqual(one["imported_count"], 1)
            self.assertEqual(two["duplicate_count"], 1)
            self.assertEqual(reusable["updated"][0]["tier"], "reusable")
            self.assertEqual(core["updated"][0]["tier"], "core")
            self.assertTrue(validation["valid"])

    def test_cleanup_is_dry_run_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            library = root / "library"
            source.mkdir()
            (source / "clock.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"></svg>',
                encoding="utf-8",
            )
            manager.ingest_icons(
                source,
                library,
                category="general",
                source_label="old-batch",
                license_name="user-owned",
            )
            manifest_path = library / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["icons"][0]["imported_at"] = "2020-01-01T00:00:00Z"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = manager.cleanup_candidates(library)
            icon_path = library / manifest["icons"][0]["path"]

            self.assertEqual(result["mode"], "dry_run")
            self.assertEqual(result["candidate_count"], 1)
            self.assertTrue(icon_path.exists())

    def test_themeable_variant_is_real_svg_path(self) -> None:
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            library = root / "library"
            source.mkdir()
            image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.ellipse((8, 8, 56, 56), fill=(8, 127, 120, 255))
            draw.ellipse((22, 22, 42, 42), fill=(255, 255, 255, 255))
            image.save(source / "ring.png")
            manager.ingest_icons(
                source,
                library,
                category="general",
                source_label="theme-test",
                license_name="user-owned",
            )

            generated = manager.make_themeable_variants(library, default_color="#6D5DFB")
            preview = manager.build_themeable_preview_html(library)
            validation = manager.validate_library(library)
            manifest = json.loads((library / "manifest.json").read_text(encoding="utf-8"))
            svg = (library / manifest["icons"][0]["themeable_svg"]).read_text(encoding="utf-8")
            html = Path(preview["output"]).read_text(encoding="utf-8")

            self.assertEqual(generated["generated_count"], 1)
            self.assertIn("<path", svg)
            self.assertNotIn("<image", svg)
            self.assertIn('fill="#6D5DFB"', svg)
            self.assertIn("#FF6A00", html)
            self.assertTrue(validation["valid"])
            self.assertEqual(validation["themeable_icon_count"], 1)


if __name__ == "__main__":
    unittest.main()
