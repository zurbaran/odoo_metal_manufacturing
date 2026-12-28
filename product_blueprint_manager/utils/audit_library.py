"""Revisión de solo lectura de todos los planos de la biblioteca.

Pensado para ejecutarse desde el shell de Odoo. Recorre los planos
(product.blueprint) y comprueba que cada SVG cumple el perfil admitido
(``parse_drawing`` y ``prepare_flow_text`` de svg.py). No escribe nada en
la base de datos: solo informa de los planos que fallan.
"""

from odoo.exceptions import ValidationError

from .svg import parse_drawing, prepare_flow_text


def audit_library(env):
    """Revisa todos los planos (incluidos los archivados) sin modificarlos.

    Devuelve una tupla ``(total, fallos)``: ``total`` es el número de planos
    revisados y ``fallos`` una lista de tuplas ``(id, nombre, motivo)`` con
    cada plano que no supera la validación.
    """
    # active_test=False incluye los archivados; bin_size=False fuerza a leer el
    # contenido real de los adjuntos en lugar de su tamaño.
    plans = env["product.blueprint"].with_context(active_test=False, bin_size=False)
    failures = []
    count = 0
    # Recorre los planos por orden de id. with_prefetch([]) evita cargar
    # en bloque otros registros relacionados (ahorra memoria).
    for plan in plans.search([], order="id").with_prefetch([]):
        count += 1
        try:
            # Plano sin archivo: se trata como error de validación.
            if not plan.file:
                raise ValidationError(env._("SVG missing"))
            # Analiza el SVG y comprueba el texto fluido; cualquier
            # incumplimiento lanza ValidationError.
            root, _size = parse_drawing(plan.file)
            prepare_flow_text(root)
        except ValidationError as exc:
            failures.append((plan.id, plan.display_name, str(exc)))
    return count, failures
