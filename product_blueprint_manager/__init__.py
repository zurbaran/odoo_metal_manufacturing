"""Paquete raíz de product_blueprint_manager.

Al cargarse el módulo, Odoo importa este paquete. Aquí solo se importan
``models`` (modelos de datos) y ``reports`` (informes PDF) para registrarlos.
"""

from . import models, reports
