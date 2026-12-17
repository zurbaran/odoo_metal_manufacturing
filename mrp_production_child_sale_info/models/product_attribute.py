"""Extensión de product.attribute con la marca de corte a medida (mrp_cut_height)."""
from odoo import fields, models


class ProductAttribute(models.Model):
    """Extiende product.attribute con una marca que indica si sus valores son de corte a medida."""
    _inherit = "product.attribute"

    # Campo booleano: si está activo, los componentes con este atributo a medida se separan por línea de venta en la lista de corte.
    mrp_cut_height = fields.Boolean(
        string="Custom cutting height",
        help="Separate custom-height components by sales line on cutting bills of materials.",
    )
