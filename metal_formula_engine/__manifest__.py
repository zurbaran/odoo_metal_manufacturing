# Manifiesto del módulo de Odoo (metal_formula_engine).
# Odoo lee este diccionario al instalar o actualizar el módulo.
# Es una dependencia técnica: no añade menús ni vistas, solo código Python
# compartido por product_configurator_attribute_price y product_blueprint_manager.
{
    # Nombre visible del módulo en la lista de Aplicaciones.
    "name": "Metal Manufacturing Formula Engine",
    # Versión: formato <versión Odoo>.<mayor>.<menor>.<parche>.
    "version": "19.0.1.0.0",
    # Autor del módulo.
    "author": "Antonio Caballero",
    # Repositorio donde está el código fuente.
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    # Licencia AGPL-3 (código abierto con obligación de compartir cambios).
    "license": "AGPL-3",
    # Módulos de Odoo que deben instalarse antes que este.
    "depends": ["base"],
    # Indica que el módulo se puede instalar desde la interfaz.
    "installable": True,
}
