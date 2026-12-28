"""Perfil SVG estático para planos técnicos, renderizado a 300 ppp.

Este módulo valida y prepara los archivos SVG de los planos antes de
convertirlos en PNG con CairoSVG. Solo admite un subconjunto seguro y
estático de SVG (sin scripts, sin enlaces externos, sin animaciones).

Flujo general al usar un plano:
  1. ``parse_drawing``: decodifica el base64, valida el XML y las reglas de
     seguridad, quita nodos de edición (Inkscape) y devuelve la raíz y el
     tamaño en píxeles.
  2. ``prepare_flow_text``: convierte el texto fluido de Inkscape (flowRoot)
     en texto SVG normal, en la copia de renderizado.
  3. ``render_png``: genera el PNG con CairoSVG a 300 ppp.

Todas las validaciones lanzan ``ValidationError`` con un mensaje para el
usuario cuando el archivo no cumple el perfil.
"""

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

# Límite de tamaño del archivo SVG decodificado: 5 MiB.
_MAX_BYTES = 5 * 1024 * 1024
# Espacio de nombres oficial de SVG.
_SVG = "http://www.w3.org/2000/svg"
# Factores para convertir unidades físicas a píxeles a 300 ppp
# (1 pulgada = 25,4 mm = 2,54 cm = 72 pt; por eso 300/72 para puntos).
_UNITS = {
    "": 1,  # Sin unidad: ya son píxeles.
    "px": 1,
    "mm": 300 / 25.4,
    "cm": 300 / 2.54,
    "in": 300,
    "pt": 300 / 72,
    "pc": 50,  # 1 pica = 12 pt = 1/6 pulgada -> 300 / 6 = 50 px.
}
# Elementos SVG permitidos. Cualquier otra etiqueta hace rechazar el archivo.
# Incluye formas, texto, degradados, máscaras, filtros básicos, texto fluido
# de Inkscape (flowRoot...) y fuentes SVG 1.1 incrustadas.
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
# Elementos que CairoSVG no sabe pintar. Se aceptan solo si están en <defs>
# sin usarse; si se usan (referenciados), el archivo se rechaza (_check_effects).
_COMPLEX = set(
    "mesh meshGradient meshPatch meshRow meshgradient meshpatch meshrow "
    "hatch hatchPath hatchpath solidColor solidcolor color-profile "
    "feColorMatrix feComponentTransfer feComposite feConvolveMatrix "
    "feDiffuseLighting feDisplacementMap feDistantLight feFuncA feFuncB "
    "feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode feMorphology "
    "fePointLight feSpecularLighting feSpotLight feTile feTurbulence".split()
)
# Todo lo que puede aparecer en un SVG válido (admitido o complejo).
_KNOWN = _ELEMENTS | _COMPLEX
# Nodos de metadatos de editores (Inkscape, Sodipodi, CorelDRAW) que se
# eliminan antes de renderizar, porque no afectan al dibujo.
_EDITOR_NODES = (
    f"{{{_SVG}}}metadata",
    "{http://www.inkscape.org/namespaces/inkscape}*",
    "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}*",
    "{http://inkscape.sourceforge.net/DTD/sodipodi-0.dtd}*",
    "{http://www.corel.com/coreldraw/odm/2003}*",
)
# Expresión regular para referencias locales del tipo url(#id) (con o sin comillas).
_LOCAL_URL = re.compile(r"""url\(\s*(["']?)#([\w.:-]+)\1\s*\)""", re.I)


def _check_bitmap(value, remaining):
    """Valida una imagen incrustada (PNG o JPEG en base64) y devuelve sus píxeles.

    CairoSVG también acepta SVG anidado; por eso solo se permiten mapas de
    bits. ``remaining`` es el número de píxeles que aún queda en el presupuesto
    total del plano (24 megapíxeles). Lanza ``ValidationError`` si no cumple.
    """
    # Separa la cabecera "data:image/png;base64" del contenido codificado.
    header, separator, data = value.partition(",")
    formats = {"data:image/png;base64": "PNG", "data:image/jpeg;base64": "JPEG"}
    fmt = formats.get(header.lower())
    if separator and fmt:
        try:
            # Decodifica estrictamente (validate=True) quitando los espacios.
            raw = base64.b64decode("".join(data.split()), validate=True)
            with Image.open(BytesIO(raw), formats=[fmt]) as img:
                pixels = img.width * img.height
                # En JPEG se rechaza el contenido que contenga "<svg" (un SVG disfrazado).
                if pixels <= remaining and (fmt == "PNG" or b"<svg" not in raw):
                    img.verify()
                    return pixels
        # pylint: disable-next=except-pass
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            # Cualquier fallo de decodificación se trata como imagen no válida.
            pass
    raise ValidationError(
        _("Embed valid PNG or JPEG images only (24 megapixels total).")
    )


