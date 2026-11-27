import csv
import io
import os
import secrets
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, Response, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from app import db
from app.models import (Announcement, AuditLog, Bill, Consumer, MeterReading,
                        Notification, Payment, PaymentConfiguration, User, WaterRate)
from app.services.billing import create_reading_and_bill
from app.services.email import send_bill_statement

bp = Blueprint("admin", __name__)


def admin_required(view):
    from functools import wraps
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            flash("Administrator access is required.", "danger")
            return redirect(url_for("main.index"))
        return view(*args, **kwargs)
    return wrapped


def record(action, entity, entity_id=None, details=None):
    db.session.add(AuditLog(user_id=current_user.id, action=action, entity_type=entity,
                            entity_id=str(entity_id) if entity_id else None, details=details))


def new_payment_reference():
    while True:
        reference = f"AT-PAY-{date.today():%Y%m%d}-{secrets.token_hex(4).upper()}"
        if not Payment.query.filter_by(reference=reference).first():
            return reference


@bp.get("/")
@admin_required
def dashboard():
    period = request.args.get("period", date.today().strftime("%Y-%m"))
    bills = Bill.query.filter_by(billing_period=period).all()
    for bill in bills:
        bill.refresh_status()
    db.session.commit()
    outstanding = sum((b.balance for b in bills), Decimal("0.00"))
    collected = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).join(Bill).filter(Bill.billing_period == period).scalar()
    month_rows = db.session.query(Bill.billing_period, func.coalesce(func.sum(Bill.consumption), 0),
                                  func.coalesce(func.sum(Bill.total_amount), 0)).group_by(Bill.billing_period).order_by(Bill.billing_period).all()
    recent_payments = Payment.query.order_by(Payment.payment_date.desc(), Payment.id.desc()).limit(7).all()
    recent_readings = MeterReading.query.order_by(MeterReading.reading_date.desc(), MeterReading.id.desc()).limit(7).all()
    return render_template("admin_dashboard.html", period=period,
        consumer_count=Consumer.query.count(), active_connections=Consumer.query.filter_by(status="Active").count(),
        consumption=sum((b.consumption for b in bills), Decimal("0")), bill_count=len(bills),
        collected=collected, outstanding=outstanding,
        unpaid_count=sum(1 for b in bills if b.status in ("Unpaid", "Partially Paid")),
        overdue_count=sum(1 for b in bills if b.status == "Overdue"), months=[r[0] for r in month_rows],
        usages=[float(r[1]) for r in month_rows], revenues=[float(r[2]) for r in month_rows],
        recent_payments=recent_payments, recent_readings=recent_readings)


@bp.route("/consumers", methods=["GET", "POST"])
@admin_required
def consumers():
    if request.method == "POST":
        try:
            consumer = Consumer(consumer_number=request.form["consumer_number"].strip(),
                first_name=request.form["first_name"].strip(), last_name=request.form["last_name"].strip(),
                phone=request.form["phone"].strip(), email=request.form.get("email", "").strip() or None,
                address=request.form["address"].strip(), meter_number=request.form["meter_number"].strip(),
                status=request.form.get("status", "Active"))
            if not all((consumer.consumer_number, consumer.first_name, consumer.last_name, consumer.phone, consumer.address, consumer.meter_number)):
                raise ValueError("Complete all required consumer fields.")
            db.session.add(consumer)
            db.session.flush()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if username or password:
                if not username or len(password) < 12 or User.query.filter_by(username=username).first():
                    raise ValueError("Portal login needs a unique username and password of at least 12 characters.")
                user = User(username=username, role="consumer", consumer_id=consumer.id, active=True)
                user.set_password(password)
                db.session.add(user)
            record("consumer_registered", "Consumer", consumer.id, consumer.consumer_number)
            db.session.commit()
            flash("Consumer saved.", "success")
            return redirect(url_for("admin.consumers"))
        except (KeyError, ValueError) as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except Exception:
            db.session.rollback()
            flash("Could not save consumer. Check that the consumer ID and meter number are unique.", "danger")
    search = request.args.get("q", "").strip()
    query = Consumer.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Consumer.consumer_number.ilike(pattern), Consumer.first_name.ilike(pattern),
                                 Consumer.last_name.ilike(pattern), Consumer.meter_number.ilike(pattern)))
    return render_template("consumers.html", consumers=query.order_by(Consumer.last_name).all(), search=search)


@bp.post("/consumers/<int:consumer_id>/toggle")
@admin_required
def toggle_consumer(consumer_id):
    consumer = Consumer.query.get_or_404(consumer_id)
    consumer.status = "Inactive" if consumer.status == "Active" else "Active"
    if consumer.user:
        consumer.user.active = consumer.status == "Active"
    record("consumer_status_changed", "Consumer", consumer.id, consumer.status)
    db.session.commit()
    flash(f"{consumer.full_name} is now {consumer.status.lower()}.", "success")
    return redirect(url_for("admin.consumers"))


