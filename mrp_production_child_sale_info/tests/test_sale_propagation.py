"""Tests del módulo mrp_production_child_sale_info: propagación de la venta a OF hijas, referencias y compras."""
from odoo import Command
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSalePropagation(TransactionCase):
    """Pruebas de propagación de la línea de venta a OF hijas, referencias y compras de componentes."""
    def test_child_procurement_and_reference(self):
        """Una OF con línea de venta propaga la venta a su referencia y a la OF hija creada por sale_mrp."""
        partner = self.env["res.partner"].create({"name": "MRP customer"})
        product = self.env["product.product"].create(
            {"name": "Assembly", "type": "consu"}
        )
        component = self.env["product.product"].create(
            {"name": "Component", "type": "consu"}
        )
        order = self.env["sale.order"].create({"partner_id": partner.id})
        line = self.env["sale.order.line"].create(
            {
                "order_id": order.id,
                "product_id": product.id,
                "product_uom_qty": 1,
            }
        )
        production = self.env["mrp.production"].create(
            {
                "product_id": product.id,
                "product_qty": 1,
                "sale_line_id": line.id,
                "move_raw_ids": [
                    Command.create(
                        {
                            "product_id": component.id,
                            "product_uom": component.uom_id.id,
                            "product_uom_qty": 1,
                            "location_id": self.env.ref(
                                "stock.stock_location_stock"
                            ).id,
                            "location_dest_id": product.property_stock_production.id,
                        }
                    )
                ],
            }
        )
        self.assertIn(order, production.reference_ids.sale_ids)
        values = production.move_raw_ids._prepare_procurement_values()
        self.assertEqual(values["sale_line_id"], line.id)
        # sale_mrp natively copies this value to a child MO.
        child = self.env["mrp.production"].create(
            {
                "product_id": component.id,
                "product_qty": 1,
                "sale_line_id": values["sale_line_id"],
            }
        )
        self.assertEqual(child.sale_line_id, line)
        self.assertIn(order, child.reference_ids.sale_ids)

    def test_production_without_sale(self):
        """Una OF sin línea de venta no debe tener órdenes de venta en sus referencias."""
        product = self.env["product.product"].create({"name": "Stock assembly"})
        production = self.env["mrp.production"].create(
            {
                "product_id": product.id,
                "product_qty": 1,
            }
        )
        self.assertFalse(production.reference_ids.sale_ids)

    def test_real_sale_creates_child_mo_and_component_purchase(self):
        """Flujo completo MTO: confirma pedidos reales y comprueba OF padre/hija, compras de componentes separadas por venta y ausencia de entregas falsas."""
        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)], limit=1
        )
        mto = self.env.ref("stock.route_warehouse0_mto")
        mto.active = True
        manufacture = warehouse.manufacture_pull_id.route_id
        buy = self.env.ref("purchase_stock.route_warehouse0_buy")
        vendor = self.env["res.partner"].create({"name": "Component vendor"})

        def product(name, routes):
            """Crea un producto de prueba con las rutas indicadas."""
            return self.env["product.product"].create(
                {
                    "name": name,
                    "is_storable": True,
                    "route_ids": [Command.set(routes.ids)],
                }
            )

        parent = product("MTO assembly", mto | manufacture)
        child = product("MTO subassembly", mto | manufacture)
        bought = product("MTO purchased component", mto | buy)
        material = product("Raw material", self.env["stock.route"])
        bought.seller_ids = [Command.create({"partner_id": vendor.id, "price": 1})]
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": parent.product_tmpl_id.id,
                "product_qty": 1,
                "bom_line_ids": [
                    Command.create({"product_id": p.id, "product_qty": 1})
                    for p in (child, bought)
                ],
            }
        )
        self.env["mrp.bom"].create(
            {
                "product_tmpl_id": child.product_tmpl_id.id,
                "product_qty": 1,
                "bom_line_ids": [
                    Command.create({"product_id": material.id, "product_qty": 1})
                ],
            }
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.env["res.partner"]
                .create({"name": "MTO customer"})
                .id,
                "warehouse_id": warehouse.id,
                "order_line": [
                    Command.create({"product_id": parent.id, "product_uom_qty": 1})
                ],
            }
        )
        order.action_confirm()
        productions = self.env["mrp.production"].search(
            [("product_id", "in", (parent | child).ids)]
        )
        self.assertEqual(len(productions), 2)
        self.assertEqual(productions.sale_line_id, order.order_line)
        for production in productions:
            self.assertIn(order, production.reference_ids.sale_ids)
        parent_mo = productions.filtered(lambda mo: mo.product_id == parent)
        child_mo = productions.filtered(lambda mo: mo.product_id == child)
        self.assertEqual(order.mrp_production_count, 1)
        self.assertEqual(order.mrp_production_ids, parent_mo)
        self.assertEqual(parent_mo._get_children(), child_mo)
        self.assertEqual(child_mo._get_sources(), parent_mo)
        for production in productions:
            self.assertEqual(production.reference_ids, order.stock_reference_ids)
        self.assertEqual(order.stock_reference_ids.production_ids, productions)
        purchase_line = self.env["purchase.order.line"].search(
            [("product_id", "=", bought.id)]
        )
        self.assertEqual(len(purchase_line), 1)
        self.assertIn(order, purchase_line.order_id.reference_ids.sale_ids)
        self.assertEqual(purchase_line.sale_line_id, order.order_line)
        # A second sale must not reuse the component line of the first sale.
        second = order.copy()
        second.action_confirm()
        purchase_lines = self.env["purchase.order.line"].search(
            [("product_id", "=", bought.id)]
        )
        self.assertEqual(len(purchase_lines), 2)
        self.assertEqual(
            purchase_lines.sale_line_id, order.order_line | second.order_line
        )
        self.assertTrue(all(line.product_qty == 1 for line in purchase_lines))
        self.assertFalse(order.stock_reference_ids & second.stock_reference_ids)
        self.assertFalse(order.mrp_production_ids & second.mrp_production_ids)
        self.assertEqual(second.mrp_production_count, 1)
        # Confirm two sales together too: buy procurements must remain separate
        # even before _find_candidate() is called.
        third, fourth = order.copy(), order.copy()
        (third | fourth).action_confirm()
        purchase_lines = self.env["purchase.order.line"].search(
            [("product_id", "=", bought.id)]
        )
        self.assertEqual(len(purchase_lines), 4)
        self.assertEqual(
            set(purchase_lines.sale_line_id.ids),
            set((order | second | third | fourth).order_line.ids),
        )
        self.assertTrue(all(line.product_qty == 1 for line in purchase_lines))
        # Ordinary MTO sale of the same SKU uses native 19.0 linking and must
        # not merge into a component line of one of the manufactured sales.
        direct = order.copy()
        direct.order_line.product_id = bought
        direct.action_confirm()
        native_line = (
            self.env["purchase.order.line"].search([("product_id", "=", bought.id)])
            - purchase_lines
        )
        self.assertEqual(len(native_line), 1)
        self.assertFalse(native_line.sale_line_id)
        self.assertIn(direct, native_line.order_id.reference_ids.sale_ids)
        # Keep Odoo 19's receipt semantics: raw-material receipts must not count
        # as delivery of the sold finished product.
        purchase_lines.order_id.button_confirm()
        receipts = purchase_lines.move_ids
        self.assertTrue(receipts)
        self.assertFalse(receipts.sale_line_id)
        self.assertEqual(order.order_line.qty_delivered, 0)
        self.assertEqual(second.order_line.qty_delivered, 0)


    def test_explicit_references_preserve_existing_sales(self):
        """Las referencias añadidas a mano a una OF no pierden las ventas que ya tenían."""
        partner = self.env["res.partner"].create({"name": "Reference customer"})
        product = self.env["product.product"].create(
            {"name": "Reference assembly", "is_storable": True}
        )
        order, existing, unrelated = self.env["sale.order"].create(
            [{"partner_id": partner.id} for _ in range(3)]
        )
        line = self.env["sale.order.line"].create(
            {"order_id": order.id, "product_id": product.id, "product_uom_qty": 1}
        )
        reference, extra, other = self.env["stock.reference"].create(
            [
                {"name": "Existing", "sale_ids": [Command.link(existing.id)]},
                {"name": "Extra"},
                {"name": "Unrelated", "sale_ids": [Command.link(unrelated.id)]},
            ]
        )
        production = self.env["mrp.production"].create(
            {
                "product_id": product.id,
                "product_qty": 1,
                "sale_line_id": line.id,
                "reference_ids": [Command.set((reference | extra).ids)],
            }
        )
        self.assertEqual(production.reference_ids, reference | extra)
        self.assertEqual(reference.sale_ids, existing | order)
        self.assertEqual(extra.sale_ids, order)
        self.assertEqual(order.stock_reference_ids, reference | extra)
        self.assertEqual(existing.stock_reference_ids, reference)
        self.assertEqual(other.sale_ids, unrelated)
        self.assertEqual(unrelated.stock_reference_ids, other)
        self.assertNotIn(production, unrelated.mrp_production_ids)
        self.assertEqual(order.mrp_production_ids, production)
        self.assertEqual(order.mrp_production_count, 1)

    def test_mts_else_mto_multicompany(self):
        # Each company gets its own products, routes and orders. A fresh
        # product for each stock scenario avoids reservations from other cases.
        """Caso híbrido MTS/MTO en dos compañías, con stock disponible de 0, 1 y 2 unidades."""
        first_company = self.env.company
        second_company = self.env["res.company"].sudo().create(
            {"name": "MRP traceability second company"}
        )
        orders = self.env["sale.order"]
        for company in first_company | second_company:
            e = self.env["sale.order"].sudo().with_company(company).with_context(
                allowed_company_ids=[company.id]
            ).env
            warehouse = e["stock.warehouse"].search(
                [("company_id", "=", company.id)], limit=1
            )
            if not warehouse:
                warehouse = e["stock.warehouse"].create(
                    {"name": "MRP test warehouse", "code": "MRPT", "company_id": company.id}
                )
            warehouse.write(
                {"delivery_steps": "ship_only", "manufacture_steps": "mrp_one_step"}
            )
            mto = e.ref("stock.route_warehouse0_mto")
            mto.active = True
            warehouse.mto_pull_id.procure_method = "mts_else_mto"
            manufacture = warehouse.manufacture_pull_id.route_id
            partner = e["res.partner"].create({"name": "Hybrid MTO customer"})

            for available, expected in ((0, 2), (1, 1), (2, 0)):
                with self.subTest(company=company.id, available=available):
                    def make_product(name, routes):
                        """Crea un producto de prueba en la compañía del escenario con las rutas indicadas."""
                        return e["product.product"].create(
                            {
                                "name": name,
                                "company_id": company.id,
                                "is_storable": True,
                                "route_ids": [Command.set(routes.ids)],
                            }
                        )

                    routes = mto | manufacture
                    parent = make_product("Hybrid assembly", routes)
                    child = make_product("Hybrid subassembly", routes)
                    raw = make_product("Hybrid raw material", e["stock.route"])
                    for final, component in ((parent, child), (child, raw)):
                        e["mrp.bom"].create(
                            {
                                "product_tmpl_id": final.product_tmpl_id.id,
                                "company_id": company.id,
                                "product_qty": 1,
                                "bom_line_ids": [
                                    Command.create(
                                        {"product_id": component.id, "product_qty": 1}
                                    )
                                ],
                            }
                        )
                    if available:
                        e["stock.quant"]._update_available_quantity(
                            parent, warehouse.lot_stock_id, available
                        )
                    order = e["sale.order"].create(
                        {
                            "partner_id": partner.id,
                            "company_id": company.id,
                            "warehouse_id": warehouse.id,
                            "order_line": [
                                Command.create(
                                    {"product_id": parent.id, "product_uom_qty": 2}
                                )
                            ],
                        }
                    )
                    order.action_confirm()
                    self.assertIn(
                        warehouse.mto_pull_id,
                        order.order_line.move_ids.rule_id,
                    )
                    productions = e["mrp.production"].search(
                        [("product_id", "in", (parent | child).ids)]
                    )
                    if expected:
                        main = productions.filtered(lambda mo: mo.product_id == parent)
                        sub = productions.filtered(lambda mo: mo.product_id == child)
                        self.assertEqual(len(main), 1)
                        self.assertEqual(len(sub), 1)
                        self.assertEqual(main.product_qty, expected)
                        self.assertEqual(sub.product_qty, expected)
                        self.assertEqual(main._get_children(), sub)
                        self.assertEqual(sub._get_sources(), main)
                        self.assertEqual(order.mrp_production_ids, main)
                        self.assertEqual(order.mrp_production_count, 1)
                        self.assertEqual(productions.company_id, company)
                        self.assertEqual(productions.sale_line_id, order.order_line)
                        self.assertEqual(
                            order.stock_reference_ids.production_ids, productions
                        )
                        for production in productions:
                            self.assertEqual(
                                production.reference_ids, order.stock_reference_ids
                            )
                            self.assertEqual(production.reference_ids.sale_ids, order)
                    else:
                        self.assertFalse(productions)
                        self.assertEqual(order.mrp_production_count, 0)
                        self.assertFalse(order.stock_reference_ids.production_ids)
                    # Compare IDs, since the current environment may be
                    # restricted to a different company from earlier orders.
                    self.assertFalse(
                        set(order.stock_reference_ids.ids)
                        & set(orders.sudo().stock_reference_ids.ids)
                    )
                    orders |= self.env["sale.order"].browse(order.id)

    def test_cut_height_is_explicit(self):
        """El atributo de altura solo cuenta como corte a medida cuando se marca mrp_cut_height."""
        attr = self.env["product.attribute"].create({"name": "Altura"})
        value = self.env["product.attribute.value"].create(
            {"attribute_id": attr.id, "name": "Custom", "is_custom": True}
        )
        template = self.env["product.template"].create({
            "name": "Cut",
            "attribute_line_ids": [Command.create({
                "attribute_id": attr.id, "value_ids": [Command.set(value.ids)]
            })],
        })
        product = template.product_variant_id
        rules = self.env["stock.rule"]
        self.assertFalse(rules._is_special_height_product(product))
        attr.write({"name": "Height", "mrp_cut_height": True})
        self.assertTrue(rules._is_special_height_product(product))
        # INV-MRP-03. El atributo por sí solo no activa el corte especial.
        bom = self.env["mrp.bom"].create(
            {"product_tmpl_id": template.id, "type": "normal"}
        )
        self.assertFalse(rules._is_special_height_cut_bom(product, bom))
