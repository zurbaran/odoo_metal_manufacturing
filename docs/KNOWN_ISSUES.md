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

## Fallos comprobados, pendientes de decisión

Reproducidos el 28 de diciembre de 2026 con datos ficticios en un Odoo 19
desechable. El mantenedor aún no ha decidido si se corrigen. No son
comportamientos deseados: no los uses como requisito ni los fijes en pruebas.

| Área | Qué ocurre hoy | Qué tener en cuenta |
| --- | --- | --- |
| Adjuntos (PLA-04) | Si imprime un usuario que no es administrador, los SVG anteriores no se retiran. | Las pruebas usan un superusuario y no lo detectan. |
| Etiquetas antiguas (PLA-01) | Al sustituir el SVG se conservan etiquetas de nodos que ya no existen. | Revisar las fórmulas del plano después de cambiarlo. |
| Condiciones (PLA-02) | Se puede elegir un atributo que el producto no tiene. La condición nunca se cumple y el plano no se imprime. | El `domain` devuelto por el onchange no actúa en Odoo 19. |
| Redondeo de cotas (PLA-03) | Las medias unidades van al entero par: 1234,5 da 1234 y 1235,5 da 1236. | Afecta a fórmulas con resultado decimal. |
| Fórmulas inválidas (PRE-01, PLA-03) | Se guardan sin aviso. El error aparece al calcular el precio o imprimir. | Probar cada fórmula nueva con un presupuesto. |
| Medidas negativas o cero (PRE-01) | El incremento negativo se limita a cero y el pedido puede confirmarse al precio base. | El límite a cero sí está cubierto por pruebas. Lo pendiente es validar la medida. |
| Divisa y unidad (PRE-02) | El incremento de la fórmula no se convierte a la divisa ni a la unidad de la línea. | No afecta a ventas en la divisa y la unidad base. |
