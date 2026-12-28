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
| [metal_formula_engine](metal_formula_engine/) | Dependencia técnica compartida por precios y planos a partir del [PR #53](https://github.com/zurbaran/odoo_metal_manufacturing/pull/53) |

## Primeros pasos

Usa la rama `19.0` con Odoo 19 Community. Añade la raíz del repositorio al
`addons_path` junto a las dependencias del módulo elegido. Consulta el
[inventario de versiones y dependencias](docs/DEPENDENCIES.md) y los
[repositorios externos](docs/ARCHITECTURE.md). Actualiza la lista de
aplicaciones e instala solo los módulos necesarios. Para probar precios y
planos desde cero sigue el [ejemplo reproducible](docs/TESTING.md).

## Cómo orientarse

| Para… | Consultar |
| --- | --- |
| Seguir un pedido hasta taller o reproducir un flujo contable | [Recorridos](docs/WORKFLOWS.md) y [glosario](docs/GLOSSARY.md) |
| Saber qué conservar antes de editar | [Funcionalidades, reglas, invariantes, código y pruebas](docs/TRACEABILITY.md) |
| Borrar o simplificar algo | [Código delicado](docs/CODIGO_DELICADO.md) e [inventario de piezas](docs/INVENTARIO_DEL_CODIGO.md) |
| Buscar un archivo, campo o integración | [Índice técnico](docs/INDICE_DEL_CODIGO.md), [arquitectura](docs/ARCHITECTURE.md) y [datos e interfaces](docs/DATA_MODEL.md) |
| Preparar y revisar un PR | [Contribuciones](CONTRIBUTING.md), [agentes de IA](AGENTS.md) y decisiones sobre [trazabilidad](docs/adr/0001-trazabilidad.md) e [inventario](docs/adr/0002-inventario-del-codigo.md) |
| Verificar o actualizar | [Pruebas](docs/TESTING.md), [límites conocidos](docs/KNOWN_ISSUES.md), [migraciones](docs/MIGRATIONS.md) e [historial](CHANGELOG.md) |

## Validación

Desde la raíz, ejecuta `python3 tools/check_docs.py` y
`python3 -m unittest discover -s tools -v` sin servidor. GitHub Actions
ejecuta [calidad](.github/workflows/quality.yml), [Odoo 19](.github/workflows/odoo19-tests.yml)
y [conciliación N43](.github/workflows/odoo19-n43-tests.yml).

## Ramas

Cada serie tiene su rama (`16.0`, `17.0`, `18.0` y `19.0`). La rama
predeterminada en GitHub para esta revisión es `19.0`. Estas guías y pruebas
corresponden a esa versión.

## 🔄 Propagación de cambios entre versiones

Cuando un cambio realizado en `18.0` debe aplicarse también en `17.0` o `16.0`, se utilizan **herramientas OCA** para portarlo:

- [oca-port](https://github.com/OCA/oca-port): detecta y aplica commits que faltan entre ramas.
- Cherry-pick manual: para casos puntuales.

## 🚨 Seguridad

Comunicar incidencias de seguridad de forma privada al mantenedor. Consultar [SECURITY.md](SECURITY.md). Evitar datos reales de clientes, nóminas o extractos bancarios en pruebas e incidencias públicas.

## Revisión de migración 19.0

Consulta [el informe por módulo](MIGRATION_AUDIT_19.md), incluidas las
duplicidades retiradas y la dependencia de nóminas fijada al PR OCA #269.
