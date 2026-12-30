# Inventario del código

Generado con `python3 tools/check_docs.py --write`. No editar a mano.

Lista lo que existe en cada módulo: campos, métodos, restricciones, vistas,
permisos, datos y pruebas. Si un cambio borra una línea de aquí, ha retirado
esa pieza. Antes de aceptarlo, consulta el [código delicado](CODIGO_DELICADO.md).
El significado de cada archivo está en el [índice](INDICE_DEL_CODIGO.md).

## account_reconcile_n43_beneficiary

### __init__.py

```text
importa . models
importa . wizards
importa .hooks post_init_hook
```

### __manifest__.py

```text
carga views/account_journal_views.xml
carga views/account_reconcile_model_views.xml
post_init_hook = post_init_hook
```

### hooks.py

```text
método _signed_amount_values(config)
método migrate_18_mappings(env)
método preserve_19_mappings(env)
método post_init_hook(env)
```

### migrations/19.0.1.1.0/post-migration.py

```text
método migrate(cr, version)
```

### models/__init__.py

```text
importa . account_journal
importa . account_reconcile_model
importa . account_bank_statement_line
```

### models/account_bank_statement_line.py

```text
clase AccountBankStatementLine
  _inherit = 'account.bank.statement.line'
  n43_imported = fields.Boolean()
  n43_complementary_concepts = fields.Json()
  método _n43_account_holders(self)
  método _n43_normalize_name(value)
    @staticmethod
  método _n43_is_holder_name(self, name)
  método _n43_is_outgoing_transfer(self)
  método _n43_beneficiary_text(self)
  método _n43_partner_rules(self, journal)
  método _n43_partner_from_beneficiary_mappings(self, beneficiary, models=None)
  método _n43_resolved_partner(self, models=None)
  método _retrieve_partner(self) [llama a super]
  método _n43_readable_label_partners(self, models=None)
```

### models/account_journal.py

```text
clase AccountJournal
  _inherit = 'account.journal'
  n43_beneficiary_enabled = fields.Boolean()
  n43_ignored_partner_ids = fields.Many2many()
  n43_outgoing_patterns = fields.Text()
  n43_beneficiary_record = fields.Selection(required=True)
  n43_allow_legacy_lines = fields.Boolean()
  n43_legacy_beneficiary_regex = fields.Char()
  método _check_n43_legacy_beneficiary_regex(self)
    @api.constrains
      'n43_legacy_beneficiary_regex'
      'n43_allow_legacy_lines'
```

### models/account_reconcile_model.py

```text
clase AccountReconcileModel
  _inherit = 'account.reconcile.model'
  n43_label_match_type = fields.Selection()
  n43_label_text = fields.Char()
  n43_label_case_sensitive = fields.Boolean()
  n43_label_legacy = fields.Json()
  n43_match_type = fields.Selection()
  n43_text = fields.Char()
  n43_case_sensitive = fields.Boolean()
  n43_match_legacy = fields.Json()
  n43_source_conditions = fields.Json()
  n43_source_mapping_id = fields.Integer()
  n43_migration_config = fields.Json()
  método _n43_bridge_values(self, vals)
  método create(self, vals_list) [llama a super]
    @api.model_create_multi
  método write(self, vals) [llama a super]
  método _check_n43_text(self)
    @api.constrains
      'n43_label_match_type'
      'n43_label_text'
      'n43_match_type'
      'n43_text'
      'line_ids'
  método _check_n43_native_pg_regex(self)
    @api.constrains
      'match_label'
      'match_label_param'
  método _n43_native_label_matches(self, value)
  método _n43_mapping_matches(self, label, note='')
  método _n43_conditions_apply(self, st_line, partner)
  método _n43_source_conditions_apply(self, line, partner)
  método _n43_old_condition(kind, pattern, value)
    @staticmethod
  método _n43_proposal_matches(self, line)
  método _get_rules_query(self, bank_statement_lines, trigger='auto_reconcile') [llama a super]
  método action_n43_simplify(self)
```

### tests/__init__.py

```text
importa . test_beneficiary
importa . test_readable_matching
```

### tests/test_beneficiary.py

```text
clase TestN43Beneficiary19
  método setUpClass(cls) [llama a super]
    @classmethod
  método _mapping(cls, partner, regex)
    @classmethod
  método _line(self, beneficiary='TEMPLAGLASS SL', **extra)
  método test_partner_mapping(self)
  método test_other_partner(self)
  método test_preserve_valid_partner(self)
  método test_replace_holder(self)
  método test_conflicting_mapping_clears_holder(self)
  método test_numeric_reference_does_not_map(self)
  método test_core_direct_debit_is_unchanged(self)
  método test_disabled_journal(self)
  método test_missing_structured_record_does_not_use_legacy(self)
  método test_amount_filter(self)
  método test_skip_context(self)
  método test_legacy_opt_in(self)
  método test_invalid_legacy_regex(self)
  método test_import_populates_partner_before_create(self)
  método test_batch_candidates_include_unrestricted_rules(self)
```

### tests/test_readable_matching.py

```text
clase TestReadableMatching19
  método setUpClass(cls) [llama a super]
    @classmethod
  método _line(self, label='COREMUTUA receipt', **extra)
  método test_operations_casing_and_exact_boundaries(self)
  método test_core_resolution_and_anchor(self)
  método test_core_import_resolves_before_create_with_skip_context(self)
  método test_conflicts_return_no_partner(self)
  método test_signed_amount_and_journal_filters(self)
  método test_bank_account_disagreement_is_ambiguous(self)
  método test_other_company_mapping_is_not_used(self)
  método test_n43_preserves_original_concepts(self)
  método test_backend_sql_uses_literal_options(self)
  método _proposal_mapping(self, partner, text, **extra)
  método test_partner_only_mapping_models_are_not_proposed(self)
  método test_mapping_only_proposals_do_not_cross_suppliers(self)
  método test_mapping_proposals_also_check_existing_managed_conditions(self)
  método test_mapping_proposals_use_extracted_transfer_beneficiary(self)
  método test_mapping_proposals_use_full_core_label(self)
  método test_mapping_proposal_restrictions_are_preserved(self)
  método test_mapping_proposals_respect_company(self)
  método test_advanced_python_never_reaches_postgresql(self)
  método test_native_regex_is_checked_in_both_engines(self)
    @mute_logger
      'odoo.sql_db'
  método test_19_upgrade_preserves_previous_search_semantics(self)
  método test_19_upgrade_preserves_contains_casefold(self)
  método test_18_migration_recovers_scopes_and_restrictions(self)
  método test_simple_prefix_conversion_keeps_anchor(self)
```