def _check_effects(root, references):
    """Rechaza efectos complejos que estén en uso.

    Un elemento de ``_COMPLEX`` está bien si vive dentro de <defs> y nadie lo
    referencia. Si se usa (por id) o está fuera de <defs>, se pide aplanarlo.
    """
    unsupported = set()
    for node in root.iter():
        name = etree.QName(node).localname
        if name not in _COMPLEX:
            continue
        # Sube por los ancestros buscando <defs> o un id referenciado.
        parent = node
        while parent is not None and parent.tag != f"{{{_SVG}}}defs":
            if parent.get("id") in references:
                unsupported.add(name)
                break
            parent = parent.getparent()
        # Si nunca encontramos <defs>, el elemento está suelto: no se admite.
        if parent is None:
            unsupported.add(name)
    if unsupported:
        raise ValidationError(
            _(
                "Flatten these effects in Inkscape before printing: %s",
                ", ".join(sorted(unsupported)),
            )
        )


# Propiedades de presentación (pintura, texto, etc.) que sí se permiten en CSS.
_PAINT = set(
    "fill fill-rule fill-opacity stroke stroke-width stroke-linecap stroke-linejoin "
    "stroke-dasharray stroke-dashoffset stroke-opacity stroke-miterlimit opacity "
    "font-family font-size font-weight font-style text-anchor letter-spacing "
    "stop-color stop-opacity color clip-path clip-rule mask filter marker-start "
    "marker-mid marker-end visibility display font-stretch word-spacing "
    "paint-order vector-effect text-decoration".split()
)
# Tipos de token CSS que se consideran valores simples (sin funciones ni URL).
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
    """True si la declaración es fill/stroke con un color fijo rgb() o rgba()."""
    if decl.lower_name not in {"fill", "stroke"}:
        return False
    # Ignora los espacios en blanco y exige un único token de tipo función.
    tokens = [t for t in decl.value if t.type != "whitespace"]
    return (
        len(tokens) == 1
        and tokens[0].type == "function"
        and tokens[0].lower_name in {"rgb", "rgba"}
        and parse_color(tokens[0]) is not None
    )


def _validate_stylesheet(node, font_ids):
    """Valida un bloque <style> del SVG.

    Solo se permiten: reglas de clase (``.clase``, también agrupadas con
    comas), declaraciones de propiedades de la lista blanca, colores rgb()
    fijos, referencias locales a degradados (url(#id)) y @font-face que
    apunten a fuentes incrustadas en el propio SVG (``font_ids``).
    """
    # Debe ser un <style> sin hijos y de tipo text/css.
    if len(node) or node.get("type", "text/css").lower() != "text/css":
        raise ValidationError(_("Invalid SVG stylesheet."))
    rules = tinycss2.parse_stylesheet(
        node.text or "", skip_comments=True, skip_whitespace=True
    )
    for rule in rules:
        # ¿Es una regla @font-face?
        font = rule.type == "at-rule" and rule.lower_at_keyword == "font-face"
        if font:
            # @font-face no debe tener prelude (texto antes de la llave).
            if rule.content is None or tinycss2.serialize(rule.prelude).strip():
                raise ValidationError(_("Invalid SVG font declaration."))
        # Si no es @font-face, debe ser una regla de clases tipo ".a, .b".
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
            # src: de @font-face solo se acepta url(#id) a una fuente incrustada.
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
            # fill/stroke con url(#id) a un degradado o patrón local.
            if decl.lower_name in _PAINT and _LOCAL_URL.fullmatch(
                tinycss2.serialize(decl.value).strip()
            ):
                continue
            # fill/stroke con rgb()/rgba() fijo.
            if _is_static_color(decl):
                continue
            # Cualquier otra propiedad debe estar en la lista blanca y tener
            # solo valores simples (o comas).
            if decl.lower_name not in _PAINT or any(
                token.type not in _CSS_VALUES
                and not (token.type == "literal" and token.value == ",")
                for token in decl.value
            ):
                raise ValidationError(_("Unsupported SVG style: %s", decl.name))


