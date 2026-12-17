# Índice de pruebas automáticas del módulo. Odoo ejecuta los test_* que
# estén importados aquí cuando se lanzan los tests del módulo.
from . import (
    test_blueprint_filtering,
    test_blueprint_filters_and_types,
    test_blueprint_formula_evaluation,
    test_blueprint_generation_output,
    test_blueprint_report_integration,
    test_flow_text,
    test_product_blueprint_models,
    test_product_blueprint,
    test_sale_order_report_addresses,
    test_security,
)
