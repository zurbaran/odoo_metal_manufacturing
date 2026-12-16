# Manufactura metálica en Odoo 19 Community

| Módulo | Función |
| --- | --- |
| [account_reconcile_n43_beneficiary](account_reconcile_n43_beneficiary/) | Identificación del beneficiario y conciliación bancaria N43 |
| [auto_journal_by_company](auto_journal_by_company/) | Selección de diario al cambiar de compañía |
| [mrp_production_child_sale_info](mrp_production_child_sale_info/) | Trazabilidad de ventas en fabricación y compras |
| [payroll_account_employee_partner](payroll_account_employee_partner/) | Contactos contables y validaciones de nóminas |
| [product_blueprint_manager](product_blueprint_manager/) | Planos técnicos de fabricación y compra |
| [product_configurator_attribute_price](product_configurator_attribute_price/) | Precios con fórmulas de atributos |
| [ui_template_enhancements](ui_template_enhancements/) | Informes, correos y plantillas |
| [web_binary_boe_download_fix](web_binary_boe_download_fix/) | Parche histórico de BOE. Usar la descarga nativa |
| `metal_formula_engine` | Dependencia técnica compartida por precios y planos a partir del [PR #53](https://github.com/zurbaran/odoo_metal_manufacturing/pull/53) |

## Validación

GitHub Actions ejecuta las pruebas de Odoo y la suite específica de N43.
El [flujo de calidad](.github/workflows/quality.yml) exige Ruff (E9 y F),
pylint-odoo con el perfil obligatorio y los controles de módulos de OCA.
El resto de avisos de estilo de Ruff son informativos.

## 🌳 Estructura de ramas

Este proyecto sigue el flujo de trabajo recomendado por la **OCA**:

- `16.0`: versión estable para Odoo 16.
- `17.0`: versión estable para Odoo 17.
- `18.0`: versión para Odoo 18 y **rama principal de desarrollo** (Odoo 18).
- `19.0`: versión para Odoo 19.

---

## 🔄 Propagación de cambios entre versiones

Cuando un cambio realizado en `18.0` debe aplicarse también en `17.0` o `16.0`, se utilizan **herramientas OCA** para portarlo:

- [oca-port](https://github.com/OCA/oca-port): detecta y aplica commits que faltan entre ramas.
- Cherry-pick manual: para casos puntuales.

## 🚨 Seguridad

Comunicar incidencias de seguridad de forma privada al mantenedor. Evitar datos reales de clientes, nóminas o extractos bancarios en pruebas e incidencias públicas.

## Revisión de migración 19.0

Consulta [el informe por módulo](MIGRATION_AUDIT_19.md), incluidas las
duplicidades retiradas y la dependencia de nóminas fijada al PR OCA #269.
