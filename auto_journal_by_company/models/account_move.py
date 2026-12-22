"""Extensión de account.move: asigna un diario compatible con la compañía al cambiar compañía o tipo en el formulario. La creación se delega en Odoo."""
import logging

from odoo import api, models
from odoo.exceptions import UserError

# Logger del módulo: los mensajes salen con el nombre del módulo para poder filtrarlos.
_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    """Extiende account.move para elegir un diario compatible con la compañía del documento."""
    _inherit = "account.move"

    def _auto_assign_journal(self):
        """Si el diario actual no vale para la compañía y tipo del documento, asigna el diario por defecto de Odoo."""
        for move in self:
            _logger.debug(
                "[auto_journal_by_company] AUTO: evaluating move %s "
                "(company_id=%s, move_type=%s, journal_id=%s)",
                move.id or "(new)",
                move.company_id.id,
                move.move_type,
                move.journal_id.id,
            )
            # Solo facturas y tickets con compañía; el resto no se toca.
            if not move.company_id or not move.is_invoice(include_receipts=True):
                continue
            # Diario actual del documento (puede venir de otra compañía).
            journal = move.journal_id
            # El diario actual se conserva si su tipo es válido para el documento y pertenece a la compañía.
            if (
                journal
                # Tipo de diario válido para este tipo de documento (venta, compra...).
                and journal.type in move._get_valid_journal_types()
                # El diario debe ser de la compañía del documento.
                and journal.filtered_domain(
                    self.env["account.journal"]._check_company_domain(move.company_id)
                )
            ):
                _logger.debug(
                    "[auto_journal_by_company] AUTO: keeping existing "
                    "journal_id=%s for move %s",
                    journal.id,
                    move.id or "(new)",
                )
                continue
            # Use the native selector, including currency and branch semantics,
            # to repair the journal left over after changing company in a form.
            try:
                # Busca el diario por defecto con el selector nativo de Odoo (moneda y sucursal incluidas).
                journal = move._search_default_journal()
            # Si no hay diario adecuado, no se bloquea el formulario: se registra un aviso y se sigue.
            except UserError:
                # Preserve the 18.0 helper's non-blocking behavior while a
                # company is being configured. Native create/posting still
                # enforce a valid journal before saving an invoice.
                _logger.warning(
                    "[auto_journal_by_company] AUTO: no journal found for "
                    "type '%s' and company %s (move %s)",
                    move.move_type,
                    move.company_id.id,
                    move.id or "(new)",
                )
                continue
            # Asigna el diario encontrado al documento.
            move.journal_id = journal
            _logger.debug(
                "[auto_journal_by_company] AUTO: selected journal %s "
                "for company %s and invoice type %s",
                move.journal_id.id,
                move.company_id.id,
                move.move_type,
            )

    @api.onchange("company_id", "move_type")
    def _onchange_company_or_type(self):
        """Al cambiar la compañía o el tipo en el formulario, vuelve a asignar el diario."""
        self._auto_assign_journal()
