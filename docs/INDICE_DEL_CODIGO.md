# Índice del código: qué hace cada archivo

Repositorio `odoo_metal_manufacturing` (módulos de Odoo 19 CE para fabricación de mamparas y carpintería de aluminio).

Este mapa resume archivos técnicos. Para saber qué comportamientos conservar y qué pruebas los ejercitan, abre la [trazabilidad](TRACEABILITY.md). Las versiones y las dependencias se extraen de los [manifiestos](DEPENDENCIES.md).

El índice incluye Python, XML, CSV y JavaScript de módulos y herramientas.
Las guías se enlazan desde el [README](../README.md). Iconos, cachés y páginas
generadas de descripción quedan fuera del inventario de código.

## Raíz del repositorio

| Archivo | Descripción |
|---|---|
| `.gitignore` | Archivos ignorados por git: caché de Python, caché de ruff y un script local (cat_all.sh). |
| `.pre-commit-config.yaml` | Hooks de pre-commit del repositorio (se ejecutan con: pre-commit run --all-files). |
| `.pylintrc` | Configuración de pylint para el repositorio (estilo y reglas de Odoo con el plugin pylint_odoo). |
| `.pylintrc-mandatory` | Configuración de pylint que se ejecuta obligatoriamente en CI (workflow quality.yml). |
| `.ruff.toml` | Configuración de ruff (linter y formateador) para todo el repositorio. |
| `DELETION_REVIEW_19.md` | Revisión histórica de retiradas de código. |
| `LICENSE` | Texto de licencia (no modificado) |
| `MIGRATION_AUDIT_19.md` | Auditoría histórica de la migración. |
| `README.md` | Punto de entrada, instalación e índice de guías. |
| `AGENTS.md` | Procedimiento para los agentes que modifiquen la rama. |
| `CLAUDE.md` | Hace que Claude Code cargue AGENTS.md. |
| `CONTRIBUTING.md` | Preparación, pruebas y revisión de cambios. |
| `SECURITY.md` | Límites de confianza y comunicación privada de incidencias. |
| `CHANGELOG.md` | Cambios relevantes y compatibilidad. |
| `tools/check_docs.py` | Inventario de manifiestos y de piezas del código, enlaces y símbolos de trazabilidad. Con `--write` regenera los inventarios. |
| `tools/code_inventory.py` | Genera el inventario de piezas del código y explica las diferencias. |
| `tools/test_code_inventory.py` | Pruebas de que el inventario detecta piezas retiradas. |
| `tools/test_formula_engine.py` | Pruebas del motor sin Odoo. |
| `eslint.config.cjs` | Configuración de ESLint para el JavaScript del repositorio (modo script, ES2024, globales de Odoo). |

### Flujos de CI (`.github/workflows`)

| Archivo | Descripción |
|---|---|
| `.github/workflows/odoo19-n43-tests.yml` | Workflow de CI: pruebas de la conciliación N43 (account_reconcile_n43_beneficiary) en Odoo 19 con PostgreSQL 16. |
| `.github/workflows/odoo19-tests.yml` | Pruebas de módulos, regresión BOE, plantillas y arranque en Odoo 19. N43 tiene su propio flujo. |
| `.github/workflows/quality.yml` | Workflow de calidad: errores de sintaxis y Pyflakes con ruff, checks OCA de módulo, pylint-odoo obligatorio y diagnósticos de estilo (sin fallar el build). |

## Módulo `metal_formula_engine`

