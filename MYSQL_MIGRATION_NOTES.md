# Room Rental database upgrade notes

The project keeps SQLite as its local default so the existing database continues to work. To use MySQL 8, install the added `PyMySQL` dependency and set `DATABASE_URL` in `.env`:

```dotenv
DATABASE_URL=mysql+pymysql://USERNAME:PASSWORD@localhost/room_rental?charset=utf8mb4
```

Do not point the application at a production database and run `db.create_all()` as a migration strategy. Back up the database first, configure the target database, then generate and review an Alembic migration:

```bash
pip install -r requirements.txt
flask --app run.py db migrate -m "add financial and room transfer foundation"
flask --app run.py db upgrade
```

Review the generated migration before applying it. Existing records need a data migration plan, especially for new non-null columns and the currency fields.

## Added schema foundation

- `expenses`: operator-owned business expenses.
- `system_settings`: exchange rate, grace period, late fee and default recurring fees.
- `audit_logs`: user actions and before/after JSON snapshots.
- `room_transfers`: old/new room, closing readings, utility charge and optional prorated rent adjustment.
- `meter_readings`: historical meter readings linked to bookings and invoices.
- `deposit_transactions`: received, deducted, refunded and transferred deposit movements.

Existing models were extended with booking deposit/recurring-fee fields and invoice/payment-transaction currency snapshot fields. Existing `Payment` remains the invoice record and `PaymentTransaction` remains the actual payment transaction model.

## Transfer calculation rule

When enabled and `remaining_days > 0`:

```text
rent_adjustment = ((new_room.monthly_rent - old_room.monthly_rent) / 30) * remaining_days
```

Store the calculated amount and the inputs in `room_transfers`. A transfer workflow must create the history row, update the booking room, update both room statuses, and create any transfer invoice in one database transaction. Roll back all changes if any step fails.

## Important implementation note

These are additive model changes only. Route workflows, UI controls, scheduler jobs, and a reviewed Alembic migration still need implementation and testing. No existing SQLite data has been modified by this update.
