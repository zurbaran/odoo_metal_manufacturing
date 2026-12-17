"""Tests de seguridad: comprueban que no existen ACL propias (el módulo no define security/) y que las fórmulas maliciosas se rechazan."""
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestConfiguratorSecurity(TransactionCase):
    """Pruebas de seguridad del evaluador de fórmulas y de la ausencia de permisos propios."""
    def test_custom_acls_do_not_grant_permissions(self):
        """Verifica que los XMLID de ACL indicados no existen en el módulo."""
        for xmlid in (
            "product_configurator_attribute_price.access_product_template_attribute_value",
            "product_configurator_attribute_price.access_sale_order_line",
        ):
            self.assertFalse(self.env.ref(xmlid, raise_if_not_found=False))

    def test_safe_formula_evaluation(self):
        """Verifica que fórmulas válidas dan el resultado esperado con el evaluador seguro."""
        model = self.env["product.template.attribute.value"]
        self.assertEqual(
            model._safe_eval(
                "((custom_value + 49) // 50 - 10) * 5",
                {"custom_value": 700, "price_so_far": 1000},
            ),
            20,
        )
        self.assertEqual(
            model._safe_eval(
                "price_so_far * 0.2",
                {"custom_value": 700, "price_so_far": 1000},
            ),
            200.0,
        )

    def test_unsafe_formula_is_rejected(self):
        """Verifica que expresiones con acceso a atributos internos o a importaciones lanzan ValueError."""
        model = self.env["product.template.attribute.value"]
        attacks = (
            "(1).__class__.__mro__",
            "__import__('os').system('id')",
            "custom_value.__class__",
        )
        for expression in attacks:
            with self.assertRaises(ValueError, msg=expression):
                model._safe_eval(
                    expression,
                    {"custom_value": 700, "price_so_far": 1000},
                )
