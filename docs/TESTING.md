# Validación antes y después de un cambio

## Sin servidor

Desde la raíz, con Python 3.12 como en CI, ejecutar en la referencia y en la rama
cuando estén disponibles los mismos controles.

```bash
python3 tools/check_docs.py
python3 -m unittest discover -s tools -v
git diff --check
```

El primer comando comprueba el catálogo de manifiestos, destinos de enlaces
Markdown locales en las guías, IDs de fichas y símbolos Python enlazados.
También detecta rutas obsoletas en el índice y archivos Python, XML, CSV
y JavaScript nuevos sin descripción dentro de módulos o herramientas.
Compara además el [inventario de piezas](INVENTARIO_DEL_CODIGO.md) e indica
qué campos, métodos, vistas o pruebas faltan (`-`) o son nuevos (`+`).
`python3 tools/check_docs.py --write` regenera ese inventario y las
[dependencias](DEPENDENCIES.md). La suite independiente cubre el motor
compartido y el propio inventario. Ninguno de estos pasos carga
el registro de Odoo.

Para reproducir el [perfil de calidad](../.github/workflows/quality.yml),
usar las versiones allí indicadas y ejecutar en Bash sobre archivos versionados.

```bash
ruff check --no-fix --select E9,F .
git ls-files -z '*.py' '*.xml' '*.csv' | xargs -0 oca-checks-odoo-module
git ls-files -z '*.py' | xargs -0 pylint --rcfile=.pylintrc-mandatory --output-format=text
git ls-files -z '*.py' | xargs -0 pylint --rcfile=.pylintrc --exit-zero --output-format=text
```

La última orden informa también de las reglas de la OCA pendientes de corregir,
sin hacer fallar la comprobación. La lista está en `.pylintrc-mandatory`.

`pre-commit run --all-files` aplica además los [hooks locales](../.pre-commit-config.yaml).
Puede escribir cambios de formato y regenerar archivos. Revisar el diff aparte.

## Con Odoo 19

Los flujos de GitHub crean entornos nuevos con PostgreSQL 16. Para una
reproducción local, usar un servidor PostgreSQL exclusivamente de prueba,
un rol sin acceso a bases reales, configuración limpia, datos ficticios y sin
envíos salientes. Partir del directorio padre de `odoo` y `custom-addons`.
Usar un virtualenv con los requisitos de Odoo y las dependencias del flujo.

Ejemplo mínimo para ambos consumidores del motor. El nombre de base y el
directorio de datos se crean para este ensayo. Usar solo en el entorno aislado
descrito, con el rol de prueba configurado en la sesión.

```bash
set -eu
datos=$(mktemp -d)
base="test_metal_$(date +%s)_$$"
createdb "$base"
python3 odoo/odoo-bin -c /dev/null -d "$base" --data-dir="$datos" \
  --addons-path=odoo/addons,custom-addons \
  -i product_configurator_attribute_price,product_blueprint_manager \
  --test-tags=/product_configurator_attribute_price,/product_blueprint_manager \
  --stop-after-init --log-level=test --max-cron-threads=0
```

Para la batería completa, reproducir los pasos y rutas de cada flujo.

| Referencia | Qué se ejecuta | Qué observar |
| --- | --- | --- |
| [General](../.github/workflows/odoo19-tests.yml) | Instalación, pruebas de diarios, MRP, nóminas, precios, planos y `boe_regression`. Después actualiza plantillas y comprueba el arranque normal. | Revisar casos ejecutados, omisiones, errores y ausencia de importación del framework de tests en el arranque normal. |
| [N43](../.github/workflows/odoo19-n43-tests.yml) | Importación, reglas, propuestas y compatibilidad en una base distinta. | Revisar ambigüedad, compañía, signo y diferencias entre coincidencia nativa y Python. |
| [BOE ampliado](../web_binary_boe_download_fix/VALIDATION.md) | `boe_native_check` con modelo 130 y navegador. | Es una comprobación separada del flujo general. Comparar contenido y nombre. |

## Corte

Prueba complementaria de MRP con una extensión que aporte `quantity_formula`.
La batería ordinaria no instala esa extensión.

1. Preparar una variante personalizada de altura y una LdM normal con la línea
   `RAW_CONTEXT = "subproduct_cut"` en la fórmula. Usar una ruta de fabricación
   directa del almacén y dos líneas distintas con el mismo componente.
2. Confirmar y comprobar que las OF de corte no se agrupan entre líneas.
   Revisar también el caso de stock disponible y las referencias de cada OF.
3. Repetir con una ruta ausente para el corte reconocido. Esperar `UserError`.
   Retirar el marcador en otra copia y verificar el método ordinario.
4. Si cambia el consumo, anotar por separado medida de venta, unidad de LdM,
   demanda, reserva y consumo tras fabricación parcial. Fijar primero el
   resultado esperado según la fórmula y el redondeo de la unidad configurada.

## Registro de resultados

Comparar revisión inicial y final con igual configuración. Anotar commits
externos, versiones, comandos, casos, resultado y omisiones. Una instalación
limpia no prueba una migración. Un render HTML no acredita el aspecto del PDF.
Consultar las [brechas](KNOWN_ISSUES.md) y el [ensayo de actualización](MIGRATIONS.md).
