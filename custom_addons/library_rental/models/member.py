from odoo import fields, models


class Member(models.Model):
    _name = 'library.member'
    _description = 'Library Member'

    name = fields.Char(required=True)
    membership_number = fields.Char(required=True)
    user_id = fields.Many2one(
        'res.users',
        ondelete='set null',
    )

    _membership_number_unique = models.Constraint(
        'unique(membership_number)',
        'Membership numbers must be unique.',
    )
    _library_member_user_unique = models.Constraint(
        'unique(user_id)',
        'An Odoo user can be linked to only one library member.',
    )
