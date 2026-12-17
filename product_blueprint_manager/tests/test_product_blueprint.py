"""Pruebas básicas del modelo product.blueprint."""

import base64

from odoo.tests.common import TransactionCase


class TestProductBlueprint(TransactionCase):
    """Pruebas básicas del modelo de plano: extracción de fórmulas y aplicación por atributo."""
    @classmethod
    def setUpClass(cls):
        """Crea un producto y un cliente de prueba para todos los tests de la clase."""
        super().setUpClass()
        cls.product = cls.env["product.template"].create(
            {"name": "Test product", "type": "consu"}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Partner"})

    def test_extract_svg_formulas_creates_names(self):
        """Extraer las fórmulas del SVG crea la etiqueta con su id y su estilo."""
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' width='100' height='100'>"
            "<text id='f1' class='odoo-formula' style='fill:#ff0000;font-size:14px'>"
            "{{LENGTH}}</text></svg>"
        )
        blueprint = self.env["product.blueprint"].create(
            {
                "name": "Blueprint 1",
                "file": base64.b64encode(svg.encode()),
                "product_id": self.product.id,
                "blueprint_condition_ids": [],
            }
        )
        blueprint._extract_svg_formulas()
        formula_name = self.env["product.blueprint.formula.name"].search(
            [("name", "=", "LENGTH"), ("blueprint_id", "=", blueprint.id)]
        )
        self.assertEqual(len(formula_name), 1)
        self.assertEqual(formula_name.svg_element_id, "f1")
        self.assertEqual(formula_name.fill_color, "#ff0000")
        self.assertEqual(formula_name.font_size, "14px")

    def test_blueprint_applies_only_with_matching_attribute_value(self):
        """El plano solo se genera para la variante cuyo atributo cumple la condición."""
        attribute = self.env["product.attribute"].create({"name": "Size"})
        value_s = self.env["product.attribute.value"].create(
            {"name": "S", "attribute_id": attribute.id}
        )
        value_l = self.env["product.attribute.value"].create(
            {"name": "L", "attribute_id": attribute.id}
        )
        self.product.attribute_line_ids = [
            (
                0,
                0,
                {
                    "attribute_id": attribute.id,
                    "value_ids": [(6, 0, [value_s.id, value_l.id])],
                },
            )
        ]
        variant_s = self.product.product_variant_ids.filtered(
            lambda p: value_s
            in p.product_template_attribute_value_ids.mapped("product_attribute_value_id")
        )[0]
        variant_l = self.product.product_variant_ids.filtered(
            lambda p: value_l
            in p.product_template_attribute_value_ids.mapped("product_attribute_value_id")
        )[0]

        svg = "<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'></svg>"
        self.env["product.blueprint"].create(
            {
                "name": "Blueprint 2",
                "file": base64.b64encode(svg.encode()),
                "product_id": self.product.id,
                "blueprint_condition_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [(6, 0, [value_s.id])],
                        },
                    )
                ],
            }
        )
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        line_s = self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": variant_s.id, "product_uom_qty": 1}
        )
        line_l = self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": variant_l.id, "product_uom_qty": 1}
        )
        self.assertTrue(line_s._get_evaluated_blueprint())
        self.assertEqual(line_l._get_evaluated_blueprint(), [])
