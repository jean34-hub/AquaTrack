from datetime import date, datetime, timedelta

import os

from flask import Blueprint, abort, current_app, redirect, render_template, send_from_directory, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Announcement, Bill, Notification, PaymentConfiguration

bp = Blueprint("portal", __name__)


def consumer_required(view):
    from functools import wraps
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "consumer" or not current_user.consumer_id:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@bp.get("/")
@consumer_required
def dashboard():
    consumer = current_user.consumer
    bills = Bill.query.filter_by(consumer_id=consumer.id).order_by(Bill.billing_period.desc()).all()
    for bill in bills:
        bill.refresh_status()
    db.session.commit()
    notices = Notification.query.filter_by(consumer_id=consumer.id).order_by(Notification.created_at.desc()).limit(10).all()
    announcements = Announcement.query.filter_by(active=True).order_by(Announcement.published_at.desc()).limit(10).all()
    floating_items = []
    for notice in notices:
        if not notice.read_at:
            floating_items.append({"title": notice.title, "message": notice.message,
                                   "date": notice.created_at, "kind": "notice", "id": notice.id})
    for announcement in announcements[:5]:
        floating_items.append({"title": announcement.title, "message": announcement.body,
                               "date": announcement.published_at, "kind": "announcement", "id": announcement.id})
    reminder_deadline = date.today() + timedelta(days=7)
    for bill in bills:
        if bill.balance > 0 and bill.due_date <= reminder_deadline:
            overdue = bill.due_date < date.today()
            title = "Overdue bill" if overdue else "Bill due soon"
            status_text = "was due" if overdue else "is due"
            floating_items.append({"title": title, "message":
                f"{bill.billing_period} bill {bill.bill_number} has ₱{bill.balance:.2f} remaining and {status_text} {bill.due_date.strftime('%b %d, %Y')}.",
                "date": datetime.combine(bill.due_date, datetime.min.time()), "kind": "reminder", "id": bill.id})
    floating_items.sort(key=lambda item: item["date"], reverse=True)
    return render_template("portal.html", consumer=consumer, bills=bills, notifications=notices,
                           announcements=announcements, floating_items=floating_items,
                           payment_config=PaymentConfiguration.query.first())


@bp.get("/payment-qr")
@consumer_required
def payment_qr():
    config = PaymentConfiguration.query.first()
    if not config or not config.enabled or not config.qr_filename:
        abort(404)
    return send_from_directory(os.path.join(current_app.instance_path, "payment_qr"), config.qr_filename)


@bp.get("/bills/<int:bill_id>")
@login_required
def statement(bill_id):
    if current_user.role not in {"admin", "consumer"}:
        abort(403)
    bill = Bill.query.get_or_404(bill_id)
    if current_user.role == "consumer" and bill.consumer_id != current_user.consumer_id:
        abort(404)
    bill.refresh_status()
    db.session.commit()
    return render_template("statement.html", bill=bill, printable=True)


@bp.post("/notifications/<int:notification_id>/read")
@consumer_required
def mark_notification_read(notification_id):
    notice = Notification.query.filter_by(id=notification_id, consumer_id=current_user.consumer_id).first_or_404()
    notice.read_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("portal.dashboard"))