| Archivo | Descripción |
|---|---|
| `metal_formula_engine/__init__.py` | Motor de fórmulas compartido por los módulos de precios y planos. |
| `metal_formula_engine/__manifest__.py` | Manifiesto del módulo de Odoo (metal_formula_engine). |
| `metal_formula_engine/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `metal_formula_engine/safe_expression.py` | Evaluador seguro de fórmulas aritméticas. |

## Módulo `product_blueprint_manager`

| Archivo | Descripción |
|---|---|
| `product_blueprint_manager/__init__.py` | Paquete raíz de product_blueprint_manager. |
| `product_blueprint_manager/__manifest__.py` | Manifiesto de product_blueprint_manager: describe el módulo a Odoo. |
| `product_blueprint_manager/data/blueprint_report_data.xml` | Registra informes de venta, compra y OF y acciones de configuración. |
| `product_blueprint_manager/models/__init__.py` | Registro de modelos del módulo. Importar aquí cada archivo de models/ |
| `product_blueprint_manager/models/ir_actions_report.py` | Extensión de ``ir.actions.report`` para los informes de planos. |
| `product_blueprint_manager/models/mrp_production.py` | Extensión de ``mrp.production`` (orden de fabricación, OF) para planos. |
| `product_blueprint_manager/models/product_blueprint.py` | Módulo de gestión de planos de producto (SVG) con fórmulas dinámicas. |
| `product_blueprint_manager/models/product_blueprint_condition.py` | Modelo ``product.blueprint.condition``: condiciones para mostrar un plano. |
| `product_blueprint_manager/models/product_blueprint_formula.py` | Modelo ``product.blueprint.formula``: fórmula de cálculo de un plano. |
| `product_blueprint_manager/models/product_blueprint_formula_name.py` | Modelo ``product.blueprint.formula.name``: etiquetas de fórmula de un SVG. |
| `product_blueprint_manager/models/product_template.py` | Extensión de ``product.template`` (plantilla de producto) para planos. |
| `product_blueprint_manager/models/sale_order.py` | Extensión de sale.order para imprimir los planos de fabricación y de compra desde el pedido. |
| `product_blueprint_manager/models/sale_order_line.py` | Planos SVG evaluados para las líneas de pedido de venta. |
| `product_blueprint_manager/pyproject.toml` | Configuración de empaquetado PEP 517. |
| `product_blueprint_manager/reports/purchase_order_report.xml` | Planos de compra por línea del pedido de venta. |
| `product_blueprint_manager/reports/report_paperformat.xml` | Declara el formato A4 vertical, márgenes y resolución de los planos. Ninguna acción del módulo lo asigna. |
| `product_blueprint_manager/reports/sale_order_report.xml` | Planos de fabricación desde el pedido o una orden de fabricación. |
| `product_blueprint_manager/security/ir.model.access.csv` | Acceso de lectura para usuarios de planos y completo para gestores. |
| `product_blueprint_manager/security/product_blueprint_security.xml` | Define grupos, privilegios y reglas de compañía para planos y fórmulas. |
| `product_blueprint_manager/tests/__init__.py` | Registra las suites de planos, condiciones, permisos e informes. |
| `product_blueprint_manager/tests/test_blueprint_filtering.py` | Tests del filtrado de planos según atributos y tipo de blueprint. |
| `product_blueprint_manager/tests/test_blueprint_filters_and_types.py` | Pruebas de filtrado de planos por atributo y tipo (fabricación/compra). |
| `product_blueprint_manager/tests/test_blueprint_formula_evaluation.py` | Tests de evaluación segura de fórmulas de planos (expresiones válidas e inválidas). |
| `product_blueprint_manager/tests/test_blueprint_generation_output.py` | Tests de generación de planos: adjuntos, límites de SVG, fuentes incrustadas, transformaciones y cambio de tipo. |
| `product_blueprint_manager/tests/test_blueprint_report_integration.py` | Pruebas de integración de los informes y acciones de impresión de planos. |
| `product_blueprint_manager/tests/test_flow_text.py` | Tests del texto fluido de Inkscape (flowRoot) y de la validación de SVG de planos. |
| `product_blueprint_manager/tests/test_product_blueprint.py` | Pruebas básicas del modelo product.blueprint. |
| `product_blueprint_manager/tests/test_product_blueprint_models.py` | Pruebas de los modelos de planos: extracción de fórmulas al crear. |
| `product_blueprint_manager/tests/test_sale_order_report_addresses.py` | Tests de los bloques de dirección del informe de planos del pedido (Odoo 19). |
| `product_blueprint_manager/tests/test_security.py` | Pruebas de seguridad: grupos, permisos de modelo, menús y evaluación de fórmulas. |
| `product_blueprint_manager/utils/__init__.py` | Reexporta el evaluador compartido de metal_formula_engine. |
| `product_blueprint_manager/utils/audit_library.py` | Revisión de solo lectura de todos los planos de la biblioteca. |
| `product_blueprint_manager/utils/svg.py` | Perfil SVG estático para planos técnicos, renderizado a 300 ppp. |
| `product_blueprint_manager/views/menu.xml` | Menú de gestión de planos y fórmulas reservado al grupo gestor. |
| `product_blueprint_manager/views/mrp_production.xml` | Añade el botón de impresión a la cabecera de la OF. |
| `product_blueprint_manager/views/product_blueprint_condition_views.xml` | Lista, formulario y acción para condiciones de atributos. |
| `product_blueprint_manager/views/product_blueprint_formula_views.xml` | Vincula la lista de fórmulas a la acción del menú. |
| `product_blueprint_manager/views/product_blueprint_views.xml` | Vincula la lista de planos a la acción del menú. |
| `product_blueprint_manager/views/product_views.xml` | Añade planos, condiciones y fórmulas a la ficha de producto. |
| `product_blueprint_manager/views/sale_order_views.xml` | Añade botones de planos de fabricación y compra al pedido de venta. |
| `product_blueprint_manager/views/security_views.xml` | Restringe pestañas y botones de impresión según el grupo. |

## Módulo `product_configurator_attribute_price`

| Archivo | Descripción |
|---|---|
| `product_configurator_attribute_price/__init__.py` | Paquete raíz de product_configurator_attribute_price. Solo importa el subpaquete models (que registra los modelos en Odoo). |
| `product_configurator_attribute_price/__manifest__.py` | Manifiesto del módulo product_configurator_attribute_price. |
| `product_configurator_attribute_price/models/__init__.py` | Registro de modelos del módulo: importa cada archivo de models/ para que Odoo cargue sus clases. |
| `product_configurator_attribute_price/models/product_custom_attribute_value.py` | Herencia de valores personalizados sin campos ni cálculos adicionales. |
| `product_configurator_attribute_price/models/product_template_attribute_value.py` | Extensión de product.template.attribute.value: fórmula de precio por valor de atributo y su evaluación segura. |
| `product_configurator_attribute_price/models/sale_order.py` | Valida las fórmulas y las medidas al confirmar el pedido sin sobrescribir los precios manuales. |
| `product_configurator_attribute_price/models/sale_order_line.py` | Extensión de sale.order.line: precio unitario con fórmulas de atributo y nombre de línea con las medidas. |
| `product_configurator_attribute_price/pyproject.toml` | Configuración de empaquetado (PEP 517) con la herramienta whool. Odoo no la usa al instalar. |
| `product_configurator_attribute_price/tests/__init__.py` | Paquete de tests del módulo. Importa los cuatro archivos de test para que Odoo los descubra. |
| `product_configurator_attribute_price/tests/test_attribute_price_computation.py` | Tests del cálculo de precio de líneas de pedido con fórmulas y price_extra, con medidas personalizadas. |
| `product_configurator_attribute_price/tests/test_description_generation.py` | Tests de generación del nombre de la línea de pedido con las medidas personalizadas. |
| `product_configurator_attribute_price/tests/test_price_formula.py` | Tests de price_formula y de calculate_price_increment, sin crear pedidos. |
| `product_configurator_attribute_price/tests/test_security.py` | Tests de seguridad: comprueban que no existen ACL propias (el módulo no define security/) y que las fórmulas maliciosas se rechazan. |
| `product_configurator_attribute_price/utils/__init__.py` | Utilidades del módulo: reexporta el evaluador seguro de fórmulas de metal_formula_engine. |
| `product_configurator_attribute_price/views/product_template_attribute_value_view.xml` | Vista heredada del formulario de "Valores de atributo de plantilla de producto" |
| `product_configurator_attribute_price/views/sale_order_line_view.xml` | Vista heredada del formulario de pedido de venta (sale.order). |

## Módulo `mrp_production_child_sale_info`

| Archivo | Descripción |
|---|---|
| `mrp_production_child_sale_info/__init__.py` | Inicialización del módulo mrp_production_child_sale_info: propaga la venta a las OF hijas y a los componentes comprados. |
| `mrp_production_child_sale_info/__manifest__.py` | Manifiesto: nombre, versión 19.0.1.0.7, dependencias (sale_mrp, sale_purchase_stock), vista de datos y hook post-instalación. |
| `mrp_production_child_sale_info/migrations/19.0.1.0.7/post-migration.py` | Migración a 19.0.1.0.7: reaplica post_init_hook para marcar el atributo Altura. |
| `mrp_production_child_sale_info/models/__init__.py` | Índice de modelos extendidos del módulo. |
| `mrp_production_child_sale_info/models/mrp_production.py` | Extensión de mrp.production: asocia la orden de venta a las referencias de cada OF creada desde una línea de venta. |
| `mrp_production_child_sale_info/models/product_attribute.py` | Extensión de product.attribute con la marca de corte a medida (mrp_cut_height). |
| `mrp_production_child_sale_info/models/purchase_order_line.py` | Extensión de purchase.order.line: mantiene la línea de venta en las compras de componentes de OF con venta. |
| `mrp_production_child_sale_info/models/stock_move.py` | Extensión de stock.move: propaga la línea de venta de la OF padre a sus componentes y gestiona piezas de altura a medida. |
| `mrp_production_child_sale_info/models/stock_rule.py` | Extensión de stock.rule: agrupa y busca OF por línea de venta y detecta piezas de altura a medida. |
| `mrp_production_child_sale_info/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `mrp_production_child_sale_info/tests/__init__.py` | Importa test_sale_propagation. Odoo solo ejecuta las pruebas importadas aquí. |
| `mrp_production_child_sale_info/tests/test_sale_propagation.py` | Tests del módulo mrp_production_child_sale_info: propagación de la venta a OF hijas, referencias y compras. |
| `mrp_production_child_sale_info/views/product_attribute.xml` | Vista heredada de product.attribute (formulario). Añade el campo mrp_cut_height |

