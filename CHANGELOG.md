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
- Planos: dos cotas con el mismo nombre y fórmulas distintas conservan cada una
  su valor. Antes ambas mostraban el de la última. Una cota sin fórmula propia
  y con varias posibles bloquea la impresión.
- Nóminas de alternancia: se recalculan al confirmar. Antes se contabilizaba el
  cálculo anterior aunque hubieran cambiado las reglas.
- Nóminas: la base lleva solo la etiqueta fiscal de factura y la retención de
  IRPF lleva al empleado. Antes el modelo 111 sumaba a la AEAT como perceptor.
- Se refuerzan los límites y el acceso del evaluador de fórmulas.
- No cambian los manifiestos ni los datos de instalación. Estos cambios
  no requieren una migración de datos.

## Referencias anteriores

El [informe de migración](MIGRATION_AUDIT_19.md) y la
[revisión de retiradas](DELETION_REVIEW_19.md) documentan decisiones anteriores.
Para el historial exacto por módulo consulta `git log -- nombre_del_modulo/`.
