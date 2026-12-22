"""Tests del cálculo de precio de líneas de pedido con fórmulas y price_extra, con medidas personalizadas."""
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAttributePriceComputation(TransactionCase):
    """Prueba el precio de línea con fórmula, la conservación de precios manuales y las validaciones al confirmar."""
    @classmethod
    def setUpClass(cls):
        """Crea atributo 'Largo' con valor personalizado, producto con precio base 100, fórmula custom_value * 0.5 y price_extra 10."""
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {"name": "Largo", "create_variant": "no_variant"}
        )
        cls.attribute_value = cls.env["product.attribute.value"].create(
            {
                "name": "Valor Largo",
                "attribute_id": cls.attribute.id,
                "is_custom": True,
            }
        )
        cls.product_template = cls.env["product.template"].create(
            {
                "name": "Producto Base",
                "type": "consu",
                "list_price": 100.0,
                "standard_price": 80.0,
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": cls.attribute.id,
                            "value_ids": [(6, 0, [cls.attribute_value.id])],
                        },
                    )
                ],
            }
        )
        cls.product = cls.product_template.product_variant_id
        cls.ptav = (
            cls.product_template.attribute_line_ids.product_template_value_ids.filtered(
                lambda value: value.product_attribute_value_id == cls.attribute_value
            )
        )
        cls.ptav.write(
            {
                "price_formula": "custom_value * 0.5",
                "price_extra": 10.0,
            }
        )
        partner = cls.env["res.partner"].create({"name": "Price Formula Partner"})
        cls.order = cls.env["sale.order"].create({"partner_id": partner.id})

    def _create_priced_line(self):
        """Crea una línea con medida 200 y recalcula su precio."""
        line = self.env["sale.order.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "product_uom_qty": 1.0,
            }
        )
        self.env["product.attribute.custom.value"].create(
            {
                "sale_order_line_id": line.id,
                "custom_product_template_attribute_value_id": self.ptav.id,
                "custom_value": "200",
            }
        )
        line.invalidate_recordset(["product_custom_attribute_value_ids"])
        line.with_context(force_price_recomputation=True)._compute_price_unit()

        return line

    def test_price_computation_with_formula_and_price_extra(self):
        """Esperado: 100 base + 200*0.5 de fórmula + 10 de price_extra."""
        line = self._create_priced_line()
        expected_price = line.currency_id.round(100 + (200 * 0.5) + 10)
        self.assertEqual(line.price_unit, expected_price)
        self.assertEqual(line.technical_price_unit, expected_price)

    def test_manual_price_is_preserved(self):
        """Un precio escrito a mano (777) no debe recalcularse."""
        line = self.env["sale.order.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "product_uom_qty": 1.0,
            }
        )
        line.price_unit = 777.0
        line._compute_price_unit()
        self.assertEqual(line.price_unit, 777.0)

        self.assertAlmostEqual(line._price_with_attributes(0.12345), 0.12345)

    def test_confirmation_keeps_negotiated_price(self):
        """INV-PRE-03. Una fórmula válida no sustituye el precio pactado."""
        line = self._create_priced_line()
        line.price_unit = 777.0
        self.order.action_confirm()
        self.assertEqual(self.order.state, "sale")
        self.assertEqual(line.price_unit, 777.0)

    def test_confirmation_rechecks_invalid_formula(self):
        """Una fórmula que divide por cero debe impedir confirmar el pedido."""
        self._create_priced_line()
        self.ptav.price_formula = "custom_value / 0"
        with self.assertRaises(ValidationError):
            self.order.action_confirm()
        self.assertEqual(self.order.state, "draft")

    def test_confirmation_requires_custom_measurement(self):
        """Sin medida pendiente, al confirmar debe fallar; con fórmula '0.001' debe dar 100.001."""
        line = self.env["sale.order.line"].create(
            {
                "order_id": self.order.id,
                "product_id": self.product.id,
                "product_no_variant_attribute_value_ids": [(6, 0, self.ptav.ids)],
            }
        )
        with self.assertRaises(ValidationError):
            line._price_with_attributes(100, confirming=True)
        self.ptav.price_formula = "0.001"
        self.assertAlmostEqual(line._price_with_attributes(100), 100.001)
