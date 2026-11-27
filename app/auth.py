from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user, login_required
from app import db
from app.models import AuditLog, Consumer, User

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        user = User.query.filter_by(username=username).first()
        if user and user.active and user.check_password(request.form.get("password", "")):
            login_user(user)
            db.session.add(AuditLog(user_id=user.id, action="login", entity_type="User", entity_id=str(user.id)))
            db.session.commit()
            return redirect(request.args.get("next") or url_for("main.index"))
        flash("The username or password is incorrect, or this account is inactive.", "danger")
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        consumer_number = request.form.get("consumer_number", "").strip()
        meter_number = request.form.get("meter_number", "").strip()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None
        address = request.form.get("address", "").strip()
        if not all((username, consumer_number, meter_number, first_name, last_name, phone, address)):
            flash("Complete all required fields.", "danger")
        elif len(password) < 12:
            flash("Choose a password with at least 12 characters.", "danger")
        elif password != confirm:
            flash("The passwords do not match.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("That username is already taken.", "danger")
        elif Consumer.query.filter_by(consumer_number=consumer_number).first():
            flash("That consumer ID is already registered. Contact the water service office if this is your account.", "danger")
        elif Consumer.query.filter_by(meter_number=meter_number).first():
            flash("That meter number is already registered. Contact the water service office if this is your meter.", "danger")
        else:
            try:
                consumer = Consumer(consumer_number=consumer_number, meter_number=meter_number,
                    first_name=first_name, last_name=last_name, phone=phone, email=email,
                    address=address, status="Pending")
                db.session.add(consumer)
                db.session.flush()
                user = User(username=username, role="consumer", consumer_id=consumer.id, active=False)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
                flash("Registration submitted. An administrator must verify and activate your account before you can sign in.", "success")
                return redirect(url_for("auth.login"))
            except Exception:
                db.session.rollback()
                flash("We could not submit your registration. Check your consumer ID and meter number, then try again.", "danger")
    return render_template("register.html")


@bp.post("/logout")
@login_required
def logout():
    db.session.add(AuditLog(user_id=current_user.id, action="logout", entity_type="User", entity_id=str(current_user.id)))
    db.session.commit()
    logout_user()
    return redirect(url_for("auth.login"))
