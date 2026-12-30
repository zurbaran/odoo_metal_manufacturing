# Trazabilidad funcional de Odoo 19

Cada ficha une una capacidad (FUNC), la regla observada (BR) y una propiedad
que se quiere preservar (INV). Los identificadores son estables. Las reglas
reflejan esta implementación y deben contrastarse antes de cambiar requisitos.
Los enlaces abren el archivo donde buscar el símbolo indicado.

Una prueba enlazada aporta evidencia para parte del escenario. La tabla no
indica que se haya ejecutado ni mide cobertura. Consultar [cómo probar](TESTING.md)
y [qué queda sin verificar](KNOWN_ISSUES.md).

## Motor

[metal_formula_engine](../metal_formula_engine/)

### FUNC-MOT-01 · Expresión y variables

- **BR-MOT-01** Los dos consumidores usan el mismo intérprete numérico y permiten condicionales.
- **INV-MOT-01** La rama descartada no se evalúa, incluso si dividiría por cero.
- Código en [evaluate_math_expression](../metal_formula_engine/safe_expression.py).
- Pruebas en [test_short_circuit](../tools/test_formula_engine.py).

### FUNC-MOT-02 · Límites

- **BR-MOT-02** Se admiten hasta 1000 caracteres, 100 nodos, exponentes y decimales de redondeo de magnitud 100 y enteros de 4096 bits.
- **INV-MOT-02** Rechazar el exceso, los valores no finitos y las operaciones fuera de la lista permitida.
- Código en [_validate_numeric](../metal_formula_engine/safe_expression.py), [evaluate_math_expression](../metal_formula_engine/safe_expression.py).
- Pruebas en [test_expression_boundaries](../tools/test_formula_engine.py), [test_round_digits_limit](../tools/test_formula_engine.py), [test_reject_invalid_values](../tools/test_formula_engine.py), [test_unsupported_syntax_and_arithmetic](../tools/test_formula_engine.py).

## Precios

[product_configurator_attribute_price](../product_configurator_attribute_price/)

### FUNC-PRE-01 · Incremento

- **BR-PRE-01** La fórmula recibe la medida y el acumulado. Sin fórmula el método devuelve el extra fijo.
- **INV-PRE-01** Un resultado negativo de fórmula aporta cero. Una expresión inválida produce ValidationError.
- Código en [calculate_price_increment](../product_configurator_attribute_price/models/product_template_attribute_value.py).
- Pruebas en [test_calculate_price_increment_negative](../product_configurator_attribute_price/tests/test_price_formula.py), [test_calculate_price_increment_error](../product_configurator_attribute_price/tests/test_price_formula.py), [test_math_formula_and_price_so_far](../product_configurator_attribute_price/tests/test_price_formula.py).

### FUNC-PRE-02 · Precio de línea

- **BR-PRE-02** A la base nativa se añaden los personalizados, luego los restantes sin variante y por último los de variante.
- **INV-PRE-02** Contar cada extra nativo una vez. Al recalcular, precio y precio técnico coinciden.
- Código en [_reset_price_unit](../product_configurator_attribute_price/models/sale_order_line.py), [_price_with_attributes](../product_configurator_attribute_price/models/sale_order_line.py).
- Pruebas en [test_price_computation_with_formula_and_price_extra](../product_configurator_attribute_price/tests/test_attribute_price_computation.py), [test_manual_price_is_preserved](../product_configurator_attribute_price/tests/test_attribute_price_computation.py).

### FUNC-PRE-03 · Confirmación

- **BR-PRE-03** Se validan las líneas con fórmulas, salvo anticipos, líneas de presentación y líneas sin producto.
- **INV-PRE-03** Conservar el precio pactado. Un valor pendiente o un cálculo inválido impide confirmar.
- Código en [action_confirm](../product_configurator_attribute_price/models/sale_order.py), [_price_with_attributes](../product_configurator_attribute_price/models/sale_order_line.py).
- Pruebas en [test_confirmation_keeps_negotiated_price](../product_configurator_attribute_price/tests/test_attribute_price_computation.py), [test_confirmation_rechecks_invalid_formula](../product_configurator_attribute_price/tests/test_attribute_price_computation.py), [test_confirmation_requires_custom_measurement](../product_configurator_attribute_price/tests/test_attribute_price_computation.py).

### FUNC-PRE-04 · Descripción

- **BR-PRE-04** La descripción nativa se amplía con atributos y valores personalizados.
- **INV-PRE-04** Conservar el valor introducido, sin añadir otra vez un texto idéntico ya presente.
- Código en [_compute_name](../product_configurator_attribute_price/models/sale_order_line.py).
- Pruebas en [test_description_contains_custom_attribute](../product_configurator_attribute_price/tests/test_description_generation.py).

