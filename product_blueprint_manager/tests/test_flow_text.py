import base64
from io import BytesIO

from lxml import etree
from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged

from ..utils.svg import parse_drawing


def drawing(content):
    return base64.b64encode(
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="80">'
            '<flowRoot style="font-size:12px;fill:#000000" xml:space="preserve">'
            '<flowRegion><rect x="10" y="12" width="120" height="50"/></flowRegion>'
            + content
            + "</flowRoot></svg>"
        ).encode()
    )


@tagged("-at_install", "post_install")
class TestInkscapeFlow(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        product = cls.env["product.product"].create({"name": "Panel"})
        order = cls.env["sale.order"].create(
            {"partner_id": cls.env.company.partner_id.id}
        )
        cls.line = cls.env["sale.order.line"].create(
            {"product_id": product.id, "order_id": order.id}
        )
        cls.plan = cls.env["product.blueprint"].create(
            {
                "name": "Panel Drawing",
                "product_id": product.product_tmpl_id.id,
                "file": drawing("<flowPara>  </flowPara>"),
            }
        )

    def test_empty_frame_never_paints_its_rectangle(self):
        original = self.plan.file
        (result,) = self.line._get_evaluated_blueprint()
        png = Image.open(BytesIO(base64.b64decode(result["png_base64"])))
        self.assertIsNone(png.getbbox())
        self.assertEqual(self.plan.file, original)
        self.assertIn(b"flowRoot", base64.b64decode(original))

    def test_frame_with_text_and_dimension(self):
        self.plan.file = drawing(
            "<flowPara><flowSpan>Width</flowSpan></flowPara>"
            '<flowPara id="w" class="odoo-formula">{{Width}}</flowPara>'
        )
        label = self.env["product.blueprint.formula.name"].search(
            [("blueprint_id", "=", self.plan.id), ("svg_element_id", "=", "w")]
        )
        self.env["product.blueprint.formula"].create(
            {
                "name": label.id,
                "product_id": self.plan.product_id.id,
                "blueprint_id": self.plan.id,
                "formula_expression": "100 + 15",
            }
        )
        (result,) = self.line._get_evaluated_blueprint()
        svg = etree.fromstring(result["markup"].encode())
        self.assertEqual(svg.xpath("string(//*[@id='w'])"), "115")
        self.assertIn("Width", "".join(svg.itertext()))
        self.assertFalse(svg.xpath("//*[local-name()='rect']"))
        png = Image.open(BytesIO(base64.b64decode(result["png_base64"])))
        self.assertIsNotNone(png.getbbox())
        self.assertEqual(png.getpixel((125, 60))[-1], 0)

    def test_frame_children_are_checked(self):
        for child in (
            "<script/>",
            '<flowSpan onclick="invalid"/>',
            '<use href="https://example.org/a.svg"/>',
        ):
            with self.subTest(child=child), self.assertRaises(ValidationError):
                parse_drawing(drawing(child))

    def test_error_identifies_failing_plan(self):
        self.plan.file = drawing(
            '<flowPara id="w" class="odoo-formula">{{Missing}}</flowPara>'
        )
        with self.assertRaises(ValidationError) as caught:
            self.line._get_evaluated_blueprint()
        for value in (self.plan.name, self.line.order_id.name, "Missing"):
            self.assertIn(value, str(caught.exception))
