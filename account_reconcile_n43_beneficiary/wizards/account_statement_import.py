"""Asistente de importación de extractos N43: rellena el socio antes de crear las líneas (en OCA 19 esa búsqueda se omite al crear)."""
# Copyright 2026 Camarbax
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AccountStatementImport(models.TransientModel):
    """Extiende el asistente de importación de extractos para resolver el beneficiario antes de crear las líneas."""
    _inherit = "account.statement.import"

    def _parse_single_file_n43(self, n43):
        """Tras el parseo nativo, marca cada transacción como importada desde N43 y guarda sus conceptos complementarios."""
        result = super()._parse_single_file_n43(n43)
        for statement in result[2]:
            for transaction in statement["transactions"]:
                transaction["n43_imported"] = True
                transaction["n43_complementary_concepts"] = transaction["n43_line"][
                    "conceptos"
                ]
        return result

    def _complete_stmts_vals(self, stmts_vals, journal, account_number):
        """Resolve before creation: N43 importer sets skip_retrieve_partner.

        OCA 19 deliberately skips partner retrieval on statement-line create,
        so this complement must be applied at the import wizard stage.
        """
        # Deja que el importador nativo complete los valores.
        result = super()._complete_stmts_vals(stmts_vals, journal, account_number)
        StatementLine = self.env["account.bank.statement.line"]
        rules = None
        for statement in result:
            for transaction in statement["transactions"]:
                if not transaction.get("n43_imported"):
                    continue
                if rules is None:
                    rules = StatementLine._n43_partner_rules(journal)
                candidate = StatementLine.new(
                    {
                        **transaction,
                        "journal_id": journal.id,
                        "company_id": journal.company_id.id,
                    }
                )
                # Candidato en memoria (new) para evaluar la transferencia sin crear la línea.
                if candidate._n43_is_outgoing_transfer():
                    # Socio resuelto a partir del beneficiario; vacío si hay conflicto.
                    partner = candidate._n43_resolved_partner(rules)
                    transaction["partner_id"] = partner.id or False
                # Otros movimientos: solo se reemplaza el socio si no hay o si es un titular de cuenta.
                elif not candidate.partner_id or (
                    candidate.partner_id.commercial_partner_id
                    in candidate._n43_account_holders()
                ):
                    # Socios que coinciden con la etiqueta legible, y si alguna regla es gestionada.
                    partners, managed = candidate._n43_readable_label_partners(rules)
                    if managed or len(partners) > 1:
                        transaction["partner_id"] = (
                            partners.id if len(partners) == 1 else False
                        )
        return result
