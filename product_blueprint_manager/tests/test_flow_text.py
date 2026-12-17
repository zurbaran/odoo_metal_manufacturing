"""Tests del texto fluido de Inkscape (flowRoot) y de la validación de SVG de planos."""
import base64
from io import BytesIO

from lxml import etree
from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged

from ..utils.svg import parse_drawing


def drawing(content):
    """Crea un SVG en base64 con un marco de texto fluido (flowRoot) que contiene ``content``."""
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
    """Pruebas del texto fluido de Inkscape y de las validaciones de SVG de Inkscape."""
    @classmethod
    def setUpClass(cls):
        """Crea un producto, un pedido, una línea de venta y un plano base con marco de texto fluido."""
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
        """Un marco vacío no dibuja su rectángulo en el PNG."""
        original = self.plan.file
        (result,) = self.line._get_evaluated_blueprint()
        png = Image.open(BytesIO(base64.b64decode(result["png_base64"])))
        self.assertIsNone(png.getbbox())
        self.assertEqual(self.plan.file, original)
        self.assertIn(b"flowRoot", base64.b64decode(original))

    def test_frame_with_text_and_dimension(self):
        """Un marco con texto y una fórmula muestra el valor calculado (115) y no pinta el rectángulo."""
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
        """Los hijos de un marco (scripts, eventos, enlaces externos) se rechazan."""
        for child in (
            "<script/>",
            '<flowSpan onclick="invalid"/>',
            '<use href="https://example.org/a.svg"/>',
        ):
            with self.subTest(child=child), self.assertRaises(ValidationError):
                parse_drawing(drawing(child))

    def test_error_identifies_failing_plan(self):
        """El error de fórmula indica pedido, plano y etiqueta."""
        self.plan.file = drawing(
            '<flowPara id="w" class="odoo-formula">{{Missing}}</flowPara>'
        )
        with self.assertRaises(ValidationError) as caught:
            self.line._get_evaluated_blueprint()
        for value in (self.plan.name, self.line.order_id.name, "Missing"):
            self.assertIn(value, str(caught.exception))

    def test_editor_data_links_and_embedded_bitmap(self):
        """Se eliminan datos de editor y enlaces, y la imagen PNG incrustada se conserva."""
        image = BytesIO()
        Image.new("RGB", (4, 4), "red").save(image, format="PNG")
        data = base64.b64encode(image.getvalue()).decode()
        self.plan.file = base64.b64encode(
            f"""<svg xmlns="http://www.w3.org/2000/svg" width="160" height="80"
              xmlns:i="http://www.inkscape.org/namespaces/inkscape"
              xmlns:xlink="http://www.w3.org/1999/xlink">
              <defs><i:path-effect id="effect"/><i:tag><i:tagref/></i:tag>
                <filter id="unused"><feGaussianBlur stdDeviation="3"/></filter>
              </defs>
              <a xlink:href="https://example.org">
                <switch><image width="40" height="40"
                  xlink:href="data:image/png;base64,{data}"/></switch>
              </a>
              <path d="M50 10H100" stroke="blue" i:path-effect="#effect"/>
            </svg>""".encode()
        )
        (result,) = self.line._get_evaluated_blueprint()
        self.assertNotIn("example.org", result["markup"])
        self.assertNotIn("<i:path-effect", result["markup"])
        png = Image.open(BytesIO(base64.b64decode(result["png_base64"])))
        self.assertEqual(png.convert("RGB").getpixel((20, 20)), (255, 0, 0))

    def test_unsafe_or_unprintable_objects(self):
        """Imágenes externas, filtros, mallas u objetos no imprimibles se rechazan."""
        for content in (
            '<image href="file:///tmp/image.png"/>',
            '<image href="data:image/svg+xml;base64,PHN2Zy8+"/>',
            '<image href="data:image/png;base64,PHN2Zy8+"/>',
            '<image href="https://example.org/test.png"/>',
            '<a href="#x"><script/></a>',
            "<switch><foreignObject/></switch>",
            '<defs><filter><feImage href="file:///tmp/x"/></filter></defs>',
            '<defs><filter id="f"><feGaussianBlur/></filter></defs>'
            '<path style="filter:url(&quot;#f&quot;)"/>',
            '<defs><meshgradient id="m"/></defs><rect fill="url(#m)"/>',
        ):
            with self.subTest(content=content), self.assertRaises(ValidationError):
                parse_drawing(drawing(content))

    def test_library_preflight(self):
        """La revisión de la biblioteca no escribe ni incluye planos válidos entre los fallos."""
        from ..utils.audit_library import audit_library

        self.plan.file = drawing("<flowPara>Width</flowPara>")
        original = self.plan.file
        count, issues = audit_library(self.env)
        self.assertGreaterEqual(count, 1)
        self.assertNotIn(self.plan.id, [row[0] for row in issues])
        self.assertEqual(original, self.plan.file)

    def test_svg2_frames_and_positioned_fallback(self):
        """El texto con shape-inside toma la posición del rectángulo o las coordenadas propias."""
        self.plan.file = base64.b64encode(b"""<svg xmlns="http://www.w3.org/2000/svg"
          width="160" height="80">
          <defs><rect id="box" x="30" y="12" width="100" height="45"/></defs>
          <text style="shape-inside:url(#box)">Panel</text>
          <text style="shape-inside:url(#box)"><tspan x="38" y="45">X</tspan></text>
        </svg>""")
        (result,) = self.line._get_evaluated_blueprint()
        svg = etree.fromstring(result["markup"].encode())
        self.assertEqual(svg[1].get("x"), "30")
        self.assertEqual(svg[1].get("dy"), "1em")
        self.assertIsNone(svg[2].get("dy"))
        self.assertEqual(svg[2][0].get("y"), "45")

    def test_text_source_and_flat_marker(self):
        """Un <tref> copia el texto de <metadata> y un marcador plano se dibuja igualmente."""
        self.plan.file = base64.b64encode(b"""<svg xmlns="http://www.w3.org/2000/svg"
          width="160" height="80" xmlns:xlink="http://www.w3.org/1999/xlink">
          <metadata id="label"><title>Cut</title></metadata>
          <defs><marker id="stop" orient="auto" style="overflow:visible">
            <path d="M 0,5 L 0,-5" stroke="black"/>
          </marker></defs>
          <text x="5" y="20"><tref xlink:href="#label"/></text>
          <path d="M 20,40 L 120,40" stroke="black" marker-end="url(#stop)"/>
        </svg>""")
        (result,) = self.line._get_evaluated_blueprint()
        self.assertIn("Cut", result["markup"])
        self.assertNotIn("<metadata", result["markup"])
        png = Image.open(BytesIO(base64.b64decode(result["png_base64"])))
        self.assertGreater(png.getpixel((120, 43))[-1], 0)
