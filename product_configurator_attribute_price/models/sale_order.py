"""Extiende sale.order: al confirmar el pedido vuelve a calcular el precio de las líneas con fórmulas."""
from odoo import models


class SaleOrder(models.Model):
    """Extensión de sale.order: revalida los precios con fórmulas antes de confirmar."""
    _inherit = "sale.order"

    def action_confirm(self):
        """Valida las fórmulas antes de delegar la confirmación (INV-PRE-03).

        El resultado se descarta para conservar el precio negociado. Si falta
        una medida requerida o la expresión falla, se propaga ValidationError.
        """
        # Revalidate existing quotations even if a manual price skips recomputation.
        for record in self.order_line:
            if record.display_type or record.is_downpayment or not record.product_id:
                continue
            line = record.with_company(record.company_id)
            attributes = (
                line.product_template_attribute_value_ids
                | line.product_no_variant_attribute_value_ids
                | line.product_custom_attribute_value_ids.mapped(
                    "custom_product_template_attribute_value_id"
                )
            )
            if any(attributes.mapped("price_formula")):
                base = line.product_id._get_tax_included_unit_price_from_price(
                    line._get_display_price(),
                    product_taxes=line.product_id.taxes_id._filter_taxes_by_company(
                        line.company_id
                    ),
                    fiscal_position=line.order_id.fiscal_position_id,
                )
                line._price_with_attributes(base, confirming=True)
        return super().action_confirm()
