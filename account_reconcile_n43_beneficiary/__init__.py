"""Paquete account_reconcile_n43_beneficiary: resuelve el beneficiario de transferencias salientes N43 con mapeos de OCA."""
# Carga modelos y wizard. El hook post_init_hook se importa para que Odoo lo encuentre al instalar.
from . import models
from . import wizards
from .hooks import post_init_hook
