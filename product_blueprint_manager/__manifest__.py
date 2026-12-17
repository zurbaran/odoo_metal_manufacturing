# Manifiesto de product_blueprint_manager: describe el módulo a Odoo.
# Odoo lee este diccionario para saber qué instalar, de qué depende y qué
# archivos XML/CSV cargar. El orden de "data" importa: se cargan en secuencia.
{
    # Nombre técnico visible en Aplicaciones.
    "name": "Product Blueprint Manager",
    # Versión del módulo (19.0 = versión de Odoo; luego mayor.menor.parche).
    "version": "19.0.12.3.6",
    # Categoría en la que aparece en la lista de aplicaciones.
    "category": "Manufacturing",
    # Resumen corto mostrado en la ficha del módulo (texto original en español).
    "summary": (
        "Gestione planos de productos y genere documentos de forma dinámica. "
        "Este módulo permite la gestión de planos de productos, incluyendo "
        "la vinculación de documentos característicos y la generación de "
        "documentos dinámicos con fórmulas integradas basadas en atributos de "
        "producto."
    ),
    # Autor y responsable del mantenimiento.
    "author": "Antonio Caballero",
    "maintainer": "Antonio Caballero",
    # Repositorio del código.
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    # Dependencias de Odoo: el motor de fórmulas propio, producto, ventas,
    # gestión de ventas y la integración ventas→fabricación (sale_mrp).
    "depends": [
        "metal_formula_engine",
        "product",
        "sale",
        "sale_management",
        "sale_mrp",
    ],
    # Archivos cargados al instalar/actualizar, en este orden:
    # seguridad, formatos de papel, datos, vistas y, por último, informes.
    "data": [
        "security/product_blueprint_security.xml",
        "security/ir.model.access.csv",
        "reports/report_paperformat.xml",
        "data/blueprint_report_data.xml",
        "views/product_blueprint_condition_views.xml",
        "views/sale_order_views.xml",
        "views/mrp_production.xml",
        "views/product_views.xml",
        "views/security_views.xml",
        "views/product_blueprint_views.xml",
        "views/product_blueprint_formula_views.xml",
        "views/menu.xml",
        "reports/sale_order_report.xml",
        "reports/purchase_order_report.xml",
        "reports/blueprint_report.xml",
    ],
    # Librerías Python externas que deben estar instaladas en el servidor:
    # cairosvg (SVG→PNG) y tinycss2 (lectura de hojas de estilo SVG).
    "external_dependencies": {"python": ["cairosvg", "tinycss2"]},
    # Se puede instalar, y aparece como aplicación completa (no solo técnica).
    "installable": True,
    "application": True,
    "license": "AGPL-3",
}
