{
    'name': 'Library Rental',
    'version': '19.0.1.0.0',
    'category': 'Services',
    'depends': ['base', 'web'],
    'data': [
        'security/library_security.xml',
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/book_views.xml',
        'views/member_views.xml',
        'views/return_wizard_views.xml',
        'views/loan_views.xml',
        'report/report_member_loan_history.xml',
    ],
    'demo': [
        'demo/library_demo.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}