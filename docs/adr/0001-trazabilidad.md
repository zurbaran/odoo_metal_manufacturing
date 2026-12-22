# ADR 0001 · Mantener una ficha por comportamiento

Estado propuesto para revisión en la rama 19.0.

## Contexto

El [índice](../INDICE_DEL_CODIGO.md) permite localizar archivos. Un cambio en
el evaluador, por ejemplo, puede afectar tanto a una cotización como a una
cota de fabricación. Revisar solo uno de esos archivos deja fuera al otro.

## Decisión propuesta

Mantener juntas la capacidad, su regla, la propiedad que se quiere conservar,
el código y la prueba en [trazabilidad](../TRACEABILITY.md). Asignar IDs
estables por dominio y generar las dependencias desde los manifiestos.
El README de cada módulo queda como guía de uso.

## Alternativas y consecuencias

Separar reglas e invariantes en catálogos independientes obliga a mantener
referencias cruzadas para una misma decisión. Extraerlo todo de los docstrings
dejaría sin explicación los requisitos de negocio y las brechas de prueba.

La ficha única reduce duplicaciones y permite verificar destinos y símbolos.
Sigue haciendo falta revisar si la prueba demuestra el comportamiento descrito.
Cuando una decisión cambie, registrar la que la sustituye y enlazar ambas.
