# Código delicado

Piezas que parecen sobrantes, repetidas o simplificables y que sostienen una
funcionalidad. Consulta esta página antes de borrar, unificar o «limpiar».
Que una búsqueda no encuentre llamadas no demuestra que algo sobre: Odoo llama
a muchos métodos por su nombre, desde una vista, un decorador o el manifiesto.

[Inventario de piezas](INVENTARIO_DEL_CODIGO.md) ·
[Reglas que conservar](TRACEABILITY.md) · [Fallos conocidos](KNOWN_ISSUES.md)

## Reglas válidas para todos los módulos

| Pieza | Por qué importa |
| --- | --- |
| `import` en `__init__.py` | Sin él, Odoo no carga el archivo y no avisa. En `tests/__init__.py`, las pruebas dejan de ejecutarse y CI sigue en verde. |
| Lista `data` del manifiesto | Un XML que no figura no se carga. El orden cuenta: los grupos van antes que las vistas que los usan. |
| Nombre de un campo | Es una columna con datos reales. Renombrarlo sin migración los deja huérfanos. |
| XML ID (`id=` en los XML) | Otros módulos y las bases instaladas lo referencian. Cambiarlo crea un registro nuevo y retira el anterior al actualizar. |
| Llamada a `super()` | Quitarla anula Odoo y cualquier otro módulo que amplíe el mismo método. |
| Método que solo llama a `super()` | Puede existir por su `@api.depends`. Ver precios. |
| Carpeta `migrations/` | Se ejecuta en bases que aún no pasaron por esa versión, aunque la tuya ya lo hiciera. |

## Motor de fórmulas

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| Evaluador propio en lugar de `eval` | Las fórmulas son texto que escribe un usuario. | La protección frente a código arbitrario. No sustituir por `eval` ni `safe_eval`. |
| `_MAX_*` en [safe_expression](../metal_formula_engine/safe_expression.py) | Acotan memoria y tiempo. | Se admitirían expresiones desproporcionadas. Tienen pruebas de límite. |
| `_bounded_round` en lugar de `round` | Aplica a los decimales un límite como los anteriores. | Se perdería ese límite. Una función nueva en la lista permitida necesita revisar los suyos. |
| `and`, `or` y `if` evaluados por ramas | Permiten `10 / x if x else 0`. | Fórmulas válidas fallarían con división por cero. |
| `utils/__init__.py` de precios y planos | Los modelos importan el motor desde ahí. | El módulo no arranca. |

## Precios

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| [_compute_price_unit](../product_configurator_attribute_price/models/sale_order_line.py), que solo llama a `super()` | Añade dependencias de las medidas personalizadas. Odoo suma las de todas las extensiones. | El precio no se recalcula al cambiar una medida. |
| `ptav not in native_ptavs` | Odoo ya incluye esos extras en el precio base. | Se cobraría dos veces el extra fijo. |
| Escribir también `technical_price_unit` | Odoo compara ambos importes para saber si el precio se editó a mano. | Odoo trataría el precio calculado como manual y dejaría de actualizarlo. |
| [action_confirm](../product_configurator_attribute_price/models/sale_order.py) calcula y descarta el resultado | Solo valida las fórmulas y las medidas. | Asignarlo borraría el precio negociado. Quitarlo permitiría confirmar con medidas pendientes. |
| Orden: personalizados, sin variante y variante | `price_so_far` acumula lo anterior. | Cambian los importes de las fórmulas con porcentaje. |