## Fabricación

[mrp_production_child_sale_info](../mrp_production_child_sale_info/)

### FUNC-MRP-01 · Referencias

- **BR-MRP-01** Al crear la OF se añade el pedido de su línea a las referencias de la OF.
- **INV-MRP-01** Mantener las otras ventas enlazadas. Una OF sin venta no recibe una inventada.
- Código en [create](../mrp_production_child_sale_info/models/mrp_production.py), [_prepare_procurement_values](../mrp_production_child_sale_info/models/stock_move.py).
- Pruebas en [test_explicit_references_preserve_existing_sales](../mrp_production_child_sale_info/tests/test_sale_propagation.py), [test_production_without_sale](../mrp_production_child_sale_info/tests/test_sale_propagation.py).

### FUNC-MRP-02 · Compras

- **BR-MRP-02** La marca del componente separa los aprovisionamientos y filtra las líneas de compra reutilizables.
- **INV-MRP-02** Componentes de líneas de venta distintas conservan su origen. Recibir material no entrega el producto vendido.
- Código en [_get_procurements_to_merge_groupby](../mrp_production_child_sale_info/models/stock_rule.py), [_find_candidate](../mrp_production_child_sale_info/models/purchase_order_line.py), [_prepare_purchase_order_line_from_procurement](../mrp_production_child_sale_info/models/purchase_order_line.py).
- Pruebas en [test_real_sale_creates_child_mo_and_component_purchase](../mrp_production_child_sale_info/tests/test_sale_propagation.py).

### FUNC-MRP-03 · Corte especial

- **BR-MRP-03** Exige atributo marcado, valor personalizado y LdM normal con marcador de corte.
- **INV-MRP-03** El atributo solo no activa MTO. En corte, exigir línea inequívoca y suministro compatible.
- Código en [_is_special_height_cut_bom](../mrp_production_child_sale_info/models/stock_rule.py), [_adjust_procure_method](../mrp_production_child_sale_info/models/stock_move.py), [_make_mo_get_domain](../mrp_production_child_sale_info/models/stock_rule.py).
- Pruebas en [test_cut_height_is_explicit](../mrp_production_child_sale_info/tests/test_sale_propagation.py).

### FUNC-MRP-04 · Stock ordinario

- **BR-MRP-04** Fuera del corte se conserva el método de suministro de Odoo.
- **INV-MRP-04** En el escenario híbrido solo se fabrica la cantidad pendiente y las referencias no se cruzan entre compañías.
- Código en [_adjust_procure_method](../mrp_production_child_sale_info/models/stock_move.py).
- Pruebas en [test_mts_else_mto_multicompany](../mrp_production_child_sale_info/tests/test_sale_propagation.py).

## Planos

[product_blueprint_manager](../product_blueprint_manager/)

### FUNC-PLA-01 · Importación

- **BR-PLA-01** El SVG se valida y se extraen etiquetas por plano para asociar fórmulas.
- **INV-PLA-01** Releer el mismo dibujo no duplica etiquetas. Rechazar contenido no admitido.
- Código en [_extract_svg_formulas](../product_blueprint_manager/models/product_blueprint.py), [parse_drawing](../product_blueprint_manager/utils/svg.py).
- Pruebas en [test_formula_extraction_is_idempotent](../product_blueprint_manager/tests/test_product_blueprint_models.py), [test_batch_write_and_svg_limits](../product_blueprint_manager/tests/test_blueprint_generation_output.py).

### FUNC-PLA-02 · Selección

- **BR-PLA-02** Filtrar por tipo y exigir todas las condiciones. Basta un valor aceptado por condición no vacía.
- **INV-PLA-02** Si falla una sola condición se excluye el plano. Sin condiciones se admite el tipo pedido.
- Código en [_get_evaluated_blueprint](../product_blueprint_manager/models/sale_order_line.py).
- Pruebas en [test_blueprint_with_multiple_attribute_conditions_must_all_match](../product_blueprint_manager/tests/test_blueprint_filtering.py), [test_blueprint_without_conditions_applies](../product_blueprint_manager/tests/test_blueprint_filtering.py).

### FUNC-PLA-03 · Cotas

