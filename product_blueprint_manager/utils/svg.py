"""Static SVG profile for technical drawings, rendered at 300 dpi."""

import base64
import math
import re
from io import BytesIO

import cairosvg
import tinycss2
from tinycss2.color3 import parse_color
from lxml import etree
from PIL import Image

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
    "pattern symbol use style a switch tref image "
    "filter feBlend feFlood feOffset "
    "flowRoot flowRegion flowRegionExclude flowDiv flowPara flowSpan flowLine flowRegionBreak "
    # SVG 1.1 font outlines embedded by drawing tools. External font-face-uri
    # remains unsupported. Every descendant and attribute is checked below.
    "font font-face font-face-src font-face-name glyph missing-glyph hkern vkern".split()
)


# Static object families from Inkscape 1.4.3 src/object/sp-factory.cpp.
# Unsupported paint servers can be left behind in defs by the editor.
# Refuse actual uses instead of printing an incorrect solid fill.
_COMPLEX = set(
    "mesh meshGradient meshPatch meshRow meshgradient meshpatch meshrow "
    "hatch hatchPath hatchpath solidColor solidcolor color-profile "
    "feColorMatrix feComponentTransfer feComposite feConvolveMatrix "
    "feDiffuseLighting feDisplacementMap feDistantLight feFuncA feFuncB "
    "feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode feMorphology "
    "fePointLight feSpecularLighting feSpotLight feTile feTurbulence".split()
)
_KNOWN = _ELEMENTS | _COMPLEX
_EDITOR_NODES = (
    f"{{{_SVG}}}metadata",
    "{http://www.inkscape.org/namespaces/inkscape}*",
    "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}*",
    "{http://inkscape.sourceforge.net/DTD/sodipodi-0.dtd}*",
    "{http://www.corel.com/coreldraw/odm/2003}*",
)
_LOCAL_URL = re.compile(r"""url\(\s*(["']?)#([\w.:-]+)\1\s*\)""", re.I)


def _check_bitmap(value, remaining):
    """CairoSVG accepts nested SVG too. Only allow bounded raster data."""
    header, separator, data = value.partition(",")
    formats = {"data:image/png;base64": "PNG", "data:image/jpeg;base64": "JPEG"}
    fmt = formats.get(header.lower())
    if separator and fmt:
        try:
            raw = base64.b64decode("".join(data.split()), validate=True)
            with Image.open(BytesIO(raw), formats=[fmt]) as img:
                pixels = img.width * img.height
                if pixels <= remaining and (fmt == "PNG" or b"<svg" not in raw):
                    img.verify()
                    return pixels
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            pass
    raise ValidationError(
        _("Embed valid PNG or JPEG images only (24 megapixels total).")
    )


def _check_effects(root, references):
    unsupported = set()
    for node in root.iter():
        name = etree.QName(node).localname
        if name not in _COMPLEX:
            continue
        parent = node
        while parent is not None and parent.tag != f"{{{_SVG}}}defs":
            if parent.get("id") in references:
                unsupported.add(name)
                break
            parent = parent.getparent()
        if parent is None:
            unsupported.add(name)
    if unsupported:
        raise ValidationError(
            _(
                "Flatten these effects in Inkscape before printing: %s",
                ", ".join(sorted(unsupported)),
            )
        )


_PAINT = set(
    "fill fill-rule fill-opacity stroke stroke-width stroke-linecap stroke-linejoin "
    "stroke-dasharray stroke-dashoffset stroke-opacity stroke-miterlimit opacity "
    "font-family font-size font-weight font-style text-anchor letter-spacing "
    "stop-color stop-opacity color clip-path clip-rule mask filter marker-start "
    "marker-mid marker-end visibility display font-stretch word-spacing "
    "paint-order vector-effect text-decoration".split()
)
_CSS_VALUES = {
    "ident",
    "string",
    "number",
    "percentage",
    "dimension",
    "hash",
    "whitespace",
}


def _is_static_color(decl):
    if decl.lower_name not in {"fill", "stroke"}:
        return False
    tokens = [t for t in decl.value if t.type != "whitespace"]
    return (
        len(tokens) == 1
        and tokens[0].type == "function"
        and tokens[0].lower_name in {"rgb", "rgba"}
        and parse_color(tokens[0]) is not None
    )