### utils/__init__.py

```text
importa . text_matching
```

### utils/text_matching.py

```text
MATCH_TYPES
método matches(kind, pattern, value, case_sensitive=False, legacy=None)
método simple_prefix(pattern)
```

### views/account_journal_views.xml

```text
registro account_journal_form (ir.ui.view)
  name = account.journal.form.n43.beneficiary
  model = account.journal
  inherit_id = account.view_account_journal_form
    field arch
  xpath inside: //page[@name='advanced_settings']/group
    field n43_beneficiary_enabled
    field n43_ignored_partner_ids
    field n43_outgoing_patterns
    field n43_beneficiary_record
    field n43_allow_legacy_lines
    field n43_legacy_beneficiary_regex
```

### views/account_reconcile_model_views.xml

```text
registro account_reconcile_model_form_readable (ir.ui.view)
  name = account.reconcile.model.form.n43.readable
  model = account.reconcile.model
  inherit_id = account.view_account_reconcile_model_form
    field arch
  xpath inside: //sheet
    field n43_label_match_type
    field n43_label_text
    field n43_label_case_sensitive
    field n43_match_type
    field n43_text
    field n43_case_sensitive
    button action_n43_simplify
  xpath attributes: //field[@name='match_label']
    atributo invisible = n43_label_match_type or n43_match_type
  xpath attributes: //field[@name='match_label_param']
    atributo invisible = not match_label or n43_label_match_type or n43_match_type
```

### wizards/__init__.py

```text
importa . account_statement_import
```

### wizards/account_statement_import.py

```text
clase AccountStatementImport
  _inherit = 'account.statement.import'
  método _parse_single_file_n43(self, n43) [llama a super]
  método _complete_stmts_vals(self, stmts_vals, journal, account_number) [llama a super]
```

## auto_journal_by_company

### __init__.py

```text
importa . models
```

### models/__init__.py

```text
importa . account_move
```

### models/account_move.py

```text
_logger = logging.getLogger()
clase AccountMove
  _inherit = 'account.move'
  método _auto_assign_journal(self)
  método _onchange_company_or_type(self)
    @api.onchange
      'company_id'
      'move_type'
```

### tests/__init__.py

```text
importa . test_auto_journal
```

### tests/test_auto_journal.py

```text
clase TestAutoJournalByCompany
  método setUpClass(cls) [llama a super]
    @classmethod
  método _assert_journal_for(self, move, journal_type)
  método test_auto_journal_sale_invoice(self)
  método test_auto_journal_purchase_invoice(self)
  método test_onchange_auto_assign_journal(self)
  método test_create_respects_existing_journal(self)
  método test_explicit_company_with_another_active_company(self)
  método test_native_refund_journals(self)
  método test_native_company_change_on_draft_invoice(self)
  método test_no_journal_keeps_warning_only_helper_behavior(self)
  método test_native_journal_for_invoices_from_sale_and_purchase(self)
```

## metal_formula_engine

### safe_expression.py

```text
_MAX_EXPRESSION_LENGTH = 1000
_MAX_AST_NODES = 100
_MAX_POWER = 100
_MAX_INT_BITS = 4096
_MAX_ROUND_DIGITS = 100
método _bounded_round(value, digits=None)
_BINARY_OPERATORS
_UNARY_OPERATORS
_COMPARE_OPERATORS
_SAFE_FUNCTIONS
_SAFE_CONSTANTS
método _validate_numeric(value)
clase _MathExpressionEvaluator
  método __init__(self, variables)
  método evaluate(self, node)
método evaluate_math_expression(expression, variables)
```

## mrp_production_child_sale_info

### __init__.py

```text
importa . models
método post_init_hook(env)
```

### __manifest__.py

```text
carga views/product_attribute.xml
post_init_hook = post_init_hook
```

### migrations/19.0.1.0.7/post-migration.py

```text
método migrate(cr, version)
```

### models/__init__.py

```text
importa . stock_move
importa . mrp_production
importa . purchase_order_line
importa . stock_rule
importa . product_attribute
```

### models/mrp_production.py

```text
clase MrpProduction
  _inherit = 'mrp.production'
  método create(self, vals_list) [llama a super]
    @api.model_create_multi
```

### models/product_attribute.py

```text
clase ProductAttribute
  _inherit = 'product.attribute'
  mrp_cut_height = fields.Boolean()
```

### models/purchase_order_line.py

```text
clase PurchaseOrderLine
  _inherit = 'purchase.order.line'
  método _prepare_purchase_order_line_from_procurement(self, product_id, product_qty, product_uom, location_dest_id, name, origin, company_id, values, po) [llama a super]
    @api.model
  método _find_candidate(self, product_id, product_qty, product_uom, location_id, name, origin, company_id, values) [llama a super]
```

### models/stock_move.py

```text
clase StockMove
  _inherit = 'stock.move'
  método _prepare_procurement_values(self) [llama a super]
  método _adjust_procure_method(self, picking_type_code=False) [llama a super]
```

### models/stock_rule.py

```text
clase StockRule
  _inherit = 'stock.rule'
  método _get_procurements_to_merge_groupby(self, procurement) [llama a super]
    @api.model
  método _is_special_height_product(self, product)
    @api.model
  método _is_special_height_cut_bom(self, product, bom)
    @api.model
  método _make_mo_get_domain(self, procurement, bom) [llama a super]
```

### tests/__init__.py

```text
importa . test_sale_propagation
```

### tests/test_sale_propagation.py

```text
clase TestSalePropagation
  método test_child_procurement_and_reference(self)
  método test_production_without_sale(self)
  método test_real_sale_creates_child_mo_and_component_purchase(self)
  método test_explicit_references_preserve_existing_sales(self)
  método test_mts_else_mto_multicompany(self)
  método test_cut_height_is_explicit(self)
```

### views/product_attribute.xml

```text
registro product_attribute_cut_height (ir.ui.view)
  name = product.attribute.cut.height
  model = product.attribute
  inherit_id = product.product_attribute_view_form
    field arch
    field create_variant
    field mrp_cut_height
```