def _pixels(size, fallback):
    """Convierte un atributo width/height (p. ej. "210mm") a píxeles a 300 ppp.

    Si no hay valor o es "100%", usa ``fallback`` (el tamaño del viewBox).
    """
    if size is None or size == "100%":
        return fallback
    # Número (decimal opcional) seguido de unidad opcional.
    match = re.fullmatch(r"([0-9]+(?:[.][0-9]+)?)([a-z]*)", size.strip())
    if not match or match[2] not in _UNITS:
        raise ValidationError(_("Unsupported SVG dimension."))
    return float(match[1]) * _UNITS[match[2]]


def _resolve_metadata_text(root):
    """Conserva el texto que <tref> referencia desde <metadata> antes de borrarlo.

    <tref> toma su contenido de otro elemento por id. Como los metadatos se
    eliminan después, se convierte cada <tref> en un <tspan> con el texto ya
    copiado. Se controla también el presupuesto de 5 MiB.
    """
    ns = f"{{{_SVG}}}"
    xlink = "{http://www.w3.org/1999/xlink}href"
    # Mapa "#id" -> elemento, solo para elementos dentro de <metadata>.
    targets = {
        "#" + n.get("id"): n
        for meta in root.iter(ns + "metadata")
        for n in meta.iter()
        if n.get("id")
    }
    remaining = _MAX_BYTES
    for ref in root.iter(ns + "tref"):
        # Busca la referencia en xlink:href o en href simple.
        source = targets.get(ref.get(xlink, ref.get("href")))
        if source is not None:
            value = "".join(source.itertext())
            remaining -= len(value.encode())
            if remaining < 0:
                raise ValidationError(_("SVG exceeds 5 MiB."))
            # Sustituye <tref> por <tspan> con el texto copiado.
            ref.tag = ns + "tspan"
            ref.attrib.pop(xlink, None)
            ref.attrib.pop("href", None)
            ref.text = value


def render_png(root, data, width, height):
    """Genera el PNG a 300 ppp con CairoSVG.

    Si CairoSVG falla por marcadores de área cero (una línea horizontal o
    vertical), asigna a cada marcador un viewBox explícito y vuelve a intentarlo.
    """
    options = {"dpi": 300, "output_width": width, "output_height": height}
    try:
        return cairosvg.svg2png(bytestring=data, **options)
    except (TypeError, ZeroDivisionError):
        # A horizontal or vertical stop has zero area. Supplying the viewport
        # explicitly avoids division by its bounding box in CairoSVG.
        changed = False
        for marker in root.iter(f"{{{_SVG}}}marker"):
            # Si el marcador ya tiene viewBox no se toca.
            if marker.get("viewBox") is not None:
                continue
            w = marker.get("markerWidth", "3")
            h = marker.get("markerHeight", "3")
            # Solo se aplica si ancho y alto son números simples.
            if all(re.fullmatch(r"[0-9]+(?:[.][0-9]+)?", v) for v in (w, h)):
                marker.set("viewBox", f"0 0 {w} {h}")
                changed = True
        # Si no se pudo corregir nada, se relanza el error original.
        if not changed:
            raise
        return cairosvg.svg2png(bytestring=etree.tostring(root), **options)


