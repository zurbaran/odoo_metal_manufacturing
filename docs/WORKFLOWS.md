# Recorridos de comprobación

Los ejemplos son ficticios. Las [fichas](TRACEABILITY.md) enlazan las pruebas
con cada método. Usar una [instancia de pruebas](TESTING.md) para reproducirlos.

## Del presupuesto al taller

1. **Configurar.** Crear un producto de precio 100 con una medida personalizada,
   extra fijo 10 y expresión `custom_value * 0.5`. Con 200 y sin otros ajustes
   se esperan 210. Cambiar manualmente a 777 y confirmar con fórmula válida.
   Deben conservarse los 777. Repetir en otro borrador con división por cero.
   Debe permanecer en borrador.
2. **Aprovisionar.** Para un producto fabricado bajo pedido, usar un hijo
   fabricado y un componente comprado. Confirmar dos pedidos distintos y luego
   dos juntos. Seguir las referencias desde la venta hasta las OF. Verificar
   que las líneas de compra conservan su venta también al confirmar en lote.
   El botón de fabricación puede mostrar la OF principal mientras la referencia
   enlaza también la hija.
3. **Separar cortes.** Revisar la [marca, la LdM y la ruta](../mrp_production_child_sale_info/README.md).
   En el corte reconocido se fija `make_to_order` y la ruta de fabricación.
   Se limpia la regla previa si usaba `mts_else_mto`. Una línea contradictoria
   impide reutilizar la OF. Corregir origen o configuración antes de reintentar.
4. **Imprimir.** Configurar dos condiciones, por ejemplo acabado y vidrio.
   Probar un valor permitido de cada una y después cambiar solo el acabado
   por uno excluido. Para imprimir desde una OF se reúnen las líneas directas,
   las de destino y las de OF padre. Si no existen, se consideran las líneas
   de producto de los pedidos referenciados, excluyendo anticipos y notas.
   Se prefiere el mismo producto. Si quedan dos candidatas, detener la impresión.
5. **Regenerar.** Comparar el adjunto de la línea antes y después de cambiar un
   plano a compra. Comprobar que los restantes sobreviven y que introducir una
   cota sin valor bloquea la salida. Contrastar el PNG con el PDF impreso.

## Facturas y extractos

- **Factura en borrador.** Cambiar compañía sin cambiar el tipo. Si el diario
  deja de ser compatible, se busca el predeterminado. Si la búsqueda falla,
  el aviso del módulo no significa que se pueda contabilizar el documento.
- **Importación N43.** En un diario bancario de prueba configurar un titular,
  dos reglas y un importe negativo. El asistente guarda los conceptos y decide
  el tercero antes de crear. Para una transferencia reconocida sin conciliar
  con el titular como contraparte, probar un beneficiario único, dos distintos
  y un concepto ausente. Se espera un tercero, vacío y vacío, respectivamente.
  Con un tercero válido ya identificado, conservarlo.
- **CORE y propuestas.** CORE sigue la comparación por etiqueta. Probar una
  regla literal con un punto y verificar que no funciona como comodín. Cambiar
  diario, compañía o signo y comprobar restricciones. Identificar un tercero
  no implica que se haya conciliado el apunte. Consultar la [configuración](../account_reconcile_n43_beneficiary/readme/CONFIGURE.md).

## Nóminas

Al confirmar, una estructura sin política delega en OCA en la compañía de la
nómina. Para una estructura con política se parte de `draft` o `verify` sin
asiento. Verificar contrato, empleado, compañía, diario, año y mensualidad
completa dentro del contrato. Si faltan jornadas se calculan. Se espera una
sola línea `WORK100` positiva. La hoja se recalcula antes de validar, salvo en
abonos o si el ajuste de OCA lo impide. Si no hay líneas, se calcula siempre.

Ante códigos ausentes o repetidos, bruto o neto no positivos o solapamiento
ordinario, detener la confirmación y corregir los datos. Validado el caso,
se marca `alternance_checked` y OCA recibe `without_compute_sheet=True`.
Contrastar los apuntes, etiquetas y contactos. En el abono comparar signos.
Consultar las [cuentas y la política](../payroll_account_employee_partner/README.rst).

## Informes, portal y descarga

Comprobar presupuesto y factura con direcciones iguales y distintas. Revisar
la columna secundaria, los totales y el formato de papel. En el correo de
restablecimiento verificar el enlace de acción sin enviar mensajes. Revisar
también inicio de sesión, portal, notificaciones, resumen y gastos tras cambiar
las plantillas base. Para BOE seguir la [reproducción nativa](../web_binary_boe_download_fix/VALIDATION.md)
con un fichero sintético. No presentar declaraciones.
