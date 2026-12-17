# AVISO: este archivo no se usa. Nada lo importa (el __init__.py raíz solo importa models),
# y los módulos que nombra (product_template_attribute_value_view, sale_order_line_view) no existen
# como .py: son archivos XML cargados desde __manifest__.py. Importarlo daría ImportError.
from . import (
    product_template_attribute_value_view,
    sale_order_line_view,
)