## payroll_account_employee_partner

### __init__.py

```text
importa . models
```

### models/__init__.py

```text
importa . hr_payslip
importa . hr_payslip_line
```

### models/hr_payslip.py

```text
clase HrPayslip
  _inherit = 'hr.payslip'
  alternance_checked = fields.Boolean()
  _unique_confirmed_alternance = models.UniqueIndex()
  método _get_tax_details(self, line) [llama a super]
  método action_payslip_done(self) [llama a super]
```

### models/hr_payslip_line.py

```text
clase HrPayslipLine
  _inherit = 'hr.payslip.line'
  método _get_partner_id(self, credit_account) [llama a super]
```

### models/policy.py

```text
_DEFAULT
_ACCOUNTS
método _settings(company, suffix, default)
método accounts(company)
método policy(company, code)
```

### tests/__init__.py

```text
importa . test_payroll_partner
```

### tests/test_payroll_partner.py

```text
clase TestPayrollPartner
  método setUpClass(cls) [llama a super]
    @classmethod
  método _account(cls, code, kind)
    @classmethod
  método _rule(cls, code, **values)
    @classmethod
  método _slip(self, structure=None, **values)
  método _line(self, slip, rule)
  método test_posting_preserves_employee_authority_and_fiscal_tags(self)
  método test_base_tags_exclude_refund_repartition(self)
  método test_social_security_without_tax_keeps_authority(self)
  método test_credit_note_reverses_amounts_and_keeps_partners(self)
  método test_465_current_also_uses_employee_not_register(self)
  método test_other_accounts_delegate_to_oca(self)
  método test_missing_employee_contact_is_rejected(self)
  método test_bank_contact_fallback_uses_odoo19_primary_account(self)
  método test_authority_accounts_require_valid_register(self)
  método _alternance(self)
  método test_alternance_computes_days_and_rules_then_posts(self)
  método _computed_slip_with_changed_rules(self)
  método _posted_net(self, slip)
  método test_alternance_recomputes_before_posting(self)
  método test_alternance_respects_native_recompute_opt_out(self)
  método test_alternance_rejects_duplicate_period(self)
  método test_alternance_rejects_partial_month_and_other_year(self)
  método test_alternance_rejects_missing_rules(self)
  método test_posting_uses_payslip_company_for_property_accounts(self)
  método test_company_policy_rejects_bad_configuration(self)
```

## product_blueprint_manager

### __init__.py

```text
importa . models
```

### __manifest__.py

```text
carga security/product_blueprint_security.xml
carga security/ir.model.access.csv
carga reports/report_paperformat.xml
carga data/blueprint_report_data.xml
carga views/product_blueprint_condition_views.xml
carga views/sale_order_views.xml
carga views/mrp_production.xml
carga views/product_views.xml
carga views/security_views.xml
carga views/product_blueprint_views.xml
carga views/product_blueprint_formula_views.xml
carga views/menu.xml
carga reports/sale_order_report.xml
carga reports/purchase_order_report.xml
```

### data/blueprint_report_data.xml

```text
registro action_report_sale_order_blueprint (ir.actions.report)
  group_ids = [(6, 0, [ref('product_blueprint_manager.group_product_blueprint_user')])]
  name = Plano Orden de Fabricación
  model = sale.order
  report_type = qweb-pdf
  report_name = product_blueprint_manager.report_sale_order_blueprint
  print_report_name = 'Plano_Fabricacion - %s' % (object.name)
  binding_model_id = sale.model_sale_order
  binding_type = report
  binding_view_types = list,form
registro action_report_purchase_order_blueprint (ir.actions.report)
  group_ids = [(6, 0, [ref('product_blueprint_manager.group_product_blueprint_user')])]
  name = Plano Orden de Compra
  model = sale.order
  report_type = qweb-pdf
  report_name = product_blueprint_manager.report_purchase_order_blueprint
  print_report_name = 'Plano_Compra - %s' % (object.name)
  binding_model_id = sale.model_sale_order
  binding_type = report
  binding_view_types = list,form
registro product_blueprint_action (ir.actions.act_window)
  group_ids = [(6, 0, [ref('product_blueprint_manager.group_product_blueprint_manager')])]
  name = Blueprints
  res_model = product.blueprint
  view_mode = list,form
registro product_blueprint_formula_action (ir.actions.act_window)
  group_ids = [(6, 0, [ref('product_blueprint_manager.group_product_blueprint_manager')])]
  name = Formulas
  res_model = product.blueprint.formula
  view_mode = list,form
registro action_report_mrp_blueprint_line (ir.actions.report)
  name = Plano de la línea de fabricación
  model = sale.order.line
  report_type = qweb-pdf
  report_name = product_blueprint_manager.report_mrp_blueprint_line
  paperformat_id = False
  group_ids = [(6, 0, [ref('group_product_blueprint_user')])]
```

### models/__init__.py

```text
importa . product_blueprint
importa . product_blueprint_condition
importa . product_blueprint_formula
importa . product_blueprint_formula_name
importa . product_template
importa . sale_order
importa . sale_order_line
importa . mrp_production
importa . ir_actions_report
```

### models/ir_actions_report.py

```text
clase IrActionsReport
  _inherit = 'ir.actions.report'
  método get_paperformat(self) [llama a super]
```

### models/mrp_production.py

```text
clase MrpProduction
  _inherit = 'mrp.production'
  método action_print_blueprint_mrp(self)
```

### models/product_blueprint.py

```text
_logger = logging.getLogger()
clase ProductBlueprint
  _name = 'product.blueprint'
  _description = 'Product Blueprint'
  name = fields.Char(required=True)
  file = fields.Binary(required=True)
  product_id = fields.Many2one(required=True)
  formula_ids = fields.One2many()
  type_blueprint = fields.Selection(required=True)
  blueprint_condition_ids = fields.One2many()
  método _sanitize_svg_root(self, root, blueprint_name=None)
  método _sanitize_svg_content(self, file_b64, blueprint_name=None)
  método _extract_svg_formulas(self)
  método _extract_formula_name_from_node(self, node)
  método _extract_style_from_node_or_children(self, node)
  _unique_product_name = models.Constraint()
  método create(self, vals_list) [llama a super]
    @api.model_create_multi
  método write(self, vals) [llama a super]
```

### models/product_blueprint_condition.py

