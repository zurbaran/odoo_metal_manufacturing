"""Planos SVG evaluados para las líneas de pedido de venta.

Este archivo extiende ``sale.order.line`` para generar los planos de cada
línea: toma las variables de los atributos, evalúa las fórmulas del plano,
sustituye las etiquetas ``odoo-formula`` del SVG por su valor y devuelve el
SVG final (adjunto) y su versión PNG para el informe PDF.
"""

import base64
import logging

from lxml import etree
from markupsafe import Markup

from odoo import _, api, fields, models  # pyright: ignore[reportMissingImports]
from odoo.exceptions import ValidationError  # pyright: ignore[reportMissingImports]

from ..utils import evaluate_math_expression
from ..utils.svg import parse_drawing, prepare_flow_text, render_png

# ---------------------------------------------------------------------------
# Extensión de `sale.order.line` para la gestión de planos SVG con fórmulas.
#
# Funciones principales de este módulo:
# - Capturar atributos (estándar, no_variant y custom) de la línea de venta
#   y proyectarlos como variables numéricas para las fórmulas de plano.
# - Evaluar expresiones matemáticas de forma controlada y segura mediante
#   el evaluador restringido del módulo.
# - Procesar el SVG del plano, localizar los nodos con class "odoo-formula"
#   y sustituirlos por nodos <text> "limpios" con los valores evaluados.
# - Generar adjuntos SVG evaluados y PNG (vía CairoSVG) para su inclusión en
#   reportes QWeb (presupuesto, plano de compra, MO, etc.).
# - Exponer utilidades para mostrar, en los reportes, las variables usadas y
#   un resumen de los atributos seleccionados en la línea.
# ---------------------------------------------------------------------------

_logger = logging.getLogger(__name__)


