"""Extensión de hr.payslip.line: socio de los apuntes de nómina de empleados, sueldos y autoridades."""
from odoo import models
from odoo.exceptions import UserError


from .policy import accounts


class HrPayslipLine(models.Model):
    """Extiende hr.payslip.line para asignar el empleado o el registro de contribución como socio de cada apunte."""
    _inherit = "hr.payslip.line"

    def _get_partner_id(self, credit_account):
        """Use the current payslip employee for salary-related entries.

        Apply the payslip company's mapping (BR-NOM-01). Exact authority
        credits require a contribution register. Employee payable credits
        and taxable salary debits use prefixes and require a contact.
        Withholdings with a tax use the employee, like their taxable base.
        Delegate unrelated accounts to OCA.
        """
        self.ensure_one()

        # Compañía de la nómina: las cuentas se leen en ese contexto.
        company = self.slip_id.company_id
        # Regla salarial en la compañía correcta.
        rule = self.salary_rule_id.with_company(company)

        # Cuenta del apunte (haber o debe).
        account = rule.account_credit if credit_account else rule.account_debit

        # Código de cuenta (vacío si no hay).
        code = account.code or ""
        # Cuentas configuradas para autoridades, empleados y sueldos.
        mapping = accounts(company)

        # Haber a Hacienda o Seguridad Social: el socio es el del registro de contribución.
        if credit_account and code in mapping["authorities"]:
            # Registro de contribución de la regla.
            register = rule.register_id

            if (
                not register
                or (register.company_id and register.company_id != company)
                # Sin registro válido o sin contacto asignado no se puede contabilizar.
                or not register.partner_id
            ):
                raise UserError(
                    self.env._(
                        "La regla %s necesita un registro "
                        "de contribución válido con contacto asignado.",
                        rule.code,
                    )
                )

            # Las retenciones con impuesto llevan al empleado, como su base: el modelo 111
            # cuenta los perceptores por los contactos distintos de base y cuota.
            if not rule.account_tax_id:
                # Socio del registro (la autoridad).
                return register.partner_id.id

        # Haber a cuenta de empleado (465) de tipo pagable o corriente.
        is_employee_payable = (
            credit_account
            and code.startswith(tuple(mapping["employee"]))
            and account.account_type
            in (
                "liability_payable",
                "liability_current",
            )
        )

        # Debe a cuenta de sueldos (640) de una regla con impuesto.
        is_taxable_salary = (
            not credit_account and code.startswith(tuple(mapping["salary"])) and bool(rule.tax_line_ids)
        )

        # Haber a una cuenta de autoridad con impuesto: retención de IRPF del empleado.
        is_withholding = (
            credit_account
            and code in mapping["authorities"]
            and bool(rule.account_tax_id)
        )

        if is_employee_payable or is_taxable_salary or is_withholding:
            # Empleado de la nómina.
            employee = self.slip_id.employee_id

            partner = (
                # Contacto de trabajo del empleado; si no hay, el titular de su cuenta bancaria principal.
                employee.work_contact_id or employee.primary_bank_account_id.partner_id
            )

            if not partner:
                raise UserError(
                    self.env._(
                        "El empleado %s no tiene contacto asociado "
                        "para contabilizar la nómina.",
                        employee.name,
                    )
                )

            return partner.id

        # Resto de cuentas: comportamiento nativo de OCA.
        return super()._get_partner_id(credit_account)
