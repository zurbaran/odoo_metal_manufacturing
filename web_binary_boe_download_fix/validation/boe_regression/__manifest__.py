{
    "name": "Native BOE download regression tests",
    "version": "19.0.1.0.4",
    "category": "Technical",
    "author": "Antonio Caballero",
    "license": "AGPL-3",
    "maintainer": "Antonio Caballero",
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    # Dependencias para la prueba de regresión: web (descarga) y l10n_es_aeat (exportación BOE).
    "depends": [
        "web",
        "l10n_es_aeat",
    ],
    "data": [],
    # Instalable solo para ejecutar pruebas de regresión.
    "installable": True,
    "application": False,
}
