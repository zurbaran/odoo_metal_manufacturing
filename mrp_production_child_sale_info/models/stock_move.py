"""Extensión de stock.move: propaga la línea de venta de la OF padre a sus componentes y gestiona piezas de altura a medida."""
from odoo import Command, models
from odoo.exceptions import UserError


class StockMove(models.Model):
    """Extensión de stock.move (ver el docstring del módulo)."""
    _inherit = "stock.move"

    def _prepare_procurement_values(self):
        """Añade a los valores de abastecimiento la línea de venta de la OF padre, si la hay."""
        # Valores de abastecimiento nativos que después se completan.
        values = super()._prepare_procurement_values()
        self.ensure_one()

        # OF padre a la que pertenece este componente (si lo es).
        parent_mo = self.raw_material_production_id
        if parent_mo and parent_mo.sale_line_id:
            # Propaga la línea de venta de la OF padre al abastecimiento.
            values["sale_line_id"] = parent_mo.sale_line_id.id
            # Clave propia que usan reglas y compras para mantener la trazabilidad.
            values["mrp_component_sale_line_id"] = parent_mo.sale_line_id.id

        return values


    def _adjust_procure_method(self, picking_type_code=False):
        """Activa MTO solo para cortes que reconoce la LdM inicial (BR-MRP-03).

        Sin marcador se conserva el resultado de super(). Una vez reconocido
        el corte, se exige línea de venta, ruta activa, regla de fabricación
        directa y una LdM de suministro compatible. Un fallo lanza UserError.
        """
        result = super()._adjust_procure_method(
            picking_type_code=picking_type_code
        )
        # Revisa cada movimiento; los que no cumplen las condiciones se saltan con 'continue'.
        for move in self:
            if (
                # Descarta: movimientos sin OF padre, hechos o cancelados, marcados como recogidos (picked) o con cantidad nula.
                not move.raw_material_production_id
                or move.state in ("done", "cancel")
                or move.picked
                or move.product_uom_qty <= 0
            ):
                continue
            move = move.with_company(move.company_id)
            rules = move.env["stock.rule"]
            product = move.product_id
            # Solo interesan productos con atributo de altura a medida.
            if not rules._is_special_height_product(product):
                continue

            bom = move.env["mrp.bom"]._bom_find(
                product, company_id=move.company_id.id, bom_type="normal"
            )[product]
            # Solo interesa la LdM con la fórmula de corte vertical (subproduct_cut).
            if not rules._is_special_height_cut_bom(product, bom):
                continue

            if not move.raw_material_production_id.sale_line_id:
                raise UserError(
                    self.env._(
                        "A custom-height component requires a sales line: %s",
                        product.display_name,
                    )
                )

            # Almacén de referencia para encontrar la ruta de fabricación.
            warehouse = move.warehouse_id or move.picking_type_id.warehouse_id
            # Ruta de fabricación del almacén.
            route = warehouse.manufacture_pull_id.route_id
            if (
                not route
                or not route.active
                or route not in (product.route_ids | product.categ_id.total_route_ids)
            ):
                raise UserError(
                    self.env._(
                        "Missing manufacturing route for custom-height component: %s",
                        product.display_name,
                    )
                )

            values = {
                "route_ids": route,
                "warehouse_id": warehouse,
                "company_id": move.company_id,
            }
            # Regla de abastecimiento aplicable a este producto y ubicación.
            rule = rules._get_rule(product, move.location_id, values)
            if (
                not rule
                or rule.action != "manufacture"
                or rule.route_id != route
                or (rule.company_id and rule.company_id != move.company_id)
            ):
                raise UserError(
                    self.env._(
                        "No direct manufacturing rule for %(product)s at %(location)s",
                        product=product.display_name,
                        location=move.location_id.display_name,
                    )
                )
            # LdM que usará la regla para fabricar la pieza.
            supply_bom = rule._get_matching_bom(
                product, move.company_id, values
            )
            if not rules._is_special_height_cut_bom(product, supply_bom):
                raise UserError(
                    self.env._(
                        "No custom-height cutting bill of materials for %s",
                        product.display_name,
                    )
                )

            # Always manufacture custom-height pieces for their own sales
            # line; an existing piece of the same variant may have a
            # different physical height.
            # Fuerza fabricación bajo pedido para que la pieza salga de su propia línea de venta.
            vals = {
                "procure_method": "make_to_order",
                "route_ids": [Command.set(route.ids)],
            }
            # A hybrid rule would subtract available stock from procurement.
            # Si la regla era híbrida, la quitamos para que no descuente stock disponible.
            if move.rule_id.procure_method == "mts_else_mto":
                vals["rule_id"] = False
            move.write(vals)
        # Devuelve el resultado nativo, con los movimientos ya modificados.
        return result
