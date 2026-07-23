from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


CONTENT_TYPES_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
CORE_PROPS_TYPE = "application/vnd.openxmlformats-package.core-properties+xml"


def repair_pptx_content_types(pptx_path: str | Path) -> None:
    """Normalize content types for better PowerPoint compatibility."""
    pptx = Path(pptx_path)
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        extracted = temp_path / "pkg"
        extracted.mkdir()

        with zipfile.ZipFile(pptx, "r") as source:
            source.extractall(extracted)

        content_types = extracted / "[Content_Types].xml"
        tree = ET.parse(content_types)
        root = tree.getroot()
        ns = {"ct": CONTENT_TYPES_NS}

        xml_default = None
        for item in root.findall("ct:Default", ns):
            if item.attrib.get("Extension") == "xml":
                xml_default = item
                break
        if xml_default is None:
            xml_default = ET.SubElement(root, f"{{{CONTENT_TYPES_NS}}}Default")
            xml_default.set("Extension", "xml")
        xml_default.set("ContentType", "application/xml")

        has_core_override = any(
            item.attrib.get("PartName") == "/docProps/core.xml"
            for item in root.findall("ct:Override", ns)
        )
        if not has_core_override:
            override = ET.SubElement(root, f"{{{CONTENT_TYPES_NS}}}Override")
            override.set("PartName", "/docProps/core.xml")
            override.set("ContentType", CORE_PROPS_TYPE)

        ET.register_namespace("", CONTENT_TYPES_NS)
        tree.write(content_types, encoding="utf-8", xml_declaration=True)

        repaired = temp_path / "repaired.pptx"
        with zipfile.ZipFile(repaired, "w", compression=zipfile.ZIP_DEFLATED) as target:
            for file_path in sorted(path for path in extracted.rglob("*") if path.is_file()):
                target.write(file_path, file_path.relative_to(extracted).as_posix())

        shutil.copyfile(repaired, pptx)
