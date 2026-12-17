"""Extensión de ``mrp.production`` (orden de fabricación, OF) para planos.

Añade la acción que imprime el plano desde una OF. La OF debe poder
vincularse a exactamente una línea de pedido de venta para saber qué
plano imprimir.
"""

from odoo import _, models
from odoo.exceptions import AccessError, UserError


class MrpProduction(models.Model):
    """Añade la acción de impresión del plano a las órdenes de fabricación."""

    _inherit = "mrp.production"

    def action_print_blueprint_mrp(self):
        """Imprime el plano de fabricación de una OF.

        Pasos:
          1. Comprueba que el usuario pertenece al grupo de planos.
          2. Busca la línea de venta de la OF: directa, a través de los
             movimientos de destino, o a través de las OF padres.
          3. Si no hay línea directa, busca entre las líneas del pedido
             origen; prefiere la del mismo producto.
          4. Exige una sola línea de la misma compañía; si no, da error.
          5. Lanza el informe ``report_mrp_blueprint_line`` para esa línea.
        """
        # Solo los usuarios del grupo de planos pueden imprimir.
        if not self.env.user.has_group(
            "product_blueprint_manager.group_product_blueprint_user"
        ):
            raise AccessError(_("No tiene permisos para generar planos de producto."))
        # La acción se ejecuta sobre una sola OF y el usuario debe poder leerla.
        self.ensure_one()
        self.check_access("read")
        # OF padres: las que consumen los productos que fabrica esta OF.
        parents = self.move_dest_ids.raw_material_production_id
        # Líneas de venta relacionadas directamente (OF, movimientos destino y OF padres).
        lines = (
            self.sale_line_id | self.move_dest_ids.sale_line_id | parents.sale_line_id
        )
        if not lines:
            # Sin enlace directo: busca los pedidos de venta a través de las referencias.
            orders = (self.reference_ids | parents.reference_ids).sale_ids
            # Candidatas: líneas con producto, que no sean sección/nota ni anticipo.
            candidates = orders.order_line.filtered(
                lambda line: line.product_id
                and not line.display_type
                and not line.is_downpayment
            )
            # A child MO can manufacture a component absent from the order.
            # Only fall back to another product if there is one possible line.
            # Una OF hija puede fabricar un componente que no está en el pedido.
            # Solo se usa otro producto si hay una única línea posible.
            lines = (
                candidates.filtered(lambda line: line.product_id == self.product_id)
                or candidates
            )
        # Exige exactamente una línea y que sea de la misma compañía.
        if len(lines) != 1 or lines.company_id != self.company_id:
            raise UserError(
                _("No se puede identificar una única línea de venta para esta OF.")
            )
        # El usuario debe poder leer la línea de venta.
        lines.check_access("read")
        # Lanza el informe de línea de OF sobre esa línea.
        return self.env.ref(
            "product_blueprint_manager.action_report_mrp_blueprint_line"
        ).report_action(lines)
