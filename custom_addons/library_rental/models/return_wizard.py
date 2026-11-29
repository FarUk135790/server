from odoo import fields, models


class LibraryReturnWizard(models.TransientModel):
    _name = 'library.return.wizard'
    _description = 'Library Book Return Wizard'

    loan_id = fields.Many2one(
        'library.loan',
        required=True,
    )
    condition_on_return = fields.Selection(
        [
            ('new', 'Новий'),
            ('good', 'Добрий'),
            ('damaged', 'Пошкоджений'),
        ],
        required=True,
    )
    notes = fields.Text()

    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        loan_id = self.env.context.get('default_loan_id')
        if not loan_id:
            loan_id = self.env.context.get('active_id')

        if loan_id:
            loan = self.env['library.loan'].browse(loan_id)
            if loan.exists():
                defaults['loan_id'] = loan.id
                defaults['condition_on_return'] = loan.copy_id.condition

        return defaults

    def action_confirm(self):
        self.ensure_one()
        loan = self.loan_id

        if not loan or loan.state != 'active':
            from odoo.exceptions import UserError
            raise UserError('Повернути можна лише активну видачу.')

        return_date = fields.Date.today()
        loan.write({
            'state': 'returned',
            'return_date': return_date,
        })
        loan.copy_id.write({
            'condition': self.condition_on_return,
        })
        loan._compute_fine_amount()

        return {'type': 'ir.actions.act_window_close'}
