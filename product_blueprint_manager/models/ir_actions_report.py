from odoo import models


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    def get_paperformat(self):
        # Follow the sales blueprint's live settings, including company defaults
        # and layouts configured by other modules.
        if (
            len(self) == 1
            and self.report_name
            == "product_blueprint_manager.report_mrp_blueprint_line"
        ):
            sale_report = self.env.ref(
                "product_blueprint_manager.action_report_sale_order_blueprint"
            )
            return sale_report.get_paperformat()
        return super().get_paperformat()
