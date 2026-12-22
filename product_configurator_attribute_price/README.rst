Precios por atributos en Odoo 19
================================

Permite configurar un incremento por valor de atributo en la plantilla
del producto. Depende de ``sale``, ``product`` y ``metal_formula_engine``.
Usa los permisos de los modelos heredados. No instala ACL adicionales.

Ejemplo reproducible
---------------------

1. En un producto de prueba de precio 100, crear un atributo sin variante
   con valor personalizado. En el valor de la plantilla, indicar un extra
   fijo de 10 y la fórmula ``custom_value * 0.5``.
2. En un presupuesto sin otros ajustes, introducir 200 como valor.
   Se espera 210 tanto en ``price_unit`` como en ``technical_price_unit``.
   Véase ``tests/test_attribute_price_computation.py``.
3. Probar también un precio negociado e introducir una fórmula inválida
   en un borrador de prueba. La validación debe impedir confirmar el
   pedido aunque se haya editado el precio manualmente.

Orden del cálculo
-----------------

* Odoo decide si corresponde recalcular. En ``_reset_price_unit`` se parte
  del precio nativo, con los extras de variante y sin variante ya incluidos.
* ``_price_with_attributes`` empieza por los valores personalizados.
  Cada fórmula recibe la medida numérica ``custom_value`` y el precio
  acumulado ``price_so_far``. A continuación suma el extra fijo de ese
  valor solo si no forma parte de la combinación nativa.
* Después procesa las fórmulas sin variante y por último las de variante,
  excluyendo las personalizadas ya procesadas. Un porcentaje depende de
  todo lo acumulado hasta ese punto. No hay una ordenación global por
  clase de fórmula. El módulo no impone una unidad a la medida.
* ``calculate_price_increment`` limita a cero los resultados negativos
  de fórmulas. Si se llama directamente sin fórmula, devuelve ``price_extra``.
  Un fallo de evaluación se comunica como ``ValidationError``.
* Si la fórmula de un valor sin medida asociada contiene ``custom_value``,
  se aplaza hasta confirmar. Un registro personalizado con fórmula y texto
  vacío falla ya en el cálculo. La confirmación valida sin escribir el
  resultado. Se excluyen secciones, notas, anticipos y líneas sin producto.

Puntos de extensión
-------------------

``models/product_template_attribute_value.py`` define ``price_formula``.
``models/sale_order_line.py`` calcula el precio y añade los atributos a la
descripción. ``price_modified`` refleja el precio sin almacenarlo.
``models/sale_order.py`` revalida antes de confirmar. La extensión de
``product.attribute.custom.value`` no añade campos ni cálculos.
Las dos vistas se cargan desde ``__manifest__.py``.