```text
clase ProductBlueprintCondition
  _name = 'product.blueprint.condition'
  _description = 'Condición del Plano de Producto'
  blueprint_id = fields.Many2one(required=True, ondelete='cascade')
  attribute_id = fields.Many2one(required=True)
  value_ids = fields.Many2many()
  product_id = fields.Many2one(related='blueprint_id.product_id')
  método _onchange_blueprint_id(self)
    @api.onchange
      'blueprint_id'
  método _onchange_attribute_id(self)
    @api.onchange
      'attribute_id'
```

### models/product_blueprint_formula.py

```text
_logger = logging.getLogger()
clase ProductBlueprintFormula
  _name = 'product.blueprint.formula'
  _description = 'Fórmula del Plano de Producto'
  name = fields.Many2one(required=True)
  formula_expression = fields.Char(required=True)
  product_id = fields.Many2one(required=True)
  blueprint_id = fields.Many2one(required=True, ondelete='cascade')
  available_attributes = fields.Char(compute='_compute_available_attributes')
  fill_color = fields.Char()
  font_size = fields.Char()
  available_name_ids = fields.Many2many(compute='_compute_available_name_ids')
  método _compute_available_attributes(self)
    @api.depends
      'product_id'
  método _compute_available_name_ids(self)
    @api.depends
      'blueprint_id'
  método _onchange_name(self)
    @api.onchange
      'name'
  método _onchange_blueprint_id(self)
    @api.onchange
      'blueprint_id'
  método _get_available_formula_names_domain(self, blueprint)
  método create(self, vals_list) [llama a super]
    @api.model_create_multi
  método write(self, vals) [llama a super]
  método unlink(self) [llama a super]
  _unique_formula_per_blueprint = models.Constraint()
  método _check_blueprint_links(self)
    @api.constrains
      'blueprint_id'
      'product_id'
      'name'
```

### models/product_blueprint_formula_name.py

```text
_logger = logging.getLogger()
clase ProductBlueprintFormulaName
  _name = 'product.blueprint.formula.name'
  _description = 'Nombre de Etiqueta de Fórmula'
  _order = 'name asc'
  name = fields.Char(required=True)
  blueprint_id = fields.Many2one(required=True, ondelete='cascade')
  fill_color = fields.Char()
  font_size = fields.Char()
  svg_element_id = fields.Char()
  _unique_formula_per_node = models.Constraint()
  método create(self, vals_list) [llama a super]
    @api.model_create_multi
  método write(self, vals) [llama a super]
  método unlink(self) [llama a super]
  método name_search(self, name='', args=None, operator='ilike', limit=100) [llama a super]
    @api.model
  método _safe_evaluate_formula(self, expression, variables)
```

### models/product_template.py

```text
_logger = logging.getLogger()
_BLUEPRINT_USER_GROUP = 'product_blueprint_manager.group_product_blueprint_user'
clase ProductTemplate
  _inherit = 'product.template'
  blueprint_ids = fields.One2many(groups=_BLUEPRINT_USER_GROUP)
  formula_ids = fields.One2many(groups=_BLUEPRINT_USER_GROUP)
  attribute_ids = fields.Many2many(compute='_compute_attribute_ids')
  método _check_blueprint_user_access(self)
  método get_custom_attribute_values(self, sale_order_line=None)
  método generate_blueprint_report(self, sale_order_line=None)
  método _compute_attribute_ids(self)
    @api.depends
      'attribute_line_ids'
```

### models/sale_order.py

```text
_logger = logging.getLogger()
_BLUEPRINT_USER_GROUP = 'product_blueprint_manager.group_product_blueprint_user'
clase SaleOrder
  _inherit = 'sale.order'
  método action_print_blueprint(self)
  método action_print_purchase_blueprint(self)
  método _check_blueprint_user_access(self)
```

### models/sale_order_line.py

```text
_logger = logging.getLogger()
clase SaleOrderLine
  _inherit = 'sale.order.line'
  blueprint_custom_values = fields.Char(compute='_compute_blueprint_custom_values')
  blueprint_attachment_id = fields.Many2one()
  método _compute_blueprint_custom_values(self)
    @api.depends
      'product_id'
      'product_no_variant_attribute_value_ids'
      'product_template_attribute_value_ids'
  método _extract_formula_name_from_svg_element(self, elem)
  método _generate_evaluated_blueprint_svg(self, blueprint, evaluated_variables)
  método _safe_evaluate_formula(self, expression, variables)
  método _evaluate_blueprint_formulas(self, blueprint, variables)
  método _get_evaluated_variables(self, sale_order_line)
  método _get_evaluated_blueprint(self, type_blueprint='manufacturing')
  método _get_blueprint_attribute_values(self)
  método _get_blueprint_display_attributes(self)
```

### reports/purchase_order_report.xml

```text
plantilla report_purchase_order_blueprint_document (hereda: None)
    t-call web.basic_layout
plantilla report_purchase_order_blueprint (hereda: None)
    t-call web.html_container
    t-call product_blueprint_manager.report_purchase_order_blueprint_document
```

### reports/report_paperformat.xml

```text
registro paperformat_blueprint_reports (report.paperformat)
  name = Formato para Reportes de Planos
  default = True
  format = A4
  page_height = 0
  page_width = 0
  orientation = Portrait
  margin_top = 40
  margin_bottom = 20
  margin_left = 7
  margin_right = 7
  header_line = False
  header_spacing = 35
  dpi = 90
```

### reports/sale_order_report.xml

```text
plantilla report_sale_order_blueprint_page (hereda: None)
    t-call web.external_layout
plantilla report_sale_order_blueprint_document (hereda: None)
    t-call product_blueprint_manager.report_sale_order_blueprint_page
plantilla report_sale_order_blueprint (hereda: None)
    t-call web.html_container
    t-call product_blueprint_manager.report_sale_order_blueprint_document
plantilla report_mrp_blueprint_line (hereda: None)
    t-call web.html_container
    t-call product_blueprint_manager.report_sale_order_blueprint_page
```

### security/ir.model.access.csv