## Módulo `account_reconcile_n43_beneficiary`

| Archivo | Descripción |
|---|---|
| `account_reconcile_n43_beneficiary/.gitignore` | Excluye la caché de Python. |
| `account_reconcile_n43_beneficiary/i18n/es.po` | Traducción española del módulo bancario. |
| `account_reconcile_n43_beneficiary/__init__.py` | Paquete account_reconcile_n43_beneficiary: resuelve el beneficiario de transferencias salientes N43 con mapeos de OCA. |
| `account_reconcile_n43_beneficiary/__manifest__.py` | Declara dependencias OCA, vistas de diario y reglas y hook de instalación. |
| `account_reconcile_n43_beneficiary/hooks.py` | Ganchos de instalación y migración de la conciliación N43: convierten las reglas de 18.0 y conservan el comportamiento de 19.0. |
| `account_reconcile_n43_beneficiary/migrations/19.0.1.1.0/post-migration.py` | Migración a 19.0.1.1.0: reaplica los ganchos de reglas N43 (18.0 y 19.0). |
| `account_reconcile_n43_beneficiary/models/__init__.py` | Índice de modelos extendidos de la conciliación N43. |
| `account_reconcile_n43_beneficiary/models/account_bank_statement_line.py` | Extensión de account.bank.statement.line: resolución del beneficiario en transferencias salientes N43 y comprobaciones de titular. |
| `account_reconcile_n43_beneficiary/models/account_journal.py` | Extensión de account.journal: opciones de resolución del beneficiario N43 y validación de su expresión. |
| `account_reconcile_n43_beneficiary/models/account_reconcile_model.py` | Extensión de account.reconcile.model: condiciones legibles para la conciliación N43, comprobadas en Python y no como SQL. |
| `account_reconcile_n43_beneficiary/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `account_reconcile_n43_beneficiary/tests/__init__.py` | Paquete de tests de la conciliación N43. |
| `account_reconcile_n43_beneficiary/tests/test_beneficiary.py` | Tests de resolución del beneficiario N43 (Odoo 19). |
| `account_reconcile_n43_beneficiary/tests/test_readable_matching.py` | Tests de condiciones legibles, propuestas y migración de reglas N43 (Odoo 19). |
| `account_reconcile_n43_beneficiary/utils/__init__.py` | Índice de utilidades del módulo. |
| `account_reconcile_n43_beneficiary/utils/text_matching.py` | Coincidencia de texto legible (empieza por, contiene, termina en, exacto y regex) ejecutada en Python, sin SQL. |
| `account_reconcile_n43_beneficiary/views/account_journal_views.xml` | Vista heredada del diario bancario: añade el grupo 'N43 Beneficiary' en la pestaña avanzada. |
| `account_reconcile_n43_beneficiary/views/account_reconcile_model_views.xml` | Vista heredada de la regla de conciliación: añade el bloque 'Readable Matching' para las condiciones N43. |
| `account_reconcile_n43_beneficiary/wizards/__init__.py` | Índice de wizards del módulo. |
| `account_reconcile_n43_beneficiary/wizards/account_statement_import.py` | Asistente de importación de extractos N43: rellena el socio antes de crear las líneas (en OCA 19 esa búsqueda se omite al crear). |

## Módulo `payroll_account_employee_partner`

| Archivo | Descripción |
|---|---|
| `payroll_account_employee_partner/__init__.py` | Paquete payroll_account_employee_partner: corrige el socio de los asientos de nómina y las etiquetas fiscales. |
| `payroll_account_employee_partner/__manifest__.py` | Depende de payroll_account (OCA). Sin vistas ni datos: solo lógica. |
| `payroll_account_employee_partner/models/__init__.py` | Índice de modelos de nómina extendidos. |
| `payroll_account_employee_partner/models/hr_payslip.py` | Extensión de hr.payslip: validación de nóminas de alternancia y normalización de etiquetas fiscales. |
| `payroll_account_employee_partner/models/hr_payslip_line.py` | Extensión de hr.payslip.line: socio de los apuntes de nómina de empleados, sueldos y autoridades. |
| `payroll_account_employee_partner/models/policy.py` | Política de nóminas: configuración por defecto y validación de los parámetros de cada compañía. |
| `payroll_account_employee_partner/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `payroll_account_employee_partner/tests/__init__.py` | Paquete de tests del módulo de nóminas. |
| `payroll_account_employee_partner/tests/test_payroll_partner.py` | Tests del socio de nóminas y de la alternancia 2026 (Odoo 19). |

