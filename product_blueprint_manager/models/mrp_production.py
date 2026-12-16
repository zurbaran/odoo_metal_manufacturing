from odoo import _, models
from odoo.exceptions import AccessError, UserError


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    def action_print_blueprint_mrp(self):
        if not self.env.user.has_group(
            "product_blueprint_manager.group_product_blueprint_user"
        ):
            raise AccessError(_("No tiene permisos para generar planos de producto."))
        self.ensure_one()
        self.check_access("read")
        lines = self.sale_line_id | self.move_dest_ids.sale_line_id
        if not lines:
            lines = self.reference_ids.sale_ids.order_line.filtered(
                lambda line: line.product_id == self.product_id
                and not line.display_type
            )
        if len(lines) != 1 or lines.company_id != self.company_id:
            raise UserError(
                _("No se puede identificar una única línea de venta para esta OF.")
            )
        lines.check_access("read")
        return self.env.ref(
            "product_blueprint_manager.action_report_mrp_blueprint_line"
        ).report_action(lines)
