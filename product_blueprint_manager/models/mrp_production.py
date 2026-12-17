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
        parents = self.move_dest_ids.raw_material_production_id
        lines = (
            self.sale_line_id | self.move_dest_ids.sale_line_id | parents.sale_line_id
        )
        if not lines:
            orders = (self.reference_ids | parents.reference_ids).sale_ids
            candidates = orders.order_line.filtered(
                lambda line: line.product_id
                and not line.display_type
                and not line.is_downpayment
            )
            # A child MO can manufacture a component absent from the order.
            # Only fall back to another product if there is one possible line.
            lines = (
                candidates.filtered(lambda line: line.product_id == self.product_id)
                or candidates
            )
        if len(lines) != 1 or lines.company_id != self.company_id:
            raise UserError(
                _("No se puede identificar una única línea de venta para esta OF.")
            )
        lines.check_access("read")
        return self.env.ref(
            "product_blueprint_manager.action_report_mrp_blueprint_line"
        ).report_action(lines)
