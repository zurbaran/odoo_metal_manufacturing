"""Extensión de hr.payslip: validación de nóminas de alternancia y normalización de etiquetas fiscales."""
from calendar import monthrange

from odoo import _, fields, models
from odoo.exceptions import UserError


from .policy import policy


class HrPayslip(models.Model):
    """Extiende hr.payslip con la validación de nóminas de alternancia 2026 y el tratamiento de etiquetas fiscales."""
    _inherit = "hr.payslip"

    # Marca que la nómina ha superado las validaciones de alternancia (no se copia al duplicar).
    alternance_checked = fields.Boolean(copy=False, readonly=True)
    # Índice único en base de datos: impide dos nóminas confirmadas de alternancia para el mismo contrato y mes.
    _unique_confirmed_alternance = models.UniqueIndex(
        "(company_id, employee_id, contract_id, date_from) "
        "WHERE alternance_checked AND state = 'done' AND credit_note IS NOT TRUE",
        "Ya existe una nómina de alternancia para este contrato y mes.",
    )

    def _get_tax_details(self, line):
        """Normalize fiscal tags returned by OCA payroll_account.

        Supports both OCA recordsets and valid Odoo Many2many commands.
        Base tags that only belong to refunds are dropped (BR-NOM-03).
        """
        # En OCA 19 las reglas usan cuentas dependientes de la compañía: se ejecuta en esa compañía.
        # Rules use company-dependent accounts in the OCA 19.0 migration.
        company = line.slip_id.company_id
        # Llama al método nativo de OCA en el contexto de la compañía de la nómina.
        tax_ids, tags, repartition_id = super(
            HrPayslip, self.with_company(company)
        )._get_tax_details(line.with_company(company))

        # Sin etiquetas fiscales no hay nada que normalizar.
        if not tags:
            return tax_ids, tags, repartition_id

        # Recordset: se toman sus ids.
        if hasattr(tags, "ids"):
            tag_ids = tags.ids
        # Lista de registros: se extraen sus ids.
        elif isinstance(tags, (list, tuple)) and tags and hasattr(tags[0], "id"):
            tag_ids = [tag.id for tag in tags]
        else:
            # Ya es un comando ORM válido: se devuelve sin cambios.
            # Already in a supported ORM command format.
            return tax_ids, tags, repartition_id

        # OCA busca las etiquetas de la base sin filtrar por tipo de documento y
        # añade también las de rectificativa (p. ej. +mod111[02] y -mod111[02]).
        # Se retiran las exclusivas de rectificativa; los abonos de nómina ya
        # invierten el importe y OCA usa siempre el reparto de factura en la cuota.
        taxes = line.with_company(company).salary_rule_id.tax_line_ids.account_tax_id
        invoice_tags = taxes.invoice_repartition_line_ids.tag_ids
        refund_base_tags = taxes.refund_repartition_line_ids.filtered(
            lambda rep: rep.repartition_type == "base"
        ).tag_ids
        refund_only = set((refund_base_tags - invoice_tags).ids)
        tag_ids = [tag_id for tag_id in tag_ids if tag_id not in refund_only]

        # Sustituye las etiquetas por un comando (6, 0, ids): reemplaza el conjunto completo.
        return tax_ids, [(6, 0, tag_ids)], repartition_id

    def action_payslip_done(self):
        """Protect alternance payslips from empty or invalid posting."""

        for record in self:
            # Política de la estructura de la nómina.
            config = policy(record.company_id, record.struct_id.code)
            # Sin política: se usa el flujo nativo de Odoo/OCA.
            if config is None:
                super(
                    HrPayslip, record.with_company(record.company_id)
                ).action_payslip_done()
                continue

            # Códigos que la nómina debe tener, incluidos bruto y neto.
            required_codes = set(config["required"]) | {config["gross"], config["net"]}
            slip = record.with_company(record.company_id)
            contract = slip.contract_id

            # Solo se confirman nóminas en borrador o en verificación.
            if slip.state not in ("draft", "verify"):
                raise UserError(_("La nómina no está pendiente de confirmación."))

            # Una nómina con asiento ya contabilizado no se vuelve a contabilizar.
            if slip.move_id:
                raise UserError(_("La nómina ya tiene un asiento contable."))

            # El contrato debe existir y ser de la misma compañía.
            if not contract or contract.company_id != slip.company_id:
                raise UserError(_("Contrato o compañía incorrectos."))

            # El contrato debe ser del empleado de la nómina.
            if contract.employee_id != slip.employee_id:
                raise UserError(_("El empleado no coincide con el contrato."))

            if not slip.date_from or not slip.date_to:
                raise UserError(_("La nómina necesita un período válido."))

            # El inicio no puede ser posterior al fin.
            if slip.date_from > slip.date_to:
                raise UserError(_("Las fechas de la nómina son incorrectas."))

            # La bonificación fija se ha
            # validado únicamente para meses completos.
            # Último día del mes de inicio (para exigir mensualidad completa).
            last_day = monthrange(
                slip.date_from.year,
                slip.date_from.month,
            )[1]

            if (
                # Solo mensualidades completas: día 1 a último día del mismo mes y año.
                slip.date_from.day != 1
                or slip.date_from.month != slip.date_to.month
                or slip.date_from.year != slip.date_to.year
                or slip.date_to.day != last_day
            ):
                raise UserError(
                    _(
                        "La bonificación del trabajador "
                        "solo está validada para mensualidades completas. "
                        "Revisar los períodos parciales antes de confirmar."
                    )
                )

            # Solo se procesan nóminas del ejercicio para el que está validada la política.
            if slip.date_from.year != config["year"]:
                raise UserError(
                    _(
                        "Las reglas de formación en alternancia "
                        "no están validadas para este ejercicio. "
                        "Revisar cuotas y bonificaciones antes "
                        "de procesar nóminas de otro ejercicio."
                    )
                )

            if (
                not contract.contract_date_start
                # El período no puede empezar antes del contrato ni acabar después de su fin.
                or slip.date_from < contract.contract_date_start
                or (
                    contract.contract_date_end
                    and slip.date_to > contract.contract_date_end
                )
            ):
                raise UserError(
                    _("El período de nómina está fuera de las fechas del contrato.")
                )

            # El diario debe pertenecer a la misma compañía.
            if slip.journal_id.company_id != slip.company_id:
                raise UserError(_("El diario de nóminas pertenece a otra compañía."))

            # Las nóminas normales no pueden solaparse con otra confirmada del mismo contrato.
            if not slip.credit_note:
                # Cuenta nóminas confirmadas que solapan el período.
                duplicates = self.search_count(
                    [
                        ("id", "!=", slip.id),
                        ("company_id", "=", slip.company_id.id),
                        ("employee_id", "=", slip.employee_id.id),
                        ("contract_id", "=", contract.id),
                        ("credit_note", "=", False),
                        ("state", "=", "done"),
                        ("date_from", "<=", slip.date_to),
                        ("date_to", ">=", slip.date_from),
                    ]
                )

                if duplicates:
                    raise UserError(
                        _(
                            "Ya existe una nómina confirmada "
                            "para este empleado y período."
                        )
                    )

            # Calcular jornadas cuando todavía no están registradas.
            # Calcula las jornadas solo si aún no existen.
            if not slip.worked_days_line_ids:
                worked = slip.get_worked_day_lines(
                    contract, slip.date_from, slip.date_to
                )

                slip.write({"worked_days_line_ids": [(0, 0, row) for row in worked]})

            # Jornadas trabajadas con código WORK100 (retribuidas).
            regular_days = slip.worked_days_line_ids.filtered(
                lambda line: line.code == "WORK100"
            )

            # Debe haber exactamente una línea WORK100 con días positivos.
            if len(regular_days) != 1 or regular_days.number_of_days <= 0:
                raise UserError(
                    _("No se han calculado jornadas retribuidas WORK100 válidas.")
                )

            # Recalcula antes de validar para no contabilizar importes antiguos.
            # Como en OCA, se conservan las líneas en los abonos (contexto) y
            # si el ajuste "prevent_compute_on_confirm" está activo.
            keep_lines = (
                self.env.context.get("without_compute_sheet")
                or slip.prevent_compute_on_confirm
            )
            if not slip.line_ids or not keep_lines:
                slip.compute_sheet()

            current_codes = set(slip.line_ids.mapped("code"))
            # Códigos requeridos que faltan.
            missing = required_codes - current_codes

            if missing:
                raise UserError(
                    _("Faltan reglas salariales: ") + ", ".join(sorted(missing))
                )

            # Sin códigos repetidos (cada regla aparece una vez).
            if len(current_codes) != len(slip.line_ids):
                raise UserError(_("La nómina contiene códigos salariales duplicados."))

            # Totales por código.
            totals = {line.code: line.total for line in slip.line_ids}

            # Bruto y neto deben ser positivos.
            if totals[config["gross"]] <= 0 or totals[config["net"]] <= 0:
                raise UserError(
                    _(
                        "El bruto o neto de la nómina "
                        "no es válido para confirmación automática."
                    )
                )

            # Marca la nómina como validada antes de contabilizar.
            slip.alternance_checked = True
            # OCA genera y publica el asiento contable.
            # OCA payroll_account genera y publica el asiento.
            # Se impide que OCA vuelva a calcular una nómina
            # que ya ha superado nuestras validaciones.
            super(
                HrPayslip,
                # Contexto que impide a OCA recalcular la nómina ya validada.
                slip.with_context(without_compute_sheet=True),
            ).action_payslip_done()

        return True