def _validate_stylesheet(node, font_ids):
    """Allow static class rules and references to embedded SVG fonts only."""
    if len(node) or node.get("type", "text/css").lower() != "text/css":
        raise ValidationError(_("Invalid SVG stylesheet."))
    rules = tinycss2.parse_stylesheet(
        node.text or "", skip_comments=True, skip_whitespace=True
    )
    for rule in rules:
        font = rule.type == "at-rule" and rule.lower_at_keyword == "font-face"
        if font:
            if rule.content is None or tinycss2.serialize(rule.prelude).strip():
                raise ValidationError(_("Invalid SVG font declaration."))
        elif rule.type != "qualified-rule" or not re.fullmatch(
            r"\.[\w-]+(?:\s*,\s*\.[\w-]+)*", tinycss2.serialize(rule.prelude).strip()
        ):
            raise ValidationError(_("Unsupported SVG stylesheet rule."))
        declarations = tinycss2.parse_declaration_list(
            rule.content, skip_comments=True, skip_whitespace=True
        )
        for decl in declarations:
            if decl.type != "declaration":
                raise ValidationError(_("Invalid SVG style declaration."))
            if font and decl.lower_name == "src":
                source = tinycss2.serialize(decl.value).strip()
                match = re.fullmatch(
                    r"""url\(\s*(["']?)#([\w.:-]+)\1\s*\)(?:\s+format\(svg\))?""",
                    source,
                    re.I,
                )
                if not match or match[2] not in font_ids:
                    raise ValidationError(_("SVG fonts must be embedded."))
                continue
            if decl.lower_name in _PAINT and _LOCAL_URL.fullmatch(
                tinycss2.serialize(decl.value).strip()
            ):
                continue
            if _is_static_color(decl):
                continue
            if decl.lower_name not in _PAINT or any(
                token.type not in _CSS_VALUES
                and not (token.type == "literal" and token.value == ",")
                for token in decl.value
            ):
                raise ValidationError(_("Unsupported SVG style: %s", decl.name))


def _pixels(size, fallback):
    if size is None or size == "100%":
        return fallback
    match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)([a-z]*)", size.strip())
    if not match or match[2] not in _UNITS:
        raise ValidationError(_("Unsupported SVG dimension."))
    return float(match[1]) * _UNITS[match[2]]


def _resolve_metadata_text(root):
    """Preserve text explicitly referenced from metadata before removing it."""
    ns = f"{{{_SVG}}}"
    xlink = "{http://www.w3.org/1999/xlink}href"
    targets = {
        "#" + n.get("id"): n
        for meta in root.iter(ns + "metadata")
        for n in meta.iter()
        if n.get("id")
    }
    remaining = _MAX_BYTES
    for ref in root.iter(ns + "tref"):
        source = targets.get(ref.get(xlink, ref.get("href")))
        if source is not None:
            value = "".join(source.itertext())
            remaining -= len(value.encode())
            if remaining < 0:
                raise ValidationError(_("SVG exceeds 5 MiB."))
            ref.tag = ns + "tspan"
            ref.attrib.pop(xlink, None)
            ref.attrib.pop("href", None)
            ref.text = value


def render_png(root, data, width, height):
    """Keep normal scaling unless Cairo cannot measure a flat marker."""
    options = {"dpi": 300, "output_width": width, "output_height": height}
    try:
        return cairosvg.svg2png(bytestring=data, **options)
    except (TypeError, ZeroDivisionError):
        # A horizontal or vertical stop has zero area. Supplying the viewport
        # explicitly avoids division by its bounding box in CairoSVG.
        changed = False
        for marker in root.iter(f"{{{_SVG}}}marker"):
            if marker.get("viewBox") is not None:
                continue
            w = marker.get("markerWidth", "3")
            h = marker.get("markerHeight", "3")
            if all(re.fullmatch(r"[0-9]+(?:[.][0-9]+)?", v) for v in (w, h)):
                marker.set("viewBox", f"0 0 {w} {h}")
                changed = True
        if not changed:
            raise
        return cairosvg.svg2png(bytestring=etree.tostring(root), **options)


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
    _resolve_metadata_text(root)
    for node in list(root.iter(*_EDITOR_NODES)):
        node.getparent().remove(node)
    font_ids = {font.get("id") for font in root.iter(f"{{{_SVG}}}font")}
    unsupported = sorted(
        {
            tag.localname
            for tag in map(etree.QName, root.iter())
            if tag.namespace != _SVG or tag.localname not in _KNOWN
        }
    )
    if unsupported:
        raise ValidationError(
            _("Unsupported SVG elements: %s", ", ".join(unsupported[:12]))
        )
    remaining = 24000000
    references = set()
    for node in root.iter():
        tag = etree.QName(node)
        if tag.localname == "style":
            _validate_stylesheet(node, font_ids)
            references.update(m[2] for m in _LOCAL_URL.finditer(node.text or ""))
        if tag.localname == "a":
            # A printed link is just a group. Never follow its target.
            for key in list(node.attrib):
                if etree.QName(key).localname in {"href", "target", "ping", "download"}:
                    del node.attrib[key]
        if tag.localname == "image" and not any(
            key in node.attrib for key in ("href", "{http://www.w3.org/1999/xlink}href")
        ):
            raise ValidationError(_("Missing embedded SVG image."))
        for key, value in node.attrib.items():
            name = etree.QName(key).localname.lower()
            if name.startswith("on") or name in {"base", "src"}:
                raise ValidationError(_("Unsupported SVG attribute: %s", name))
            if name == "href":
                if tag.localname == "image":
                    remaining -= _check_bitmap(value, remaining)
                    continue
                if not re.fullmatch(r"#[\w.:-]+", value):
                    raise ValidationError(_("SVG references must be local."))
                references.add(value[1:])
            if name == "style" and re.search(
                r"(?:^|;)\s*(width|height)\s*:", value, re.I
            ):
                raise ValidationError(_("Use SVG width and height attributes."))
            references.update(m[2] for m in _LOCAL_URL.finditer(value))
            clean = _LOCAL_URL.sub("", value)
            if re.search(r"url\s*\(|@import|javascript:|/\*|\\", clean, re.I):
                raise ValidationError(_("Unsupported SVG resource."))
    _check_effects(root, references)
    # Cairo rounds the canvas after computing the viewBox transform.
    # Rounding physical units earlier shifts fine strokes on A4 drawings.
    return root, (width, height)


