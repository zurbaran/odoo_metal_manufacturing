from odoo import SUPERUSER_ID, api
from odoo.addons.mrp_production_child_sale_info import post_init_hook


def migrate(cr, version):
    post_init_hook(api.Environment(cr, SUPERUSER_ID, {}))
