# Dependencias directas de la rama

Generado con `python3 tools/check_docs.py --write`. Cada enlace abre
el manifiesto con los datos, el orden de carga y los hooks.
Consultar también [integraciones opcionales](ARCHITECTURE.md).

| Módulo | Versión | Uso | Depends | Python externo |
| --- | --- | --- | --- | --- |
| [account_reconcile_n43_beneficiary](../account_reconcile_n43_beneficiary/__manifest__.py) | 19.0.1.1.2 | Instalable | account_reconcile_oca, l10n_es_account_statement_import_n43 | — |
| [auto_journal_by_company](../auto_journal_by_company/__manifest__.py) | 19.0.2.1.6 | Instalable | account | — |
| [metal_formula_engine](../metal_formula_engine/__manifest__.py) | 19.0.1.0.0 | Instalable | base | — |
| [mrp_production_child_sale_info](../mrp_production_child_sale_info/__manifest__.py) | 19.0.1.0.7 | Instalable | sale_mrp, sale_purchase_stock | — |
| [payroll_account_employee_partner](../payroll_account_employee_partner/__manifest__.py) | 19.0.1.0.2 | Instalable | payroll_account | — |
| [product_blueprint_manager](../product_blueprint_manager/__manifest__.py) | 19.0.12.3.7 | Instalable | metal_formula_engine, product, sale, sale_management, sale_mrp | cairosvg, tinycss2 |
| [product_configurator_attribute_price](../product_configurator_attribute_price/__manifest__.py) | 19.0.5.4.2 | Instalable | sale, product, metal_formula_engine | — |
| [ui_template_enhancements](../ui_template_enhancements/__manifest__.py) | 19.0.1.0.6 | Instalable | base, web, portal, digest, auth_signup, mail, hr_expense, sale, purchase, account, sale_order_secondary_unit | — |
| [web_binary_boe_download_fix](../web_binary_boe_download_fix/__manifest__.py) | 19.0.1.0.5 | Desactivado | web, l10n_es_aeat | — |
| [boe_native_check](../web_binary_boe_download_fix/validation/boe_native_check/__manifest__.py) | 19.0.1.0.0 | Solo pruebas | l10n_es_aeat_mod130 | — |
| [boe_regression](../web_binary_boe_download_fix/validation/boe_regression/__manifest__.py) | 19.0.1.0.4 | Solo pruebas | web, l10n_es_aeat | — |