```text
id, name, model_id:id, group_id:id, perm_read, perm_write, perm_create, perm_unlink
access_product_blueprint, access.product.blueprint, model_product_blueprint, product_blueprint_manager.group_product_blueprint_manager, 1, 1, 1, 1
access_product_blueprint_formula, access.product.blueprint.formula, model_product_blueprint_formula, product_blueprint_manager.group_product_blueprint_manager, 1, 1, 1, 1
access_product_blueprint_formula_name, access_product_blueprint_formula_name, model_product_blueprint_formula_name, product_blueprint_manager.group_product_blueprint_manager, 1, 1, 1, 1
access_product_blueprint_condition, access.product.blueprint.condition, model_product_blueprint_condition, product_blueprint_manager.group_product_blueprint_manager, 1, 1, 1, 1
access_product_blueprint_user, access.product.blueprint.user, model_product_blueprint, product_blueprint_manager.group_product_blueprint_user, 1, 0, 0, 0
access_product_blueprint_formula_user, access.product.blueprint.formula.user, model_product_blueprint_formula, product_blueprint_manager.group_product_blueprint_user, 1, 0, 0, 0
access_product_blueprint_formula_name_user, access.product.blueprint.formula.name.user, model_product_blueprint_formula_name, product_blueprint_manager.group_product_blueprint_user, 1, 0, 0, 0
access_product_blueprint_condition_user, access.product.blueprint.condition.user, model_product_blueprint_condition, product_blueprint_manager.group_product_blueprint_user, 1, 0, 0, 0
```

### security/product_blueprint_security.xml

```text
registro module_category_product_blueprint (ir.module.category)
  name = Product Blueprints
  description = Controls access to product blueprints, formulas and blueprint generation.
  sequence = 35
registro privilege_product_blueprint (res.groups.privilege)
  name = Product Blueprints
  category_id = module_category_product_blueprint
  sequence = 35
registro group_product_blueprint_user (res.groups)
  name = User
  privilege_id = privilege_product_blueprint
  implied_ids = [(4, ref('base.group_user'))]
registro group_product_blueprint_manager (res.groups)
  name = Administrator
  privilege_id = privilege_product_blueprint
  implied_ids = [(4, ref('group_product_blueprint_user'))]
  user_ids = [(4, ref('base.user_root')), (4, ref('base.user_admin'))]
registro rule_blueprint_company (ir.rule)
  name = Blueprint by product company
  model_id = model_product_blueprint
  domain_force = [('product_id.company_id', 'in', company_ids + [False])]
registro rule_blueprint_formula_company (ir.rule)
  name = Blueprint formula by product company
  model_id = model_product_blueprint_formula
  domain_force = [('blueprint_id.product_id.company_id', 'in', company_ids + [False])]
registro rule_blueprint_formula_name_company (ir.rule)
  name = Blueprint formula name by product company
  model_id = model_product_blueprint_formula_name
  domain_force = [('blueprint_id.product_id.company_id', 'in', company_ids + [False])]
registro rule_blueprint_condition_company (ir.rule)
  name = Blueprint condition by product company
  model_id = model_product_blueprint_condition
  domain_force = [('blueprint_id.product_id.company_id', 'in', company_ids + [False])]
```

### tests/__init__.py

```text
importa . test_blueprint_filtering
importa . test_blueprint_filters_and_types
importa . test_blueprint_formula_evaluation
importa . test_blueprint_generation_output
importa . test_blueprint_report_integration
importa . test_flow_text
importa . test_product_blueprint_models
importa . test_product_blueprint
importa . test_sale_order_report_addresses
importa . test_security
```

### tests/test_blueprint_filtering.py

```text
clase TestBlueprintFiltering
  método setUp(self) [llama a super]
  método _variant_for(self, *values)
  método _create_blueprint(self, name, type_blueprint, conditions)
  método _evaluated_names(self, product, type_blueprint)
  método test_blueprint_is_included_when_attribute_matches(self)
  método test_blueprint_is_excluded_when_attribute_does_not_match(self)
  método test_blueprint_without_conditions_applies(self)
  método test_blueprint_with_multiple_conditions(self)
  método test_blueprint_with_multiple_attribute_conditions_must_all_match(self)
```

### tests/test_blueprint_filters_and_types.py

```text
clase TestBlueprintFilters
  método test_blueprint_filtered_by_attribute(self)
```

### tests/test_blueprint_formula_evaluation.py

```text
clase TestBlueprintFormulaEvaluation
  método test_safe_evaluate_valid_expression(self)
  método test_safe_evaluate_invalid_expression(self)
```

### tests/test_blueprint_generation_output.py

```text
clase TestBlueprintGeneration
  método test_attachment_generated(self)
  método test_batch_write_and_svg_limits(self)
  método test_embedded_svg_font_and_evaluated_dimension(self)
  método test_repeated_label_uses_the_formula_of_its_own_node(self)
  método test_embedded_font_is_still_validated(self)
  método test_a4_transform_keeps_fractional_pixels(self)
  método test_stylesheet_rejects_external_resources_and_layout_overrides(self)
  método test_grouped_class_colors(self)
  método test_switch_type_only_replaces_same_plan_and_line(self)
```

### tests/test_blueprint_report_integration.py

```text
clase TestBlueprintReport
  método test_action_print_blueprint(self)
  método test_mrp_blueprint_uses_odoo19_stock_reference(self)
  método test_child_mo_uses_only_unambiguous_sale_line(self)
  método test_mrp_tracks_sale_paperformat(self)
  método test_order_download_names_and_line_numbers(self)
```

### tests/test_flow_text.py

```text
método drawing(content)
clase TestInkscapeFlow
  método setUpClass(cls) [llama a super]
    @classmethod
  método test_empty_frame_never_paints_its_rectangle(self)
  método test_frame_with_text_and_dimension(self)
  método test_frame_children_are_checked(self)
  método test_error_identifies_failing_plan(self)
  método test_editor_data_links_and_embedded_bitmap(self)
  método test_unsafe_or_unprintable_objects(self)
  método test_library_preflight(self)
  método test_svg2_frames_and_positioned_fallback(self)
  método test_text_source_and_flat_marker(self)
```

### tests/test_product_blueprint.py

```text
clase TestProductBlueprint
  método setUpClass(cls) [llama a super]
    @classmethod
  método test_extract_svg_formulas_creates_names(self)
  método test_blueprint_applies_only_with_matching_attribute_value(self)
```

### tests/test_product_blueprint_models.py

```text
clase TestProductBlueprintModels
  método setUp(self) [llama a super]
  método _create_blueprint(self, name, svg)
  método test_formula_extraction_on_create(self)
  método test_formula_extraction_is_idempotent(self)
```

