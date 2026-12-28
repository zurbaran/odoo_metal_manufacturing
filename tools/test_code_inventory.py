"""Pruebas del inventario: debe delatar las piezas que se retiran sin error."""

import tempfile
import unittest
from pathlib import Path

from code_inventory import code_inventory, differences

MODEL = '''
class SaleOrder(models.Model):
    _inherit = "sale.order"
    height = fields.Float(compute="_compute_height")

    @api.depends("width", "name")
    def _compute_height(self):
        """Texto que no forma parte del inventario."""
        super()._compute_height()
'''
VIEW = """<odoo><record id="form" model="ir.ui.view">
<field name="arch" type="xml"><xpath expr="//header" position="inside">
<button name="action_print"/></xpath></field></record></odoo>"""

ACCESS = "id,perm_read\nuser,1\n"


class TestCodeInventory(unittest.TestCase):
    """Usa un módulo ficticio en una carpeta temporal."""

    def setUp(self):
        """Crea un módulo mínimo y guarda su inventario de referencia."""
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self._write("__manifest__.py", '{"data": ["view.xml"], "post_init_hook": "h"}')
        self._write("__init__.py", "from . import sale")
        self._write("sale.py", MODEL)
        self._write("view.xml", VIEW)
        self._write("access.csv", ACCESS)
        self.saved = code_inventory(self.root)

    def _write(self, name, text):
        """Escribe un archivo dentro del módulo ficticio."""
        path = self.root / "demo" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def _changes(self):
        """Devuelve las diferencias con el inventario de referencia."""
        return list(differences(self.saved, code_inventory(self.root)))

    def test_removed_pieces_are_reported(self):
        """Cada retirada silenciosa aparece con su archivo."""
        cases = (
            ("sale.py", MODEL, '"width", ', "- demo/sale.py: 'width'"),
            (
                "view.xml",
                VIEW,
                '<button name="action_print"/>',
                "- demo/view.xml: button action_print",
            ),
            (
                "__init__.py",
                "from . import sale",
                "from . import sale",
                "- demo/__init__.py: importa . sale",
            ),
            (
                "__manifest__.py",
                '{"data": ["view.xml"], "post_init_hook": "h"}',
                '"view.xml"',
                "- demo/__manifest__.py: carga view.xml",
            ),
            ("access.csv", ACCESS, "user,1\n", "- demo/access.csv: user, 1"),
        )
        for name, original, removed, expected in cases:
            with self.subTest(name=name):
                self._write(name, original.replace(removed, ""))
                self.assertEqual(self._changes(), [expected])
                self._write(name, original)

    def test_comments_do_not_change_the_inventory(self):
        """Reescribir documentación no obliga a regenerar el inventario."""
        edited = MODEL.replace("Texto que", "Otra frase que")
        self._write("sale.py", edited + "# nota\n")
        self.assertEqual(self._changes(), [])


if __name__ == "__main__":
    unittest.main()
