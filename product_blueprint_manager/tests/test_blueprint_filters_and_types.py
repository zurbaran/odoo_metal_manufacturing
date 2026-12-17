"""Pruebas de filtrado de planos por atributo y tipo (fabricación/compra)."""

import base64

from odoo.tests.common import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestBlueprintFilters(TransactionCase):
    """Prueba de filtrado de planos por atributo en un producto con variantes."""
    def test_blueprint_filtered_by_attribute(self):
        """Un plano con condición de atributo aparece en la línea del producto que cumple la condición."""
        attr = self.env["product.attribute"].create({"name": "Vidrio"})
        val = self.env["product.attribute.value"].create(
            {"name": "Transparente", "attribute_id": attr.id}
        )
        tmpl = self.env["product.template"].create(
            {
                "name": "Producto con Filtro",
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attr.id,
                            "value_ids": [(6, 0, [val.id])],
                        },
                    )
                ],
            }
        )

        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>'
        blueprint = self.env["product.blueprint"].create(
            {
                "name": "Plano Solo Transparente",
                "product_id": tmpl.id,
                "blueprint_condition_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attr.id,
                            "value_ids": [(6, 0, [val.id])],
                        },
                    )
                ],
                "file": base64.b64encode(svg),
                "type_blueprint": "manufacturing",
            }
        )

        partner = self.env["res.partner"].create({"name": "Blueprint Test Partner"})
        order = self.env["sale.order"].create({"partner_id": partner.id})
        line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": tmpl.product_variant_id.id,
                "product_uom_qty": 1,
            }
        )

        names = [item["blueprint_name"] for item in line._get_evaluated_blueprint()]
        self.assertIn(blueprint.name, names)
