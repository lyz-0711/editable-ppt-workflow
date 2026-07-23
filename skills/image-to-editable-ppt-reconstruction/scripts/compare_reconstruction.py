from __future__ import annotations

import argparse
import json
from pathlib import Path


def compare_images(source_path: Path, preview_path: Path) -> dict[str, object]:
    try:
        from PIL import Image, ImageChops, ImageFilter, ImageStat
    except ImportError as exc:
        raise RuntimeError("Pillow is required. Install with: python -m pip install 'editable-ppt-workflow[qa]'") from exc

    with Image.open(source_path) as source_image, Image.open(preview_path) as preview_image:
        source = source_image.convert("RGB")
        original_preview_size = preview_image.size
        preview = preview_image.convert("RGB")
        size_match = source.size == preview.size
        if not size_match:
            preview = preview.resize(source.size, Image.Resampling.LANCZOS)

        pixel_difference = ImageChops.difference(source, preview)
        pixel_mean = sum(ImageStat.Stat(pixel_difference).mean) / 3
        pixel_similarity = max(0.0, 1.0 - pixel_mean / 255.0)

        source_edges = source.convert("L").filter(ImageFilter.FIND_EDGES)
        preview_edges = preview.convert("L").filter(ImageFilter.FIND_EDGES)
        edge_difference = ImageChops.difference(source_edges, preview_edges)
        edge_mean = ImageStat.Stat(edge_difference).mean[0]
        edge_similarity = max(0.0, 1.0 - edge_mean / 255.0)

        return {
            "source_size": list(source.size),
            "preview_size": list(original_preview_size),
            "size_match": size_match,
            "pixel_similarity": round(pixel_similarity, 4),
            "edge_similarity": round(edge_similarity, 4),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare a source slide image with a reconstructed preview.")
    parser.add_argument("source", type=Path)
    parser.add_argument("preview", type=Path)
    parser.add_argument("--pixel-threshold", type=float, default=0.75)
    parser.add_argument("--edge-threshold", type=float, default=0.60)
    parser.add_argument("--strict-size", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    metrics = compare_images(args.source, args.preview)
    passes = (
        metrics["pixel_similarity"] >= args.pixel_threshold
        and metrics["edge_similarity"] >= args.edge_threshold
        and (metrics["size_match"] or not args.strict_size)
    )
    result = {
        "passes": passes,
        "thresholds": {
            "pixel_similarity": args.pixel_threshold,
            "edge_similarity": args.edge_threshold,
            "strict_size": args.strict_size,
        },
        **metrics,
        "note": "Similarity scores are triage signals; full-size visual inspection remains required.",
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if passes else 1


if __name__ == "__main__":
    raise SystemExit(main())
