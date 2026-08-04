from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


SUPPORTED_EXTENSIONS = {".svg", ".png", ".jpg", ".jpeg", ".webp"}


def build_manifest(
    icon_dir: Path,
    *,
    source: str,
    license_name: str,
    default_domain: str,
) -> dict[str, Any]:
    icon_dir = icon_dir.resolve()
    icons = []
    for path in sorted(icon_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        relative = path.relative_to(icon_dir)
        tokens = tokenize(" ".join(relative.with_suffix("").parts))
        domain = relative.parts[0] if len(relative.parts) > 1 else default_domain
        icons.append(
            {
                "id": slugify(relative.with_suffix("").as_posix()),
                "name": path.stem,
                "path": relative.as_posix(),
                "format": path.suffix.lower().lstrip("."),
                "domain": domain,
                "style": infer_style(tokens),
                "tags": sorted(tokens),
                "source": source,
                "license": license_name,
                "sha256": file_sha256(path),
            }
        )
    return {
        "schema_version": 1,
        "root": str(icon_dir),
        "icon_count": len(icons),
        "icons": icons,
    }


def tokenize(value: str) -> set[str]:
    normalized = value.lower().replace("\\", " ").replace("/", " ")
    tokens = set(re.findall(r"[\u4e00-\u9fff]+|[a-z0-9]+", normalized))
    expanded = set(tokens)
    for token in tokens:
        expanded.update(part for part in re.split(r"[-_]+", token) if part)
    return {token for token in expanded if token}


def infer_style(tokens: set[str]) -> str:
    for style in ("outline", "filled", "duotone", "flat", "line", "solid"):
        if style in tokens:
            return style
    return "unspecified"


def slugify(value: str) -> str:
    value = value.lower().replace("\\", "-").replace("/", "-")
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff-]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-") or "icon"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a searchable icon-pack manifest.")
    parser.add_argument("icon_dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", default="user_provided")
    parser.add_argument("--license", dest="license_name", default="user_owned_or_unknown")
    parser.add_argument("--domain", default="general")
    args = parser.parse_args()

    if not args.icon_dir.is_dir():
        parser.error(f"icon directory not found: {args.icon_dir}")
    manifest = build_manifest(
        args.icon_dir,
        source=args.source,
        license_name=args.license_name,
        default_domain=args.domain,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "icon_count": manifest["icon_count"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
