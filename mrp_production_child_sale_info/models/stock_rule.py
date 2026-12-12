import re

from odoo import _, api, models
from odoo.exceptions import UserError


class StockRule(models.Model):
    _inherit = "stock.rule"

    @api.model
    def _get_procurements_to_merge_groupby(self, procurement):
        # Preserve the originating sales line BEFORE native buy procurements
        # are merged, as well as when matching existing purchase lines.
        return super()._get_procurements_to_merge_groupby(procurement) + (
            procurement.values.get("mrp_component_sale_line_id") or False,
        )


    @api.model
    def _is_special_height_product(self, product):
        """Recognize the custom height value without database-specific IDs."""
        return any(
            ptav.attribute_id.name == "Altura"
            and ptav.product_attribute_value_id.is_custom
            for ptav in product.with_context(lang=None).product_template_attribute_value_ids
        )

    @api.model
    def _is_special_height_cut_bom(self, product, bom):
        """Opt in through the existing vertical subproduct cut formula marker.

        The quantity formula addon is optional: ordinary installations keep
        the original procurement behavior.
        """
        if (
            not bom
            or bom.type != "normal"
            or not self._is_special_height_product(product)
            or "quantity_formula" not in self.env["mrp.bom.line"]._fields
        ):
            return False
        return any(
            re.search(
                r"^\s*RAW_CONTEXT\s*=\s*(['\"])subproduct_cut\1\s*(?:#.*)?$",
                line.quantity_formula or "",
                flags=re.MULTILINE,
            )
            for line in bom.bom_line_ids
        )

    def _make_mo_get_domain(self, procurement, bom):
        domain = super()._make_mo_get_domain(procurement, bom)
        if not self._is_special_height_cut_bom(procurement.product_id, bom):
            return domain

        sale_line = procurement.values.get("sale_line_id")
        sale_line_id = sale_line.id if hasattr(sale_line, "id") else sale_line
        destinations = procurement.values.get("move_dest_ids")
        if destinations and hasattr(destinations, "raw_material_production_id"):
            parent_lines = destinations.raw_material_production_id.sale_line_id
            if len(parent_lines) > 1 or (
                sale_line_id and parent_lines and sale_line_id != parent_lines.id
            ):
                raise UserError(_("Conflicting sales lines for a custom-height component."))
            if not sale_line_id and parent_lines:
                sale_line_id = parent_lines.id

        if not sale_line_id:
            raise UserError(
                _("A custom-height component requires a sales line: %s")
                % procurement.product_id.display_name
            )
        return tuple(domain) + (("sale_line_id", "=", sale_line_id),)
