from __future__ import annotations

import re
import xml.etree.ElementTree as ET

_BLOCKED_TAGS = {
    "script",
    "iframe",
    "object",
    "embed",
    "foreignobject",
    "audio",
    "video",
    "applet",
    "meta",
    "link",
}

_SAFE_HREF_RE = re.compile(r"^\s*(#[A-Za-z0-9_.:-]+)\s*$")
_UNSAFE_STYLE_RE = re.compile(r"(javascript:|expression\s*\(|url\s*\(\s*['\"]?\s*(?!#))", re.IGNORECASE)


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1].lower()
    return tag.lower()


def _sanitize_element(elem: ET.Element) -> None:
    # Remove dangerous child elements recursively
    for child in list(elem):
        if _local_name(child.tag) in _BLOCKED_TAGS:
            elem.remove(child)
        else:
            _sanitize_element(child)

    # Strip event handlers and unsafe href/style attributes
    for attr in list(elem.attrib.keys()):
        attr_lower = _local_name(attr)
        val = elem.attrib[attr]
        if attr_lower.startswith("on"):
            del elem.attrib[attr]
        elif attr_lower in ("href", "xlink:href"):
            if not _SAFE_HREF_RE.match(val or ""):
                del elem.attrib[attr]
        elif attr_lower == "style":
            if _UNSAFE_STYLE_RE.search(val or ""):
                del elem.attrib[attr]


def sanitize_svg(raw_svg: str | None) -> str | None:
    """Validate and sanitize an inline SVG string. Returns None if empty."""
    if raw_svg is None or not raw_svg.strip():
        return None

    cleaned = raw_svg.strip()
    # Strip optional XML declaration / DOCTYPE safely before parsing
    cleaned = re.sub(r"<\?xml[^>]*\?>", "", cleaned, flags=re.IGNORECASE).strip()
    if re.search(r"<!DOCTYPE|<!ENTITY", cleaned, flags=re.IGNORECASE):
        raise ValueError("SVG diagrams must not contain DOCTYPE or ENTITY declarations.")

    try:
        ET.register_namespace("", "http://www.w3.org/2000/svg")
        root = ET.fromstring(cleaned)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid SVG XML: {exc}") from exc

    if _local_name(root.tag) != "svg":
        raise ValueError("Diagram must have an <svg> root element.")

    _sanitize_element(root)

    # Ensure responsive viewBox if width/height provided without viewBox
    if "viewBox" not in root.attrib and "viewbox" not in {k.lower() for k in root.attrib}:
        w = re.sub(r"[^0-9.]", "", root.attrib.get("width", ""))
        h = re.sub(r"[^0-9.]", "", root.attrib.get("height", ""))
        if w and h:
            root.attrib["viewBox"] = f"0 0 {w} {h}"

    return ET.tostring(root, encoding="unicode")
