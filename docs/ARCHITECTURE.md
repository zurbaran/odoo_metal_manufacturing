# Arquitectura y mapa de impacto

Los módulos amplían el registro de modelos de Odoo 19. Cada `__manifest__.py`
declara las dependencias y el orden de los datos. Los `__init__.py` registran
modelos y asistentes. Las vistas XML, los campos calculados, los hooks y
`super()` también conectan código aunque no haya una llamada directa en Python.

[Manifiestos](DEPENDENCIES.md) · [Archivos](INDICE_DEL_CODIGO.md) ·
[Datos e interfaces](DATA_MODEL.md) · [Reglas y pruebas](TRACEABILITY.md) ·
[Código delicado](CODIGO_DELICADO.md)

## Venta, fabricación y planos

El diagrama muestra circulación de datos. Cada módulo puede instalarse con
las dependencias de su manifiesto. Las flechas no implican instalación mutua.

```mermaid
flowchart TD
    V["Línea de venta y atributos"] --> P["Precio y descripción"]
    F["Motor de fórmulas"] --> P
    F --> D["Cotas del plano"]
    V --> D
    V --> S["Aprovisionamiento de Odoo"]
    S --> M["OF y referencias"]
    M --> C["Componentes"]
    C --> H["OF hija"]
    C --> B["Línea de compra"]
    H --> L["Resolver una línea de venta"]
    M --> L
    L --> D
    D --> R["SVG adjunto y PNG para QWeb"]
```

El cálculo del consumo en la LdM depende de configuración y extensiones
externas. El motor local de expresiones lo usan precios y planos. La marca
`RAW_CONTEXT` solo identifica el tipo de corte en el módulo de MRP.

## Si cambias una pieza, revisa también

| Cambio | Consumidores y rutas indirectas | Pruebas que conviene repetir |
| --- | --- | --- |
| Operador o límite numérico | Los dos consumidores convierten los errores de forma distinta. | [Motor](TRACEABILITY.md#motor), [precios](TRACEABILITY.md#precios) y [planos](TRACEABILITY.md#planos) |
| Valor de atributo o nombre de medida | La línea de venta guarda texto. El precio solicita un número y el plano intenta extraer un entero. El corte consulta una marca independiente. | PRE-02/03/04, PLA-02/03 y MRP-03 |
| Referencia o agrupación de stock | Creación de OF, agrupación previa a la compra, reutilización de línea, botón de fabricación e impresión desde la OF hija. | [Fabricación](TRACEABILITY.md#fabricación) y PLA-05 |
| Papel o XML ID de informe | La carga XML de plantillas escribe en acciones existentes. El plano de OF consulta en ejecución el formato de venta. | [Plantillas](TRACEABILITY.md#plantillas) y PLA-07 |
| Compañía, diario o tercero | El formulario de factura, el extracto y la nómina tienen puntos de entrada distintos. Verificar compañía activa distinta de la del documento. | [Diarios](TRACEABILITY.md#diarios), [N43](TRACEABILITY.md#n43) y [nóminas](TRACEABILITY.md#nóminas) |
| Cliente web o localización española | El asistente BOE pertenece a la localización. El binario lo descarga Odoo. | [BOE](TRACEABILITY.md#boe) y [validación ampliada](../web_binary_boe_download_fix/VALIDATION.md) |

## Integraciones opcionales y carga

- **Fabricación.** `sale_mrp` y `sale_purchase_stock` aportan los flujos base.
  El código comprueba la existencia de `quantity_formula` en el registro.
  Instalar solo las dependencias declaradas permite probar el camino ordinario.
- **Planos.** Las [acciones](../product_blueprint_manager/data/blueprint_report_data.xml)
  y las [restricciones de vista](../product_blueprint_manager/views/security_views.xml)
  se cargan después de los grupos. El módulo de precios es independiente.
- **Plantillas.** `sale_order_secondary_unit` es una dependencia obligatoria.
  Las acciones opcionales de planos, albaranes y otros informes se resuelven
  por XML ID con `raise_if_not_found=False`. Probar ambos órdenes de instalación.
- **Contabilidad.** N43 requiere los repositorios OCA del
  [flujo bancario](../.github/workflows/odoo19-n43-tests.yml). Nóminas usa la
  revisión exacta de OCA/payroll fijada en el [flujo general](../.github/workflows/odoo19-tests.yml).
  No asumir que una rama móvil equivale a ese commit.
- **BOE.** La carpeta [validation](../web_binary_boe_download_fix/validation/)
  solo entra en la ruta de complementos de prueba. El módulo exterior permanece
  desactivado.
