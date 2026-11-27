from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="consumer")
    active = db.Column(db.Boolean, nullable=False, default=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey("consumers.id", ondelete="SET NULL"), unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    @property
    def is_active(self):
        return self.active

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Consumer(db.Model):
    __tablename__ = "consumers"
    id = db.Column(db.Integer, primary_key=True)
    consumer_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.String(300), nullable=False)
    meter_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="Active")
    registered_at = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    user = db.relationship("User", backref=db.backref("consumer", uselist=False), uselist=False,
                           primaryjoin="Consumer.id == User.consumer_id")
    readings = db.relationship("MeterReading", back_populates="consumer", cascade="all, delete-orphan")
    bills = db.relationship("Bill", back_populates="consumer")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class WaterRate(db.Model):
    __tablename__ = "water_rates"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    effective_from = db.Column(db.Date, nullable=False, index=True)
    basic_charge = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    price_per_cubic_meter = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    minimum_charge = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    late_penalty = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    due_day = db.Column(db.Integer, nullable=False, default=15)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"))


class MeterReading(db.Model):
    __tablename__ = "meter_readings"
    __table_args__ = (db.UniqueConstraint("consumer_id", "billing_period", name="uq_reading_consumer_period"),)
    id = db.Column(db.Integer, primary_key=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey("consumers.id"), nullable=False, index=True)
    previous_reading = db.Column(db.Numeric(12, 3), nullable=False)
    current_reading = db.Column(db.Numeric(12, 3), nullable=False)
    consumption = db.Column(db.Numeric(12, 3), nullable=False)
    reading_date = db.Column(db.Date, nullable=False)
    billing_period = db.Column(db.String(7), nullable=False, index=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    consumer = db.relationship("Consumer", back_populates="readings")


class Bill(db.Model):
    __tablename__ = "bills"
    __table_args__ = (db.UniqueConstraint("consumer_id", "billing_period", name="uq_bill_consumer_period"),)
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey("consumers.id"), nullable=False, index=True)
    reading_id = db.Column(db.Integer, db.ForeignKey("meter_readings.id"), unique=True, nullable=False)
    rate_id = db.Column(db.Integer, db.ForeignKey("water_rates.id"), nullable=False)
    billing_period = db.Column(db.String(7), nullable=False, index=True)
    due_date = db.Column(db.Date, nullable=False)
    consumption = db.Column(db.Numeric(12, 3), nullable=False)
    basic_charge = db.Column(db.Numeric(10, 2), nullable=False)
    consumption_charge = db.Column(db.Numeric(10, 2), nullable=False)
    additional_fees = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    previous_balance = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Unpaid", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    consumer = db.relationship("Consumer", back_populates="bills")
    reading = db.relationship("MeterReading")
    rate = db.relationship("WaterRate")
    payments = db.relationship("Payment", back_populates="bill", cascade="all, delete-orphan")

    @property
    def paid_amount(self):
        return sum((p.amount for p in self.payments), Decimal("0.00"))

    @property
    def balance(self):
        return max(Decimal("0.00"), self.total_amount - self.paid_amount)

    def refresh_status(self, as_of=None):
        as_of = as_of or datetime.utcnow().date()
        if self.balance <= 0:
            self.status = "Paid"
        elif self.paid_amount > 0:
            self.status = "Partially Paid"
        elif self.due_date < as_of:
            self.status = "Overdue"
        else:
            self.status = "Unpaid"


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_date = db.Column(db.Date, nullable=False)
    method = db.Column(db.String(30), nullable=False)
    reference = db.Column(db.String(100))
    received_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    remarks = db.Column(db.String(300))
    bill = db.relationship("Bill", back_populates="payments")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    consumer_id = db.Column(db.Integer, db.ForeignKey("consumers.id"), index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    read_at = db.Column(db.DateTime)


class Announcement(db.Model):
    __tablename__ = "announcements"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    body = db.Column(db.Text, nullable=False)
    published_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


class PaymentConfiguration(db.Model):
    __tablename__ = "payment_configuration"
    id = db.Column(db.Integer, primary_key=True)
    provider = db.Column(db.String(40), nullable=False, default="GCash")
    account_name = db.Column(db.String(120), nullable=False)
    account_reference = db.Column(db.String(120), nullable=False)
    instructions = db.Column(db.String(500))
    qr_filename = db.Column(db.String(120))
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.String(50))
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    user = db.relationship("User")
