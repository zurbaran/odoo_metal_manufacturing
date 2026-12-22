"""Extensión de account.bank.statement.line: resolución del beneficiario en transferencias salientes N43 y comprobaciones de titular."""
# Copyright 2026 Camarbax
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re
import unicodedata

from odoo import fields, models


class AccountBankStatementLine(models.Model):
    """Extiende account.bank.statement.line: detecta transferencias salientes N43 y resuelve el socio a partir del beneficiario."""
    _inherit = "account.bank.statement.line"

    # Marca que la línea viene de un extracto N43 (no se copia al duplicar).
    n43_imported = fields.Boolean(string="Imported from N43", readonly=True, copy=False)
    # Copia de los registros complementarios N43 del extracto (se conservan sin cambios).
    n43_complementary_concepts = fields.Json(
        string="Original N43 Concept Details",
        readonly=True,
        copy=False,
        help="Additional copy of parsed N43 concept records. Original bank fields "
        "are preserved.",
    )

    def _n43_account_holders(self):
        """Titulares de la cuenta (empresa y diario) con su contacto comercial; las transferencias a ellos no son beneficiarios."""
        self.ensure_one()
        return (
            self.company_id.partner_id | self.journal_id.n43_ignored_partner_ids
        ).commercial_partner_id

    @staticmethod
    def _n43_normalize_name(value):
        """Normaliza un nombre: sin tildes, solo palabras, en minúsculas (casefold)."""
        # Descompone los caracteres acentuados para poder quitar las tildes.
        normalized = unicodedata.normalize("NFKD", value or "")
        return " ".join(
            # Conserva solo las palabras (sin signos de puntuación).
            re.findall(
                r"\w+", "".join(c for c in normalized if not unicodedata.combining(c))
            )
        ).casefold()

    def _n43_is_holder_name(self, name):
        """Indica si un nombre coincide con un titular de la cuenta."""
        normalized = self._n43_normalize_name(name)
        return bool(normalized) and any(
            normalized == self._n43_normalize_name(partner.name)
            for partner in (
                self._n43_account_holders() | self.journal_id.n43_ignored_partner_ids
            )
        )

    def _n43_is_outgoing_transfer(self):
        """Indica si el movimiento es una transferencia saliente N43 susceptible de resolución."""
        self.ensure_one()
        journal = self.journal_id
        label = self.payment_ref or ""
        return (
            # Solo diarios bancarios con la opción activa.
            journal.type == "bank"
            and journal.n43_beneficiary_enabled
            # Solo importes negativos (pagos salientes).
            and self.amount < 0
            and not self.is_reconciled
            # Líneas N43 nuevas, o antiguas si el diario lo permite.
            and (self.n43_imported or journal.n43_allow_legacy_lines)
            # Los adeudos directos (CORE) no son transferencias salientes.
            and not re.search(r"\bCORE", label, re.IGNORECASE)
            and any(
                marker.strip().casefold() in label.casefold()
                for marker in (journal.n43_outgoing_patterns or "").splitlines()
                if marker.strip()
            )
        )

    def _n43_beneficiary_text(self):
        """Use structured concepts first; never fall back if that record is missing."""
        self.ensure_one()
        # Conceptos estructurados guardados en la línea.
        concepts = self.n43_complementary_concepts or {}
        if self.n43_imported:
            # Solo se usa el registro configurado en el diario, sin recurrir a la etiqueta.
            parts = concepts.get(self.journal_id.n43_beneficiary_record, [])
            return " ".join(part.strip() for part in parts if part.strip())
        pattern = self.journal_id.n43_legacy_beneficiary_regex
        # Línea antigua: el beneficiario se extrae con la expresión del diario.
        match = re.search(pattern, self.payment_ref or "") if pattern else None
        return (match.group("beneficiary") or "").strip() if match else ""

    def _n43_partner_rules(self, journal):
        """Reglas de conciliación activas con socio, de la compañía y del diario (o sin diario restringido)."""
        return self.env["account.reconcile.model"].search([
            ("active", "=", True),
            ("company_id", "=", journal.company_id.id),
            ("mapped_partner_id", "!=", False),
            "|", ("match_journal_ids", "=", False),
            ("match_journal_ids", "in", journal.ids),
        ])

    def _n43_partner_from_beneficiary_mappings(self, beneficiary, models=None):
        """Use native partner-only lines, preserving original condition scopes."""
        self.ensure_one()
        partners = self.env["res.partner"]
        holders = self._n43_account_holders()
        if models is None:
            models = self._n43_partner_rules(self.journal_id)
        for model in models:
            partner = model.mapped_partner_id
            if (
                # Descarta: socio de un titular, de otra compañía, o cuyas condiciones no aplican.
                partner.commercial_partner_id in holders
                or (partner.company_id and partner.company_id != self.company_id)
                or not model._n43_conditions_apply(self, partner)
            ):
                continue
            # El beneficiario coincide con la regla: se añade el socio.
            if model._n43_mapping_matches(beneficiary, beneficiary):
                partners |= partner
        # Solo se devuelve un socio si hay exactamente uno; si hay varios, ninguno.
        return partners if len(partners) == 1 else self.env["res.partner"]

    def _n43_resolved_partner(self, models=None):
        """Resolve a holder only when the beneficiary is unambiguous (INV-N43-02).

        Return a partner recordset, possibly empty. In particular, ambiguity
        must clear the holder rather than select the first mapping by order.
        """
        self.ensure_one()
        partner = self.partner_id
        # No es transferencia saliente: se devuelve el socio actual.
        if not self._n43_is_outgoing_transfer():
            return partner
        # Un socio identificado que no es titular no se toca.
        if partner and partner.commercial_partner_id not in self._n43_account_holders():
            return partner
        if not partner and not self._n43_is_holder_name(self.partner_name):
            return partner
        beneficiary = self._n43_beneficiary_text()
        # Beneficiario sin letras o que es el titular: no se resuelve.
        if not any(char.isalpha() for char in beneficiary) or self._n43_is_holder_name(
            beneficiary
        ):
            return self.env["res.partner"]
        return self._n43_partner_from_beneficiary_mappings(beneficiary, models)

    def _retrieve_partner(self):
        """Odoo 19 writes partner_id directly and supports record batches."""
        # Socio original de cada línea, antes de que el método nativo lo cambie.
        original = {line.id: line.partner_id for line in self}
        result = super()._retrieve_partner()
        # Contexto que desactiva la resolución (usado durante la creación).
        if self.env.context.get("skip_retrieve_partner"):
            return result
        rules = {}
        for line in self:
            explicit = original[line.id]
            if (
                # Socio explícito que no es titular: se conserva tal cual.
                explicit
                and explicit.commercial_partner_id not in line._n43_account_holders()
            ):
                continue
            journal = line.journal_id
            if journal not in rules:
                rules[journal] = self._n43_partner_rules(journal)
            if line._n43_is_outgoing_transfer():
                # Resolución de transferencias salientes.
                resolved = line._n43_resolved_partner(rules[journal])
                if resolved != line.partner_id:
                    line.partner_id = resolved
            elif not line.is_reconciled and not explicit:
                # Resolución por etiqueta legible (solo líneas no conciliadas y sin socio explícito).
                partners, managed = line._n43_readable_label_partners(rules[journal])
                if managed or len(partners) > 1:
                    if (
                        line.partner_id
                        and line.partner_id.commercial_partner_id
                        not in line._n43_account_holders()
                    ):
                        partners |= line.partner_id
                    line.partner_id = partners if len(partners) == 1 else False
        return result

    def _n43_readable_label_partners(self, models=None):
        """Socios que cumplen las reglas legibles para la etiqueta y la nota; devuelve también si alguna regla es gestionada."""
        partners = self.env["res.partner"]
        managed = False
        if models is None:
            models = self._n43_partner_rules(self.journal_id)
        for model in models:
            partner = model.mapped_partner_id
            if (
                (not partner.company_id or partner.company_id == self.company_id)
                and model._n43_conditions_apply(self, partner)
                and model._n43_mapping_matches(self.payment_ref, self.narration)
            ):
                partners |= partner
                managed |= bool(model.n43_match_type)
        return partners, managed
