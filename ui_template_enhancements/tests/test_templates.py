"""Tests de las plantillas y formatos de informes de ui_template_enhancements."""
from odoo.tests.common import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestTemplates(TransactionCase):
    """Pruebas de las plantillas: sin branding de Odoo en los informes, en el correo de contraseña y con el formato compacto."""
    def test_external_reports(self):
        """En presupuestos y facturas no hay columnas de impuestos y las direcciones usan formato de contacto con email."""
        for xmlid, column in (
            ("sale.report_saleorder_document", "td_product_taxes"),
            ("account.report_invoice_document", "td_taxes"),
        ):
            with self.subTest(xmlid=xmlid):
                arch = self.env.ref(xmlid)._get_combined_arch()
                self.assertFalse(arch.xpath(f"//*[@name='{column}']"))
                self.assertTrue(arch.xpath("//*[@t-options and contains(@t-options, 'email')]"))

    def test_password_reset_keeps_action(self):
        """El correo de restablecer contraseña no tiene enlaces a odoo.com, y conserva el enlace de acción."""
        arch = self.env.ref("auth_signup.reset_password_email")._get_combined_arch()
        self.assertFalse(arch.xpath("//a[contains(@href,'odoo.com')]"))
        self.assertTrue(arch.xpath("//a[@t-att-href or @t-attf-href]"))

    def test_report_paperformat(self):
        """Los informes de factura y presupuesto usan el formato de papel compacto."""
        compact = self.env.ref("ui_template_enhancements.paperformat_ute_external_compact")
        for xmlid in ("account.account_invoices", "sale.action_report_saleorder"):
            self.assertEqual(self.env.ref(xmlid).paperformat_id, compact)