def parse_drawing(encoded):
    """Decodifica y valida un plano SVG guardado en base64.

    Devuelve ``(root, (ancho, alto))``: la raíz del árbol XML ya depurada y
    el tamaño en píxeles. Comprueba tamaño, XML bien formado, sin DTD,
    elementos y atributos permitidos, referencias solo locales, imágenes
    válidas, estilos seguros y efectos no soportados.
    """
    # Rechazo rápido: el base64 ya es demasiado grande para 5 MiB.
    if len(encoded) > 4 * ((_MAX_BYTES + 2) // 3):
        raise ValidationError(_("SVG exceeds 5 MiB."))
    try:
        raw = base64.b64decode(encoded, validate=True)
        # Parser endurecido: sin resolver entidades externas, sin red, sin DTD,
        # sin comentarios ni instrucciones de procesamiento, sin espacios sobrantes.
        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
            remove_comments=True,
            remove_pis=True,
            remove_blank_text=True,
        )
        root = etree.fromstring(raw, parser=parser)
        # Lee el viewBox "minx miny ancho alto" (admite comas como separador).
        view = [
            float(v) for v in root.get("viewBox", "0 0 0 0").replace(",", " ").split()
        ]
    except (ValueError, etree.XMLSyntaxError) as exc:
        raise ValidationError(_("Invalid SVG file.")) from exc
    # Cabecera: tamaño máximo, raíz <svg>, sin DOCTYPE, viewBox de 4 números finitos.
    if (
        len(raw) > _MAX_BYTES
        or root.tag != f"{{{_SVG}}}svg"
        or root.getroottree().docinfo.doctype
        or len(view) != 4
        or not all(math.isfinite(v) for v in view)
    ):
        raise ValidationError(_("Invalid SVG header."))
    # Tamaño físico del plano; si no lo indica, se usa el viewBox.
    width = _pixels(root.get("width"), view[2])
    height = _pixels(root.get("height"), view[3])
    # Límites: entre 1 y 8192 px por lado y máximo 24 megapíxeles.
    if not (1 <= width <= 8192 and 1 <= height <= 8192 and width * height <= 24000000):
        raise ValidationError(_("Invalid SVG dimensions or drawing too large."))
    # Pasa el texto de <metadata> a los <tref> antes de borrar los metadatos.
    _resolve_metadata_text(root)
    # Elimina los nodos de edición de Inkscape/Sodipodi/Corel y <metadata>.
    for node in list(root.iter(*_EDITOR_NODES)):
        node.getparent().remove(node)
    # Ids de las fuentes SVG incrustadas (<font id="...">).
    font_ids = {font.get("id") for font in root.iter(f"{{{_SVG}}}font")}
    # Lista de etiquetas no permitidas (de otros espacios de nombre o desconocidas).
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
    # Presupuesto de píxeles de imágenes incrustadas (24 megapíxeles).
    remaining = 24000000
    # Ids referenciados desde algún atributo (para _check_effects).
    references = set()
    for node in root.iter():
        tag = etree.QName(node)
        # Bloques <style>: validación de reglas y recogida de referencias.
        if tag.localname == "style":
            _validate_stylesheet(node, font_ids)
            references.update(m[2] for m in _LOCAL_URL.finditer(node.text or ""))
        if tag.localname == "a":
            # A printed link is just a group. Never follow its target.
            # Un enlace impreso es solo un grupo: se quitan los atributos de destino.
            for key in list(node.attrib):
                if etree.QName(key).localname in {"href", "target", "ping", "download"}:
                    del node.attrib[key]
        # Toda <image> debe tener su contenido incrustado (href).
        if tag.localname == "image" and not any(
            key in node.attrib for key in ("href", "{http://www.w3.org/1999/xlink}href")
        ):
            raise ValidationError(_("Missing embedded SVG image."))
        for key, value in node.attrib.items():
            name = etree.QName(key).localname.lower()
            # Rechaza atributos de eventos (onclick...) y base/src.
            if name.startswith("on") or name in {"base", "src"}:
                raise ValidationError(_("Unsupported SVG attribute: %s", name))
            if name == "href":
                # En <image> el href es la imagen incrustada: se valida como bitmap.
                if tag.localname == "image":
                    remaining -= _check_bitmap(value, remaining)
                    continue
                # En el resto, solo referencias locales "#id".
                if not re.fullmatch(r"#[\w.:-]+", value):
                    raise ValidationError(_("SVG references must be local."))
                references.add(value[1:])
            # Un ancho/alto en style= no está permitido: se usan atributos.
            if name == "style" and re.search(
                r"(?:^|;)\s*(width|height)\s*:", value, re.I
            ):
                raise ValidationError(_("Use SVG width and height attributes."))
            references.update(m[2] for m in _LOCAL_URL.finditer(value))
            # Tras quitar las url(#id) válidas, no puede quedar ningún recurso
            # externo, importación, javascript: ni comentario/escape sospechoso.
            clean = _LOCAL_URL.sub("", value)
            if re.search(r"url\s*\(|@import|javascript:|/\*|\\", clean, re.I):
                raise ValidationError(_("Unsupported SVG resource."))
    # Último control: efectos complejos en uso.
    _check_effects(root, references)
    # Cairo rounds the canvas after computing the viewBox transform.
    # Rounding physical units earlier shifts fine strokes on A4 drawings.
    # Redondear las unidades físicas antes desplaza los trazos finos en A4.
    return root, (width, height)


