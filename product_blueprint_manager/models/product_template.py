"""Extensión de ``product.template`` (plantilla de producto) para planos.

Añade a la ficha del producto los planos (``blueprint_ids``), las fórmulas
(``formula_ids``) y los atributos usados, y ofrece métodos que generan el
informe de planos de una línea de pedido.
"""

import logging

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

# Logger del módulo: los mensajes [Blueprint] aparecen en el log de Odoo.
_logger = logging.getLogger(__name__)

# Grupo de seguridad que puede ver y usar planos y fórmulas.
_BLUEPRINT_USER_GROUP = "product_blueprint_manager.group_product_blueprint_user"


class ProductTemplate(models.Model):
    """Campos de planos y fórmulas en la plantilla de producto."""

    _inherit = "product.template"

    # Planos (SVG) asociados al producto. Solo visibles para el grupo de planos.
    blueprint_ids = fields.One2many(
        "product.blueprint",
        "product_id",
        string="Planos",
        groups=_BLUEPRINT_USER_GROUP,
    )

    # Fórmulas definidas para el producto. Solo visibles para el grupo de planos.
    formula_ids = fields.One2many(
        "product.blueprint.formula",
        "product_id",
        string="Fórmulas",
        groups=_BLUEPRINT_USER_GROUP,
    )

    # Atributos del producto, calculados al vuelo (no se guardan en base de datos).
    attribute_ids = fields.Many2many(
        comodel_name="product.attribute",
        compute="_compute_attribute_ids",
        store=False,
    )

    def _check_blueprint_user_access(self):
        """Require explicit blueprint access for public helpers."""
        # Los métodos públicos de abajo llaman aquí antes de devolver datos.
        if not self.env.user.has_group(_BLUEPRINT_USER_GROUP):
            raise AccessError(_("No tiene permisos para acceder a planos de producto."))

    def get_custom_attribute_values(self, sale_order_line=None):
        """Devuelve los valores de atributos personalizados guardados en la línea.

        Si no hay línea de venta, devuelve un diccionario vacío.
        """
        self._check_blueprint_user_access()
        _logger.debug(
            "[Blueprint] Obteniendo valores de atributos personalizados para %s, "
            "Linea de venta: %s",
            self.name,
            sale_order_line.id if sale_order_line else "Ninguna",
        )
        return sale_order_line.blueprint_custom_values if sale_order_line else {}

    def generate_blueprint_report(self, sale_order_line=None):
        """Lanza el informe de planos de venta del pedido de la línea indicada.

        Devuelve ``False`` si no se indica línea de venta.

        No usar como ejemplo: ``_get_report_from_name`` busca por
        ``report_name`` y aquí recibe el XML ID de la acción, que es distinto.
        No encuentra el informe. Los botones usan ``action_print_blueprint``
        de ``sale.order``. Nadie llama a este método, salvo una prueba de permisos.
        """
        self.ensure_one()
        self._check_blueprint_user_access()

        if not sale_order_line:
            _logger.error("Sale order line is required for generating the blueprint.")
            return False

        _logger.debug(
            "Generando reporte de blueprint para el producto %s (SO line ID: %s)",
            self.name,
            sale_order_line.id,
        )
        # Busca el informe por su nombre técnico y lo lanza sobre el pedido.
        report_action = self.env["ir.actions.report"]._get_report_from_name(
            "product_blueprint_manager.action_report_sale_order_blueprint"
        )
        return report_action.report_action(sale_order_line.order_id)

    @api.depends("attribute_line_ids")
    def _compute_attribute_ids(self):
        """Calcula ``attribute_ids`` a partir de las líneas de atributos del producto."""
        for product in self:
            product.attribute_ids = product.attribute_line_ids.mapped("attribute_id")
