"""Extensión de ir.actions.report: asigna el formato de papel compacto a los informes de venta, compra, factura y albarán."""
from odoo import api, models


class IrActionsReport(models.Model):
    """Extiende ir.actions.report para aplicar el formato de papel compacto a los informes con dirección."""
    _inherit = "ir.actions.report"

    @api.model
    def _ute_apply_compact_external_paperformat(self):
        """Apply the compact format to reports present at XML load time.

        Missing optional XML IDs are skipped. Installing another report
        later does not replay this write automatically (BR-UI-02).
        """
        # Formato de papel creado en views/report_paperformat.xml.
        paperformat = self.env.ref(
            "ui_template_enhancements.paperformat_ute_external_compact"
        )

        # Informes a los que se aplica. Algunos pertenecen a módulos que pueden no estar instalados.
        report_xmlids = (
            "account.account_invoices",
            "account.account_invoices_without_payment",
            "l10n_es_aeat_mod347.347_partner",
            "purchase.action_report_purchase_order",
            "purchase.report_purchase_quotation",
            "sale.action_report_pro_forma_invoice",
            "product_blueprint_manager.action_report_sale_order_blueprint",
            "sale_pdf_quote_builder.action_report_saleorder_raw",
            "sale.action_report_saleorder",
            "stock.action_report_delivery",
            "stock.action_report_picking",
        )

        for xmlid in report_xmlids:
            # Busca cada informe sin fallar si el módulo no está instalado.
            action = self.env.ref(xmlid, raise_if_not_found=False)
            # Solo se modifica si el registro existe y es un informe.
            if action and action._name == "ir.actions.report":
                # Asigna el formato compacto (con sudo, porque el usuario puede no tener permisos sobre informes).
                action.sudo().write({"paperformat_id": paperformat.id})

        return True
