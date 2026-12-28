"""Evaluador seguro de fórmulas aritméticas.

Este módulo permite a los usuarios escribir fórmulas (por ejemplo, para
calcular precios o medidas de planos) sin ejecutar código arbitrario.

En lugar de usar ``eval()``, la fórmula se convierte en un árbol sintáctico
(AST) con el parser de Python y después se recorre nodo a nodo. Solo se
aceptan los tipos de nodo y las funciones de las listas blancas definidas
abajo; cualquier otra cosa se rechaza con ``ValueError``.

Función pública principal: ``evaluate_math_expression(expression, variables)``.
"""

import ast
import math
import operator

# Límites de seguridad para evitar fórmulas abusivas (memoria o CPU).
_MAX_EXPRESSION_LENGTH = 1000  # Número máximo de caracteres de la fórmula.
_MAX_AST_NODES = 100  # Número máximo de nodos del árbol sintáctico.
_MAX_POWER = 100  # Valor absoluto máximo permitido en un exponente.
_MAX_INT_BITS = 4096  # Tamaño máximo en bits de un entero resultante.
_MAX_ROUND_DIGITS = 100  # Valor absoluto máximo de decimales en round().


def _bounded_round(value, digits=None):
    """Equivale a ``round``, con un número de decimales limitado (INV-MOT-02)."""
    if digits is not None and abs(digits) > _MAX_ROUND_DIGITS:
        raise ValueError("Demasiados decimales de redondeo")
    return round(value, digits)


# Operadores binarios permitidos (a + b, a * b, ...) y su implementación.
_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
# Operadores unarios permitidos (+a, -a, not a).
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
}
# Comparadores permitidos (a < b, a == b, ...).
_COMPARE_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}
# Funciones que una fórmula puede llamar. Cualquier otra se rechaza.
_SAFE_FUNCTIONS = {
    "abs": abs,
    "min": min,
    "max": max,
    "round": _bounded_round,
    "ceil": math.ceil,
    "floor": math.floor,
    "trunc": math.trunc,
    "sqrt": math.sqrt,
    "fabs": math.fabs,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "atan2": math.atan2,
    "degrees": math.degrees,
    "radians": math.radians,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "hypot": math.hypot,
    "fmod": math.fmod,
    "copysign": math.copysign,
}
# Constantes matemáticas disponibles como nombres (pi, e, tau) o math.pi, etc.
_SAFE_CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _validate_numeric(value):
    """Comprueba que un valor intermedio o final sea un número utilizable.

    Rechaza valores no numéricos, enteros demasiado grandes y floats
    infinitos o NaN. Devuelve el mismo valor si es válido.
    """
    if isinstance(value, bool):
        # Los booleanos se aceptan porque las comparaciones devuelven bool.
        return value
    if isinstance(value, int):
        if value.bit_length() > _MAX_INT_BITS:
            raise ValueError("El resultado entero es demasiado grande")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("El resultado debe ser un número finito")
        return value
    raise ValueError("Las fórmulas solo pueden trabajar con valores numéricos")


