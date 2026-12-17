"""Extensión de product.template.attribute.value: fórmula de precio por valor de atributo y su evaluación segura."""
import logging

from odoo import _, fields, models
from odoo.exceptions import ValidationError

from ..utils import evaluate_math_expression

_logger = logging.getLogger(__name__)


class ProductTemplateAttributeValue(models.Model):
    """Extiende product.template.attribute.value con una fórmula de precio (price_formula) y su evaluación."""
    _inherit = "product.template.attribute.value"

    price_formula = fields.Char(
        help=(
            "Define a formula to calculate the price variation dynamically. "
            "Use 'custom_value' and 'price_so_far' as variables. "
            "Example: ((custom_value + 49) // 50 - 10) * 5"
            "or (price_so_far * 0.2)"
        ),
    )

    def _safe_eval(self, expression, variables):
        """Evaluate formulas using the explicit allowlisted AST evaluator."""
        return evaluate_math_expression(expression, variables)

    def calculate_price_increment(self, custom_value, price_so_far):
        """Calcula el incremento de precio de este valor de atributo. Sin fórmula devuelve price_extra; con fórmula, evalúa con custom_value y price_so_far; los incrementos negativos se fijan en 0."""
        _logger.debug("Starting calculate_price_increment for attribute %s", self.name)

        if not self.price_formula:
            return self.price_extra

        try:
            custom_value = float(custom_value)
            price_so_far = float(price_so_far)
            variables = {
                "custom_value": custom_value,
                "price_so_far": price_so_far,
            }
            increment = self._safe_eval(self.price_formula, variables)
            if increment < 0:
                _logger.warning(
                    "Negative increment calculated for %s: %s. Resetting to 0.",
                    self.name,
                    increment,
                )
                increment = 0
            return float(increment)
        except (ArithmeticError, SyntaxError, TypeError, ValueError) as exc:
            _logger.warning(
                "Error evaluating formula for attribute %r: %s",
                self.name,
                exc,
            )
            raise ValidationError(
                _("Error evaluating formula for attribute '%(name)s': %(error)s", name=self.name, error=exc)
            ) from exc
