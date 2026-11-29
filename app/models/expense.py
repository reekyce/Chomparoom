from datetime import date, datetime, timezone
from decimal import Decimal
from app.extensions import db


class Expense(db.Model):
    __tablename__ = "expenses"

    expense_id = db.Column(db.Integer, primary_key=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    description = db.Column(db.String(180), nullable=False)
    amount_usd = db.Column(db.Numeric(12, 2), nullable=False)
    expense_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    note = db.Column(db.Text)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    owner = db.relationship("User", foreign_keys=[created_by])
    recorder = db.relationship("User", foreign_keys=[recorded_by])

    def __repr__(self):
        return f"<Expense {self.expense_id}: {self.category}>"
