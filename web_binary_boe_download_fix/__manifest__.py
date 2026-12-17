{
    # ADVERTENCIA: módulo INNECESARIO en Odoo/OCA 19.0 actualizados. No se instala (installable=False); ver VALIDATION.md.
    "name": "Binary download fix for AEAT BOE exports (innecesario)",
    "version": "19.0.1.0.5",
    "category": "Technical",
    "summary": "INNECESARIO en Odoo/OCA 19.0 actualizados; ver VALIDATION.md",
    "author": "Antonio Caballero",
    "license": "AGPL-3",
    "maintainer": "Antonio Caballero",
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    # Dependencias originales: web y l10n_es_aeat (exportación BOE de AEAT).
    "depends": [
        "web",
        "l10n_es_aeat",
    ],
    "data": [],
    "installable": False,
    "application": False,
}
