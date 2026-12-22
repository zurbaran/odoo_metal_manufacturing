# Trabajar en esta rama de Odoo 19

Estas instrucciones abarcan los módulos, informes, migraciones y herramientas de
esta rama. Si existe una guía más específica en el directorio afectado, léela.

## Antes de editar

1. Revisa `git status --short --branch` y `git rev-parse HEAD`. Conserva los cambios ajenos.
2. Localiza el flujo en [arquitectura](docs/ARCHITECTURE.md) y sus fichas en
   [trazabilidad](docs/TRACEABILITY.md). Anota qué FUNC cambian y qué INV deben
   mantenerse. Si una regla contradice la petición, describe el conflicto y
   aclara el criterio antes de cambiar ese comportamiento.
3. Lee el manifiesto, los imports, la cadena de `super()`, vistas heredadas,
   permisos y pruebas. Sigue los consumidores señalados en el mapa de impacto.
   Para una migración consulta [las comprobaciones de datos](docs/MIGRATIONS.md).
4. Obtén una referencia con las [pruebas](docs/TESTING.md) afectadas. Si falta
   cobertura, caracteriza primero el caso con datos ficticios. Separa fallos
   previos de resultados nuevos.

## Al cambiar código

- Mantén el alcance pedido. Conserva contratos de retorno, operaciones por lotes,
  compañía efectiva, permisos, unidades y precisión salvo cambio explícito.
- Examina también las rutas sin configuración opcional. En precios y planos
  comprueba ambos consumidores del motor. En MRP incluye compras y referencias.
- Usa bases desechables aisladas sin envíos externos. Nunca publiques secretos,
  extractos, nóminas ni documentos de clientes. Consulta [seguridad](SECURITY.md).
- Mantén las pruebas en su paquete de tests. No las importes en el arranque
  del módulo. No elimines aserciones para ocultar regresiones.

## Antes de entregar

Desde la raíz, ejecuta `python3 tools/check_docs.py` y
`python3 -m unittest discover -s tools -v`. Si cambió un manifiesto, regenera
con `python3 tools/check_docs.py --write`. Repite los escenarios afectados en
Odoo. Revisa `git diff --check`, el diff completo y los archivos nuevos.

Actualiza las fichas y la guía de uso en el mismo cambio. Conserva los IDs
cuando se mueva código. Para una decisión duradera registra motivo y alternativas
en [ADR](docs/adr/0001-trazabilidad.md). Informa de los resultados comparables,
riesgos y pruebas omitidas. Distingue lectura de código de ejecución satisfactoria.
