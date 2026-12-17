"""Extensión de purchase.order.line: mantiene la línea de venta en las compras de componentes de OF con venta."""
from odoo import api, models


class PurchaseOrderLine(models.Model):
    """Extensión de purchase.order.line: trazabilidad de la línea de venta en compras de componentes."""
    _inherit = "purchase.order.line"

    @api.model
    def _prepare_purchase_order_line_from_procurement(
        self,
        product_id,
        product_qty,
        product_uom,
        location_dest_id,
        name,
        origin,
        company_id,
        values,
        po,
    ):
        """Prepara la línea de compra a partir de un abastecimiento y copia la línea de venta del componente."""
        result = super()._prepare_purchase_order_line_from_procurement(
            product_id,
            product_qty,
            product_uom,
            location_dest_id,
            name,
            origin,
            company_id,
            values,
            po,
        )
        # NOTA: en Odoo 19 sale_purchase_stock solo rellena sale_line_id en dropshipping; esto restaura la trazabilidad de la 18.0.
        # sale_purchase_stock 19 only fills sale_line_id for dropshipping.
        # Restore the 18.0 traceability for components of sale-linked MOs.
        # Si el componente viene de una OF con venta, restaura la línea de venta.
        if values.get("mrp_component_sale_line_id"):
            result["sale_line_id"] = values["mrp_component_sale_line_id"]
        return result

    def _find_candidate(
        self,
        product_id,
        product_qty,
        product_uom,
        location_id,
        name,
        origin,
        company_id,
        values,
    ):
        """Busca una línea de compra reutilizable, respetando la línea de venta del componente."""
        # Por defecto se consideran todas las líneas de compra candidatas.
        lines = self
        # Línea de venta del componente (si la tiene).
        sale_line_id = values.get("mrp_component_sale_line_id")
        if sale_line_id:
            # Con línea de venta: solo se reutilizan líneas de compra de esa misma venta.
            lines = lines.filtered(lambda line: line.sale_line_id.id == sale_line_id)
        # Sin línea de venta pero con destino: es una reposición normal.
        elif values.get("move_dest_ids"):
            # An ordinary stock replenishment must not consume a component
            # purchase line which is attributed to a particular sales line.
            # Una reposición normal no puede consumir una línea de compra ligada a una venta.
            lines = lines.filtered(lambda line: not line.sale_line_id)
        return super(PurchaseOrderLine, lines)._find_candidate(
            product_id,
            product_qty,
            product_uom,
            location_id,
            name,
            origin,
            company_id,
            values,
        )