@bp.route("/readings", methods=["GET", "POST"])
@admin_required
def readings():
    if request.method == "POST":
        try:
            consumer = db.session.get(Consumer, int(request.form["consumer_id"]))
            if not consumer:
                raise ValueError("Choose a valid consumer.")
            reading_date = date.fromisoformat(request.form["reading_date"])
            reading, bill = create_reading_and_bill(consumer=consumer, current=request.form["current_reading"],
                period=request.form["billing_period"], reading_date=reading_date, user=current_user)
            record("meter_reading_created", "MeterReading", reading.id, f"{consumer.consumer_number}: {reading.consumption} m³")
            db.session.commit()
            try:
                sent, reason = send_bill_statement(bill)
                if sent:
                    flash(f"Bill {bill.bill_number} generated and emailed to the consumer.", "success")
                else:
                    flash(f"Bill {bill.bill_number} was generated, but email was not sent because {reason}.", "warning")
            except Exception:
                current_app.logger.exception("Could not email bill %s", bill.bill_number)
                flash(f"Bill {bill.bill_number} was generated, but email delivery failed. Check the server log and SMTP settings.", "warning")
            return redirect(url_for("admin.readings"))
        except (ValueError, KeyError, InvalidOperation) as exc:
            db.session.rollback()
            flash(str(exc) or "Check the reading values.", "danger")
    latest = MeterReading.query.order_by(MeterReading.reading_date.desc(), MeterReading.id.desc()).limit(40).all()
    consumer_list = Consumer.query.filter_by(status="Active").order_by(Consumer.last_name).all()
    previous_by_consumer = {}
    for consumer in consumer_list:
        previous_by_consumer[consumer.id] = MeterReading.query.filter_by(consumer_id=consumer.id).order_by(
            MeterReading.reading_date.desc(), MeterReading.id.desc()).first()
    return render_template("readings.html", consumers=consumer_list, previous_by_consumer=previous_by_consumer,
                           readings=latest, today=date.today().isoformat(), period=date.today().strftime("%Y-%m"))


@bp.get("/bills")
@admin_required
def bills():
    period = request.args.get("period", "")
    query = Bill.query
    if period:
        query = query.filter_by(billing_period=period)
    rows = query.order_by(Bill.due_date.desc()).all()
    for bill in rows:
        bill.refresh_status()
    db.session.commit()
    return render_template("bills.html", bills=rows, period=period)


@bp.route("/payments", methods=["GET", "POST"])
@admin_required
def payments():
    if request.method == "POST":
        try:
            bill = db.session.get(Bill, int(request.form["bill_id"]))
            amount = Decimal(request.form["amount"])
            if not bill or amount <= 0 or amount > bill.balance:
                raise ValueError("Payment must be positive and cannot exceed the remaining bill balance.")
            payment = Payment(bill=bill, amount=amount, payment_date=date.fromisoformat(request.form["payment_date"]),
                method=request.form["method"], reference=new_payment_reference(),
                received_by=current_user.id, remarks=request.form.get("remarks", "").strip() or None)
            db.session.add(payment)
            db.session.flush()
            bill.refresh_status()
            db.session.add(Notification(consumer_id=bill.consumer_id, title="Payment recorded",
                message=f"A payment of ₱{amount:.2f} was recorded for bill {bill.bill_number}. Remaining balance: ₱{bill.balance:.2f}."))
            record("payment_recorded", "Payment", payment.id, f"Bill {bill.bill_number}: ₱{amount:.2f}")
            db.session.commit()
            return redirect(url_for("admin.receipt", payment_id=payment.id))
        except (KeyError, ValueError, InvalidOperation) as exc:
            db.session.rollback()
            flash(str(exc) or "Check the payment details.", "danger")
    open_bills = Bill.query.filter(Bill.status != "Paid").order_by(Bill.due_date).all()
    for bill in open_bills:
        bill.refresh_status()
    db.session.commit()
    recent = Payment.query.order_by(Payment.payment_date.desc(), Payment.id.desc()).limit(50).all()
    return render_template("payments.html", bills=open_bills, payments=recent, today=date.today().isoformat())


