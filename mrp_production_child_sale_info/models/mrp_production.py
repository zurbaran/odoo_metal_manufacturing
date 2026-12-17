"""Extensión de mrp.production: asocia la orden de venta a las referencias de cada OF creada desde una línea de venta."""
from odoo import Command, api, models


class MrpProduction(models.Model):
    """Extensión de mrp.production: referencias de la orden de venta en cada OF nueva."""
    _inherit = "mrp.production"

    @api.model_create_multi
    def create(self, vals_list):
        """Tras crear las OF, copia la orden de venta a las referencias de cada OF que tenga línea de venta."""
        # Crea las OF con el comportamiento nativo.
        productions = super().create(vals_list)
        for production in productions:
            if production.sale_line_id:
                # Vincula la orden de venta a las referencias de la OF (Command.link añade sin quitar los existentes).
                production.reference_ids.write(
                    {"sale_ids": [Command.link(production.sale_line_id.order_id.id)]}
                )
        return productions
