"""Tests de price_formula y de calculate_price_increment, sin crear pedidos."""
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPriceFormula(TransactionCase):
    """Prueba el cálculo del incremento de precio de un valor de atributo con fórmula."""
    @classmethod
    def setUpClass(cls):
        """Crea un atributo sin variantes con un valor y una plantilla de producto para probar las fórmulas."""
        super().setUpClass()
        attribute = cls.env["product.attribute"].create(
            {"name": "Formula Attribute", "create_variant": "no_variant"}
        )
        value = cls.env["product.attribute.value"].create(
            {"name": "Formula Value", "attribute_id": attribute.id}
        )
        template = cls.env["product.template"].create(
            {
                "name": "Formula Product",
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [(6, 0, [value.id])],
                        },
                    )
                ],
            }
        )
        cls.ptav = template.attribute_line_ids.product_template_value_ids

    def test_calculate_price_increment_formula(self):
        """Fórmula simple: custom_value * 2 debe dar 20 para 10."""
        self.ptav.write({"price_formula": "custom_value * 2", "price_extra": 0})
        self.assertEqual(self.ptav.calculate_price_increment(10, 0), 20)

    def test_calculate_price_increment_no_formula(self):
        """Sin fórmula debe devolverse price_extra."""
        self.ptav.write({"price_formula": False, "price_extra": 5})
        self.assertEqual(self.ptav.calculate_price_increment(10, 0), 5)

    def test_calculate_price_increment_negative(self):
        """Un resultado negativo se fija en 0."""
        self.ptav.write({"price_formula": "custom_value - 50", "price_extra": 0})
        self.assertEqual(self.ptav.calculate_price_increment(10, 0), 0)

    def test_calculate_price_increment_error(self):
        """Una fórmula inválida debe lanzar ValidationError."""
        self.ptav.write({"price_formula": "custom_value *** 2", "price_extra": 0})
        with self.assertRaises(ValidationError):
            self.ptav.calculate_price_increment(10, 0)

    def test_math_formula_and_price_so_far(self):
        """Comprueba math.ceil y price_so_far en la misma fórmula."""
        self.ptav.write(
            {"price_formula": "math.ceil(custom_value / 50) + price_so_far * 0.1"}
        )
        self.assertEqual(self.ptav.calculate_price_increment(101, 100), 13.0)
