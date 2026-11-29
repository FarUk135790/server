# Odoo

[![Build Status](https://runbot.odoo.com/runbot/badge/flat/1/master.svg)](https://runbot.odoo.com/runbot)
[![Tech Doc](https://img.shields.io/badge/master-docs-875A7B.svg?style=flat&colorA=8F8F8F)](https://www.odoo.com/documentation/master)
[![Help](https://img.shields.io/badge/master-help-875A7B.svg?style=flat&colorA=8F8F8F)](https://www.odoo.com/forum/help-1)
[![Nightly Builds](https://img.shields.io/badge/master-nightly-875A7B.svg?style=flat&colorA=8F8F8F)](https://nightly.odoo.com/)

Odoo is a suite of web based open source business apps.

The main Odoo Apps include an [Open Source CRM](https://www.odoo.com/page/crm),
[Website Builder](https://www.odoo.com/app/website),
[eCommerce](https://www.odoo.com/app/ecommerce),
[Warehouse Management](https://www.odoo.com/app/inventory),
[Project Management](https://www.odoo.com/app/project),
[Billing &amp; Accounting](https://www.odoo.com/app/accounting),
[Point of Sale](https://www.odoo.com/app/point-of-sale-shop),
[Human Resources](https://www.odoo.com/app/employees),
[Marketing](https://www.odoo.com/app/social-marketing),
[Manufacturing](https://www.odoo.com/app/manufacturing),
[...](https://www.odoo.com/)

Odoo Apps can be used as stand-alone applications, but they also integrate seamlessly so you get
a full-featured [Open Source ERP](https://www.odoo.com) when you install several Apps.

## Getting started with Odoo

For a standard installation please follow the [Setup instructions](https://www.odoo.com/documentation/master/administration/install/install.html)
from the documentation.

To learn the software, we recommend the [Odoo eLearning](https://www.odoo.com/slides),
or [Scale-up, the business game](https://www.odoo.com/page/scale-up-business-game).
Developers can start with [the developer tutorials](https://www.odoo.com/documentation/master/developer/howtos.html).

## Library Rental module

This repository includes the custom `library_rental` addon in `custom_addons/library_rental`.
It provides models and menus for books, physical copies, members, and loans. Membership numbers
are unique, and books or members with loan history, as well as books with copies, cannot be deleted
until their linked records are removed. Loans are due 14 days after issue; returned loans accrue
a fine of 5 UAH per day when returned late.

### Loan rules and AI review

The Loan model enforces these business rules with `@api.constrains`:

- `_check_active_copy_loan` prevents one physical copy from having two active loans at once. Its
  search excludes the current loan ID so editing an existing loan does not conflict with itself.
  A partial unique database index on `copy_id` for active loans also prevents concurrent requests
  from creating duplicates.
- `_check_due_date_after_loan_date` rejects a due date that is the same as or earlier than the loan
  date.
- `_check_return_date_after_loan_date` rejects an actual return date earlier than the loan date.

The loan term is **14 days** (`_LOAN_PERIOD_DAYS`), and the late fee is **5 UAH per overdue day**
(`_FINE_PER_DAY`). `due_date` is stored and depends on `loan_date`; `fine_amount` is stored and
depends on both `due_date` and `return_date`. `is_overdue` is intentionally not stored because it
is used only for dynamic list decoration.

During manual AI review, both stored fields had complete `@api.depends` declarations and
`store=True`; no missing dependency or storage flag needed fixing. The manual cleanup was to move
the 14-day term and daily fine into named constants and remove explicit `due_date` values from demo
loans so the computed field remains the single source of truth. The `copy_id` onchange only warns;
the server-side constraint provides a clear validation message, while the database index closes the
race between simultaneous saves.

Install the addon into an existing database from the repository root:

```shell
python odoo-bin -c odoo.conf -d YOUR_DATABASE -i library_rental
```

For an already installed addon, use `-u library_rental` instead of `-i` to apply updates.
Demo data (4 books, 8 copies, 3 members, and 4 loans) is loaded when demo data is enabled.

To open an Odoo shell for the database:

```shell
python odoo-bin shell -c odoo.conf -d YOUR_DATABASE
```

For example, list the demo books with `env['library.book'].search([]).mapped('name')`.

### Library access groups and security

The module defines two groups in the **Бібліотека** category:

- **Бібліотекар** (`library_rental.group_library_librarian`) administers books, copies, members,
  and loans.
- **Читач** (`library_rental.group_library_reader`) can only read books, copies, and loans.
  The reader has no access to member cards.

Access rights matrix:

| Модель | Бібліотекар | Читач |
|---|---:|---:|
| `library.book` | read/write/create/unlink | read only |
| `library.copy` | read/write/create/unlink | read only |
| `library.member` | read/write/create/unlink | no access |
| `library.loan` | read/write/create/unlink | read only |

A group-specific record rule limits loans for readers with
`[('member_id.user_id', '=', user.id)]`. It is assigned explicitly to
`library_rental.group_library_reader`, so it is not global and does not restrict librarians or
administrators. A member card is linked to an Odoo user through `library.member.user_id`; the
field is optional because existing readers may not have a linked user, and `user_id` is unique in
the database so one Odoo user cannot belong to several library members.

To test as a reader:

1. Create or select a user and assign only the **Читач** group.
2. Open or create the corresponding `library.member` record and set its **User** (`user_id`) to
   that Odoo user.
3. Sign in as the reader.
4. Confirm that only **Мої видачі** is available under Library.
5. Confirm that the loan list contains only loans whose `member_id.user_id` equals the reader.
6. Try direct URLs for a loan owned by somebody else, a book, a copy, or a member card; access
   must be denied where the model or record is outside the reader permissions.
7. Sign in as a librarian or administrator and confirm that all loans remain visible.

If a reader form or list raises an access error for `member_id`, `member_name`, or
`membership_number`, remove those fields or their containing group from the reader-visible loan
view. Do not grant `library.member` read access to readers if the purpose is to protect other
members' cards. Keep the member details visible only to the librarian group.

## Security

If you believe you have found a security issue, check our [Responsible Disclosure page](https://www.odoo.com/security-report)
for details and get in touch with us via email.
