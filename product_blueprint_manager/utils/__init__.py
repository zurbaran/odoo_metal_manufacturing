# Utilidades del módulo. Reexporta el evaluador de fórmulas del módulo
# metal_formula_engine para que los demás archivos lo importen desde aquí.
from odoo.addons.metal_formula_engine.safe_expression import evaluate_math_expression

__all__ = ["evaluate_math_expression"]
