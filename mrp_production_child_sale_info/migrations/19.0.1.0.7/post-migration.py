"""Migración a 19.0.1.0.7: reaplica post_init_hook para marcar el atributo Altura."""
from odoo import SUPERUSER_ID, api
from odoo.addons.mrp_production_child_sale_info import post_init_hook


# Migración a 19.0.1.0.7: vuelve a ejecutar el hook post-instalación con el superusuario.
def migrate(cr, version):
    """Ejecuta post_init_hook con el superusuario al migrar a 19.0.1.0.7."""
    post_init_hook(api.Environment(cr, SUPERUSER_ID, {}))
