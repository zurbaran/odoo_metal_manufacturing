"""Inicialización del módulo mrp_production_child_sale_info: propaga la venta a las OF hijas y a los componentes comprados."""
# Carga el paquete models (registra los modelos inicializando sus clases).
from . import models


# Hook de instalación: marca el atributo 'Altura' como atributo de corte a medida (mrp_cut_height=True).
def post_init_hook(env):
    """Se ejecuta al instalar o migrar. Busca el atributo 'Altura' incluyendo archivados (active_test=False) y sin traducir (lang=None), y activa su marca de corte a medida."""
    attributes = env["product.attribute"].with_context(lang=None, active_test=False)
    attributes.search([("name", "=", "Altura")]).write({"mrp_cut_height": True})