- **BR-PLA-03** La medida personalizada entera precede al alias estándar. La cota visible se redondea a entero. Cada nodo usa su propia fórmula. Sin ella, usa la de su nombre si no hay varias distintas.
- **INV-PLA-03** Una cota requerida ausente o inválida bloquea la generación e identifica el plano.
- Código en [_get_blueprint_attribute_values](../product_blueprint_manager/models/sale_order_line.py), [_evaluate_blueprint_formulas](../product_blueprint_manager/models/sale_order_line.py), [_generate_evaluated_blueprint_svg](../product_blueprint_manager/models/sale_order_line.py).
- Pruebas en [test_repeated_label_uses_the_formula_of_its_own_node](../product_blueprint_manager/tests/test_blueprint_generation_output.py), [test_error_identifies_failing_plan](../product_blueprint_manager/tests/test_flow_text.py), [test_embedded_svg_font_and_evaluated_dimension](../product_blueprint_manager/tests/test_blueprint_generation_output.py).

### FUNC-PLA-04 · Adjuntos

- **BR-PLA-04** Generar el SVG y el PNG antes de retirar versiones anteriores del mismo plano y línea.
- **INV-PLA-04** Un fallo de cota conserva el SVG previo. Cambiar de tipo no debe borrar otros planos.
- Código en [_get_evaluated_blueprint](../product_blueprint_manager/models/sale_order_line.py).
- Pruebas en [test_attachment_generated](../product_blueprint_manager/tests/test_blueprint_generation_output.py), [test_switch_type_only_replaces_same_plan_and_line](../product_blueprint_manager/tests/test_blueprint_generation_output.py).

### FUNC-PLA-05 · Impresión de OF

- **BR-PLA-05** Combinar líneas directas, destino y padres. Solo en su ausencia consultar las referencias.
- **INV-PLA-05** Una sola línea de la misma compañía. La ambigüedad bloquea la impresión.
- Código en [action_print_blueprint_mrp](../product_blueprint_manager/models/mrp_production.py).
- Pruebas en [test_child_mo_uses_only_unambiguous_sale_line](../product_blueprint_manager/tests/test_blueprint_report_integration.py), [test_mrp_blueprint_uses_odoo19_stock_reference](../product_blueprint_manager/tests/test_blueprint_report_integration.py).

### FUNC-PLA-06 · Permisos

- **BR-PLA-06** Se distingue lectura de gestión. Se comprueba el grupo al entrar por acciones públicas. El evaluador de fórmulas es interno.
- **INV-PLA-06** Sin el grupo no se imprimen planos. Los productos privados mantienen el aislamiento por compañía.
- Código en [_check_blueprint_user_access](../product_blueprint_manager/models/sale_order.py), [action_print_blueprint_mrp](../product_blueprint_manager/models/mrp_production.py).
- Pruebas en [test_formula_evaluator_is_not_remotely_callable](../product_blueprint_manager/tests/test_security.py), [test_sale_report_rpc_actions_require_blueprint_group](../product_blueprint_manager/tests/test_security.py), [test_private_product_plan_is_isolated](../product_blueprint_manager/tests/test_security.py), [test_blueprint_user_is_read_only](../product_blueprint_manager/tests/test_security.py).

### FUNC-PLA-07 · Informes

- **BR-PLA-07** Ambos informes de pedido se lanzan desde venta. El de OF sigue el papel del plano de venta.
- **INV-PLA-07** Conservar el nombre de descarga, la numeración y el formato efectivo aunque cambie la configuración.
- Código en [action_print_purchase_blueprint](../product_blueprint_manager/models/sale_order.py), [get_paperformat](../product_blueprint_manager/models/ir_actions_report.py).
- Pruebas en [test_order_download_names_and_line_numbers](../product_blueprint_manager/tests/test_blueprint_report_integration.py), [test_mrp_tracks_sale_paperformat](../product_blueprint_manager/tests/test_blueprint_report_integration.py).

### FUNC-PLA-08 · Texto y recursos

- **BR-PLA-08** Preparar el texto fluido antes de rasterizar y validar también los hijos de los marcos.
- **INV-PLA-08** Una caja de texto vacía no pinta el rectángulo. No cargar referencias externas.
- Código en [prepare_flow_text](../product_blueprint_manager/utils/svg.py), [parse_drawing](../product_blueprint_manager/utils/svg.py).
- Pruebas en [test_empty_frame_never_paints_its_rectangle](../product_blueprint_manager/tests/test_flow_text.py), [test_frame_children_are_checked](../product_blueprint_manager/tests/test_flow_text.py), [test_library_preflight](../product_blueprint_manager/tests/test_flow_text.py).

## Diarios

[auto_journal_by_company](../auto_journal_by_company/)

### FUNC-DIA-01 · Cambio en formulario

