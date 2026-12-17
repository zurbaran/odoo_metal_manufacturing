import json

from odoo import _
from odoo.exceptions import UserError

_DEFAULT = {
    "year": 2026,
    "gross": "FA26_DEV",
    "net": "FA26_NET",
    "required": [
        "FA26_BASE", "FA26_EXTRA", "FA26_CC_T", "FA26_MEI_T", "FA26_DESEM_T",
        "FA26_FP_T", "FA26_BONIF_T", "FA26_IRPF", "FA26_CC_E", "FA26_MEI_E",
        "FA26_AT_EP_E", "FA26_DESEM_E", "FA26_FP_E", "FA26_FOGASA_E",
    ],
}
_ACCOUNTS = {
    "authorities": ["475100", "476000"],
    "employee": ["465"],
    "salary": ["640"],
}


def _settings(company, suffix, default):
    key = f"payroll_account_employee_partner.{company.id}.{suffix}"
    raw = company.env["ir.config_parameter"].sudo().get_param(key)
    if not raw:
        return default
    try:
        values = json.loads(raw)
        if not isinstance(values, dict) or values.keys() != default.keys():
            raise ValueError
        for name, example in default.items():
            value = values[name]
            if type(value) is not type(example) or not value:
                raise ValueError
            if isinstance(value, list) and not all(
                isinstance(code, str) and code.strip() for code in value
            ):
                raise ValueError
        if "gross" in values and values["gross"] == values["net"]:
            raise ValueError
        return values
    except ValueError as exc:
        raise UserError(_("Invalid payroll configuration in %s", key)) from exc


def accounts(company):
    return _settings(company, "accounts", _ACCOUNTS)


def policy(company, code):
    if not code:
        return None
    suffix = f"structure.{code}"
    if code != "ES_FORM_ALT_2026":
        key = f"payroll_account_employee_partner.{company.id}.{suffix}"
        if not company.env["ir.config_parameter"].sudo().get_param(key):
            return None
    return _settings(company, suffix, _DEFAULT)
