# Índice de vistas en Python. ATENCIÓN: este archivo NO se importa desde
# __init__.py del módulo (que solo importa models y reports), así que no se
# ejecuta. Además, nombra módulos que no existen en views/ (por ejemplo
# blueprint_report_template o menu_views). Las vistas reales son archivos XML
# y se cargan desde la lista "data" de __manifest__.py.
from . import (
    blueprint_report_template,
    menu_views,
    product_views,
    product_blueprint_views,
    product_blueprint_formula_views,
    product_blueprint_condition_views,
    sale_order_views,
    sale_report_blueprint_final,
    mrp_production,
)
