import datetime
import logging

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_LOAN_PERIOD_DAYS = 14
_FINE_PER_DAY = 5
_logger = logging.getLogger(__name__)


class Loan(models.Model):
    _name = 'library.loan'
    _description = 'Library Loan'

    copy_id = fields.Many2one(
        'library.copy',
        required=True,
        ondelete='restrict',
    )
    member_id = fields.Many2one(
        'library.member',
        required=True,
        ondelete='restrict',
    )
    loan_date = fields.Date(default=fields.Date.today)
    due_date = fields.Date(
        compute='_compute_due_date',
        store=True,
    )
    return_date = fields.Date()
    fine_amount = fields.Float(
        compute='_compute_fine_amount',
        store=True,
    )
    is_overdue = fields.Boolean(compute='_compute_is_overdue')
    state = fields.Selection(
        [
            ('active', 'Активна'),
            ('returned', 'Повернена'),
        ],
        default='active',
        required=True,
    )

    _unique_active_copy_loan = models.UniqueIndex(
        "(copy_id) WHERE (state = 'active')",
        _('Цей примірник уже має іншу активну видачу.'),
    )

    copy_inventory_number = fields.Char(
        related='copy_id.inventory_number',
        readonly=True,
    )
    copy_condition = fields.Selection(
        related='copy_id.condition',
        readonly=True,
    )
    book_id = fields.Many2one(
        related='copy_id.book_id',
        readonly=True,
    )
    book_author = fields.Char(
        related='copy_id.book_id.author',
        readonly=True,
    )
    book_isbn = fields.Char(
        related='copy_id.book_id.isbn',
        readonly=True,
    )
    book_publish_year = fields.Integer(
        related='copy_id.book_id.publish_year',
        readonly=True,
    )
    member_name = fields.Char(
        related='member_id.name',
        readonly=True,
    )
    membership_number = fields.Char(
        related='member_id.membership_number',
        readonly=True,
    )

    @api.depends('loan_date')
    def _compute_due_date(self):
        for loan in self:
            loan.due_date = (
                loan.loan_date + datetime.timedelta(days=_LOAN_PERIOD_DAYS)
                if loan.loan_date
                else False
            )

    @api.depends('due_date', 'return_date', 'state')
    def _compute_fine_amount(self):
        today = fields.Date.today()
        for loan in self:
            if loan.state == 'returned' and loan.return_date and loan.due_date and loan.return_date > loan.due_date:
                late_days = (loan.return_date - loan.due_date).days
                loan.fine_amount = late_days * _FINE_PER_DAY
            elif loan.state == 'active' and loan.due_date and today > loan.due_date:
                late_days = (today - loan.due_date).days
                loan.fine_amount = late_days * _FINE_PER_DAY
            else:
                loan.fine_amount = 0.0

    @api.depends('state', 'due_date')
    def _compute_is_overdue(self):
        today = fields.Date.today()
        for loan in self:
            loan.is_overdue = bool(
                loan.state == 'active'
                and loan.due_date
                and loan.due_date < today
            )

    @api.model
    def _cron_check_overdue_loans(self):
        today = fields.Date.today()
        overdue_loans = self.search([
            ('state', '=', 'active'),
            ('due_date', '<', today),
        ])
        processed = 0
        errors = 0

        _logger.info(
            'Library overdue-loan check started: %s record(s)',
            len(overdue_loans),
        )

        for loan in overdue_loans:
            try:
                loan.invalidate_recordset(['fine_amount', 'is_overdue'])
                fine_amount = loan.fine_amount
                overdue = loan.is_overdue
                _logger.info(
                    'Overdue loan id=%s copy=%s member=%s due=%s overdue=%s fine=%s',
                    loan.id,
                    loan.copy_id.inventory_number,
                    loan.member_id.name,
                    loan.due_date,
                    overdue,
                    fine_amount,
                )
                processed += 1
            except Exception:
                errors += 1
                _logger.exception(
                    'Failed to process overdue library loan id=%s',
                    loan.id,
                )

        _logger.info(
            'Library overdue-loan check finished: processed=%s errors=%s',
            processed,
            errors,
        )
        return {
            'processed': processed,
            'errors': errors,
        }

    @api.onchange('copy_id')
    def _onchange_copy_id(self):
        copy_id = self.copy_id._origin.id
        if not copy_id:
            return

        domain = [
            ('copy_id', '=', copy_id),
            ('state', '=', 'active'),
        ]
        if self._origin.id:
            domain.append(('id', '!=', self._origin.id))

        if self.search_count(domain):
            return {
                'warning': {
                    'title': _('Copy already on loan'),
                    'message': _('This copy already has an active loan.'),
                },
            }

    @api.constrains('copy_id', 'state')
    def _check_active_copy_loan(self):
        for loan in self:
            if loan.state != 'active' or not loan.copy_id:
                continue
            duplicate = self.search_count([
                ('id', '!=', loan.id),
                ('copy_id', '=', loan.copy_id.id),
                ('state', '=', 'active'),
            ])
            if duplicate:
                raise ValidationError(
                    _('Цей примірник уже має іншу активну видачу.')
                )

    @api.constrains('loan_date', 'due_date')
    def _check_due_date_after_loan_date(self):
        for loan in self:
            if loan.loan_date and loan.due_date and loan.due_date <= loan.loan_date:
                raise ValidationError(
                    _('Дата повернення має бути пізніше дати видачі.')
                )

    @api.constrains('loan_date', 'return_date')
    def _check_return_date_after_loan_date(self):
        for loan in self:
            if loan.loan_date and loan.return_date and loan.return_date < loan.loan_date:
                raise ValidationError(
                    _('Фактична дата повернення не може бути раніше дати видачі.')
                )
