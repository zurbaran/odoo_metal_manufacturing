Product Blueprint Manager
=========================

Módulo para Odoo que permite generar planos técnicos SVG evaluados
dinámicamente según los atributos configurables del producto.

Descripción
===========

Este módulo permite asociar planos SVG dinámicos a productos en Odoo. Cada
plano puede contener fórmulas matemáticas que se evalúan automáticamente según
los atributos configurados por el cliente, por ejemplo ancho, alto o tipo de
vidrio. Los resultados se muestran directamente en el plano que se incluye en
los informes PDF.

Está pensado para fabricantes de productos a medida: mamparas, ventanas,
carpintería metálica, mobiliario técnico y casos similares.

Características principales
===========================

* Cargar uno o varios planos SVG por plantilla de producto.
* Definir fórmulas dinámicas vinculadas a elementos del SVG.
* Evaluar las fórmulas usando atributos estándar, ``no_variant`` y
  personalizados de la línea de venta.
* Guardar el SVG evaluado como adjunto de la línea de venta y generar
  el PNG para el informe. El plano de compra también parte de la venta.
* Soportar tipos de plano para orden de fabricación y orden de compra.
* Aplicar condiciones opcionales basadas en atributos del producto para
  determinar qué plano se genera.
* Conservar el estilo visual original, incluyendo ``font-size``, ``fill`` y
  ``transform``, con posibilidad de sobrescribir color y tamaño de fuente en la
  configuración de la fórmula.
* Exponer un helper para mostrar en el plano un resumen de atributos
  seleccionados en la línea, como color, vidrio o altura.

Filtrado de planos con condiciones
----------------------------------

El filtrado se realiza mediante el modelo ``product.blueprint.condition``. Cada
registro de condición vincula un atributo con los valores que activan el plano.
Un mismo plano puede tener varias condiciones y todas deben cumplirse para que
el plano se incluya en el informe.

Ejemplo con múltiples condiciones
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Plano ``Mampara Premium``:

1. ``Vidrio`` debe ser ``Transparente`` o ``Impreso Carglas``.
2. ``Acabado`` debe ser ``Negro``.

El plano solo se generará si la línea del pedido cumple los dos criterios
anteriores.

Requisitos
==========

Módulos de Odoo necesarios
--------------------------

* ``product``
* ``sale``
* ``sale_management``
* ``sale_mrp``
* ``metal_formula_engine``

El manifiesto también requiere CairoSVG y tinycss2 en Python.
``product_configurator_attribute_price`` es opcional. Los dos módulos
comparten el evaluador y leen los atributos de la línea de venta.

Requisitos del archivo SVG
==========================

Cómo marcar los elementos reemplazables
---------------------------------------

Para que una fórmula se aplique a un nodo en el SVG, este debe:

1. Tener la clase CSS ``odoo-formula``.
2. Tener algún texto o etiqueta que identifique el nombre de la fórmula.

El motor toma el primer valor no vacío, en este orden:

1. El texto del propio nodo.
2. ``aria-label`` del nodo.
3. ``aria-text`` del nodo.
4. El texto y los atributos anteriores de sus descendientes.

Se quitan las llaves ``{{ }}``. El nodo necesita además un ``id``: sin él,
la etiqueta no se registra.

La práctica recomendada es utilizar:

* ``class="odoo-formula"``
* ``id`` único dentro del SVG
* El nombre de la fórmula como texto del nodo, o ``aria-label="NombreFormula"``
  si el nodo no tiene texto, por ejemplo un ``<path>``

Ejemplo con el nombre como texto::

    <text id="cota_ancho" x="100" y="50" font-size="12" fill="#000000"
          class="odoo-formula">{{AnchoCalculado}}</text>

Ejemplo con ``aria-label``, sin texto en el nodo::

    <text id="cota_ancho" x="100" y="50" font-size="12" fill="#000000"
          class="odoo-formula"
          aria-label="AnchoCalculado"></text>

En ambos casos el nodo será reemplazado por el resultado evaluado. No escribir un valor
provisional como ``0``: se registraría una etiqueta llamada ``0`` aunque
exista ``aria-label``.

El estilo visual será conservado o puede configurarse manualmente en Odoo.

Importante: no es necesario convertir los textos a ``path`` si puedes usar
nodos ``<text>`` bien posicionados con ``class="odoo-formula"``. El módulo
también es capaz de sustituir nodos de otro tipo, por ejemplo ``<path>``, por
``<text>`` si llevan la clase ``odoo-formula``.

Cómo se definen las fórmulas
============================

En la ficha del producto, en la pestaña ``Planos y Fórmulas``:

* Selecciona el plano SVG.
* Añade una fórmula indicando:

  * Etiqueta de fórmula. Debe coincidir con el nombre que se extrae del SVG
    (texto del nodo o ``aria-label``). Se elige en una lista con esos nombres.
  * Expresión matemática. Usa los nombres de variables definidos por los
    atributos, por ejemplo ``mmA``, ``mmB`` o ``mmAltura``.
  * Color y tamaño de fuente. Son opcionales; cuando es posible se detectan del
    SVG original, pero pueden editarse manualmente para corregir o unificar el
    estilo.

