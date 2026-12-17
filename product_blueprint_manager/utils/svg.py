"""Static SVG profile for technical drawings, rendered at 300 dpi."""

import base64
import math
import re

from lxml import etree

from odoo import _
from odoo.exceptions import ValidationError

_MAX_BYTES = 5 * 1024 * 1024
_SVG = "http://www.w3.org/2000/svg"
_UNITS = {
    "": 1,
    "px": 1,
    "mm": 300 / 25.4,
    "cm": 300 / 2.54,
    "in": 300,
    "pt": 300 / 72,
    "pc": 50,
}
_ELEMENTS = set(
    "svg g defs title desc metadata path line polyline polygon rect circle ellipse "
    "text tspan textPath linearGradient radialGradient stop clipPath mask marker "
    "pattern symbol use "
    # SVG 1.1 font outlines embedded by drawing tools. External font-face-uri
    # remains unsupported. Every descendant and attribute is checked below.
    "font font-face font-face-src font-face-name glyph missing-glyph hkern vkern".split()
)


def _pixels(size, fallback):
    if size is None or size == "100%":
        return fallback
    match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)([a-z]*)", size.strip())
    if not match or match[2] not in _UNITS:
        raise ValidationError(_("Unsupported SVG dimension."))
    return float(match[1]) * _UNITS[match[2]]


def parse_drawing(encoded):
    if len(encoded) > 4 * ((_MAX_BYTES + 2) // 3):
        raise ValidationError(_("SVG exceeds 5 MiB."))
    try:
        raw = base64.b64decode(encoded, validate=True)
        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
            remove_comments=True,
            remove_pis=True,
            remove_blank_text=True,
        )
        root = etree.fromstring(raw, parser=parser)
        view = [
            float(v) for v in root.get("viewBox", "0 0 0 0").replace(",", " ").split()
        ]
    except (ValueError, etree.XMLSyntaxError) as exc:
        raise ValidationError(_("Invalid SVG file.")) from exc
    if (
        len(raw) > _MAX_BYTES
        or root.tag != f"{{{_SVG}}}svg"
        or root.getroottree().docinfo.doctype
        or len(view) != 4
        or not all(math.isfinite(v) for v in view)
    ):
        raise ValidationError(_("Invalid SVG header."))
    width = _pixels(root.get("width"), view[2])
    height = _pixels(root.get("height"), view[3])
    if not (1 <= width <= 8192 and 1 <= height <= 8192 and width * height <= 24000000):
        raise ValidationError(_("Invalid SVG dimensions or drawing too large."))
    for node in list(root.iter(f"{{{_SVG}}}metadata")):
        node.getparent().remove(node)
    for node in root.iter():
        tag = etree.QName(node)
        if tag.namespace != _SVG or tag.localname not in _ELEMENTS:
            raise ValidationError(_("Unsupported SVG element: %s", tag.localname))
        for key, value in node.attrib.items():
            name = etree.QName(key).localname.lower()
            if name.startswith("on") or name in {"base", "src"}:
                raise ValidationError(_("Unsupported SVG attribute: %s", name))
            if name == "href" and not re.fullmatch(r"#[\w.:-]+", value):
                raise ValidationError(_("SVG references must be local."))
            if name == "style" and re.search(
                r"(?:^|;)\s*(width|height)\s*:", value, re.I
            ):
                raise ValidationError(_("Use SVG width and height attributes."))
            clean = re.sub(r"url\(\s*#[\w.:-]+\s*\)", "", value, flags=re.I)
            if re.search(r"url\s*\(|@import|javascript:|/\*|\\", clean, re.I):
                raise ValidationError(_("Unsupported SVG resource."))
    return root, (round(width), round(height))
