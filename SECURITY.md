# Seguridad y datos de prueba

Comunica incidencias de seguridad en privado al mantenedor, como indica el
[README](README.md). Incluye versión, alcance y reproducción mínima ficticia.
No adjuntes volcados, cookies, enlaces de recuperación, SVG privados, datos
bancarios ni documentos de empleados a incidencias, trazas o PR públicos.

## Qué revisar cuando cambia un módulo

- **Planos.** Contrasta [permisos por modelo](product_blueprint_manager/security/ir.model.access.csv),
  [reglas de compañía](product_blueprint_manager/security/product_blueprint_security.xml),
  botones y llamadas directas. Comprueba con un empleado sin grupo, un lector
  y un gestor. Los planos de productos compartidos también son compartidos.
- **Entradas externas.** Revisa el perfil SVG antes de guardar e imprimir,
  los límites del motor de expresiones y la separación de criterios Python
  y SQL en N43. Conserva casos de rechazo en las pruebas.
- **Acceso elevado.** Verifica la compañía usada en parámetros de nóminas y
  el alcance de las escrituras sobre formatos de papel. Justifica cualquier
  ampliación de permisos y prueba la denegación con un usuario ordinario.
- **Pruebas.** Usa PostgreSQL y datos de prueba independientes. Bloquea correo,
  integraciones y envíos reales. Revisa los logs antes de compartirlos. Un
  rollback de base de datos no revierte un envío externo.
