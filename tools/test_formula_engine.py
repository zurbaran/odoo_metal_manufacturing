"""Contratos del motor compartido. Se ejecutan sin Odoo ni PostgreSQL."""

import unittest

from metal_formula_engine.safe_expression import evaluate_math_expression as evaluate


class TestFormulaEngine(unittest.TestCase):
    """Llama al motor como lo hacen precios y planos, sin cargar Odoo."""

    def test_measurement_and_accumulated_price(self):
        """Las variables de precios y de cotas se calculan igual."""
        values = {"custom_value": 101, "price_so_far": 100}
        formula = "math.ceil(custom_value / 50) + price_so_far * 0.1"
        self.assertEqual(evaluate(formula, values), 13)
        self.assertEqual(evaluate("mmA - 16", {"mmA": 1850}), 1834)

    def test_short_circuit(self):
        """La rama descartada no se evalúa, aunque divida por cero."""
        for size in (0, 5, 10):
            with self.subTest(size=size):
                values = {"size": size}
                self.assertEqual(
                    evaluate("10 / size if size else 0", values),
                    {0: 0, 5: 2, 10: 1}[size],
                )
                self.assertIs(evaluate("size and 10 / size", values), size > 0)
                self.assertIs(evaluate("0 < size <= 5", values), size == 5)

    def test_expression_boundaries(self):
        """Se acepta el valor límite y se rechaza el siguiente."""
        self.assertEqual(evaluate("1" + " " * 999, {}), 1)
        self.assertEqual(evaluate("2**100", {}), 2**100)
        self.assertEqual(evaluate("2**-100", {}), 2**-100)
        for expression in ("1" + " " * 1000, "2**101", "2**-101", "+".join(["1"] * 40)):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                evaluate(expression, {})

    def test_round_digits_limit(self):
        """round() funciona como en Python dentro del límite de decimales."""
        self.assertEqual(evaluate("round(12.345, 2)", {}), 12.35)
        self.assertEqual(evaluate("round(1234, -2)", {}), 1200)
        self.assertEqual(evaluate("round(12.6)", {}), 13)
        self.assertEqual(evaluate("round(1, -100)", {}), 0)
        for expression in ("round(1, 101)", "round(1, -101)", "math.round(1, -101)"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                evaluate(expression, {})

    def test_reject_invalid_values(self):
        """Solo entran números finitos y de tamaño razonable."""
        for value in (float("nan"), float("inf"), "123", 1 << 4096):
            with self.subTest(kind=type(value)), self.assertRaises(ValueError):
                evaluate("size", {"size": value})

    def test_unsupported_syntax_and_arithmetic(self):
        """Lo no admitido falla con un error que el consumidor conoce."""
        for expression in ("", "missing", "math.unknown", "x[0]", "round(x, ndigits=1)"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                evaluate(expression, {"x": 1})
        with self.assertRaises(SyntaxError):
            evaluate("1 +", {})
        with self.assertRaises(ZeroDivisionError):
            evaluate("1 / 0", {})
