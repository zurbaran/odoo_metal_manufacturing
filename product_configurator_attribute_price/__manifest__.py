{
    "name": "Product Configurator Attribute Price",
    "version": "19.0.5.4.1",
    "category": "Manufacturing",
    "summary": """Configura precios dinámicos con fórmulas en atributos de producto""",
    "author": "Antonio Caballero",
    "maintainer": "Antonio Caballero",
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    "depends": ["sale", "product", "metal_formula_engine"],
    "data": [
        "views/product_template_attribute_value_view.xml",
        "views/sale_order_line_view.xml",
    ],
    "installable": True,
    "license": "AGPL-3",
}
