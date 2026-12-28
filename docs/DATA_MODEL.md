# Datos y contratos de integración

Guía de los campos que cruzan componentes. Las interfaces son modelos ORM,
acciones y plantillas de Odoo. Los métodos privados que empiezan por `_` son
puntos de extensión internos y dependen de la versión. Los nombres de archivo
y método de cada flujo están en [trazabilidad](TRACEABILITY.md).

## Venta y medidas

| Dato | Origen y destino | Contrato |
| --- | --- | --- |
| `product.template.attribute.value.price_formula` | Valor de atributo de una plantilla (PTAV) → línea de venta | Texto. La misma opción puede configurarse por plantilla. |
| `product.attribute.custom.value.custom_value` | Valor introducido → PTAV de la línea | Texto. En precios se convierte mediante `float`. En planos se intenta `int` antes de preparar las variables. |
| `price_unit`, `technical_price_unit` | `sale.order.line._reset_price_unit` | Importes por unidad. Al recalcular se sincronizan. `price_modified` es una copia calculada sin almacenar. |
| `product.attribute.mrp_cut_height` | Atributo → variante del componente | Booleano independiente de la medida. Se combina con `is_custom` en el valor. |

`evaluate_math_expression(expression, variables)` recibe texto y un mapa de
nombres a valores numéricos. Devuelve un número o booleano. Las variables
tienen prioridad sobre las constantes sin prefijo. `and` y `or` devuelven
booleanos. El evaluador no convierte unidades. Una expresión inválida puede
producir `ValueError`, `SyntaxError`, `TypeError` o un error aritmético.
Precios lo traduce a `ValidationError`. En planos, `_safe_evaluate_formula`
devuelve texto y usa `Error` como señal de evaluación fallida.

## Fabricación y compra

- `mrp.production.sale_line_id` identifica una línea. `reference_ids.sale_ids`
  representa pedidos relacionados, potencialmente varios por referencia.
  Una referencia compartida no identifica por sí sola una medida.
- `stock.move.raw_material_production_id` conduce a la OF consumidora.
  `_prepare_procurement_values` extiende el diccionario con `sale_line_id`
  y `mrp_component_sale_line_id` como IDs si la OF tiene línea. El segundo es
  una clave de transporte, no un campo nuevo persistente.
- `purchase.order.line.sale_line_id` conserva el origen de la compra de
  componente. Para un destino sin la marca se excluyen candidatos ya asociados
  a venta. El movimiento de recepción mantiene la semántica nativa.
- `_make_mo_get_domain` restringe la reutilización de OF de corte. Acepta ID
  o registro en `sale_line_id` y contrasta los destinos cuando están disponibles.
  Si hay varias líneas de padres o contradicción lanza `UserError`.

## Planos

`product.template` puede tener varios `product.blueprint` con nombre único
por plantilla. `file` es un binario adjunto obligatorio. Cada plano tiene tipo
`manufacturing` o `purchase`, condiciones y fórmulas. Una condición relaciona
un atributo con un conjunto de valores. El filtro compara nombres dentro del
atributo. Una fórmula vincula la etiqueta `product.blueprint.formula.name`
con su expresión y opciones de estilo.

`sale.order.line._get_evaluated_blueprint(type_blueprint)` devuelve una lista
vacía si no hay planos aplicables. Cada resultado contiene `attachment_id`,
`markup`, `png_base64` y `blueprint_name`. El SVG generado se guarda en
`ir.attachment` para la línea. El PNG se entrega al informe. La limpieza se
limita a adjuntos binarios SVG generados para ese plano y línea, incluidos
nombres históricos. No borrar todos los adjuntos de una línea.

Las acciones de venta y compra devuelven una acción de informe sobre
`sale.order`. La acción de fabricación imprime sobre `sale.order.line`.
`audit_library(env)` devuelve el número de planos accesibles y una lista de
fallos con ID, nombre y motivo. Solo comprueba los dibujos, sin evaluar pedidos.

## Contabilidad, nóminas y presentación

| Modelo | Datos y límites |
| --- | --- |
| `account.move` | El onchange de `company_id` y `move_type` puede cambiar `journal_id` en memoria. Las altas directas se delegan al núcleo. |
| `account.journal` | Activa la extracción de transferencias y define titulares adicionales, marcadores, registro de concepto (por defecto `05`) y modo histórico. |
| `account.bank.statement.line` | `n43_imported` y `n43_complementary_concepts` guardan procedencia y conceptos JSON sin copiarse al duplicar. `partner_id` puede quedar vacío. |
| `account.reconcile.model` | `n43_match_type` y `n43_text` identifican al tercero. `n43_label_match_type` y `n43_label_text` condicionan la etiqueta completa. Las instantáneas de migración preservan restricciones. |
| `hr.payslip` | `alternance_checked` no se copia. El índice único parcial cubre compañía, empleado, contrato y fecha inicial para nóminas verificadas en estado `done` que no son abonos. |
| `ir.config_parameter` | Claves `payroll_account_employee_partner.<id_compañía>.accounts` y `.structure.<código>` bajo el mismo prefijo. Validación de claves y tipos en [policy.py](../payroll_account_employee_partner/models/policy.py). |
| `ir.actions.report` | `paperformat_id` se asigna al cargar el [formato compacto](../ui_template_enhancements/views/report_paperformat.xml). La acción de plano de OF consulta el de venta con `get_paperformat`. |
| `l10n.es.aeat.report.export_to_boe` | El asistente externo aporta `name` y `data`. Las pruebas comparan nombre y bytes tras descargar mediante `/web/content`. |
