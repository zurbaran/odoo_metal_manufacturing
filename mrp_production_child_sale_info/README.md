# De la venta a la fabricación y la compra

En Odoo 19 este módulo conserva la línea de venta al aprovisionar componentes.
Consulta el [flujo y sus excepciones](README.txt) y las [pruebas](tests/test_sale_propagation.py).

## Altura de corte

Al instalar o ejecutar la [migración a 19.0.1.0.7](migrations/19.0.1.0.7/post-migration.py)
se marcan los atributos con nombre base «Altura», incluidos los archivados.
En atributos nuevos, activar **Custom cutting height** en la ficha.
El cambio de idioma o de nombre conserva la selección.

Para separar cortes por línea de venta deben coincidir los siguientes datos.

1. La variante tiene un valor personalizado de un atributo marcado.
2. Hay una lista de materiales normal y existe el campo opcional
   `mrp.bom.line.quantity_formula`. Una línea contiene la asignación
   `RAW_CONTEXT = "subproduct_cut"` en su propia línea. Se admiten comillas
   simples y comentario final. No se ejecuta la fórmula para detectarla.
3. El componente pendiente tiene demanda positiva, no está marcado como
   recogido y procede de una OF con línea de venta. La ruta de fabricación
   del almacén está activa y asignada al producto o a su categoría.
   La regla directa y la lista de suministro deben corresponder al corte.

Sin las dos primeras condiciones se conserva el aprovisionamiento nativo.
Una vez reconocido el corte, una línea de venta ausente, una regla inadecuada
o una lista de suministro incompatible interrumpen el proceso con `UserError`.
Revisar la configuración antes de reintentar. Este módulo no calcula longitudes,
consumos ni reservas.

[Reglas y verificaciones](../docs/TRACEABILITY.md#fabricación) ·
[Prueba con el complemento opcional](../docs/TESTING.md#corte)