class SaleOrderLine(models.Model):
    """Línea de pedido con la lógica de planos evaluados (SVG, PNG y fórmulas)."""

    # Extiende el modelo estándar de líneas de pedido.
    _inherit = "sale.order.line"

    # Campo técnico para guardar, en texto, el dict de variables que se usan
    # en las fórmulas del plano. Se recalcula cada vez que cambian los atributos.
    blueprint_custom_values = fields.Char(
        compute="_compute_blueprint_custom_values",
    )

    # Último adjunto SVG generado y evaluado para la línea (no es necesario
    # para el flujo, pero puede ser útil para inspección/debug).
    # Ese era su propósito. Hoy ningún código del repositorio escribe ni lee este campo: el adjunto se
    # localiza por nombre en _get_evaluated_blueprint. Es una columna de la base
    # de datos, así que retirarla exige comprobar antes los datos existentes.
    blueprint_attachment_id = fields.Many2one("ir.attachment")

    @api.depends(
        "product_id",
        "product_no_variant_attribute_value_ids",
        "product_template_attribute_value_ids",
        # el campo custom es opcional: solo si existe
        # no lo ponemos en depends para no crear dependencia dura
    )
    def _compute_blueprint_custom_values(self):
        """Calcula un resumen con las variables disponibles para las fórmulas
        del blueprint en esta línea."""
        for line in self:
            _logger.debug(
                f"[Blueprint] Capturando valores para la línea de pedido {line.id}"
            )
            blueprint_custom_values = line._get_blueprint_attribute_values()
            # Se guarda en texto para consumo sencillo (ej. en otros modelos/vistas)
            line.blueprint_custom_values = str(blueprint_custom_values)

    def _extract_formula_name_from_svg_element(self, elem):
        """Intenta extraer el nombre de la fórmula a partir del nodo SVG.

        Busca texto en:
          - elem.text
          - aria-label / aria-text
          - descendientes
        y limpia llaves '{{ }}' para quedarse con el nombre de la variable.

        Debe usar el mismo orden que ``_extract_formula_name_from_node`` de
        ``product.blueprint``, que registra la etiqueta al subir el plano.
        """
        candidates = [
            elem.text,
            elem.get("aria-label"),
            elem.get("aria-text"),
        ]
        for child in elem.iterdescendants():
            if child.text:
                candidates.append(child.text)
            if child.get("aria-label"):
                candidates.append(child.get("aria-label"))
            if child.get("aria-text"):
                candidates.append(child.get("aria-text"))

        for candidate in candidates:
            if candidate and candidate.strip():
                cleaned = candidate.replace("{{", "").replace("}}", "").strip()
                _logger.debug(
                    f"[Blueprint] Nombre de fórmula detectado en SVG: '{cleaned}'"
                )
                return cleaned

        _logger.debug(
            "[Blueprint] No se pudo determinar un nombre de fórmula para un nodo SVG."
        )
        return None

    def _generate_evaluated_blueprint_svg(self, blueprint, evaluated_variables):
        """Genera el SVG evaluado para un blueprint concreto.

        - Carga el SVG original del blueprint.
        - Localiza los nodos con class 'odoo-formula'.
        - Sustituye las fórmulas por los valores evaluados.
        - Normaliza estilo y font-size para evitar emborronamientos.
        - Crea un adjunto SVG y un PNG (vía CairoSVG) para incrustar en el PDF.

        ``evaluated_variables`` asocia ``(nombre, id del nodo)`` con el valor de
        su fórmula y ``nombre`` con el valor común a los nodos sin fórmula.
        """
        _logger.debug(
            f"[Blueprint] Generando SVG evaluado para el blueprint '{blueprint.name}'"
        )

        if not blueprint.file:
            raise ValidationError(_("No hay archivo SVG en el blueprint."))

        try:
            # Valida el SVG y devuelve la raíz del árbol y su tamaño en píxeles.
            root, (width, height) = parse_drawing(blueprint.with_context(bin_size=False).file)
            # Limpieza del nodo raíz (estilos de renderizado globales).
            blueprint._sanitize_svg_root(root)
            # Convierte el texto fluido de Inkscape en texto normal (en la copia).
            # Devuelve los elementos transformados para tratarlos aparte más abajo.
            flowed = prepare_flow_text(root)
            # Namespaces del SVG
            nsmap = {"svg": root.nsmap.get(None, "http://www.w3.org/2000/svg")}
            _logger.debug(f"[Blueprint] Espacios de nombres detectados: {nsmap}")

            # Nodos que representan fórmulas (class contiene 'odoo-formula')
            elements = root.xpath(
                ".//*[@class and contains(concat(' ', normalize-space(@class), ' '), ' odoo-formula ')]", namespaces=nsmap
            )
            _logger.debug(
                f"[Blueprint] Se encontraron {len(elements)} elementos con fórmulas."
            )

            # ------------------------------------------------------------------
            # Cálculo del font-size "de referencia" del plano
            # ------------------------------------------------------------------

            def _parse_font_size(value):
                """Devuelve el valor numérico del font-size (en px) si se puede.

                Ejemplos soportados:
                  - '12px'  → 12.0
                  - '10pt'  → 10.0  (no convertimos unidades, solo el número)
                  - '8.5'   → 8.5
                Si no se puede parsear, devuelve None.
                """
                if not value:
                    return None
                v = value.strip()
                num = ""
                for ch in v:
                    if ch.isdigit() or ch in ".,-":
                        num += ch
                    else:
                        break
                if not num:
                    return None
                try:
                    return float(num.replace(",", "."))
                except Exception:
                    return None

            # Buscamos <text> que NO sean fórmulas para estimar el tamaño
            # de fuente típico del plano (así evitamos números gigantes).
            # Todos los <text> del plano. Los de fórmula se omiten en el bucle siguiente.
            text_nodes = root.xpath(".//svg:text", namespaces=nsmap)
            # Conjunto de ids de fórmulas (no se usa; se conserva del original).
            # El bucle siguiente reconoce las fórmulas por su clase.
            formula_ids = {e.get("id") for e in elements}  # noqa: F841
            # Lista de tamaños de letra encontrados en los textos normales.
            size_values = []

            for t in text_nodes:
                # Saltar textos que también son 'odoo-formula'
                cls = t.get("class", "")
                if "odoo-formula" in cls:
                    continue
                # Font-size desde style o atributo directo
                style = t.get("style", "")
                font_size_candidate = None
                for attr in style.split(";"):
                    kv = attr.split(":", 1)
                    if len(kv) != 2:
                        continue
                    k = kv[0].strip()
                    v = kv[1].strip()
                    if k == "font-size":
                        font_size_candidate = v
                        break
                if not font_size_candidate and t.get("font-size"):
                    font_size_candidate = t.get("font-size")
                if font_size_candidate:
                    parsed = _parse_font_size(font_size_candidate)
                    if parsed:
                        size_values.append(parsed)

            # Tamaño de referencia: la media de los textos normales del plano,
            # o 12px si el plano no tiene textos normales.
            if size_values:
                avg_size = sum(size_values) / len(size_values)
                # Redondeamos a entero para algo estable tipo "10px", "12px", etc.
                default_font_size = f"{int(round(avg_size))}px"
            else:
                default_font_size = "12px"

            default_font_size_numeric = _parse_font_size(default_font_size)
            _logger.debug(
                "[Blueprint][STYLE] font-size de referencia calculado: %s \
                    (numérico=%s)",
                default_font_size,
                default_font_size_numeric,
            )

            # ------------------------------------------------------------------
            # Helper para construir un nodo <text> limpio y legible
            # ------------------------------------------------------------------
            # Función interna (cierre sobre ``blueprint`` y ``default_font_size``):
            # crea el nodo <text> que sustituye a la etiqueta de fórmula.
            def _build_clean_text_node(elem, elem_id, text_value):
                """Convierte cualquier nodo SVG (text, path, etc.) en un <text>
                con estilo y posición coherentes para que el valor se vea nítido.
                """
                # 1) Extraer estilo original del nodo de origen
                style = elem.get("style", "")
                font_size = None
                fill_color = None
                font_size_source = "svg"  # por defecto asumimos que viene del SVG
                _logger.debug(
                    f"[Blueprint][STYLE] Nodo ID={elem_id} fórmula='{text_value}' \
                         - style='{style}'"
                )

                for attr in style.split(";"):
                    kv = attr.split(":", 1)
                    if len(kv) != 2:
                        continue
                    k = kv[0].strip()
                    v = kv[1].strip()
                    if k == "font-size":
                        font_size = v
                    elif k == "fill":
                        fill_color = v

                # 2) Complementar con atributos directos si faltan
                if not fill_color and elem.get("fill"):
                    fill_color = elem.get("fill")
                    _logger.debug(
                        f"[Blueprint][STYLE] Nodo ID={elem_id} fill \
                            directo='{fill_color}'"
                    )
                if not font_size and elem.get("font-size"):
                    font_size = elem.get("font-size")
                    _logger.debug(
                        f"[Blueprint][STYLE] Nodo ID={elem_id} font-size \
                            directo='{font_size}'"
                    )

                # 3) Aplicar estilos desde la fórmula (si están definidos)
                formula_filtered = blueprint.formula_ids.filtered(
                    lambda f, _elem_id=elem_id: f.name
                    and f.name.svg_element_id == _elem_id
                )
                formula_obj = formula_filtered[0] if formula_filtered else None
                if formula_obj:
                    _logger.debug(
                        f"[Blueprint] Usando estilo configurado para '{text_value}': "
                        f"fill={formula_obj.fill_color}, \
                        font_size={formula_obj.font_size}"
                    )
                    if formula_obj.font_size:
                        font_size = formula_obj.font_size
                        font_size_source = "formula"
                    if formula_obj.fill_color:
                        fill_color = formula_obj.fill_color

                # 4) Defaults si siguen vacíos
                if not font_size:
                    font_size = default_font_size
                    font_size_source = "default"
                if not fill_color:
                    fill_color = "#000000"

                # Normalizar font-size desproporcionados (ej. valores enormes
                # arrastrados desde CorelDraw/Inkscape) SOLO si NO vienen de
                # una configuración explícita de la fórmula.
                parsed_font_size = _parse_font_size(font_size)
                if (
                    font_size_source != "formula"
                    and parsed_font_size
                    and default_font_size_numeric
                    and parsed_font_size > default_font_size_numeric * 3
                ):
                    _logger.debug(
                        "[Blueprint][STYLE] Nodo ID=%s font-size=%s demasiado grande "
                        "(fuente: %s). Normalizando a valor de referencia %s.",
                        elem_id,
                        font_size,
                        font_size_source,
                        default_font_size,
                    )
                    font_size = default_font_size

                # Nos aseguramos de que tenga unidad 'px' si no la trae
                if isinstance(font_size, str) and not font_size.strip().endswith("px"):
                    # Si es algo como '12', lo convertimos a '12px'
                    numeric_fs = _parse_font_size(font_size)
                    if numeric_fs is not None:
                        font_size = f"{int(round(numeric_fs))}px"
                    else:
                        # fallback por si el parse falla
                        font_size = default_font_size

                final_style = f"fill:{fill_color}; font-size:{font_size};"
                _logger.debug(
                    f"[Blueprint][STYLE] Nodo ID={elem_id} estilo aplicado \
                        final='{final_style}'"
                )

                # 5) Posición: usamos x/y o, si es un path, el primer punto del 'd'
                transform = elem.get("transform", "")
                x = elem.get("x", "0")
                y = elem.get("y", "0")
                if elem.tag.endswith("path") and "d" in elem.attrib:
                    try:
                        path_commands = elem.attrib["d"].split(" ")
                        x = (
                            path_commands[1].split(",")[0]
                            if len(path_commands) > 1
                            else "0"
                        )
                        y = (
                            path_commands[1].split(",")[1]
                            if len(path_commands) > 1
                            else "0"
                        )
                    except Exception:
                        _logger.debug(
                            f"[Blueprint] No se pudo obtener la posición \
                                de {elem_id}, usando (0,0)"
                        )

                # Construimos el nodo <text> limpio con el valor evaluado
                text_element = etree.Element(
                    "text",
                    {
                        "x": x,
                        "y": y,
                        "style": final_style,
                        "transform": transform,
                    },
                )
                text_element.text = str(text_value)
                return text_element

            # ------------------------------------------------------------------
            # Sustitución de fórmulas y normalización de textos
            # ------------------------------------------------------------------
            # Recorre cada etiqueta de fórmula y la sustituye por su valor.
            for elem in elements:
                # Nombre de la fórmula leído del nodo (aria-label, texto...).
                formula_name = self._extract_formula_name_from_svg_element(elem)
                elem_id = elem.get("id", "sin ID")

                # Si no hay valor (o la evaluación dio "Error"), el plano no se puede generar.
                # La fórmula del propio nodo precede a la compartida por nombre.
                value = evaluated_variables.get(
                    (formula_name, elem.get("id")),
                    evaluated_variables.get(formula_name),
                )
                if value is None or value == "Error":
                    raise ValidationError(
                        _("Missing or invalid dimension %(name)s in %(plan)s",
                          name=formula_name or elem_id, plan=blueprint.name)
                    )
                # Nota: el valor se redondea SIEMPRE a entero antes de pintarlo.
                text_element = _build_clean_text_node(elem, elem_id, str(round(float(value))))
                if elem in flowed:
                    # Texto fluido: se mantienen coordenadas, desplazamientos y transformaciones
                    # del padre; solo se cambian el texto y el estilo.
                    # Keep inherited coordinates, paragraph offsets and transforms.
                    elem[:] = []
                    elem.text = text_element.text
                    elem.set("style", text_element.get("style"))
                else:
                    # Caso normal: el nodo de fórmula se reemplaza por el <text> nuevo.
                    elem.getparent().replace(elem, text_element)

            # Serializamos el SVG resultante (ya evaluado y normalizado).
            # Se convierte a texto (str) para guardarlo como adjunto.
            new_svg_data = etree.tostring(
                root, pretty_print=True, encoding="utf-8"
            ).decode("utf-8")

            # Guardar adjunto SVG evaluado: registro ir.attachment ligado a esta línea
            # (res_model/res_id) con el SVG final codificado en base64.
            attachment = self.env["ir.attachment"].create(
                {
                    "name": f"blueprint_{blueprint.type_blueprint}_{blueprint.id}_line_{self.id}_evaluated.svg",
                    "type": "binary",
                    "datas": base64.b64encode(new_svg_data.encode("utf-8")),
                    "res_model": "sale.order.line",
                    "res_id": self.id,
                    "mimetype": "image/svg+xml",
                }
            )

            # Convertir a PNG (mantengo tu dpi=300 para mejorar nitidez en PDF)
            png_output = render_png(root, new_svg_data.encode("utf-8"), width, height)
            png_base64 = base64.b64encode(png_output).decode("utf-8")

            _logger.debug(
                f"[Blueprint] Adjunto creado: ID={attachment.id}, \
                    Nombre={attachment.name}, "
                f"Res_model={attachment.res_model}, Res_id={attachment.res_id}"
            )

            return {
                "attachment_id": attachment.id,
                "svg_markup": Markup(new_svg_data),
                "png_base64": png_base64,
            }

        except ValidationError:
            # Los errores de validación ya son mensajes para el usuario: se relanzan tal cual.
            raise
        except Exception as e:
            # Cualquier otro fallo se registra en el log con su traza y se convierte
            # en un ValidationError con el mensaje original.
            _logger.exception("[Blueprint] Error en la evaluación del plano")
            raise ValidationError(
                self.env._("Error procesando el SVG: %s", e)
            ) from e

    def _safe_evaluate_formula(self, expression, variables):
        """Evaluate blueprint formulas without Python ``eval``.

        Only numeric variables, explicit arithmetic/comparison operators and a
        small set of mathematical functions are accepted. Attribute traversal,
        imports, comprehensions, subscripting and arbitrary calls are rejected.
        """
        try:
            result = evaluate_math_expression(expression, variables)
            return str(result)
        except Exception as exc:
            _logger.warning(
                "[Blueprint] Fórmula rechazada por el evaluador seguro %r: %s",
                expression,
                exc,
            )
            return "Error"

    def _evaluate_blueprint_formulas(self, blueprint, variables):
        """Evalúa las fórmulas de un plano para sus etiquetas (INV-PLA-03).

        Devuelve el resultado (texto, o "Error" si la expresión no es válida)
        con la clave ``(nombre, id del nodo)``. Añade la clave ``nombre`` solo
        si todas las fórmulas de ese nombre coinciden. Así, un nodo sin fórmula
        propia no toma una cota al azar entre varias distintas.
        """
        values = {}
        expressions = {}
        for formula in blueprint.formula_ids:
            label = formula.name
            if not label or not formula.formula_expression:
                continue
            value = self._safe_evaluate_formula(formula.formula_expression, variables)
            values[label.name, label.svg_element_id] = value
            values[label.name] = value
            expressions.setdefault(label.name, set()).add(
                formula.formula_expression.strip()
            )
        for name, different in expressions.items():
            if len(different) > 1:
                del values[name]
        return values

    def _get_evaluated_variables(self, sale_order_line):
        """
        Devuelve un diccionario con los nombres de las variables personalizadas
        y sus valores correspondientes.

        Args:
            sale_order_line (recordset): La línea de pedido de venta.

        Returns:
            dict: Un diccionario con las variables evaluadas.
        """
        _logger.debug(
            f"[Blueprint] Iniciando la captura de variables evaluadas para la línea\
            de venta ID: {sale_order_line.id}"
        )

        # Atributos (custom + estándar) proyectados a variables para fórmulas
        attribute_values = sale_order_line._get_blueprint_attribute_values()
        _logger.debug(f"[Blueprint] Atributos capturados: {attribute_values}")

        variable_mapping = {}

        if (
            not sale_order_line.product_id
            or not sale_order_line.product_id.product_tmpl_id
        ):
            _logger.warning(
                f"[Blueprint] Producto o plantilla no encontrados para\
                      línea {sale_order_line.id}."
            )
            return {}

        # Recorremos todas las fórmulas definidas en la plantilla de producto
        # y extraemos sólo las variables listadas en available_attributes.
        # Nota: no se filtra por plano; se recorren las fórmulas del producto entero.
        for formula in sale_order_line.product_id.product_tmpl_id.formula_ids:
            if not formula.formula_expression or not formula.available_attributes:
                continue

            for attribute_name in formula.available_attributes.split(","):
                attribute_name = attribute_name.strip()
                if attribute_name in attribute_values:
                    try:
                        variable_mapping[attribute_name] = float(
                            attribute_values[attribute_name]
                        )
                    except ValueError:
                        variable_mapping[attribute_name] = attribute_values[
                            attribute_name
                        ]

        return variable_mapping

    def _get_evaluated_blueprint(self, type_blueprint="manufacturing"):
        """Genera todos los planos evaluados para la línea (por tipo de plano).

        - Reemplaza el SVG anterior del mismo plano y línea solo tras generar
          el nuevo. Conserva los adjuntos de los demás planos (INV-PLA-04).
        - Filtra los blueprints según tipo (fabricación / compra).
        - Aplica condiciones de atributos.
        - Evalúa las fórmulas y genera SVG + PNG.
        """
        self.ensure_one()
        _logger.debug(
            f"[Blueprint] Generando planos evaluados para línea {self.id}\
                  (Producto: {self.product_id.name})"
        )

        # Si el producto no tiene planos, no hacemos nada
        if not self.product_id or not self.product_id.product_tmpl_id.blueprint_ids:
            _logger.warning(
                f"[Blueprint] No hay blueprints para el producto {self.product_id.name}"
            )
            return []

        # Mapa de atributos seleccionados (para aplicar condiciones de plano):
        # {id_del_atributo: {nombres de los valores elegidos}}.
        attribute_values = {}

        # a) variantes / dinámicos
        for v in self.product_template_attribute_value_ids:
            attribute_values.setdefault(v.attribute_id.id, set()).add(v.name)
        # b) no_variant
        for v in self.product_no_variant_attribute_value_ids:
            attribute_values.setdefault(v.attribute_id.id, set()).add(v.name)
        # c) custom (opcional)
        if "product_custom_attribute_value_ids" in self._fields:
            for cav in self.product_custom_attribute_value_ids:
                ptav = getattr(cav, "custom_product_template_attribute_value_id", False)
                if ptav:
                    attr = ptav.attribute_id
                    attribute_values.setdefault(attr.id, set()).add(ptav.name)

        evaluated_svgs = []

        # Recorremos todos los planos configurados en la plantilla
        for blueprint in self.product_id.product_tmpl_id.blueprint_ids:
            if blueprint.type_blueprint != type_blueprint:
                continue

            # Aplicar condiciones de atributos (blueprint_condition_ids).
            # Si una condición exige valores y la línea no tiene ninguno de ellos,
            # el plano se salta (skip_blueprint=True).
            skip_blueprint = False
            for condition in blueprint.blueprint_condition_ids:
                required = set(condition.value_ids.mapped("name"))
                selected = attribute_values.get(condition.attribute_id.id, set())
                if required and selected.isdisjoint(required):
                    _logger.debug(
                        "[Blueprint] → Saltando plano %s por no cumplir "
                        "condición del atributo %s",
                        blueprint.name,
                        condition.attribute_id and condition.attribute_id.name or "-",
                    )
                    skip_blueprint = True
                    break

            if skip_blueprint:
                continue

            _logger.debug(f"[Blueprint] Evaluando plano: {blueprint.name}")

            # Variables disponibles para las fórmulas de este plano
            variables = self._get_evaluated_variables(self)
            evaluated_values = self._evaluate_blueprint_formulas(blueprint, variables)

            # Generar SVG evaluado + PNG para este blueprint
            # A plan can change type. Only replace this plan's generated
            # files, including names used before the type was added.
            suffix = f"{blueprint.id}_line_{self.id}_evaluated.svg"
            previous = self.env["ir.attachment"].search(
                [
                    ("res_model", "=", self._name),
                    ("res_id", "=", self.id),
                    ("mimetype", "=", "image/svg+xml"),
                    ("type", "=", "binary"),
                    ("res_field", "=", False),
                    ("name", "in", [
                        f"blueprint_{suffix}",
                        f"blueprint_manufacturing_{suffix}",
                        f"blueprint_purchase_{suffix}",
                    ]),
                ]
            )
            # Genera el SVG y el PNG. Si falla, se añade a la excepción el contexto
            # (pedido, línea, producto y plano) para localizar el problema.
            try:
                result = self._generate_evaluated_blueprint_svg(blueprint, evaluated_values)
            except ValidationError as exc:
                raise ValidationError(
                    self.env._(
                        "Pedido %(order)s, línea ID %(line)s, producto %(product)s, "
                        "plano %(plan)s (ID %(plan_id)s): %(reason)s",
                        order=self.order_id.name,
                        line=self.id,
                        product=self.product_id.display_name,
                        plan=blueprint.name,
                        plan_id=blueprint.id,
                        reason=str(exc),
                    )
                ) from exc
            # Borra los adjuntos generados antes para este plano (los sustituye el nuevo).
            previous.unlink()
            evaluated_svgs.append(
                {
                    "attachment_id": result["attachment_id"],
                    "markup": result["svg_markup"],
                    "png_base64": result["png_base64"],
                    "blueprint_name": blueprint.name,
                }
            )

        if not evaluated_svgs:
            _logger.warning(
                f"[Blueprint] No se generó ningún SVG evaluado para línea {self.id}"
            )

        return evaluated_svgs

    def _get_blueprint_attribute_values(self):
        """
        Devuelve un dict con los valores de variables para las fórmulas del blueprint,
        igual que hacía el antiguo hook pero sin usar ningún modelo externo.

        Claves del dict: nombres de variables (mmA, mmB, etc.).
        Valores: normalmente enteros (medidas), si se pueden convertir.
        """
        self.ensure_one()
        result = {}

        _logger.debug(
            "[Blueprint][ATTR] Iniciando extracción de variables para fórmulas. "
            "Linea ID: %s, Producto: %s",
            self.id,
            getattr(self, "product_id", False) and self.product_id.display_name or "-",
        )

        # --- Atributos personalizados (custom) (opcional) ---
        # Cada valor custom con ptav.is_custom=True define una variable (ptav.name)
        if "product_custom_attribute_value_ids" in self._fields:
            for val in self.product_custom_attribute_value_ids:
                ptav = val.custom_product_template_attribute_value_id
                if ptav and ptav.is_custom:
                    var_name = ptav.name
                    _logger.debug(
                        "[Blueprint][ATTR] Encontrado atributo personalizado: %s "
                        "(is_custom) → variable '%s'",
                        ptav.display_name,
                        var_name,
                    )
                    if val.custom_value is not None:
                        try:
                            int_value = int(val.custom_value)
                            result[var_name] = int_value
                            _logger.debug(
                                "[Blueprint][ATTR] Variable '%s' definida por "
                                "custom_value: %s (valor crudo: %r)",
                                var_name,
                                int_value,
                                val.custom_value,
                            )
                        except Exception as e:
                            _logger.warning(
                                "[Blueprint][ATTR] No se pudo convertir custom_value "
                                "'%r' a int para variable '%s' (Error: %s)",
                                val.custom_value,
                                var_name,
                                e,
                            )
                    else:
                        _logger.debug(
                            "[Blueprint][ATTR] custom_value es None para variable "
                            "'%s' (atributo: %s)",
                            var_name,
                            ptav.display_name,
                        )

        # --- Atributos estándar proyectados como variable, si el atributo tiene
        #     algún valor is_custom (para obtener el "alias" de variable) ---
        # Ejemplo: el atributo "Altura" tiene un valor is_custom "mmAltura";
        # si el valor elegido es "1500", la variable mmAltura vale 1500.
        std_values = (
            self.product_template_attribute_value_ids
            + self.product_no_variant_attribute_value_ids
        ).filtered(lambda v: not v.is_custom)

        for val in std_values:
            attr = val.attribute_id
            custom_vals = attr.value_ids.filtered(lambda v: v.is_custom)
            if not custom_vals:
                _logger.debug(
                    "[Blueprint][ATTR] Atributo '%s' (%s) ignorado: "
                    "no tiene valores is_custom.",
                    attr.display_name,
                    attr.name,
                )
                continue  # Este atributo no tiene variable asociada
            var_name = custom_vals[0].name
            if var_name in result:
                _logger.debug(
                    "[Blueprint][ATTR] Variable '%s' ya fue definida previamente, "
                    "se omite atributo estándar '%s'.",
                    var_name,
                    attr.display_name,
                )
                continue
            try:
                # Si el nombre del valor es un número (por ejemplo '1500' mmAltura)
                int_value = int(val.name)
                result[var_name] = int_value
                _logger.debug(
                    "[Blueprint][ATTR] Variable '%s' definida a partir de "
                    "valor estándar: %s (valor: %s)",
                    var_name,
                    int_value,
                    val.display_name,
                )
            except ValueError as e:
                _logger.debug(
                    "[Blueprint][ATTR] Valor estándar '%s' para atributo '%s' "
                    "no es convertible a int (ignorado). Error: %s",
                    val.name,
                    attr.display_name,
                    e,
                )

        _logger.debug(
            "[Blueprint][ATTR] Resultado final de variables extraídas para "
            "línea %s: %r",
            self.id,
            result,
        )

        return result

    def _get_blueprint_display_attributes(self):
        """Devuelve lista de dicts [{'attr': 'Color', 'value': 'Blanco'}, ...]
        sin depender del módulo externo.

        Se usa para mostrar, en el plano, un resumen de los atributos seleccionados.
        """
        self.ensure_one()
        items = []

        # variantes / dinámicos
        for v in self.product_template_attribute_value_ids:
            items.append({"attr": v.attribute_id.name, "value": v.name})

        # no_variant
        for v in self.product_no_variant_attribute_value_ids:
            items.append({"attr": v.attribute_id.name, "value": v.name})

        # custom (si existe)
        if "product_custom_attribute_value_ids" in self._fields:
            for cav in self.product_custom_attribute_value_ids:
                ptav = getattr(cav, "custom_product_template_attribute_value_id", False)
                if ptav:
                    label = ptav.name
                    val = getattr(cav, "custom_value", None)
                    shown = f"{label}: {val}" if val not in (None, False, "") else label
                    items.append({"attr": ptav.attribute_id.name, "value": shown})

        return items
