{
    "name": "BOE native download validation",
    "version": "19.0.1.0.0",
    "author": "Antonio Caballero",
    "website": "https://github.com/zurbaran/odoo_metal_manufacturing",
    "license": "AGPL-3",
    # Depende del modelo 130 (IRPF trimestral) para generar un fichero real y descargarlo.
    "depends": ["l10n_es_aeat_mod130"],
    # Se instala solo para validar; es un módulo de pruebas.
    "installable": True,
}
