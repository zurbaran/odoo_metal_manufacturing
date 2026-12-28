"""Extensión de stock.rule: agrupa y busca OF por línea de venta y detecta piezas de altura a medida."""
import re

from odoo import api, models
from odoo.exceptions import UserError


class StockRule(models.Model):
    """Extensión de stock.rule: agrupación y búsqueda de OF por línea de venta, y detección de cortes de altura a medida."""
    _inherit = "stock.rule"

    @api.model
    def _get_procurements_to_merge_groupby(self, procurement):
        """Clave de agrupación de abastecimientos que incluye la línea de venta del componente."""
        # Preserve the originating sales line BEFORE native buy procurements
        # are merged, as well as when matching existing purchase lines.
        # Añade la línea de venta a la clave de agrupación: no se fusionan abastecimientos de líneas distintas.
        return super()._get_procurements_to_merge_groupby(procurement) + (
            # Línea de venta del componente (o False si no aplica).
            procurement.values.get("mrp_component_sale_line_id") or False,
        )


    @api.model
    def _is_special_height_product(self, product):
        """Recognize the custom height value without database-specific IDs."""
        return any(
            ptav.attribute_id.mrp_cut_height
            and ptav.product_attribute_value_id.is_custom
            # Recorre las variantes del producto buscando un atributo de altura con valor personalizado.
            for ptav in product.product_template_attribute_value_ids
        )

    @api.model
    def _is_special_height_cut_bom(self, product, bom):
        """Opt in through the existing vertical subproduct cut formula marker.

        The quantity formula addon is optional: ordinary installations keep
        the original procurement behavior.
        """
        # Descarta la LdM si no es normal, si el producto no es de altura a medida o si el addon de fórmulas no está instalado.
        if (
            not bom
            or bom.type != "normal"
            or not self._is_special_height_product(product)
            or "quantity_formula" not in self.env["mrp.bom.line"]._fields
        ):
            return False
        return any(
            # Busca la marca RAW_CONTEXT = 'subproduct_cut' en cada línea de la LdM (línea propia, comentario opcional).
            re.search(
                r"^\s*RAW_CONTEXT\s*=\s*(['\"])subproduct_cut\1\s*(?:#.*)?$",
                line.quantity_formula or "",
                flags=re.MULTILINE,
            )
            for line in bom.bom_line_ids
        )

    def _make_mo_get_domain(self, procurement, bom):
        """Amplía el dominio de búsqueda de OF con la línea de venta en los cortes de altura a medida; lanza UserError si hay conflicto o falta la línea."""
        # Dominio nativo que busca OF existentes para reutilizar.
        domain = super()._make_mo_get_domain(procurement, bom)
        if not self._is_special_height_cut_bom(procurement.product_id, bom):
            return domain

        # Línea de venta del abastecimiento (registro o id).
        sale_line = procurement.values.get("sale_line_id")
        # Normaliza a id numérico.
        sale_line_id = sale_line.id if hasattr(sale_line, "id") else sale_line
        # Movimientos destino de este abastecimiento (su OF destino).
        destinations = procurement.values.get("move_dest_ids")
        if destinations and hasattr(destinations, "raw_material_production_id"):
            parent_lines = destinations.raw_material_production_id.sale_line_id
            # Si hay varias líneas de venta padre, o no coincide con la del abastecimiento, es un conflicto.
            if len(parent_lines) > 1 or (
                sale_line_id and parent_lines and sale_line_id != parent_lines.id
            ):
                raise UserError(
                    self.env._("Conflicting sales lines for a custom-height component.")
                )
            # Si el abastecimiento no traía línea, se toma la de la OF padre.
            if not sale_line_id and parent_lines:
                sale_line_id = parent_lines.id

        if not sale_line_id:
            raise UserError(
                self.env._(
                    "A custom-height component requires a sales line: %s",
                    procurement.product_id.display_name,
                )
            )
        # Añade el filtro por línea de venta: solo se reutiliza una OF de esa misma línea.
        return tuple(domain) + (("sale_line_id", "=", sale_line_id),)