class _MathExpressionEvaluator:
    """Recorre el AST de una fórmula y calcula su valor.

    ``variables`` es un diccionario ``{nombre: valor}`` con los datos que
    la fórmula puede usar (medidas, cantidades, etc.).
    """

    def __init__(self, variables):
        """Guarda una copia de las variables disponibles para la fórmula."""
        self.variables = dict(variables)

    def evaluate(self, node):
        """Devuelve el valor del nodo ``node`` o lanza ``ValueError``.

        Cada ``if`` trata un tipo de nodo del AST. Si el tipo no está
        contemplado, se rechaza la expresión al final de la función.
        """
        # Números y booleanos literales: 3, 2.5, True.
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, bool)):
                return _validate_numeric(node.value)
            raise ValueError("Constante no permitida")

        # Nombres: primero se buscan en las variables de la fórmula y,
        # si no existen, en las constantes (pi, e, tau).
        if isinstance(node, ast.Name):
            if node.id in self.variables:
                return _validate_numeric(self.variables[node.id])
            if node.id in _SAFE_CONSTANTS:
                return _SAFE_CONSTANTS[node.id]
            raise ValueError(f"Nombre no permitido: {node.id}")

        # Acceso a atributos: solo math.pi, math.e y math.tau.
        if isinstance(node, ast.Attribute):
            if (
                isinstance(node.value, ast.Name)
                and node.value.id == "math"
                and node.attr in _SAFE_CONSTANTS
            ):
                return _SAFE_CONSTANTS[node.attr]
            raise ValueError("Acceso a atributos no permitido")

        # Operaciones binarias: a + b, a ** b, etc.
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            # Evita potencias gigantes que consumirían mucha memoria o CPU.
            if isinstance(node.op, ast.Pow) and abs(right) > _MAX_POWER:
                raise ValueError("Exponente demasiado grande")
            return _validate_numeric(_BINARY_OPERATORS[type(node.op)](left, right))

        # Operaciones unarias: -a, +a, not a.
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _validate_numeric(
                _UNARY_OPERATORS[type(node.op)](self.evaluate(node.operand))
            )

        # Comparaciones encadenadas: 1 < x <= 5. Se evalúan par a par y
        # se devuelve False en cuanto una comparación falle.
        if isinstance(node, ast.Compare):
            left = self.evaluate(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                if type(op) not in _COMPARE_OPERATORS:
                    raise ValueError("Comparador no permitido")
                right = self.evaluate(comparator)
                if not _COMPARE_OPERATORS[type(op)](left, right):
                    return False
                left = right
            return True

        # "and": se detiene en el primer valor falso (cortocircuito).
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
            for value in node.values:
                if not self.evaluate(value):
                    return False
            return True

        # "or": se detiene en el primer valor verdadero (cortocircuito).
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            for value in node.values:
                if self.evaluate(value):
                    return True
            return False

        # Condicional en una línea: valor_si_true if condicion else valor_si_false.
        # Solo se evalúa la rama elegida.
        if isinstance(node, ast.IfExp):
            branch = node.body if self.evaluate(node.test) else node.orelse
            return self.evaluate(branch)

        # Llamadas a funciones: solo si el nombre está en _SAFE_FUNCTIONS,
        # ya sea directo (sqrt(x)) o con prefijo math (math.sqrt(x)).
        if isinstance(node, ast.Call):
            # Los argumentos con nombre (f(x=1)) no se admiten.
            if node.keywords:
                raise ValueError("Los argumentos con nombre no están permitidos")
            function_name = None
            if isinstance(node.func, ast.Name):
                function_name = node.func.id
            elif (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "math"
            ):
                function_name = node.func.attr
            if function_name not in _SAFE_FUNCTIONS:
                raise ValueError("Función no permitida")
            args = [self.evaluate(arg) for arg in node.args]
            return _validate_numeric(_SAFE_FUNCTIONS[function_name](*args))

        # Cualquier otro tipo de nodo (import, lambda, subíndices...) no se permite.
        raise ValueError(f"Expresión no permitida: {type(node).__name__}")


def evaluate_math_expression(expression, variables):
    """Evalúa una fórmula de texto con las variables indicadas.

    Pasos: valida que el texto no esté vacío ni sea demasiado largo,
    lo convierte en AST, comprueba que el árbol no tenga demasiados nodos
    y lo calcula con ``_MathExpressionEvaluator``.

    Devuelve un número o booleano, sin conversión de unidades. Una expresión
    no admitida puede producir ValueError. Los errores sintácticos, de tipos
    y aritméticos llegan al consumidor, que decide cómo presentarlos.
    Véanse BR-MOT-01 e INV-MOT-02.

    Ejemplo: ``evaluate_math_expression("ancho * 2", {"ancho": 1.5})`` → ``3.0``.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("La fórmula está vacía")
    if len(expression) > _MAX_EXPRESSION_LENGTH:
        raise ValueError("La fórmula es demasiado larga")

    # mode="eval" acepta solo una expresión (no sentencias, ni asignaciones).
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
        raise ValueError("La fórmula es demasiado compleja")

    return _MathExpressionEvaluator(variables).evaluate(tree.body)