def prepare_flow_text(root):
    """Adapt validated Inkscape text frames in the rendering copy only.

    CairoSVG paints the flowRegion rectangle as artwork and ignores flowPara.
    Preserve explicit paragraphs and spans without drawing the layout geometry.
    """
    ns = f"{{{_SVG}}}"
    flowed = set()
    # SVG 2 Inkscape frames often include positioned fallback tspans.
    # Preserve those coordinates. For plain content supply the rectangle origin.
    rectangles = {n.get("id"): n for n in root.iter(ns + "rect") if n.get("id")}
    for text in root.iter(ns + "text"):
        shape = text.get("shape-inside", "")
        for prop in text.get("style", "").split(";"):
            key, _separator, value = prop.partition(":")
            if key.strip().lower() == "shape-inside":
                shape = value.strip()
        match = _LOCAL_URL.fullmatch(shape)
        if not match or not "".join(text.itertext()).strip():
            continue
        if (text.get("x") and text.get("y")) or (
            len(text) and text[0].get("x") and text[0].get("y")
        ):
            continue
        rect = rectangles.get(match[2])
        if rect is None or rect.get("transform"):
            raise ValidationError(_("Convert shaped text to regular text in Inkscape."))
        text.set("x", rect.get("x", "0"))
        text.set("y", rect.get("y", "0"))
        text.set("dy", "1em")
    for frame in list(root.iter(ns + "flowRoot")):
        rect = frame.find(f"{ns}flowRegion/{ns}rect")
        regions = frame.findall(ns + "flowRegion")
        simple = (
            len(regions) == 1
            and len(regions[0]) == 1
            and not regions[0].get("transform")
            and frame.find(ns + "flowRegionExclude") is None
        )
        for region in list(frame):
            if region.tag in (ns + "flowRegion", ns + "flowRegionExclude"):
                frame.remove(region)
        has_formula = any(
            "odoo-formula" in node.get("class", "").split() for node in frame.iter()
        )
        if not has_formula and not "".join(frame.itertext()).strip():
            frame.getparent().remove(frame)
            continue
        if (
            not simple
            or rect is None
            or rect.get("transform")
            or frame.find(".//" + ns + "flowRegionBreak") is not None
        ):
            raise ValidationError(
                _("Convert non-rectangular flowed text to regular text in Inkscape.")
            )
        x = rect.get("x", "0")
        frame.tag = ns + "text"
        frame.set("x", x)
        frame.set("y", rect.get("y", "0"))
        frame.set("dy", "1em")
        flowed.add(frame)
        first = True
        for child in frame.iterdescendants():
            if child.tag in (ns + "flowPara", ns + "flowLine"):
                if not first:
                    child.set("x", x)
                    child.set("dy", "1.25em")
                first = False
            if child.tag in (
                ns + "flowDiv",
                ns + "flowPara",
                ns + "flowSpan",
                ns + "flowLine",
            ):
                child.tag = ns + "tspan"
                flowed.add(child)
    return flowed