## Planos

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| Dos extractores de nombre, en [product_blueprint](../product_blueprint_manager/models/product_blueprint.py) y [sale_order_line](../product_blueprint_manager/models/sale_order_line.py) | Uno registra la etiqueta al subir el SVG y otro la busca al imprimir. | Deben usar el mismo orden. Si difieren, las cotas no encuentran su valor. |
| Dos claves en `_evaluate_blueprint_formulas`: nodo y nombre | Cada etiqueta usa la fórmula de su nodo. La del nombre sirve a nodos sin fórmula propia. | Con solo el nombre, dos cotas iguales con fórmulas distintas mostrarían la misma medida. |
| Guion bajo en `_safe_evaluate_formula` | Es un método interno. | No quitarlo ni crear un atajo público. Hay una prueba que lo comprueba. |
| `raise` cuando falta una cota | Es preferible no imprimir a fabricar con una medida errónea. | Saldrían planos con huecos o textos sin sustituir. |
| `previous.unlink()` después de generar | Conserva el último plano válido si falla el nuevo. | Un error dejaría la línea sin plano. |
| Tres nombres de adjunto al buscar anteriores | Uno es anterior a los tipos de plano y los otros cubren el cambio de tipo. | Quedarían SVG obsoletos en la línea. |
| `available_name_ids` y `name_search` con `blueprint_id` | Filtran las etiquetas del desplegable. El `domain` del onchange no actúa en Odoo 19. | Se ofrecerían etiquetas de otro plano, que el modelo rechaza al guardar. |
| `with_context(bin_size=False)` | Sin él, Odoo puede devolver el tamaño del archivo y no su contenido. | El SVG se rechazaría como inválido. |
| Listas de elementos y propiedades en [svg](../product_blueprint_manager/utils/svg.py) | CairoSVG ignora o dibuja mal lo que no conoce, y un SVG puede traer recursos externos. | Planos incorrectos sin aviso o contenido no deseado. |
| [render_png](../product_blueprint_manager/utils/svg.py) con reintento | CairoSVG divide por cero con marcadores en líneas horizontales o verticales. | Fallarían planos con flechas de cota. |
| [get_paperformat](../product_blueprint_manager/models/ir_actions_report.py) | El plano lanzado desde la OF usa el papel del plano de venta. | El mismo plano saldría con márgenes distintos. |
| [security_views](../product_blueprint_manager/views/security_views.xml) y comprobaciones de grupo en Python | La vista oculta el botón. El método protege la llamada directa. | Hacen falta las dos. |
| [audit_library](../product_blueprint_manager/utils/audit_library.py) | Se ejecuta a mano en el shell de Odoo. | La revisión de todos los planos antes de una actualización. |

## Fabricación

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| `mrp_component_sale_line_id` junto a `sale_line_id` | Distingue la compra de un componente de una compra bajo pedido normal. | Se mezclarían compras de ventas distintas o se alterarían las ordinarias. |
| Separación en [stock_rule](../mrp_production_child_sale_info/models/stock_rule.py) y en [purchase_order_line](../mrp_production_child_sale_info/models/purchase_order_line.py) | La primera evita agrupar necesidades. La segunda evita reutilizar una línea de compra existente. | Cada una cubre un momento distinto. Con una sola se pierde el origen. |
| `Command.link` en [create](../mrp_production_child_sale_info/models/mrp_production.py) | Una referencia puede pertenecer a varias ventas. | `Command.set` borraría las demás. |
| Texto `RAW_CONTEXT = "subproduct_cut"` | Marca la lista de materiales de corte. Está escrito en datos, fuera del repositorio. | Cambiarlo aquí desactiva el corte especial sin error. |
| `"quantity_formula" in ..._fields` | El módulo que aporta ese campo es opcional. | Fallaría donde no está instalado. |
| `rule_id = False` si la regla es `mts_else_mto` | La regla híbrida descuenta existencias de otra altura. | Se reservaría una pieza con la medida equivocada. |
| [post_init_hook](../mrp_production_child_sale_info/__init__.py) y el nombre «Altura» | Marca el atributo existente al instalar o migrar. | El corte quedaría desactivado tras instalar. |

## Diarios y nóminas

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| [_onchange_company_or_type](../auto_journal_by_company/models/account_move.py) | Odoo no vuelve a elegir diario si solo cambia la compañía. | La factura conservaría el diario de otra empresa. |
| `except UserError` con aviso | Permite seguir en el formulario mientras se configura la compañía. | El formulario se bloquearía. |
| `with_company` en [hr_payslip](../payroll_account_employee_partner/models/hr_payslip.py) | Las cuentas dependen de la compañía de la nómina, no de la activa. | Asientos con cuentas de otra empresa. |
| Conversión de etiquetas en [_get_tax_details](../payroll_account_employee_partner/models/hr_payslip.py) | OCA puede devolver registros donde Odoo espera comandos. | Se perderían etiquetas fiscales del asiento. |
| Descarte de etiquetas de rectificativa en [_get_tax_details](../payroll_account_employee_partner/models/hr_payslip.py) | OCA busca las etiquetas de la base sin filtrar el tipo de documento. | Cada nómina llevaría a la vez `+mod111[02]` y `-mod111[02]`. |
| Retención con contacto del empleado en [_get_partner_id](../payroll_account_employee_partner/models/hr_payslip_line.py) | El modelo 111 cuenta como perceptores los contactos distintos de base y cuota. | La AEAT contaría como un perceptor más. |
| `compute_sheet()` antes de validar, con `without_compute_sheet=True` después | Se valida un cálculo reciente y OCA contabiliza ese mismo. Los abonos y el ajuste de OCA conservan sus líneas. | Se contabilizarían importes antiguos o distintos de los validados. |
| Índice único además de la búsqueda de duplicados | La búsqueda no cubre dos confirmaciones simultáneas. | Podrían contabilizarse dos nóminas iguales. |
| Comprobación del año en [policy](../payroll_account_employee_partner/models/policy.py) | Las reglas solo se revisaron para 2026. | No ampliar el año sin revisión laboral. |