def prepare_flow_text(root):
    """Adapta los marcos de texto fluido de Inkscape solo en la copia de renderizado.

    CairoSVG dibuja el rectángulo del flowRegion como si fuera un dibujo y
    además ignora flowPara. Por eso se convierte cada marco en un <text>
    normal con los párrafos colocados en vertical. Devuelve el conjunto de
    elementos que se transformaron.

    También trata el texto con ``shape-inside`` (texto dentro de una forma):
    si el texto no tiene coordenadas propias, toma el origen del rectángulo.
    """
    ns = f"{{{_SVG}}}"
    flowed = set()
    # SVG 2 Inkscape frames often include positioned fallback tspans.
    # Preserve those coordinates. For plain content supply the rectangle origin.
    # Mapa de rectángulos por id, para resolver shape-inside.
    rectangles = {n.get("id"): n for n in root.iter(ns + "rect") if n.get("id")}
    for text in root.iter(ns + "text"):
        # Busca shape-inside en el atributo y, si existe, en el style (gana el style).
        shape = text.get("shape-inside", "")
        for prop in text.get("style", "").split(";"):
            key, _separator, value = prop.partition(":")
            if key.strip().lower() == "shape-inside":
                shape = value.strip()
        match = _LOCAL_URL.fullmatch(shape)
        # Solo interesa texto con shape-inside=url(#id) y contenido no vacío.
        if not match or not "".join(text.itertext()).strip():
            continue
        # Si el texto o su primer hijo ya tienen posición, no se toca.
        if (text.get("x") and text.get("y")) or (
            len(text) and text[0].get("x") and text[0].get("y")
        ):
            continue
        rect = rectangles.get(match[2])
        # Sin rectángulo de referencia, o con transformación, no se puede adaptar.
        if rect is None or rect.get("transform"):
            raise ValidationError(_("Convert shaped text to regular text in Inkscape."))
        # Coloca el texto en la esquina del rectángulo.
        text.set("x", rect.get("x", "0"))
        text.set("y", rect.get("y", "0"))
        text.set("dy", "1em")
    # Ahora los marcos de texto fluido (flowRoot).
    for frame in list(root.iter(ns + "flowRoot")):
        rect = frame.find(f"{ns}flowRegion/{ns}rect")
        regions = frame.findall(ns + "flowRegion")
        # "Simple": una sola región, un solo rectángulo, sin transformación
        # y sin regiones de exclusión.
        simple = (
            len(regions) == 1
            and len(regions[0]) == 1
            and not regions[0].get("transform")
            and frame.find(ns + "flowRegionExclude") is None
        )
        # Quita las regiones (ya no se necesitan en el texto final).
        for region in list(frame):
            if region.tag in (ns + "flowRegion", ns + "flowRegionExclude"):
                frame.remove(region)
        # ¿Tiene algún campo de fórmula (odoo-formula)?
        has_formula = any(
            "odoo-formula" in node.get("class", "").split() for node in frame.iter()
        )
        # Marco vacío y sin fórmulas: se elimina del dibujo.
        if not has_formula and not "".join(frame.itertext()).strip():
            frame.getparent().remove(frame)
            continue
        # Si no es simple, tiene saltos de región o no hay rectángulo, se rechaza.
        if (
            not simple
            or rect is None
            or rect.get("transform")
            or frame.find(".//" + ns + "flowRegionBreak") is not None
        ):
            raise ValidationError(
                _("Convert non-rectangular flowed text to regular text in Inkscape.")
            )
        # Convierte el marco en <text> posicionado en el origen del rectángulo.
        x = rect.get("x", "0")
        frame.tag = ns + "text"
        frame.set("x", x)
        frame.set("y", rect.get("y", "0"))
        frame.set("dy", "1em")
        flowed.add(frame)
        # Cada párrafo o línea siguiente baja 1,25 em respecto al anterior.
        first = True
        for child in frame.iterdescendants():
            if child.tag in (ns + "flowPara", ns + "flowLine"):
                if not first:
                    child.set("x", x)
                    child.set("dy", "1.25em")
                first = False
            # Los elementos de flujo se convierten en <tspan> normales.
            if child.tag in (
                ns + "flowDiv",
                ns + "flowPara",
                ns + "flowSpan",
                ns + "flowLine",
            ):
                child.tag = ns + "tspan"
                flowed.add(child)
    return flowed
