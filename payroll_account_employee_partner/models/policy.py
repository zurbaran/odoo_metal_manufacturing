"""Política de nóminas: configuración por defecto y validación de los parámetros de cada compañía."""
import json

from odoo import _
from odoo.exceptions import UserError

# Configuración por defecto de la estructura de alternancia 2026 (ES_FORM_ALT_2026).
_DEFAULT = {
    # Ejercicio para el que están validadas las reglas.
    "year": 2026,
    # Código de la regla de bruto.
    "gross": "FA26_DEV",
    # Código de la regla de neto.
    "net": "FA26_NET",
    # Códigos que deben existir en cada nómina validada.
    "required": [
        "FA26_BASE", "FA26_EXTRA", "FA26_CC_T", "FA26_MEI_T", "FA26_DESEM_T",
        "FA26_FP_T", "FA26_BONIF_T", "FA26_IRPF", "FA26_CC_E", "FA26_MEI_E",
        "FA26_AT_EP_E", "FA26_DESEM_E", "FA26_FP_E", "FA26_FOGASA_E",
    ],
}
# Cuentas PGC por defecto: 475/476 son organismos (Hacienda, Seguridad Social), 465 empleados, 640 sueldos.
_ACCOUNTS = {
    "authorities": ["475100", "476000"],
    "employee": ["465"],
    "salary": ["640"],
}


def _settings(company, suffix, default):
    # Clave del parámetro de sistema por compañía y sección.
    """Lee y valida la configuración JSON de una sección de una compañía; si falta o es inválida, usa el defecto o lanza UserError."""
    key = f"payroll_account_employee_partner.{company.id}.{suffix}"
    # Lee el JSON configurado (si lo hay).
    raw = company.env["ir.config_parameter"].sudo().get_param(key)
    # Sin configuración: se usa el valor por defecto.
    if not raw:
        return default
    try:
        # Interpreta el JSON.
        values = json.loads(raw)
        # Debe ser un diccionario con exactamente las mismas claves que el defecto.
        if not isinstance(values, dict) or values.keys() != default.keys():
            raise ValueError
        for name, example in default.items():
            value = values[name]
            # Cada valor debe tener el mismo tipo que el defecto y no estar vacío.
            if type(value) is not type(example) or not value:
                raise ValueError
            # Las listas solo pueden contener códigos de texto no vacíos.
            if isinstance(value, list) and not all(
                isinstance(code, str) and code.strip() for code in value
            ):
                raise ValueError
        # El bruto y el neto no pueden ser la misma regla.
        if "gross" in values and values["gross"] == values["net"]:
            raise ValueError
        return values
    except ValueError as exc:
        raise UserError(_("Invalid payroll configuration in %s", key)) from exc


def accounts(company):
    # Configuración de cuentas de la compañía.
    """Devuelve las cuentas de autoridades, empleados y sueldos de la compañía."""
    return _settings(company, "accounts", _ACCOUNTS)


def policy(company, code):
    # Sin estructura no hay política.
    """Devuelve la política (año, bruto, neto y códigos requeridos) de una estructura, o None si no aplica."""
    if not code:
        return None
    suffix = f"structure.{code}"
    # La estructura de alternancia 2026 siempre tiene política; las demás solo si se configuran.
    if code != "ES_FORM_ALT_2026":
        key = f"payroll_account_employee_partner.{company.id}.{suffix}"
        # Estructura sin configuración: no se aplica ninguna política.
        if not company.env["ir.config_parameter"].sudo().get_param(key):
            return None
    return _settings(company, suffix, _DEFAULT)
