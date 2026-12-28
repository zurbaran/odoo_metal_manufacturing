# ADR 0002 · Hacer visible cada pieza retirada

Estado propuesto para revisión en la rama 19.0.

## Contexto

Las pruebas no cubren todas las piezas. Borrar un campo, un `@api.depends` o el
import de un archivo de pruebas puede pasar CI sin un solo error. Los
comentarios tampoco lo evitan: desaparecen junto con el código que explican.

## Decisión propuesta

Generar [un inventario](../INVENTARIO_DEL_CODIGO.md) a partir del código y
compararlo en cada PR. Si no coincide, el control indica qué falta. Aceptar el
cambio exige regenerarlo, y la línea borrada queda visible en la revisión.
Los motivos se escriben a mano en [código delicado](../CODIGO_DELICADO.md).

## Alternativas y consecuencias

Una lista manual se quedaría desfasada. Exigir una prueba por pieza sería más
sólido, pero requiere mucho más trabajo y no sustituye a este aviso.

El inventario detecta piezas que faltan o cambian de firma. No detecta un error
dentro de un método, un cálculo distinto ni una vista mal diseñada. Para eso
siguen siendo necesarias las pruebas. Dos PR simultáneos pueden entrar en
conflicto en este archivo: se resuelve regenerándolo, no editándolo a mano.