Condiciones opcionales. Permiten mostrar el plano solo cuando se cumple un
criterio concreto, por ejemplo un valor de ``TipoVidrio``. Se definen en el
plano, no en cada fórmula.

Las variables se construyen a partir de:

* Atributos personalizados con ``is_custom=True``. El nombre del valor define
  la variable y ``custom_value`` define su valor numérico.
* Atributos estándar que tengan al menos un valor ``is_custom=True``. Se usa
  ese valor como alias de variable y el valor seleccionado en la línea, por
  ejemplo ``1850``, se convierte a entero.

Qué se genera
=============

En cada línea del pedido de venta, al generar el informe:

1. Se capturan los valores de atributos relevantes y se proyectan a un
   diccionario de variables.
2. Se evalúan las expresiones matemáticas de cada fórmula de forma segura.
3. Se localizan los nodos con ``class="odoo-formula"`` en el SVG.
4. Cada nodo de fórmula se sustituye por un nodo ``<text>`` limpio con el
   resultado evaluado, la posición correcta y el estilo heredado o configurado.
5. Una cota ausente o inválida bloquea la generación. Las cotas válidas
   se muestran como enteros mediante ``round(float(value))``.
6. Se crea el adjunto SVG y se genera el PNG mediante CairoSVG.
7. Las plantillas QWeb de venta y compra muestran el PNG. Al regenerar,
   se eliminan solo los SVG generados previamente para ese plano y línea.

Flujo de trabajo completo
=========================

1. Diseña el plano SVG
----------------------

* En Inkscape o similar, usa texto donde quieras un valor dinámico.
* Asegúrate de que cada texto tenga ``class="odoo-formula"``, un ``id`` y el
  nombre de la fórmula como contenido, o en ``aria-label`` si no tiene texto.
* Evita estilos excesivos: tamaños de fuente muy grandes o transformaciones
  complejas pueden dificultar el renderizado.

2. Configura la plantilla de producto en Odoo
---------------------------------------------

* Añade los atributos personalizados, por ejemplo ``mmAncho`` o ``mmAltura``.
* Sube el SVG como plano asociado al producto.
* Define las fórmulas correspondientes, por ejemplo ``mmAltura - 50`` o
  ``(mmA + mmB) / 2``.
* Opcionalmente, define condiciones de plano basadas en atributos mediante el
  modelo ``product.blueprint.condition``.

3. Crea un pedido de venta o compra
-----------------------------------

* Selecciona el producto.
* Configura los valores de atributos, incluidos los personalizados.
* Guarda el pedido.

4. Genera el plano
------------------

* Desde el menú ``Imprimir``, elige ``Plano Orden de Fabricación`` o
  ``Plano Orden de Compra`` según el tipo de plano configurado.
* Se genera un PDF con los planos dinámicos evaluados y, opcionalmente, un
  resumen de atributos.

Seguridad
=========

Las fórmulas se evalúan en un entorno restringido:

* Solo se permiten operadores y funciones matemáticas, por ejemplo ``+``,
  ``-``, ``*``, ``/``, ``//``, ``math.ceil`` o ``math.floor``.
* El motor recorre el árbol de ``ast.parse`` con una lista explícita de
  operaciones admitidas. Las variables proceden de los atributos de la línea.

Una fórmula rechazada devuelve ``Error`` al generador. Cuando un nodo
requiere esa cota, se lanza ``ValidationError``. Revisar la línea y el
plano indicados antes de imprimir de nuevo.

Estructura del módulo
=====================

::

    product_blueprint_manager/
    ├── models/
    │   ├── sale_order_line.py
    │   ├── product_blueprint.py
    │   ├── product_blueprint_formula_name.py
    │   └── ...
    ├── views/
    │   ├── product_blueprint_views.xml
    │   └── ...
    ├── reports/
    │   ├── sale_order_report.xml
    │   └── purchase_order_report.xml
    └── static/
        └── ...

Consejo práctico
================

Si los valores evaluados no se ven o no aparecen donde esperas:

* Asegúrate de que los nodos tengan ``class="odoo-formula"``.
* Verifica que el nombre que se extrae del SVG, ya sea texto o
  ``aria-label``, coincida exactamente con la etiqueta de la fórmula
  configurada.
* Comprueba que los atributos personalizados tengan valores numéricos y que
  estén marcados como ``is_custom`` cuando deban generar variables.
* Revisa los logs de Odoo en nivel ``debug`` para localizar mensajes
  ``[Blueprint]``.

TODO / Roadmap
==============

Las siguientes tareas están previstas para futuras versiones del módulo:

* Añadir un botón ``Reescanear SVG`` en la ficha del plano para:

  * Detectar automáticamente todos los nodos con ``class="odoo-formula"``.
  * Proponer la creación o actualización de registros de fórmula incluyendo el
    ID del nodo, el nombre sugerido y el color y tamaño de fuente detectados.

