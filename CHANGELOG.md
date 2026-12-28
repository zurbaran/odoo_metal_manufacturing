# Historial de cambios

## 19.0 · Pendiente de publicación

- Se incorporan instrucciones de mantenimiento, trazabilidad entre reglas,
  código y pruebas, y verificación del inventario de dependencias.
- Se corrigen las guías de precios, planos, fabricación, plantillas, nóminas y
  descarga BOE para reflejar los contratos de la rama.
- Se añaden pruebas independientes del motor y comprobaciones de confirmación,
  activación del corte y conservación del último plano válido.
- Se actualizan los controles de la OCA a su configuración para 19.0. La versión
  anterior de pylint-odoo no reconocía Odoo 19 y no informaba de ningún aviso.
- Los mensajes de error de nóminas, planos y piezas de altura a medida pasan por
  el sistema de traducción. Seis reglas más de la OCA bloquean en CI.
- Se añade una guía de código delicado y un inventario de piezas que CI compara
  para que no desaparezcan campos, métodos, vistas o pruebas sin que se vea.
- Se corrige documentación errónea: el ejemplo de etiqueta SVG del README de
  planos, los filtros por `onchange` que Odoo 19 ignora, el papel de los planos
  y el alcance del grupo de usuarios de planos.
- No cambian los manifiestos, los datos de instalación ni la lógica de negocio.
  Estos cambios no requieren una migración de datos.

## Referencias anteriores

El [informe de migración](MIGRATION_AUDIT_19.md) y la
[revisión de retiradas](DELETION_REVIEW_19.md) documentan decisiones anteriores.
Para el historial exacto por módulo consulta `git log -- nombre_del_modulo/`.
