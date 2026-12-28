"""Extensión vacía de ``product.attribute.custom.value``.

Ese modelo de Odoo guarda la medida que se escribe en el configurador
(``custom_value``). Esta clase no añade campos ni cambia métodos: es un lugar
reservado para futuras validaciones de medidas.

La medida se usa en ``sale_order_line.py`` de este módulo para el precio y en
el de ``product_blueprint_manager`` para las cotas. Cada módulo la convierte a
número por su cuenta, así que una validación nueva debe probarse en ambos.
"""

from odoo import models


class ProductCustomAttributeValue(models.Model):
    """Punto de extensión sin comportamiento propio (ver docstring del archivo)."""

    # _inherit sin _name amplía el modelo de Odoo. No crea una tabla nueva.
    _inherit = "product.attribute.custom.value"
