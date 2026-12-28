"""Extensión de sale.order.line: precio unitario con fórmulas de atributo y nombre de línea con las medidas."""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    """Extensión de sale.order.line: calcula el precio unitario aplicando las fórmulas de atributo y el nombre con las medidas."""
    _inherit = "sale.order.line"

    price_modified = fields.Monetary(
        string="Precio Modificado",
        currency_field="currency_id",
        compute="_compute_price_modified",
        store=False,
    )

    @api.depends("price_unit")
    def _compute_price_modified(self):
        """Copia price_unit al campo informativo price_modified (no almacenado)."""
        for line in self:
            line.price_modified = line.price_unit

    @api.depends(
        "product_id",
        "product_uom_id",
        "product_uom_qty",
        "product_custom_attribute_value_ids.custom_product_template_attribute_value_id",
        "product_custom_attribute_value_ids.custom_value",
        "product_no_variant_attribute_value_ids",
        "product_template_attribute_value_ids",
    )
    def _compute_price_unit(self):  # pylint: disable=missing-return
        """Recompute on attribute changes while preserving Odoo 19 semantics.

        The native method decides whether a price is still computed or has been
        manually overridden. Formula application lives in ``_reset_price_unit``
        so manual prices remain untouched.

        No borrar por contener solo ``super()``: Odoo suma las dependencias de
        ``@api.depends`` de cada extensión. Sin este método, cambiar una medida
        personalizada dejaría de recalcular el precio.
        """
        super()._compute_price_unit()

    def _reset_price_unit(self):
        """Extend Odoo 19's native price reset with attribute formulas.

        Odoo first computes its regular price, including native variant and
        no-variant ``price_extra`` values. We then add formula increments and
        custom-value extras not already contained in that native combination,
        finally keeping ``price_unit`` and ``technical_price_unit`` aligned.
        """
        self.ensure_one()
        super()._reset_price_unit()

        line = self
        if not line.product_id or not line.product_uom_id:
            return

        final_price = line._price_with_attributes(line.price_unit)
        line.update({"price_unit": final_price, "technical_price_unit": final_price})

    def _price_with_attributes(self, price_so_far, *, confirming=False):
        """Devuelve el precio acumulado sin escribirlo ni redondearlo (BR-PRE-02).

        La base ya incluye los extras nativos. Cada valor personalizado añade
        su fórmula y solo el extra que no esté en esa combinación. Después
        se procesan los restantes sin variante y los de variante, en ese orden.
        En confirmación, una fórmula pendiente de custom_value bloquea la venta.
        """
        self.ensure_one()
        line = self
        custom_ptavs = line.product_custom_attribute_value_ids.mapped(
            "custom_product_template_attribute_value_id"
        )
        native_ptavs = (
            line.product_template_attribute_value_ids
            | line.product_no_variant_attribute_value_ids
        )

        for custom_value in line.product_custom_attribute_value_ids:
            ptav = custom_value.custom_product_template_attribute_value_id
            if not ptav:
                continue
            if ptav.price_formula:
                if not (custom_value.custom_value or "").strip():
                    raise ValidationError(
                        _(
                            "Missing value for %(attribute)s",
                            attribute=ptav.display_name,
                        )
                    )
                price_so_far += ptav.calculate_price_increment(
                    custom_value.custom_value, price_so_far
                )
            if ptav not in native_ptavs:
                price_so_far += ptav.price_extra or 0.0

        for values in (
            line.product_no_variant_attribute_value_ids,
            line.product_template_attribute_value_ids,
        ):
            for ptav in values - custom_ptavs:
                if not ptav.price_formula:
                    continue
                if "custom_value" in ptav.price_formula:
                    # During configuration the custom row may still be pending.
                    if not confirming:
                        continue
                    raise ValidationError(
                        _(
                            "Missing value for %(attribute)s",
                            attribute=ptav.display_name,
                        )
                    )
                price_so_far += ptav.calculate_price_increment(0.0, price_so_far)
        return price_so_far

    @api.depends(
        "product_id",
        "linked_line_id",
        "linked_line_ids",
        "product_custom_attribute_value_ids.custom_product_template_attribute_value_id",
        "product_custom_attribute_value_ids.custom_value",
        "product_no_variant_attribute_value_ids",
        "product_template_attribute_value_ids",
    )
    def _compute_name(self):  # pylint: disable=missing-return
        """Keep the module's detailed attribute description on Odoo 19."""
        super()._compute_name()

        for line in self:
            if not line.product_id or line.is_downpayment:
                continue

            custom_ptav_ids = {
                cav.custom_product_template_attribute_value_id._origin.id
                for cav in line.product_custom_attribute_value_ids
                if cav.custom_product_template_attribute_value_id
            }
            descriptions = []

            for ptav in line.product_template_attribute_value_ids:
                if ptav.attribute_id and ptav.name:
                    descriptions.append(f"{ptav.attribute_id.name}: {ptav.name}")

            for ptav in line.product_no_variant_attribute_value_ids:
                if ptav._origin.id in custom_ptav_ids:
                    continue
                if ptav.attribute_id and ptav.name:
                    descriptions.append(f"{ptav.attribute_id.name}: {ptav.name}")

            for cav in line.product_custom_attribute_value_ids:
                ptav = cav.custom_product_template_attribute_value_id
                if ptav and ptav.attribute_id:
                    descriptions.append(
                        f"{ptav.attribute_id.name}: {ptav.name}: {cav.custom_value}"
                    )

            existing = (line.name or "").splitlines()
            line.name = "\n".join(
                existing + [d for d in descriptions if d not in existing]
            )
