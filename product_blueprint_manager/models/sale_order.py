"""Extensión de sale.order para imprimir los planos de fabricación y de compra desde el pedido."""
import logging

from odoo import _, models
from odoo.exceptions import AccessError

# Logger para trazar la ejecución de las acciones relacionadas con planos.
_logger = logging.getLogger(__name__)
# Grupo de seguridad necesario para imprimir planos.
_BLUEPRINT_USER_GROUP = "product_blueprint_manager.group_product_blueprint_user"


class SaleOrder(models.Model):
    """Los nombres de descarga se definen en print_report_name de cada acción."""

    _inherit = "sale.order"

    def action_print_blueprint(self):
        """Imprime el plano de fabricación del pedido (acción de botón).

        Flujo:
          1. Comprueba el permiso del usuario.
          2. ``ensure_one()`` garantiza que la acción se ejecute sobre un único
             registro de pedido de venta.
          3. Se escribe una traza de depuración en el log.
          4. Se localiza la acción de informe por su XML-ID y se llama a
             ``report_action(self)`` para generar el PDF.
        """
        self._check_blueprint_user_access()
        self.ensure_one()
        _logger.debug(
            "[Blueprint] Acción ejecutada: impresión de blueprints de "
            f"fabricación para el pedido: {self.name}"
        )

        # `env.ref()` recupera el registro de `ir.actions.report` por su XML-ID.
        # `report_action(self)` genera y devuelve la acción que Odoo utilizará
        # para construir el informe (PDF/HTML) en el cliente.
        return self.env.ref(
            "product_blueprint_manager.action_report_sale_order_blueprint"
        ).report_action(self)

    def action_print_purchase_blueprint(self):
        """Imprime los planos de compra del pedido (acción de botón).

        Aunque el modelo de informe está ligado a ``sale.order``, este método
        genera un reporte pensado para el proveedor (plano de compra) en base
        a las líneas del propio pedido de venta.

        Flujo: igual que ``action_print_blueprint`` pero con el informe de compra.
        """
        self._check_blueprint_user_access()
        self.ensure_one()
        _logger.debug(
            "[Blueprint] Acción ejecutada: impresión de blueprints de "
            f"compra para el pedido: {self.name}"
        )
        return self.env.ref(
            "product_blueprint_manager.action_report_purchase_order_blueprint"
        ).report_action(self)

    def _check_blueprint_user_access(self):
        """Lanza ``AccessError`` si el usuario no pertenece al grupo de planos."""
        if not self.env.user.has_group(_BLUEPRINT_USER_GROUP):
            raise AccessError(_("No tiene permisos para generar planos de producto."))
