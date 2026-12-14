from odoo import _, Command, models
from odoo.exceptions import UserError


class StockMove(models.Model):
    _inherit = "stock.move"

    def _prepare_procurement_values(self):
        values = super()._prepare_procurement_values()
        self.ensure_one()

        parent_mo = self.raw_material_production_id
        if parent_mo and parent_mo.sale_line_id:
            values["sale_line_id"] = parent_mo.sale_line_id.id
            values["mrp_component_sale_line_id"] = parent_mo.sale_line_id.id

        return values


    def _adjust_procure_method(self, picking_type_code=False):
        result = super()._adjust_procure_method(
            picking_type_code=picking_type_code
        )
        for move in self:
            if (
                not move.raw_material_production_id
                or move.state in ("done", "cancel")
                or move.picked
                or move.product_uom_qty <= 0
            ):
                continue
            move = move.with_company(move.company_id)
            rules = move.env["stock.rule"]
            product = move.product_id
            if not rules._is_special_height_product(product):
                continue

            bom = move.env["mrp.bom"]._bom_find(
                product, company_id=move.company_id.id, bom_type="normal"
            )[product]
            if not rules._is_special_height_cut_bom(product, bom):
                continue

            if not move.raw_material_production_id.sale_line_id:
                raise UserError(
                    _("A custom-height component requires a sales line: %s")
                    % product.display_name
                )

            warehouse = move.warehouse_id or move.picking_type_id.warehouse_id
            route = warehouse.manufacture_pull_id.route_id
            if (
                not route
                or not route.active
                or route not in (product.route_ids | product.categ_id.total_route_ids)
            ):
                raise UserError(
                    _("Missing manufacturing route for custom-height component: %s")
                    % product.display_name
                )

            values = {
                "route_ids": route,
                "warehouse_id": warehouse,
                "company_id": move.company_id,
            }
            rule = rules._get_rule(product, move.location_id, values)
            if (
                not rule
                or rule.action != "manufacture"
                or rule.route_id != route
                or (rule.company_id and rule.company_id != move.company_id)
            ):
                raise UserError(
                    _("No direct manufacturing rule for %s at %s")
                    % (product.display_name, move.location_id.display_name)
                )
            supply_bom = rule._get_matching_bom(
                product, move.company_id, values
            )
            if not rules._is_special_height_cut_bom(product, supply_bom):
                raise UserError(
                    _("No custom-height cutting bill of materials for %s")
                    % product.display_name
                )

            # Always manufacture custom-height pieces for their own sales
            # line; an existing piece of the same variant may have a
            # different physical height.
            vals = {
                "procure_method": "make_to_order",
                "route_ids": [Command.set(route.ids)],
            }
            # A hybrid rule would subtract available stock from procurement.
            if move.rule_id.procure_method == "mts_else_mto":
                vals["rule_id"] = False
            move.write(vals)
        return result
