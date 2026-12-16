from odoo import fields, models


class ProductAttribute(models.Model):
    _inherit = "product.attribute"

    mrp_cut_height = fields.Boolean(
        string="Custom cutting height",
        help="Separate custom-height components by sales line on cutting bills of materials.",
    )