* Documentar y, en su caso, extender el soporte a más tipos de nodos SVG,
  como líneas o polígonos, manteniendo la conversión final a ``<text>`` cuando
  se trate de fórmulas.
* Permitir condiciones de plano más avanzadas, como rangos numéricos o
  exclusiones, sin romper la compatibilidad con las condiciones actuales
  basadas en valores de atributos.

Actualización 19.0.12.3.3
-------------------------
Revisar nombres de plano duplicados por producto antes de actualizar.
Los planos de productos compartidos siguen compartidos entre compañías.
Los SVG se validan al cargar e imprimir. Exportar como SVG estático con
estilos en línea, dimensiones explícitas o viewBox, referencias locales
y sin imágenes enlazadas, scripts ni hojas de estilo. Límites de 5 MiB,
8192 píxeles por eje y 24 megapíxeles a 300 ppp.
La impresión desde fabricación exige una sola línea de venta identificable.

Actualización 19.0.12.3.4
-------------------------
Se vuelven a admitir fuentes SVG 1.1 incrustadas y sus glifos en planos
existentes. No es necesario volver a cargar los archivos. No se descargan
fuentes externas. CairoSVG usa las fuentes del sistema para el texto del PNG.
Se conservan los estilos estáticos de clases de dibujo y las referencias
a fuentes del propio SVG. Se omiten los datos de edición de Inkscape
(perspective y namedview) en la copia procesada. Se mantiene la precisión
de las dimensiones físicas hasta que CairoSVG rasteriza el plano.

Actualización 19.0.12.3.5
-------------------------
Se admiten selectores agrupados de clases y colores rgb() y rgba() en
trazos y rellenos de hojas de estilo. Las OF hijas consultan la línea de
la OF padre y las referencias de venta. Si el componente no se vende
directamente, se admite una única línea de producto sin anticipos. Las
referencias contradictorias o ambiguas bloquean la impresión.

La OF usa el formato de papel del informe de planos de venta. Al regenerar
un plano se reemplazan sus SVG anteriores de la misma línea, incluso si
ha cambiado de fabricación a compra o viceversa.

Actualización 19.0.12.3.6
-------------------------
Las cajas de texto fluido de Inkscape (flowRoot) se validan con el resto
del SVG. La copia de impresión omite cajas vacías y transforma las cajas
rectangulares en texto SVG con saltos explícitos. El archivo guardado no
se reescribe al imprimir. CairoSVG no reproduce el ajuste automático de
líneas de Inkscape. Para maquetación compleja o regiones no rectangulares,
convertir el texto fluido a texto normal en Inkscape.

Los errores de generación indican pedido, línea, producto y plano. Revisar
todos los planos aplicables a las líneas del pedido, incluido el SVG
almacenado en Odoo, que puede diferir de la copia local.

Compatibilidad de impresión con Inkscape
----------------------------------------
Se han contrastado los nombres SVG registrados en sp-factory.cpp de
Inkscape 1.4.3. El lector prepara planos estáticos para CairoSVG.

* Se procesan formas, curvas, grupos, clones locales, símbolos, marcadores,
  degradados lineales y radiales, patrones, máscaras, recortes, fuentes SVG,
  texto, referencias de texto, switch e imágenes PNG/JPEG incrustadas
  (24 megapíxeles en total). Los enlaces pierden el destino.
* Al importar se eliminan nodos auxiliares de Inkscape, Sodipodi y Corel.
  Conservar el original editable. Los efectos de trayecto deben incluir la
  geometría calculada en el atributo d.
* Para shape-inside se respetan los tspan posicionados o se toma el origen
  del rectángulo. Revisar la composición del texto largo y las fuentes.
  Las regiones de texto complejas sin posiciones requieren conversión.
* CairoSVG ofrece soporte parcial de feBlend, feFlood y feOffset. Los filtros
  complejos, mallas y tramas sin uso pueden permanecer en defs. Cuando se
  utilizan, convertir solo esos objetos a trazados o a imágenes incrustadas.
  Mantener las cotas odoo-formula como texto.
* Se rechazan scripts, eventos, contenido HTML, animaciones, referencias
  externas, DTD y reglas CSS fuera del perfil admitido. Se mantienen los
  límites de 5 MiB, 8192 píxeles por lado y 24 megapíxeles por plano.

Para revisar en una pasada los planos accesibles, incluso los archivados,
ejecutar en el shell de Odoo de la base correspondiente::

    from odoo.addons.product_blueprint_manager.utils.audit_library import audit_library
    total, errores = audit_library(env)
    print(total, len(errores))
    for problema in errores:
        print(problema)

La revisión lee los archivos guardados sin crear adjuntos ni escribir en la
base. Devuelve identificador, nombre y motivo por plano incompatible. No
evalúa las fórmulas de un pedido ni comprueba el aspecto final del PDF.