### tests/test_sale_order_report_addresses.py

```text
clase TestSaleOrderReportAddresses
  método setUpClass(cls) [llama a super]
    @classmethod
  método _render_address_text(self)
  método test_same_customer_invoice_and_shipping_address(self)
  método test_combined_invoice_and_shipping_address(self)
  método test_alternate_contact_with_separate_invoice_and_shipping(self)
  método test_shipping_block_only_when_invoice_is_primary_address(self)
  método test_invoice_block_only_when_shipping_is_primary_address(self)
```

### tests/test_security.py

```text
_BLUEPRINT_MODELS
clase TestBlueprintSecurity
  método setUpClass(cls) [llama a super]
    @classmethod
  método test_odoo19_privilege_structure(self)
  método test_employee_has_no_blueprint_model_access(self)
  método test_blueprint_user_is_read_only(self)
  método test_blueprint_manager_has_full_access(self)
  método test_employee_cannot_discover_blueprint_product_fields(self)
  método test_public_product_helpers_require_blueprint_group(self)
  método test_sale_report_rpc_actions_require_blueprint_group(self)
  método test_mrp_report_rpc_action_requires_blueprint_group(self)
  método test_security_metadata_restricts_menus_and_actions(self)
  método test_safe_formula_evaluation(self)
  método test_unsafe_formula_is_rejected(self)
  método test_formula_evaluator_is_not_remotely_callable(self)
  método test_private_product_plan_is_isolated(self)
```

### utils/__init__.py

```text
importa odoo.addons.metal_formula_engine.safe_expression evaluate_math_expression
__all__
```

### utils/audit_library.py

```text
método audit_library(env)
```

### utils/svg.py

```text
_MAX_BYTES
_SVG = 'http://www.w3.org/2000/svg'
_UNITS
_ELEMENTS = set()
_COMPLEX = set()
_KNOWN
_EDITOR_NODES
_LOCAL_URL = re.compile()
método _check_bitmap(value, remaining)
método _check_effects(root, references)
_PAINT = set()
_CSS_VALUES
método _is_static_color(decl)
método _validate_stylesheet(node, font_ids)
método _pixels(size, fallback)
método _resolve_metadata_text(root)
método render_png(root, data, width, height)
método parse_drawing(encoded)
método prepare_flow_text(root)
```

### views/menu.xml

```text
menú menu_product_blueprints_root → None
menú menu_product_blueprints → product_blueprint_manager.product_blueprint_action
menú menu_product_blueprint_formulas → product_blueprint_manager.product_blueprint_formula_action
```

### views/mrp_production.xml

```text
registro mrp_production_form_inherit_blueprint_button (ir.ui.view)
  name = mrp.production.form.inherit.blueprint.button
  model = mrp.production
  inherit_id = mrp.mrp_production_form_view
    field arch
  xpath inside: //header
    button action_print_blueprint_mrp
```

### views/product_blueprint_condition_views.xml

```text
registro view_product_blueprint_condition_form (ir.ui.view)
  name = product.blueprint.condition.form
  model = product.blueprint.condition
    field arch
    field blueprint_id
    field attribute_id
    field value_ids
registro view_product_blueprint_condition_tree (ir.ui.view)
  name = product.blueprint.condition.tree
  model = product.blueprint.condition
    field arch
    field blueprint_id
    field attribute_id
    field value_ids
registro action_product_blueprint_condition (ir.actions.act_window)
  name = Condiciones de Planos
  res_model = product.blueprint.condition
  view_mode = tree,form
  help =
```

### views/product_blueprint_formula_views.xml

```text
registro view_product_blueprint_formula_list (ir.ui.view)
  name = product.blueprint.formula.list
  model = product.blueprint.formula
    field arch
    field name
    field product_id
    field blueprint_id
    field formula_expression
    field fill_color
    field font_size
registro product_blueprint_formula_action_view_list (ir.actions.act_window.view)
  act_window_id = product_blueprint_manager.product_blueprint_formula_action
  view_mode = list
  view_id = product_blueprint_manager.view_product_blueprint_formula_list
  sequence = 1
```

### views/product_blueprint_views.xml

```text
registro view_product_blueprint_list (ir.ui.view)
  name = product.blueprint.list
  model = product.blueprint
    field arch
    field name
    field product_id
    field type_blueprint
registro product_blueprint_action_view_list (ir.actions.act_window.view)
  act_window_id = product_blueprint_manager.product_blueprint_action
  view_mode = list
  view_id = product_blueprint_manager.view_product_blueprint_list
  sequence = 1
```

### views/product_views.xml

```text
registro view_product_template_form_inherit_blueprint (ir.ui.view)
  name = product.template.form.inherit.blueprint
  model = product.template
  inherit_id = product.product_template_only_form_view
    field arch
  xpath inside: //sheet/notebook
    field blueprint_ids
    field name
    field product_id
    field name
    field file
    field product_id
    field type_blueprint
    field blueprint_condition_ids
    field attribute_id
    field value_ids
    field formula_ids
    field name
    field blueprint_id
    field formula_expression
    field product_id
    field blueprint_id
    field available_name_ids
    field name
    field formula_expression
    field available_attributes
    field fill_color
    field font_size
```

### views/sale_order_views.xml

```text
registro view_order_form_inherit_blueprint_buttons (ir.ui.view)
  name = sale.order.form.inherit.blueprint.buttons
  model = sale.order
  inherit_id = sale.view_order_form
    field arch
  xpath inside: //header
    button action_print_blueprint
    button action_print_purchase_blueprint
```

### views/security_views.xml

```text
registro view_product_template_blueprint_security (ir.ui.view)
  name = product.template.blueprint.security
  model = product.template
  inherit_id = product_blueprint_manager.view_product_template_form_inherit_blueprint
    field arch
  xpath attributes: //field[@name='blueprint_ids']/ancestor::page[1]
    atributo groups = product_blueprint_manager.group_product_blueprint_manager
registro view_sale_order_blueprint_security (ir.ui.view)
  name = sale.order.blueprint.security
  model = sale.order
  inherit_id = product_blueprint_manager.view_order_form_inherit_blueprint_buttons
    field arch
  xpath attributes: //button[@name='action_print_blueprint']
    atributo groups = product_blueprint_manager.group_product_blueprint_user
  xpath attributes: //button[@name='action_print_purchase_blueprint']
    atributo groups = product_blueprint_manager.group_product_blueprint_user
registro view_mrp_production_blueprint_security (ir.ui.view)
  name = mrp.production.blueprint.security
  model = mrp.production
  inherit_id = product_blueprint_manager.mrp_production_form_inherit_blueprint_button
    field arch
  xpath attributes: //button[@name='action_print_blueprint_mrp']
    atributo groups = product_blueprint_manager.group_product_blueprint_user
```

