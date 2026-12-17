import base64

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestBlueprintReport(TransactionCase):
    def test_action_print_blueprint(self):
        partner = self.env["res.partner"].create({"name": "Blueprint Report Partner"})
        order = self.env["sale.order"].create({"partner_id": partner.id})

        action = order.action_print_blueprint()
        report_action = action.get("context", {}).get("report_action") or action

        self.assertEqual(
            report_action.get("report_name"),
            "product_blueprint_manager.report_sale_order_blueprint",
        )
        self.assertEqual(report_action.get("report_type"), "qweb-pdf")

    def test_mrp_blueprint_uses_odoo19_stock_reference(self):
        partner = self.env["res.partner"].create({"name": "MRP blueprint partner"})
        order = self.env["sale.order"].create({"partner_id": partner.id})
        product = self.env["product.product"].create({"name": "Blueprint assembly"})
        production = self.env["mrp.production"].create(
            {
                "product_id": product.id,
                "product_qty": 1,
            }
        )
        production.reference_ids.write({"sale_ids": [Command.link(order.id)]})
        self.assertFalse(production.move_dest_ids)
        vals = {"order_id": order.id, "product_id": product.id}
        line = self.env["sale.order.line"].create(vals)
        action = production.action_print_blueprint_mrp()
        report = action["context"].get("report_action") or action
        self.assertEqual(report["context"]["active_ids"], line.ids)
        self.assertEqual(
            report["report_name"], "product_blueprint_manager.report_mrp_blueprint_line"
        )
        self.env["product.blueprint"].create(
            {
                "name": "AssemblyPlan",
                "product_id": product.product_tmpl_id.id,
                "file": base64.b64encode(
                    b'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"/>'
                ),
            }
        )
        rendered, _format = self.env["ir.actions.report"]._render_qweb_html(
            report["report_name"], line.ids
        )
        self.assertIn(b"AssemblyPlan", rendered)
        self.env["sale.order.line"].create(dict(vals))
        with self.assertRaises(UserError):
            production.action_print_blueprint_mrp()