- **BR-DIA-01** En facturas y recibos, comprobar tipo y dominio de compañía antes de buscar el diario por defecto.
- **INV-DIA-01** Mantener un diario válido. Si la búsqueda lanza UserError, el asistente de selección avisa sin bloquear.
- Código en [_onchange_company_or_type](../auto_journal_by_company/models/account_move.py), [_auto_assign_journal](../auto_journal_by_company/models/account_move.py).
- Pruebas en [test_native_company_change_on_draft_invoice](../auto_journal_by_company/tests/test_auto_journal.py), [test_no_journal_keeps_warning_only_helper_behavior](../auto_journal_by_company/tests/test_auto_journal.py), [test_onchange_auto_assign_journal](../auto_journal_by_company/tests/test_auto_journal.py).

## Nóminas

[payroll_account_employee_partner](../payroll_account_employee_partner/)

### FUNC-NOM-01 · Contacto contable

- **BR-NOM-01** En el haber las autoridades usan código exacto y registro. Para empleado y sueldo se aplican prefijos y condiciones de cuenta o impuestos. Las retenciones con impuesto exigen registro pero llevan al empleado, para que el modelo 111 cuente bien los perceptores.
- **INV-NOM-01** Se exige contacto en los casos gestionados. Otras cuentas delegan en OCA.
- Código en [_get_partner_id](../payroll_account_employee_partner/models/hr_payslip_line.py), [accounts](../payroll_account_employee_partner/models/policy.py).
- Pruebas en [test_social_security_without_tax_keeps_authority](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_missing_employee_contact_is_rejected](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_authority_accounts_require_valid_register](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_other_accounts_delegate_to_oca](../payroll_account_employee_partner/tests/test_payroll_partner.py).

### FUNC-NOM-02 · Confirmación

- **BR-NOM-02** Las estructuras con política requieren mes completo, contrato válido, jornadas y reglas completas, bruto y neto positivos. Las reglas se recalculan antes de validar, salvo en abonos o si OCA lo impide por ajuste.
- **INV-NOM-02** Impedir solapamiento de nóminas ordinarias confirmadas del mismo contrato, empleado y compañía. Distinguir abonos.
- Código en [action_payslip_done](../payroll_account_employee_partner/models/hr_payslip.py), [policy](../payroll_account_employee_partner/models/policy.py).
- Pruebas en [test_alternance_recomputes_before_posting](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_alternance_respects_native_recompute_opt_out](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_alternance_rejects_duplicate_period](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_alternance_rejects_partial_month_and_other_year](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_alternance_rejects_missing_rules](../payroll_account_employee_partner/tests/test_payroll_partner.py).

### FUNC-NOM-03 · Etiquetas

- **BR-NOM-03** Trabajar en la compañía de la nómina y convertir colecciones de etiquetas a comandos relacionales. Descartar de la base las etiquetas exclusivas de rectificativa.
- **INV-NOM-03** Conservar impuestos, etiquetas y contactos al contabilizar. El abono invierte importes.
- Código en [_get_tax_details](../payroll_account_employee_partner/models/hr_payslip.py).
- Pruebas en [test_base_tags_exclude_refund_repartition](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_posting_preserves_employee_authority_and_fiscal_tags](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_credit_note_reverses_amounts_and_keeps_partners](../payroll_account_employee_partner/tests/test_payroll_partner.py), [test_posting_uses_payslip_company_for_property_accounts](../payroll_account_employee_partner/tests/test_payroll_partner.py).

## N43

[account_reconcile_n43_beneficiary](../account_reconcile_n43_beneficiary/)

### FUNC-N43-01 · Importación

- **BR-N43-01** Conservar conceptos originales y resolver antes de crear cuando el importador omite la búsqueda posterior.
- **INV-N43-01** No reconstruir con regex histórica un registro estructurado ausente.
- Código en [_parse_single_file_n43](../account_reconcile_n43_beneficiary/wizards/account_statement_import.py), [_complete_stmts_vals](../account_reconcile_n43_beneficiary/wizards/account_statement_import.py), [_n43_beneficiary_text](../account_reconcile_n43_beneficiary/models/account_bank_statement_line.py).
- Pruebas en [test_n43_preserves_original_concepts](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py), [test_missing_structured_record_does_not_use_legacy](../account_reconcile_n43_beneficiary/tests/test_beneficiary.py), [test_import_populates_partner_before_create](../account_reconcile_n43_beneficiary/tests/test_beneficiary.py).

### FUNC-N43-02 · Beneficiario

