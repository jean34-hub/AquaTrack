from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import secrets

from app import db
from app.models import AuditLog, Bill, Consumer, MeterReading, Notification, WaterRate


def money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def active_rate(period):
    first_day = date.fromisoformat(period + "-01")
    # Rates take effect by billing month. Using the month boundary also lets
    # an initial rate entered mid-month cover that month's first bill run.
    next_month = date(first_day.year + (first_day.month == 12),
                      1 if first_day.month == 12 else first_day.month + 1, 1)
    return WaterRate.query.filter(WaterRate.effective_from < next_month)\
        .order_by(WaterRate.effective_from.desc()).first()


def create_reading_and_bill(*, consumer, current, period, reading_date, user):
    """Validate a reading, persist it and calculate a bill using the rate effective for the period."""
    if consumer.status != "Active":
        raise ValueError("This consumer account is inactive.")
    try:
        first_day = date.fromisoformat(period + "-01")
    except ValueError as exc:
        raise ValueError("Billing period must use YYYY-MM format.") from exc
    if first_day.strftime("%Y-%m") != period:
        raise ValueError("Billing period must use YYYY-MM format.")
    if Bill.query.filter_by(consumer_id=consumer.id, billing_period=period).first():
        raise ValueError("A bill already exists for this consumer and period.")
    previous = MeterReading.query.filter_by(consumer_id=consumer.id).order_by(
        MeterReading.reading_date.desc(), MeterReading.id.desc()).first()
    first_reading = previous is None
    prior_value = previous.current_reading if previous else Decimal("0")
    current_value = Decimal(str(current))
    if current_value < prior_value:
        raise ValueError(f"Current reading cannot be less than the previous reading ({prior_value}).")
    rate = active_rate(period)
    if not rate:
        raise ValueError("No active water rate is configured for this billing period.")
    use = current_value - prior_value
    consumption_charge = money(use * rate.price_per_cubic_meter)
    # The first recorded reading establishes the baseline and bills only the
    # measured usage. Basic and minimum charges apply to subsequent periods.
    billed_basic_charge = Decimal("0.00") if first_reading else money(rate.basic_charge)
    subtotal = money(billed_basic_charge + consumption_charge)
    total = subtotal if first_reading else max(subtotal, money(rate.minimum_charge))
    due_day = min(rate.due_day, monthrange(first_day.year, first_day.month)[1])
    due_date = date(first_day.year, first_day.month, due_day)
    if due_date <= first_day:
        due_date = date(first_day.year, first_day.month, monthrange(first_day.year, first_day.month)[1])
    reading = MeterReading(consumer=consumer, previous_reading=prior_value,
        current_reading=current_value, consumption=use, reading_date=reading_date,
        billing_period=period, recorded_by=user.id)
    db.session.add(reading)
    db.session.flush()
    bill = Bill(bill_number=f"AT-{period.replace('-', '')}-{secrets.token_hex(3).upper()}",
        consumer=consumer, reading=reading, rate=rate, billing_period=period,
        due_date=due_date, consumption=use, basic_charge=billed_basic_charge,
        consumption_charge=consumption_charge, total_amount=total)
    db.session.add(bill)
    db.session.add(Notification(consumer_id=consumer.id, title="New water bill",
        message=f"Your {period} bill is {total:.2f}, due {due_date.isoformat()}."))
    db.session.add(AuditLog(user_id=user.id, action="bill_generated", entity_type="Bill",
        entity_id=None, details=f"Generated bill for consumer {consumer.consumer_number}, period {period}."))
    db.session.flush()
    return reading, bill