## Módulo `auto_journal_by_company`

| Archivo | Descripción |
|---|---|
| `auto_journal_by_company/__init__.py` | Paquete auto_journal_by_company: mantiene un diario de factura compatible al cambiar de compañía. |
| `auto_journal_by_company/__manifest__.py` | Depende solo de account (contabilidad). Sin vistas ni datos. |
| `auto_journal_by_company/models/__init__.py` | Índice de modelos del módulo. |
| `auto_journal_by_company/models/account_move.py` | Extensión de account.move: asigna un diario compatible con la compañía al cambiar compañía o tipo en el formulario. La creación se delega en Odoo. |
| `auto_journal_by_company/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `auto_journal_by_company/tests/__init__.py` | Paquete de tests de auto_journal_by_company. |
| `auto_journal_by_company/tests/test_auto_journal.py` | Tests de selección automática del diario por compañía (Odoo 19). |

## Módulo `ui_template_enhancements`

| Archivo | Descripción |
|---|---|
| `ui_template_enhancements/__init__.py` | Paquete ui_template_enhancements: ajustes visuales de plantillas y formatos de informes de Odoo 19. |
| `ui_template_enhancements/__manifest__.py` | Dependencias de las plantillas que se modifican (web, portal, digest, auth_signup, mail, hr_expense, sale, purchase, account) y sale_order_secondary_unit por su columna de unidad. |
| `ui_template_enhancements/migrations/19.0.1.0.3/post-migration.py` | Migración a 19.0.1.0.3: limpia los formatos de papel y la vista de un XML eliminado. |
| `ui_template_enhancements/models/__init__.py` | Índice de modelos del módulo. |
| `ui_template_enhancements/models/ir_actions_report.py` | Extensión de ir.actions.report: asigna el formato de papel compacto a los informes de venta, compra, factura y albarán. |
| `ui_template_enhancements/pyproject.toml` | Configuración de empaquetado del módulo (PEP 517/518). |
| `ui_template_enhancements/tests/__init__.py` | Paquete de tests de ui_template_enhancements. |
| `ui_template_enhancements/tests/test_templates.py` | Tests de las plantillas y formatos de informes de ui_template_enhancements. |
| `ui_template_enhancements/views/brand_promotion_message.xml` | Vista heredada de web.brand_promotion_message (pie de los correos y páginas de Odoo). |
| `ui_template_enhancements/views/digest_disable_mobile.xml` | Vista heredada de digest.digest_section_mobile: oculta la sección de promoción de Odoo Mobile |
| `ui_template_enhancements/views/digest_mail_main.xml` | Personaliza el correo de resumen. |
| `ui_template_enhancements/views/hr_expense_template_register_no_user.xml` | Template heredada de hr_expense.hr_expense_template_register_no_user |
| `ui_template_enhancements/views/invoice_report_custom.xml` | Vista heredada de account.report_invoice_document (factura de cliente). |
| `ui_template_enhancements/views/login_layout.xml` | Adapta la plantilla de acceso web. |
| `ui_template_enhancements/views/mail_notification_layout.xml` | Vista heredada de mail.mail_notification_layout: sustituye el pie con enlace a odoo.com |
| `ui_template_enhancements/views/mail_notification_light.xml` | Vista heredada de mail.mail_notification_light: sustituye la fila con enlace a odoo.com |
| `ui_template_enhancements/views/portal_record_sidebar.xml` | Template: rm_poweredby__portal_record_sidebar |
| `ui_template_enhancements/views/report_paperformat.xml` | Formato único para documentos externos con direcciones. |
| `ui_template_enhancements/views/report_parties_layout.xml` | Diseño global para web.external_layout_standard |
| `ui_template_enhancements/views/reset_password_email.xml` | PLANTILLA: rm_poweredby__auth_signup_reset_password_email |
| `ui_template_enhancements/views/sale_order_report_custom.xml` | Vista heredada de sale.report_saleorder_document (presupuesto/pedido de venta). |

## Módulo `web_binary_boe_download_fix`

| Archivo | Descripción |
|---|---|
| `web_binary_boe_download_fix/__init__.py` | Binary downloads use the native Odoo field; no business imports are needed. |
| `web_binary_boe_download_fix/__manifest__.py` | ADVERTENCIA: módulo INNECESARIO en Odoo/OCA 19.0 actualizados. No se instala (installable=False); ver VALIDATION.md. |
| `web_binary_boe_download_fix/pyproject.toml` | Configuración de empaquetado PEP 517 (herramienta whool). Odoo no la usa al instalar. |
| `web_binary_boe_download_fix/validation/boe_native_check/__init__.py` | Paquete del módulo de validación nativa de BOE (sin lógica propia; sus pruebas están en tests/). |
| `web_binary_boe_download_fix/validation/boe_native_check/__manifest__.py` | Depende del modelo 130 (IRPF trimestral) para generar un fichero real y descargarlo. |
| `web_binary_boe_download_fix/validation/boe_native_check/tests/__init__.py` | Paquete de pruebas: importa test_actual_boe (exportación real del modelo 130). |
| `web_binary_boe_download_fix/validation/boe_native_check/tests/browser_actual_boe.js` | Comprobación de la descarga BOE nativa desde el navegador. |
| `web_binary_boe_download_fix/validation/boe_native_check/tests/test_actual_boe.py` | Prueba end-to-end de la exportación BOE del modelo 130 con la descarga nativa de Odoo (sin el módulo de parche instalado). |
| `web_binary_boe_download_fix/validation/boe_regression/__init__.py` | Binary downloads use the native Odoo field; no business imports are needed. |
| `web_binary_boe_download_fix/validation/boe_regression/__manifest__.py` | Dependencias para la prueba de regresión: web (descarga) y l10n_es_aeat (exportación BOE). |
| `web_binary_boe_download_fix/validation/boe_regression/tests/__init__.py` | Paquete de pruebas: importa test_native_download (regresión de descarga nativa). |
| `web_binary_boe_download_fix/validation/boe_regression/tests/test_native_download.py` | Pruebas de regresión de la descarga nativa de ficheros BOE (HttpCase y navegador). |