@bp.route("/payment-settings", methods=["GET", "POST"])
@admin_required
def payment_settings():
    config = PaymentConfiguration.query.first()
    if request.method == "POST":
        provider = request.form.get("provider", "").strip()
        account_name = request.form.get("account_name", "").strip()
        account_reference = request.form.get("account_reference", "").strip()
        instructions = request.form.get("instructions", "").strip() or None
        if not provider or not account_name or not account_reference:
            flash("Choose a provider and enter the receiving account name and number/reference.", "danger")
            return render_template("payment_settings.html", config=config)
        qr_file = request.files.get("qr_image")
        new_filename = None
        if qr_file and qr_file.filename:
            try:
                header = qr_file.stream.read(12)
                image_formats = {
                    "PNG": header.startswith(b"\x89PNG\r\n\x1a\n"),
                    "JPEG": header.startswith(b"\xff\xd8\xff"),
                    "WEBP": header.startswith(b"RIFF") and header[8:12] == b"WEBP",
                }
                image_format = next((name for name, valid in image_formats.items() if valid), None)
                if not image_format:
                    raise ValueError("Upload the payment QR as a PNG, JPG, or WEBP image.")
                extension = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}[image_format]
                new_filename = f"{secrets.token_hex(16)}{extension}"
                upload_dir = os.path.join(current_app.instance_path, "payment_qr")
                os.makedirs(upload_dir, exist_ok=True)
                qr_file.stream.seek(0)
                qr_file.save(os.path.join(upload_dir, new_filename))
            except (OSError, ValueError):
                flash("The QR image could not be read. Upload a valid PNG, JPG, or WEBP image (maximum 2 MB).", "danger")
                return render_template("payment_settings.html", config=config)
        if not config:
            config = PaymentConfiguration(updated_by=current_user.id)
            db.session.add(config)
        config.provider = provider
        config.account_name = account_name
        config.account_reference = account_reference
        config.instructions = instructions
        config.enabled = request.form.get("enabled") == "on"
        config.updated_by = current_user.id
        if new_filename:
            config.qr_filename = new_filename
        record("payment_configuration_changed", "PaymentConfiguration", config.id,
               f"Payment instructions for {provider} updated.")
        try:
            db.session.commit()
            flash("Consumer payment instructions saved.", "success")
            return redirect(url_for("admin.payment_settings"))
        except Exception:
            db.session.rollback()
            flash("Could not save payment instructions.", "danger")
    return render_template("payment_settings.html", config=config)


@bp.get("/payment-qr/<filename>")
@admin_required
def admin_payment_qr(filename):
    config = PaymentConfiguration.query.first()
    if not config or config.qr_filename != filename:
        return "Not found", 404
    return send_from_directory(os.path.join(current_app.instance_path, "payment_qr"), filename)


@bp.get("/payments/<int:payment_id>/receipt")
@admin_required
def receipt(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    return render_template("receipt.html", payment=payment)


@bp.route("/rates", methods=["GET", "POST"])
@admin_required
def rates():
    if request.method == "POST":
        try:
            rate = WaterRate(name=request.form["name"].strip(), effective_from=date.fromisoformat(request.form["effective_from"]),
                basic_charge=Decimal(request.form["basic_charge"]), price_per_cubic_meter=Decimal(request.form["price_per_cubic_meter"]),
                minimum_charge=Decimal(request.form.get("minimum_charge", "0") or 0), late_penalty=Decimal(request.form.get("late_penalty", "0") or 0),
                due_day=int(request.form["due_day"]), created_by=current_user.id)
            if min(rate.basic_charge, rate.price_per_cubic_meter, rate.minimum_charge, rate.late_penalty) < 0 or not 1 <= rate.due_day <= 31:
                raise ValueError("Charges must be zero or higher, and due day must be 1–31.")
            db.session.add(rate)
            record("water_rate_changed", "WaterRate", details=f"New rate effective {rate.effective_from}.")
            db.session.commit()
            flash("Rate configuration saved. Existing bills retain their stored amounts.", "success")
            return redirect(url_for("admin.rates"))
        except (KeyError, ValueError, InvalidOperation) as exc:
            db.session.rollback()
            flash(str(exc) or "Check the rate values.", "danger")
    return render_template("rates.html", rates=WaterRate.query.order_by(WaterRate.effective_from.desc()).all(), today=date.today().isoformat())


@bp.route("/announcements", methods=["GET", "POST"])
@admin_required
def announcements():
    if request.method == "POST":
        title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
        if title and body:
            announcement = Announcement(title=title, body=body, created_by=current_user.id)
            db.session.add(announcement)
            record("announcement_created", "Announcement", details=title)
            db.session.commit()
            flash("Announcement published.", "success")
            return redirect(url_for("admin.announcements"))
        flash("A title and message are required.", "danger")
    return render_template("announcements.html", announcements=Announcement.query.order_by(Announcement.published_at.desc()).all())


@bp.get("/reports.csv")
@admin_required
def reports_csv():
    period = request.args.get("period", date.today().strftime("%Y-%m"))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Bill", "Consumer ID", "Consumer", "Period", "Consumption m3", "Amount due PHP", "Paid PHP", "Balance PHP", "Status"])
    for bill in Bill.query.filter_by(billing_period=period).order_by(Bill.id).all():
        bill.refresh_status()
        writer.writerow([bill.bill_number, bill.consumer.consumer_number, bill.consumer.full_name, bill.billing_period,
                         bill.consumption, bill.total_amount, bill.paid_amount, bill.balance, bill.status])
    db.session.commit()
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=aquatrack-{period}-report.csv"})


@bp.get("/audit")
@admin_required
def audit():
    return render_template("audit.html", entries=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all())
