"""Pruebas de integración de los informes y acciones de impresión de planos."""

import base64

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged
from odoo.tools.safe_eval import safe_eval


@tagged("-at_install", "post_install")
class TestBlueprintReport(TransactionCase):
    """Pruebas de integración de las acciones de impresión y los informes de planos."""
    def test_action_print_blueprint(self):
        """La acción de imprimir planos de venta apunta al informe correcto en PDF."""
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
        """La impresión desde la OF usa la referencia de venta y falla si hay varias líneas."""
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

    def test_child_mo_uses_only_unambiguous_sale_line(self):
        """Una OF hija solo imprime si puede identificar una única línea de venta."""
        order = self.env["sale.order"].create(
            {"partner_id": self.env.company.partner_id.id}
        )
        assembly, component = self.env["product.product"].create(
            [{"name": "Assembly"}, {"name": "Component"}]
        )
        line = self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": assembly.id}
        )
        production = self.env["mrp.production"].create(
            {"product_id": component.id, "product_qty": 1}
        )
        production.reference_ids.write({"sale_ids": [Command.link(order.id)]})
        action = production.action_print_blueprint_mrp()
        report = action["context"].get("report_action") or action
        self.assertEqual(report["context"]["active_ids"], line.ids)
        self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": assembly.id}
        )
        with self.assertRaises(UserError):
            production.action_print_blueprint_mrp()
        parent = self.env["mrp.production"].create(
            {"product_id": assembly.id, "product_qty": 1, "sale_line_id": line.id}
        )
        self.env["stock.move"].create(
            {
                "product_id": component.id,
                "product_uom_qty": 1,
                "product_uom": component.uom_id.id,
                "location_id": parent.location_src_id.id,
                "location_dest_id": parent.production_location_id.id,
                "created_production_id": production.id,
                "raw_material_production_id": parent.id,
            }
        )
        action = production.action_print_blueprint_mrp()
        report = action["context"].get("report_action") or action
        self.assertEqual(report["context"]["active_ids"], line.ids)
        production.sale_line_id = order.order_line - line
        with self.assertRaises(UserError):
            production.action_print_blueprint_mrp()
        production.sale_line_id = line
        action = production.action_print_blueprint_mrp()
        report = action["context"].get("report_action") or action
        self.assertEqual(report["context"]["active_ids"], line.ids)

    def test_mrp_tracks_sale_paperformat(self):
        """El formato de papel del plano de OF sigue al del plano de venta."""
        sale = self.env.ref(
            "product_blueprint_manager.action_report_sale_order_blueprint"
        )
        mrp = self.env.ref("product_blueprint_manager.action_report_mrp_blueprint_line")
        sale.paperformat_id = False
        self.assertEqual(mrp.get_paperformat(), self.env.company.paperformat_id)
        sale.paperformat_id = self.env["report.paperformat"].create(
            {"name": "Test blueprint format", "format": "A4", "margin_left": 17}
        )
        self.assertEqual(mrp.get_paperformat(), sale.paperformat_id)

    def test_order_download_names_and_line_numbers(self):
        """Los dos informes usan el pedido original y numeran sus dos líneas."""
        order = self.env["sale.order"].create(
            {"partner_id": self.env.company.partner_id.id}
        )
        product = self.env["product.product"].create({"name": "Panel"})
        self.env["sale.order.line"].create(
            [
                {"order_id": order.id, "product_id": product.id, "sequence": seq}
                for seq in (10, 20)
            ]
        )
        for kind, plan_type, prefix in (
            ("sale", "manufacturing", "Plano_Fabricacion"),
            ("purchase", "purchase", "Plano_Compra"),
        ):
            with self.subTest(kind=kind):
                self.env["product.blueprint"].create(
                    {
                        "name": prefix,
                        "type_blueprint": plan_type,
                        "product_id": product.product_tmpl_id.id,
                        "file": base64.b64encode(
                            b'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"/>'
                        ),
                    }
                )
                report = self.env.ref(
                    f"product_blueprint_manager.action_report_{kind}_order_blueprint"
                )
                self.assertEqual(report.model, "sale.order")
                self.assertEqual(
                    safe_eval(report.print_report_name, {"object": order}),
                    f"{prefix} - {order.name}",
                )
                rendered, _format = report._render_qweb_html(report.report_name, order.ids)
                for index in (1, 2):
                    self.assertIn(f"Línea del pedido: {index}".encode(), rendered)
