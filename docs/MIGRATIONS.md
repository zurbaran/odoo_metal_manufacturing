# Actualizaciones y conservación de datos

Distinguir instalación limpia, actualización de un módulo ya instalado en 19.0
y migración desde otra serie. Para el contexto histórico consultar la
[auditoría](../MIGRATION_AUDIT_19.md) y la [revisión de retiradas](../DELETION_REVIEW_19.md).

## Ensayo aislado

1. Registrar revisiones de Odoo, OCA y módulos locales, versiones instaladas
   y rutas de addons. Preparar una base sintética en la versión de origen con
   casos válidos y excepciones. Conservar instantánea de PostgreSQL, filestore
   correspondiente, configuración y código de origen. Ensayar su restauración.
2. Registrar antes y después los identificadores externos relevantes, recuentos
   por compañía y estado, relaciones y valores de referencia de las pruebas.
   Comparar también adjuntos y accesos con usuarios de permisos distintos.
3. En una actualización 19.0, ejecutar la actualización de los módulos afectados
   sobre una copia de ese entorno. En un salto de versión, seguir primero la
   migración del núcleo y de sus dependencias. Revisar los hooks que corren
   antes y después. No sustituir el ensayo de migración por una instalación.
4. Si falta un vínculo, cambia un importe o deja de abrirse un plano, conservar
   el diagnóstico sin datos sensibles. Restaurar juntos base, filestore y código
   de origen en el entorno aislado. Repetir y comparar antes de desplegar.

## Puntos específicos de esta rama

| Área | Código o referencia | Comprobación antes y después |
| --- | --- | --- |
| N43 | [Guía 18 → 19](../account_reconcile_n43_beneficiary/MIGRATION_ES.md), [19.0.1.1.0](../account_reconcile_n43_beneficiary/migrations/19.0.1.1.0/post-migration.py) | Preparar instantáneas de reglas de 18 antes del salto. El hook de instalación recupera mapeos. La actualización conserva además búsquedas previas de 19. Revisar disparadores, restricciones, vigencia y terceros. Un fallo previo de la migración de `account` requiere resolución en esa fase. |
| MRP | [19.0.1.0.7](../mrp_production_child_sale_info/migrations/19.0.1.0.7/post-migration.py) | Comparar atributos marcados, incluidos archivados. Revisar en ambos sentidos pedido, referencia y OF. El hook marca atributos, no reconstruye relaciones históricas. |
| Plantillas | [19.0.1.0.3](../ui_template_enhancements/migrations/19.0.1.0.3/post-migration.py) | Inventariar acciones que usan los tres formatos anteriores. La migración desvincula esas acciones y elimina formatos y vista antigua si existen. Verificar informes personalizados y papel efectivo tras cargar XML. |
| Motor, precios y planos | [Motor](../metal_formula_engine/README.rst) y [planos](../product_blueprint_manager/README.txt) | Hacer disponible el motor y actualizar ambos consumidores instalados. Comparar precios pactados, nombres únicos por plantilla, SVG almacenados, cotas y acceso por compañía. |
| Diarios y nóminas | [Diarios](../auto_journal_by_company/README.md) y [nóminas](../payroll_account_employee_partner/README.rst) | Verificar diario manual, abonos, contactos y etiquetas fiscales. Contrastar la revisión de OCA y nóminas antiguas sin la nueva marca. |
| BOE | [Validación](../web_binary_boe_download_fix/VALIDATION.md) | Probar la descarga nativa con las revisiones destino antes de retirar una instalación histórica. |