- **BR-N43-02** Para una salida elegible del titular, descartar titulares, referencias solo numéricas y candidatos ajenos a la compañía.
- **INV-N43-02** Conservar el tercero ya identificado. Con dos beneficiarios distintos, dejar vacío en vez de escoger el primero.
- Código en [_n43_resolved_partner](../account_reconcile_n43_beneficiary/models/account_bank_statement_line.py), [_n43_partner_from_beneficiary_mappings](../account_reconcile_n43_beneficiary/models/account_bank_statement_line.py).
- Pruebas en [test_preserve_valid_partner](../account_reconcile_n43_beneficiary/tests/test_beneficiary.py), [test_conflicting_mapping_clears_holder](../account_reconcile_n43_beneficiary/tests/test_beneficiary.py), [test_other_company_mapping_is_not_used](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py).

### FUNC-N43-03 · Propuestas

- **BR-N43-03** Las salidas usan el beneficiario y CORE la etiqueta completa. Respetar diario, tercero e importe con signo.
- **INV-N43-03** Aplicar la condición en Python a los pares regla y línea. No enviar la regex avanzada de Python a PostgreSQL.
- Código en [_get_rules_query](../account_reconcile_n43_beneficiary/models/account_reconcile_model.py), [_n43_proposal_matches](../account_reconcile_n43_beneficiary/models/account_reconcile_model.py), [matches](../account_reconcile_n43_beneficiary/utils/text_matching.py).
- Pruebas en [test_mapping_proposals_use_extracted_transfer_beneficiary](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py), [test_mapping_proposals_use_full_core_label](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py), [test_advanced_python_never_reaches_postgresql](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py).

### FUNC-N43-04 · Migración

- **BR-N43-04** Recuperar restricciones de 18.0 y conservar los modos de comparación anteriores de 19.0 al actualizar.
- **INV-N43-04** No ampliar el alcance ni cambiar el anclaje o la sensibilidad de los patrones heredados.
- Código en [migrate_18_mappings](../account_reconcile_n43_beneficiary/hooks.py), [preserve_19_mappings](../account_reconcile_n43_beneficiary/hooks.py), [action_n43_simplify](../account_reconcile_n43_beneficiary/models/account_reconcile_model.py).
- Pruebas en [test_18_migration_recovers_scopes_and_restrictions](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py), [test_19_upgrade_preserves_previous_search_semantics](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py), [test_simple_prefix_conversion_keeps_anchor](../account_reconcile_n43_beneficiary/tests/test_readable_matching.py).

## Plantillas

[ui_template_enhancements](../ui_template_enhancements/)

### FUNC-UI-01 · Vistas heredadas

- **BR-UI-01** Aplicar XPath sobre presupuesto, factura y restablecimiento de contraseña.
- **INV-UI-01** Ocultar la columna de impuestos de línea sin quitar el contacto. Conservar el enlace de acción del correo.
- Código en [sale_order_report_custom](../ui_template_enhancements/views/sale_order_report_custom.xml), [invoice_report_custom](../ui_template_enhancements/views/invoice_report_custom.xml), [reset_password_email](../ui_template_enhancements/views/reset_password_email.xml).
- Pruebas en [test_external_reports](../ui_template_enhancements/tests/test_templates.py), [test_password_reset_keeps_action](../ui_template_enhancements/tests/test_templates.py).

### FUNC-UI-02 · Papel

- **BR-UI-02** Al cargar los datos, asignar el formato compacto a informes existentes de la lista.
- **INV-UI-02** Factura y presupuesto reciben el formato. Las acciones opcionales ausentes se omiten.
- Código en [_ute_apply_compact_external_paperformat](../ui_template_enhancements/models/ir_actions_report.py), [report_paperformat](../ui_template_enhancements/views/report_paperformat.xml).
- Pruebas en [test_report_paperformat](../ui_template_enhancements/tests/test_templates.py).

## BOE

[web_binary_boe_download_fix](../web_binary_boe_download_fix/)

### FUNC-BOE-01 · Descarga nativa

- **BR-BOE-01** El parche está desactivado. Los complementos de validación ejercitan el campo binario de Odoo.
- **INV-BOE-01** Preservar nombre y bytes sin instalar el parche. El modelo 130 requiere una prueba independiente.
- Código en [__manifest__](../web_binary_boe_download_fix/__manifest__.py), [browser_actual_boe](../web_binary_boe_download_fix/validation/boe_native_check/tests/browser_actual_boe.js).
- Pruebas en [test_native_content_route_downloads_boe_bytes](../web_binary_boe_download_fix/validation/boe_regression/tests/test_native_download.py), [test_native_binary_component_download_in_browser](../web_binary_boe_download_fix/validation/boe_regression/tests/test_native_download.py), [test_actual_mod130_export_and_download_without_patch](../web_binary_boe_download_fix/validation/boe_native_check/tests/test_actual_boe.py).
