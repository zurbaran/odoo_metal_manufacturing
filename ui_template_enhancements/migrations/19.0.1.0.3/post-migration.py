"""Migración a 19.0.1.0.3: limpia los formatos de papel y la vista de un XML eliminado."""
from odoo import SUPERUSER_ID, api

# Formatos de papel de la versión anterior (ya no se cargan).
PAPERFORMAT_XMLIDS = (
    "ui_template_enhancements.paperformat_ute_sale_external",
    "ui_template_enhancements.paperformat_ute_purchase_external",
    "ui_template_enhancements.paperformat_ute_account_external",
)

# Vista de la versión anterior que hay que retirar.
VIEW_XMLIDS = ("ui_template_enhancements.ui_external_layout_standard_align_address",)


def migrate(cr, version):
    """Migración a 19.0.1.0.3: elimina los formatos de papel y la vista que creaba un XML ya retirado."""
    env = api.Environment(cr, SUPERUSER_ID, {})

    # Localizar los formatos de papel creados por el XML eliminado.
    paperformats = env["report.paperformat"]

    for xmlid in PAPERFORMAT_XMLIDS:
        record = env.ref(xmlid, raise_if_not_found=False)
        if record:
            paperformats |= record

    # Descarta registros que ya no existen en la base de datos.
    paperformats = paperformats.exists()

    if paperformats:
        # Desvincular todos los informes antes de eliminar los formatos.
        reports = env["ir.actions.report"].search(
            [("paperformat_id", "in", paperformats.ids)]
        )
        # Quita el formato de los informes antes de borrarlo (si no, la base lo impide).
        reports.write({"paperformat_id": False})

        paperformats.unlink()

    # Eliminar la vista heredada creada por report_layout_fix.xml.
    for xmlid in VIEW_XMLIDS:
        view = env.ref(xmlid, raise_if_not_found=False)
        if view:
            view.unlink()
