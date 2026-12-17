"""Extensión de ``ir.actions.report`` para los informes de planos.

Odoo guarda cada informe como un registro ``ir.actions.report``. Este
archivo añade una regla de formato de papel para el plano de fabricación.
"""

from odoo import models


class IrActionsReport(models.Model):
    """Añade la lógica de formato de papel (paperformat) a los planos de OF."""

    # Extiende el modelo estándar de informes sin crear uno nuevo.
    _inherit = "ir.actions.report"

    def get_paperformat(self):
        """Devuelve el formato de papel del informe.

        Si el informe es el plano de línea de OF (``report_mrp_blueprint_line``),
        usa el formato del plano de venta, para que ambos impriman igual.
        En cualquier otro caso se usa el comportamiento estándar de Odoo.
        """
        # Follow the sales blueprint's live settings, including company defaults
        # and layouts configured by other modules.
        # Sigue la configuración actual del plano de venta, incluidos los
        # valores por defecto de la compañía y los formatos de otros módulos.
        if (
            len(self) == 1
            and self.report_name
            == "product_blueprint_manager.report_mrp_blueprint_line"
        ):
            # Obtiene el informe de venta por su XML-ID y le pide su formato.
            sale_report = self.env.ref(
                "product_blueprint_manager.action_report_sale_order_blueprint"
            )
            return sale_report.get_paperformat()
        # Para el resto de informes, comportamiento estándar.
        return super().get_paperformat()
