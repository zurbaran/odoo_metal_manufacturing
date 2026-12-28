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

## Para no perder funcionalidades

- Antes de borrar, unificar o simplificar algo, búscalo en
  [código delicado](docs/CODIGO_DELICADO.md). Que no haya llamadas en el
  repositorio no prueba que sobre: Odoo invoca métodos por su nombre.
- No retires código fuera del alcance pedido. Si algo parece sobrar, dilo en
  el PR y deja que decida el mantenedor.
- [KNOWN_ISSUES](docs/KNOWN_ISSUES.md) separa los fallos pendientes de los
  comportamientos deseados. No corrijas esos fallos de paso ni escribas
  pruebas que los den por buenos.
- Si `check_docs.py` indica que falta una pieza (`-`), averigua por qué antes
  de regenerar. Regenerar sin mirar anula la protección.
- No borres ni resumas comentarios o documentación que sigan siendo correctos,
  aunque sean largos. Añade a lo que hay. Si una frase es falsa, corrige solo
  esa frase, conserva la intención original y dilo en el PR.
- Al añadir código que otro podría creer sobrante, explica el motivo junto a
  él y añádelo a código delicado.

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
`python3 -m unittest discover -s tools -v`. Si cambiaron manifiestos o piezas
del código, revisa las diferencias que indica y regenera los inventarios con
`python3 tools/check_docs.py --write`. Enumera en el PR las piezas retiradas. Repite los escenarios afectados en
Odoo. Revisa `git diff --check`, el diff completo y los archivos nuevos.

Actualiza las fichas y la guía de uso en el mismo cambio. Conserva los IDs
cuando se mueva código. Para una decisión duradera registra motivo y alternativas
en [ADR](docs/adr/0001-trazabilidad.md). Informa de los resultados comparables,
riesgos y pruebas omitidas. Distingue lectura de código de ejecución satisfactoria.
