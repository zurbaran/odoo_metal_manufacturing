# Paquete de informes. Está vacío: no importa ningún archivo de este directorio.
#
# HALLAZGO (pendiente de verificar en Odoo real): report_sale_order_blueprint.py
# y report_purchase_order_blueprint.py definen los modelos abstractos
# "report.product_blueprint_manager.*", pero nada los importa. Si Odoo no
# los carga, la clase de informe no se registra. Los XML de reports/ sí se
# cargan porque aparecen en __manifest__.py.
