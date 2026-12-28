# Cómo proponer un cambio

Abre una rama desde la versión que se va a modificar. Indica en el PR la
versión de Odoo, el módulo y un caso reproducible con datos ficticios. Para
esta rama usa una base 19.0. Evalúa cada adaptación a otra versión aparte.

## Secuencia de revisión

1. Identifica el flujo en el [mapa de impacto](docs/ARCHITECTURE.md). Escribe
   un ejemplo con entradas, resultado actual y resultado esperado. Para un
   defecto, comprueba que la prueba reproduce el fallo antes de corregirlo.
2. Separa cambios de comportamiento, refactorización y formato. Documenta en
   el propio método solo precondiciones, unidades, efectos o decisiones que
   no sean evidentes. Usa tipos cuando el contrato sea conocido. En ORM
   distingue modelo, registro único y conjunto de registros.
3. Actualiza el README de uso, la [matriz](docs/TRACEABILITY.md) y el
   [índice técnico](docs/INDICE_DEL_CODIGO.md) si cambia una responsabilidad o se crea, mueve o retira un archivo técnico.
   Para una capacidad nueva, copia una ficha de su módulo y asigna un ID
   libre. Enlaza cada símbolo Python por su nombre exacto al archivo que lo
   define. Si falta prueba, usa la línea `- Brecha documentada:` seguida de
   un caso concreto y su resultado esperado. No recicles IDs retirados.
4. Si cambia un manifiesto, un campo, un método, una vista o una prueba,
   ejecuta `python3 tools/check_docs.py`. Revisa las piezas que faltan y
   después usa `python3 tools/check_docs.py --write`. Explica cada retirada en
   el PR. Consulta antes el [código delicado](docs/CODIGO_DELICADO.md).
   Para N43 edita los fragmentos en [readme](account_reconcile_n43_beneficiary/readme/).
   Mantén la documentación generada con los hooks del repositorio.
5. Ejecuta las [pruebas de referencia y finales](docs/TESTING.md). Comprueba
   las diferencias de datos, permisos e informes además del estado de CI.
   Anota cambios visibles en [CHANGELOG](CHANGELOG.md). Para cambios de
   esquema documenta la conversión y la restauración.

## Qué incluir en el PR

- Alcance, motivo e IDs afectados. Indicar cualquier cambio intencional de contrato.
- Escenario normal, límite y fallo, con sus resultados anteriores y posteriores.
- Entorno, revisiones y comandos. Distinguir pruebas realizadas, omitidas y fallidas.
- Impacto sobre instalaciones existentes y pasos de recuperación si procede.
- Decisiones pendientes que deba revisar el mantenedor.