## product_configurator_attribute_price

### __init__.py

```text
importa . models
```

### __manifest__.py

```text
carga views/product_template_attribute_value_view.xml
carga views/sale_order_line_view.xml
```

### models/__init__.py

```text
importa . product_custom_attribute_value
importa . product_template_attribute_value
importa . sale_order
importa . sale_order_line
```

### models/product_custom_attribute_value.py

```text
clase ProductCustomAttributeValue
  _inherit = 'product.attribute.custom.value'
```

### models/product_template_attribute_value.py

```text
_logger = logging.getLogger()
clase ProductTemplateAttributeValue
  _inherit = 'product.template.attribute.value'
  price_formula = fields.Char()
  método _safe_eval(self, expression, variables)
  método calculate_price_increment(self, custom_value, price_so_far)
```

### models/sale_order.py

```text
clase SaleOrder
  _inherit = 'sale.order'
  método action_confirm(self) [llama a super]
```

### models/sale_order_line.py

```text
clase SaleOrderLine
  _inherit = 'sale.order.line'
  price_modified = fields.Monetary(compute='_compute_price_modified')
  método _compute_price_modified(self)
    @api.depends
      'price_unit'
  método _compute_price_unit(self) [llama a super]
    @api.depends
      'product_id'
      'product_uom_id'
      'product_uom_qty'
      'product_custom_attribute_value_ids.custom_product_template_attribute_value_id'
      'product_custom_attribute_value_ids.custom_value'
      'product_no_variant_attribute_value_ids'
      'product_template_attribute_value_ids'
  método _reset_price_unit(self) [llama a super]
  método _price_with_attributes(self, price_so_far, *, confirming=False)
  método _compute_name(self) [llama a super]
    @api.depends
      'product_id'
      'linked_line_id'
      'linked_line_ids'
      'product_custom_attribute_value_ids.custom_product_template_attribute_value_id'
      'product_custom_attribute_value_ids.custom_value'
      'product_no_variant_attribute_value_ids'
      'product_template_attribute_value_ids'
```

### tests/__init__.py

```text
importa . test_attribute_price_computation
importa . test_description_generation
importa . test_price_formula
importa . test_security
```

### tests/test_attribute_price_computation.py

```text
clase TestAttributePriceComputation
  método setUpClass(cls) [llama a super]
    @classmethod
  método _create_priced_line(self)
  método test_price_computation_with_formula_and_price_extra(self)
  método test_manual_price_is_preserved(self)
  método test_confirmation_keeps_negotiated_price(self)
  método test_confirmation_rechecks_invalid_formula(self)
  método test_confirmation_requires_custom_measurement(self)
```

### tests/test_description_generation.py

```text
clase TestDescriptionGeneration
  método setUpClass(cls) [llama a super]
    @classmethod
  método test_description_contains_custom_attribute(self)
```

### tests/test_price_formula.py

```text
clase TestPriceFormula
  método setUpClass(cls) [llama a super]
    @classmethod
  método test_calculate_price_increment_formula(self)
  método test_calculate_price_increment_no_formula(self)
  método test_calculate_price_increment_negative(self)
  método test_calculate_price_increment_error(self)
  método test_math_formula_and_price_so_far(self)
```

### tests/test_security.py

```text
clase TestConfiguratorSecurity
  método test_custom_acls_do_not_grant_permissions(self)
  método test_safe_formula_evaluation(self)
  método test_unsafe_formula_is_rejected(self)
```

### utils/__init__.py

```text
importa odoo.addons.metal_formula_engine.safe_expression evaluate_math_expression
__all__
```

### views/product_template_attribute_value_view.xml

```text
registro view_product_template_attribute_value_form_inherit (ir.ui.view)
  name = product.template.attribute.value.form.inherit
  model = product.template.attribute.value
  inherit_id = product.product_template_attribute_value_view_form
    field arch
  xpath after: //field[@name='price_extra']
    field price_formula
```

### views/sale_order_line_view.xml

```text
registro view_sale_order_line_form_inherit (ir.ui.view)
  name = sale.order.form.inherit.product.configurator
  model = sale.order
  inherit_id = sale.view_order_form
    field arch
  xpath after: //field[@name='order_line']//field[@name='price_unit']
    field price_modified
```

## ui_template_enhancements

### __init__.py

```text
importa . models
```

### __manifest__.py

```text
carga views/brand_promotion_message.xml
carga views/digest_disable_mobile.xml
carga views/digest_mail_main.xml
carga views/hr_expense_template_register_no_user.xml
carga views/invoice_report_custom.xml
carga views/login_layout.xml
carga views/mail_notification_layout.xml
carga views/mail_notification_light.xml
carga views/portal_record_sidebar.xml
carga views/reset_password_email.xml
carga views/sale_order_report_custom.xml
carga views/report_parties_layout.xml
carga views/report_paperformat.xml
```

### migrations/19.0.1.0.3/post-migration.py

```text
PAPERFORMAT_XMLIDS
VIEW_XMLIDS
método migrate(cr, version)
```

### models/__init__.py

```text
importa . ir_actions_report
```

### models/ir_actions_report.py

```text
clase IrActionsReport
  _inherit = 'ir.actions.report'
  método _ute_apply_compact_external_paperformat(self)
    @api.model
```

### tests/__init__.py

```text
importa . test_templates
```

### tests/test_templates.py

```text
clase TestTemplates
  método test_external_reports(self)
  método test_password_reset_keeps_action(self)
  método test_report_paperformat(self)
```

### views/brand_promotion_message.xml

```text
plantilla rm_poweredby__web_brand_promotion_message (hereda: web.brand_promotion_message)
  xpath replace: //t[@t-set='final_message']/following-sibling::t[@t-out]
```

### views/digest_disable_mobile.xml

