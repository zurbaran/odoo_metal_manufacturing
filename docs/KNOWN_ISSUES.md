# Límites conocidos y verificaciones pendientes

Estos puntos sirven para decidir qué comprobar en el siguiente cambio.
No implican por sí mismos un fallo reproducido ni un compromiso de desarrollo.

| Área | Evidencia actual | Próxima comprobación |
| --- | --- | --- |
| MRP-03 | Se prueba la marca explícita y una LdM sin marcador. La extensión de fórmula es opcional. | [Ensayar corte completo](TESTING.md#corte) con dos alturas y aprovisionamiento parcial. |
| PRE-02 y PLA-03 | Una cadena como `"1200.5"` es convertible a `float`, pero la extracción de planos intenta `int`. | Confirmar qué medidas admiten decimales antes de unificar el tratamiento. Probar también el separador decimal introducido por el usuario. |
| PLA-08 | La inspección de la biblioteca comprueba el SVG, sin evaluar pedidos. CairoSVG puede usar fuentes distintas. | Revisar un PDF con texto largo, cotas, imágenes y fuentes del entorno destino. |
| UI-01/02 | Las pruebas comprueban vistas combinadas, enlace de contraseña y papel en factura y presupuesto. | Probar visualmente portal, acceso, gastos, resúmenes y otros informes. Repetir con planos instalados antes y después. |
| NOM-02 | La política predeterminada de alternancia corresponde a 2026. | Validar cualquier otro ejercicio de forma independiente. Las pruebas técnicas no certifican la normativa. |
| N43-01/04 | El registro usado por defecto es `05`. Las pruebas simulan reglas y migraciones concretas. | Comprobar disposición por banco con ejemplos sintéticos representativos y ensayar el salto completo en aislamiento. |
| BOE-01 | El flujo general valida la descarga nativa. | Ejecutar el ensayo de modelo 130 al cambiar revisiones. No acredita cálculos fiscales. |