## Conciliación N43

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| Condición nativa `.*` en [_n43_bridge_values](../account_reconcile_n43_beneficiary/models/account_reconcile_model.py) | Es neutra a propósito. El criterio real se comprueba en Python. | Sin [_get_rules_query](../account_reconcile_n43_beneficiary/models/account_reconcile_model.py), la regla aceptaría cualquier línea. |
| Límites `between` aparentemente invertidos | OCA 19 usa importes con signo. | Las reglas de pagos dejarían de aplicarse. |
| Campos `*_legacy`, `n43_source_*` y `n43_migration_config` | Conservan condiciones de Odoo 18. El último lo lee [hooks](../account_reconcile_n43_beneficiary/hooks.py) por SQL. | Se ampliaría el alcance de reglas migradas. |
| Dejar el tercero vacío si hay varios | Ante la duda decide una persona. | Pagos atribuidos al proveedor equivocado. |
| Resolución en el [asistente](../account_reconcile_n43_beneficiary/wizards/account_statement_import.py) y en `_retrieve_partner` | El importador omite la búsqueda al crear líneas. | Con una sola fallaría la importación o la revisión posterior. |

## Plantillas y descarga BOE

| Pieza | Por qué está así | Qué se pierde si se quita |
| --- | --- | --- |
| Prioridades 99, 999, 1001 y 1100 | Deciden el orden entre vistas que tocan la misma plantilla. | Un `xpath` puede no encontrar su nodo y bloquear la actualización. |
| `xpath` con `position="move"` en [report_parties_layout](../ui_template_enhancements/views/report_parties_layout.xml) | Traslada la dirección de la empresa de la cabecera al cuerpo. | La dirección desaparecería o se repetiría. |
| Reglas CSS con `#verifactu` | Ajustan un bloque que añade otro módulo. Aquí no se define. | El bloque se descolocaría donde esté instalado. |
| Enlace `Unfollow` en los correos | Se conserva al sustituir el pie original. | Los destinatarios no podrían dejar de seguir. |
| `<function>` en [report_paperformat](../ui_template_enhancements/views/report_paperformat.xml) | Es la única llamada al método que asigna el papel. | Los informes volverían a su formato anterior en instalaciones nuevas. |
| [web_binary_boe_download_fix](../web_binary_boe_download_fix/README.rst) desactivado | Documenta el parche y contiene las pruebas de la descarga nativa. | CI usa su carpeta `validation`. |

## Sin uso conocido dentro del repositorio

No se ha encontrado quién use estas piezas en producción. No es permiso para
borrarlas: pueden usarse desde una vista creada a mano, una acción automática u
otro módulo. Retirarlas es una decisión del mantenedor.

| Pieza | Situación |
| --- | --- |
| `sale.order.line.blueprint_attachment_id` | Columna que nadie escribe ni lee. |
| `sale.order.line.blueprint_custom_values` | Solo la lee `get_custom_attribute_values`, que solo se llama desde pruebas. |
| `product.template.generate_blueprint_report` | Busca el informe con un nombre incorrecto. Solo la llama una prueba de permisos. |
| `product.template.attribute_ids` | Campo calculado sin lectores. |
| `product.blueprint.formula.name._safe_evaluate_formula` | Atajo que solo usan las pruebas. |
| Acción `action_product_blueprint_condition` | Sin menú. Usa `tree`, que Odoo 19 no reconoce. |
| `paperformat_blueprint_reports` | Ninguna acción lo asigna. Puede estar elegido a mano en la base. |
| Extensión de `product.attribute.custom.value` en precios | Clase vacía reservada para validaciones. |

## Antes de retirar una pieza

1. Busca su nombre en Python, XML, CSV, manifiestos y pruebas de todos los módulos.
2. Comprueba si amplía un método de Odoo u OCA. En ese caso no habrá llamadas aquí.
3. En una copia de la base de datos, revisa vistas personalizadas, acciones
   automáticas y, si es un campo, si contiene datos.
4. Ejecuta las [pruebas afectadas](TESTING.md) antes y después.
5. Regenera el inventario y explica en el PR cada línea que desaparece.
6. Actualiza esta página y la ficha de [trazabilidad](TRACEABILITY.md).