```text
plantilla ui_disable_digest_section_mobile (hereda: digest.digest_section_mobile)
  xpath attributes: //td[@colspan='3']
    atributo t-if = False
```

### views/digest_mail_main.xml

```text
plantilla rm_poweredby__digest_mail_main (hereda: digest.digest_mail_main)
  xpath replace: //div[contains(@class,'by_odoo')]/a[contains(@href,'odoo.com')]
  xpath replace: //*[@id='powered']
```

### views/hr_expense_template_register_no_user.xml

```text
plantilla rm_poweredby__hr_expense_template_register_no_user (hereda: hr_expense.hr_expense_template_register_no_user)
  xpath replace: //p[a[contains(@href,'odoo.com')]]
```

### views/invoice_report_custom.xml

```text
plantilla invoice_report_custom (hereda: account.report_invoice_document)
  xpath attributes: //div[@name='shipping_address_block']//div[@t-field='o.partner_shipping_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True}
  xpath attributes: //div[@name='address_not_same_as_shipping']//address[@t-field='o.partner_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True}
  xpath attributes: //div[@name='address_same_as_shipping']//address[@t-field='o.partner_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True}
  xpath attributes: //div[@name='no_shipping']//address[@t-field='o.partner_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True}
  xpath replace: //th[@name='th_taxes']
  xpath replace: //td[@name='td_taxes']
  xpath replace: //td[@name='td_taxes_grouped']
```

### views/login_layout.xml

```text
plantilla rm_poweredby__web_login_layout (hereda: web.login_layout)
  xpath replace: //div[contains(@class,'text-center') and contains(@class,'border-top')]
```

### views/mail_notification_layout.xml

```text
plantilla rm_poweredby__mail_notification_layout (hereda: mail.mail_notification_layout)
  xpath replace: //div[a[contains(@href, 'odoo.com')]]
```

### views/mail_notification_light.xml

```text
plantilla rm_poweredby__mail_notification_light (hereda: mail.mail_notification_light)
  xpath replace: //tr[.//a[contains(@href, 'odoo.com')]]
```

### views/portal_record_sidebar.xml

```text
plantilla rm_poweredby__portal_record_sidebar (hereda: portal.portal_record_sidebar)
  xpath replace: //div[contains(@class,'text-muted')][.//a[contains(@href,'odoo.com')]]
```

### views/report_paperformat.xml

```text
registro paperformat_ute_external_compact (report.paperformat)
  name = A4 - UTE Externo Compacto
  default = False
  format = A4
  page_height = 0
  page_width = 0
  orientation = Portrait
  margin_top = 34
  margin_bottom = 32
  margin_left = 0
  margin_right = 0
  header_line = False
  header_spacing = 29
  dpi = 90
  css_margins = True
llamada ir.actions.report._ute_apply_compact_external_paperformat
```

### views/report_parties_layout.xml

```text
plantilla ui_external_layout_standard_parties (hereda: web.external_layout_standard)
  xpath attributes: //div[contains(@t-attf-class, 'header')]/div[contains(concat(' ', normalize-space(@class), ' '), ' row ')][div[@name='company_address']]
    atributo class = row align-items-start mb-4 ute-report-parties
  xpath attributes: //div[contains(@t-attf-class, 'header')]//div[@name='company_address']
    atributo class = col-5 pe-2 ute-report-company
    atributo style = min-width:0; overflow-wrap:break-word; word-wrap:break-word;
  xpath after: //div[contains(@t-attf-class, 'header')]//div[@name='company_address']
    t-call web.address_layout
  xpath replace: //div[contains(@t-attf-class, 'article')]/t[@t-call='web.address_layout']
  xpath move: //div[contains(@t-attf-class, 'header')]/div[contains(concat(' ', normalize-space(@class), ' '), ' row ')][div[@name='company_address']]
plantilla ui_address_layout_for_parties (hereda: web.address_layout)
  xpath attributes: //div[contains(@t-attf-class, 'address row')]/div[@name='address']
    atributo t-if = not ( custom_layout_address == 'ute_report_parties' and information_block and o and o._name == 'sale.order' and ( o.partner_id == o.partner_invoice_id or o.par…
```

### views/reset_password_email.xml

```text
plantilla rm_poweredby__auth_signup_reset_password_email (hereda: auth_signup.reset_password_email)
  xpath replace: //tr[.//a[contains(@href,'odoo.com')]]
```

### views/sale_order_report_custom.xml

```text
plantilla ui_template_enhancements_sale_report_mod (hereda: sale.report_saleorder_document)
  xpath attributes: //t[@t-set='address']/div[@t-field='doc.partner_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True}
  xpath attributes: //t[@t-set='information_block']/t[@t-if='doc.partner_shipping_id == doc.partner_invoice_id']/div[@t-field='doc.partner_invoice_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True, 'phone_icons': True}
  xpath after: //t[@t-set='information_block']/t[@t-if='doc.partner_shipping_id == doc.partner_invoice_id']/div[@t-field='doc.partner_invoice_id']
  xpath attributes: //t[@t-set='information_block']/div[@class='row']//div[@t-field='doc.partner_invoice_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True, 'phone_icons': True}
  xpath after: //t[@t-set='information_block']/div[@class='row']//div[@t-field='doc.partner_invoice_id']
  xpath attributes: //t[@t-set='information_block']/div[@class='row']//div[@t-field='doc.partner_shipping_id']
    atributo t-options = {'widget': 'contact', 'fields': ['address', 'name', 'phone', 'mobile', 'email'], 'no_marker': True, 'phone_icons': True}
  xpath replace: //th[@name='th_taxes']
  xpath replace: //td[@name='td_product_taxes']
  xpath replace: //td[@name='td_section_group_taxes']
  xpath replace: //th[@name='th_secondary_uom_id']
  xpath replace: //td[@name='td_secondary_uom_id']
```

## web_binary_boe_download_fix

### validation/boe_native_check/tests/__init__.py

```text
importa . test_actual_boe
```

### validation/boe_native_check/tests/test_actual_boe.py

```text
clase TestActualBoeExport
  método test_actual_mod130_export_and_download_without_patch(self)
```

### validation/boe_regression/tests/__init__.py

```text
importa . test_native_download
```

### validation/boe_regression/tests/test_native_download.py

```text
clase TestNativeBoeDownload
  método test_native_content_route_downloads_boe_bytes(self)
  método test_native_binary_component_download_in_browser(self)
```
