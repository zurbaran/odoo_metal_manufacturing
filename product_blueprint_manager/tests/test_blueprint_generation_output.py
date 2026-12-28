"""Tests de generación de planos: adjuntos, límites de SVG, fuentes incrustadas, transformaciones y cambio de tipo."""
import base64

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


from ..utils.svg import parse_drawing


@tagged("-at_install", "post_install")
class TestBlueprintGeneration(TransactionCase):
    """Pruebas de la generación de adjuntos SVG/PNG y de las validaciones del SVG."""
    def test_attachment_generated(self):
        """Comprueba que se genera el adjunto SVG y el PNG, y que un plano con fórmula sin valor da error."""
        template = self.env["product.template"].create(
            {"name": "Blueprint Generation Product"}
        )
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"></svg>'
        blueprint = self.env["product.blueprint"].create(
            {
                "name": "Generated Blueprint",
                "product_id": template.id,
                "type_blueprint": "manufacturing",
                "file": base64.b64encode(svg),
            }
        )
        partner = self.env["res.partner"].create(
            {"name": "Blueprint Generation Partner"}
        )
        order = self.env["sale.order"].create({"partner_id": partner.id})
        line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": template.product_variant_id.id,
                "product_uom_qty": 1,
            }
        )

        generated = line._get_evaluated_blueprint()

        self.assertEqual(len(generated), 1)
        self.assertEqual(generated[0]["blueprint_name"], blueprint.name)
        self.assertTrue(generated[0]["png_base64"])

        attachment = self.env["ir.attachment"].browse(generated[0]["attachment_id"])
        self.assertTrue(attachment.exists())
        self.assertEqual(attachment.res_model, "sale.order.line")
        self.assertEqual(attachment.res_id, line.id)
        self.assertEqual(attachment.mimetype, "image/svg+xml")
        self.assertTrue(attachment.datas)

        line._get_evaluated_blueprint("purchase")
        self.assertTrue(attachment.exists())

        blueprint.file = base64.b64encode(
            svg.replace(
                b"</svg>", b'<text id="a" class="odoo-formula">{{Missing}}</text></svg>'
            )
        )
        with self.assertRaises(ValidationError):
            line._get_evaluated_blueprint()
        # INV-PLA-04. Un fallo de cotas no debe borrar el último SVG válido.
        self.assertTrue(attachment.exists())

    def test_batch_write_and_svg_limits(self):
        """Comprueba escritura en lote y que los SVG no válidos o con script se rechazan."""
        template = self.env["product.template"].create({"name": "Drawing"})
        model = self.env["product.blueprint"]
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"/>'
        plans = model.create(
            [
                {"product_id": template.id, "name": name, "file": base64.b64encode(svg)}
                for name in ("Front", "Side")
            ]
        )
        plans.write({"file": base64.b64encode(svg), "type_blueprint": "purchase"})
        self.assertEqual(set(plans.mapped("type_blueprint")), {"purchase"})
        for invalid in (
            b"not XML",
            svg.replace(b"50", b"10000"),
            svg.replace(b"/>", b"><script/></svg>"),
        ):
            with self.assertRaises(ValidationError):
                plans.write({"file": base64.b64encode(invalid)})

    def test_embedded_svg_font_and_evaluated_dimension(self):
        """Comprueba que una fuente SVG incrustada se conserva y que la cota se sustituye por su valor."""
        svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="160" height="70">
          <defs>
            <perspective xmlns="http://www.inkscape.org/namespaces/inkscape"/>
            <font id="drawing" horiz-adv-x="600">
              <font-face font-family="Drawing" units-per-em="1000">
                <font-face-src><font-face-name name="Drawing"/></font-face-src>
              </font-face>
              <missing-glyph horiz-adv-x="500"/>
              <glyph unicode="A" d="M0 0L200 500L400 0Z"/>
              <hkern u1="A" u2="V" k="50"/>
              <vkern u1="A" u2="V" k="10"/>
            </font>
            <style type="text/css">
              @font-face { font-family:"Drawing"; src:url("#drawing") format(svg) }
              .outline { stroke:#333; stroke-width:1; stroke-dasharray:1 2 }
              .label { font-weight:normal; font-size:12px; font-family:'Drawing' }
            </style>
          </defs>
          <namedview xmlns="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"/>
          <path class="outline" d="M1 1L150 1"/>
          <text class="label" x="5" y="24" font-family="Drawing">A</text>
          <text id="measure" class="odoo-formula" x="20" y="50">{{Ancho}}</text>
        </svg>"""
        product = self.env["product.product"].create({"name": "Panel"})
        order = self.env["sale.order"].create(
            {"partner_id": self.env.company.partner_id.id}
        )
        line = self.env["sale.order.line"].create(
            {"product_id": product.id, "order_id": order.id}
        )
        plan = self.env["product.blueprint"].create(
            {
                "name": "Embedded font",
                "product_id": product.product_tmpl_id.id,
                "file": base64.b64encode(svg),
            }
        )
        label = self.env["product.blueprint.formula.name"].search(
            [("blueprint_id", "=", plan.id), ("name", "=", "Ancho")]
        )
        self.env["product.blueprint.formula"].create(
            {
                "name": label.id,
                "blueprint_id": plan.id,
                "product_id": plan.product_id.id,
                "formula_expression": "200 + 15",
            }
        )
        (result,) = line._get_evaluated_blueprint()
        self.assertTrue(base64.b64decode(result["png_base64"]).startswith(b"\x89PNG"))
        attachment = self.env["ir.attachment"].browse(result["attachment_id"])
        evaluated = base64.b64decode(attachment.datas)
        self.assertIn(b'<font id="drawing"', evaluated)
        self.assertIn(b">215</text>", evaluated)
        self.assertIn(b".outline", evaluated)
        self.assertNotIn(b"<namedview", evaluated)
        self.assertNotIn(b"<perspective", evaluated)

    def test_repeated_label_uses_the_formula_of_its_own_node(self):
        """INV-PLA-03. Dos cotas con el mismo nombre conservan cada una su fórmula."""
        svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="160" height="70">
          <text id="full" class="odoo-formula" x="5" y="20">{{Ancho}}</text>
          <text id="half" class="odoo-formula" x="5" y="50">{{Ancho}}</text>
        </svg>"""
        product = self.env["product.product"].create({"name": "Panel"})
        order = self.env["sale.order"].create(
            {"partner_id": self.env.company.partner_id.id}
        )
        line = self.env["sale.order.line"].create(
            {"product_id": product.id, "order_id": order.id}
        )
        plan = self.env["product.blueprint"].create(
            {
                "name": "Repeated label",
                "product_id": product.product_tmpl_id.id,
                "file": base64.b64encode(svg),
            }
        )
        labels = {
            label.svg_element_id: label
            for label in self.env["product.blueprint.formula.name"].search(
                [("blueprint_id", "=", plan.id)]
            )
        }

        def add_formula(node, expression):
            """Asocia una expresión a la etiqueta del nodo indicado."""
            return self.env["product.blueprint.formula"].create(
                {
                    "name": labels[node].id,
                    "blueprint_id": plan.id,
                    "product_id": plan.product_id.id,
                    "formula_expression": expression,
                }
            )

        def dimensions():
            """Devuelve las cotas impresas en el orden del dibujo."""
            (result,) = line._get_evaluated_blueprint()
            data = self.env["ir.attachment"].browse(result["attachment_id"]).datas
            root, _size = parse_drawing(data)
            return [node.text for node in root.iter("{*}text")]

        add_formula("full", "1000")
        # Una sola fórmula sirve para todas las cotas con ese nombre.
        self.assertEqual(dimensions(), ["1000", "1000"])
        half = add_formula("half", "1000 / 2")
        self.assertEqual(dimensions(), ["1000", "500"])

        # Un nodo sin fórmula propia no puede elegir entre dos distintas.
        plan.file = base64.b64encode(
            svg.replace(
                b"</svg>",
                b'<text id="new" class="odoo-formula" x="5" y="60">{{Ancho}}</text></svg>',
            )
        )
        with self.assertRaises(ValidationError):
            line._get_evaluated_blueprint()
        half.formula_expression = "1000"
        self.assertEqual(dimensions(), ["1000", "1000", "1000"])

    def test_embedded_font_is_still_validated(self):
        """Comprueba que las fuentes incrustadas con recursos externos o scripts se rechazan."""
        model = self.env["product.blueprint"]
        for child in (
            b'<font-face><font-face-src><font-face-uri href="https://example.org/font"/></font-face-src></font-face>',
            b'<glyph onload="invalid"/>',
            b"<glyph><script/></glyph>",
            b'<glyph><use href="https://example.org/drawing.svg"/></glyph>',
        ):
            svg = (
                b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
                b"<defs><font>" + child + b"</font></defs></svg>"
            )
            with self.subTest(child=child), self.assertRaises(ValidationError):
                model._sanitize_svg_content(base64.b64encode(svg))

    def test_a4_transform_keeps_fractional_pixels(self):
        """Comprueba la conversión de mm a píxeles (297×210 mm A4) a 300 ppp."""
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm"/>'
        _, (width, height) = parse_drawing(base64.b64encode(svg))
        self.assertAlmostEqual(width, 297 * 300 / 25.4)
        self.assertAlmostEqual(height, 210 * 300 / 25.4)

    def test_stylesheet_rejects_external_resources_and_layout_overrides(self):
        """Comprueba que las hojas de estilo con recursos externos o tamaños de página se rechazan."""
        for css in (
            b'@import "https://example.org/theme.css";',
            b'@font-face {src:url("https://example.org/font")}',
            b'@font-face {src:url("#unknown") format(svg)}',
            b'.line {fill:url("https://example.org/color")}',
            b".page {width:100000px}",
        ):
            svg = (
                b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
                b"<style>" + css + b"</style></svg>"
            )
            with self.subTest(css=css), self.assertRaises(ValidationError):
                parse_drawing(base64.b64encode(svg))

    def test_grouped_class_colors(self):
        """Comprueba colores rgb()/rgba() en selectores agrupados y que las formas no válidas se rechazan."""
        svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50">
          <style>.a, .b {fill:rgb(120,20,20); stroke:rgba(0,0,0,0.5)}</style>
          <rect class="b" width="20" height="20"/>
        </svg>"""
        root, _size = parse_drawing(base64.b64encode(svg))
        self.assertIn("rgb(120,20,20)", root[0].text)
        for invalid in (
            svg.replace(b".a, .b", b".a, *"),
            svg.replace(b".a, .b", b".a, .b > .c"),
            svg.replace(b"rgb(120,20,20)", b"rgb(10,url(external),10)"),
            svg.replace(b"rgb(120,20,20)", b"rgb(10,20)"),
        ):
            with self.assertRaises(ValidationError):
                parse_drawing(base64.b64encode(invalid))

    def test_switch_type_only_replaces_same_plan_and_line(self):
        """Al cambiar el tipo de un plano, solo se sustituyen sus adjuntos de la misma línea."""
        product = self.env["product.product"].create({"name": "Panel"})
        order = self.env["sale.order"].create(
            {"partner_id": self.env.company.partner_id.id}
        )
        line, other = self.env["sale.order.line"].create(
            [{"order_id": order.id, "product_id": product.id} for _ in range(2)]
        )
        plan, sibling = self.env["product.blueprint"].create(
            [
                {
                    "product_id": product.product_tmpl_id.id,
                    "name": name,
                    "file": base64.b64encode(
                        b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>'
                    ),
                }
                for name in ("Front", "Side")
            ]
        )
        attachments = self.env["ir.attachment"]

        def generated(record, kind):
            """Devuelve, por nombre de plano, el adjunto generado para un registro y un tipo (fabricación o compra)."""
            return {
                item["blueprint_name"]: attachments.browse(item["attachment_id"])
                for item in record._get_evaluated_blueprint(kind)
            }

        previous = generated(line, "manufacturing")
        untouched = generated(other, "manufacturing")
        plan.type_blueprint = "purchase"
        purchase = generated(line, "purchase")
        self.assertFalse(previous[plan.name].exists())
        self.assertTrue(previous[sibling.name].exists())
        self.assertTrue(untouched[plan.name].exists())
        self.assertTrue(purchase[plan.name].exists())
        plan.type_blueprint = "manufacturing"
        generated(line, "manufacturing")
        self.assertFalse(purchase[plan.name].exists())
