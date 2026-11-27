import os
from datetime import date
from decimal import Decimal

from dotenv import load_dotenv
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

load_dotenv()
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-this-secret"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///aquatrack.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        COMMUNITY_NAME=os.getenv("COMMUNITY_NAME", "AquaTrack Community Water Service"),
        DEBUG=os.getenv("FLASK_DEBUG", "0") == "1",
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SMTP_HOST=os.getenv("SMTP_HOST"),
        SMTP_PORT=os.getenv("SMTP_PORT", "587"),
        SMTP_USERNAME=os.getenv("SMTP_USERNAME"),
        SMTP_PASSWORD=os.getenv("SMTP_PASSWORD"),
        SMTP_FROM=os.getenv("SMTP_FROM"),
        SMTP_USE_TLS=os.getenv("SMTP_USE_TLS", "true").lower() == "true",
        SMTP_USE_SSL=os.getenv("SMTP_USE_SSL", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"
    csrf.init_app(app)

    from app.models import User, WaterRate

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.auth import bp as auth_bp
    from app.main import bp as main_bp
    from app.admin import bp as admin_bp
    from app.portal import bp as portal_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(portal_bp, url_prefix="/portal")

    @app.context_processor
    def inject_globals():
        return {"community_name": app.config["COMMUNITY_NAME"], "today": date.today()}

    @app.cli.command("init-db")
    def init_db():
        """Create tables and seed an initial rate (no demo accounts or fake metrics)."""
        db.create_all()
        if not db.session.query(WaterRate).filter_by(active=True).first():
            db.session.add(WaterRate(
                name="Initial rate", effective_from=date.today().replace(day=1), basic_charge=Decimal("100.00"),
                price_per_cubic_meter=Decimal("20.00"), minimum_charge=Decimal("0.00"),
                late_penalty=Decimal("0.00"), due_day=15, active=True,
            ))
            db.session.commit()
        print("Database tables are ready. Create the first admin with: flask create-admin")

    @app.cli.command("create-admin")
    def create_admin():
        """Create an administrator account interactively."""
        import getpass
        from app.models import User
        username = input("Admin username: ").strip()
        if not username or User.query.filter_by(username=username).first():
            print("Username is empty or already in use.")
            return
        password = getpass.getpass("Password (12+ characters): ")
        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return
        user = User(username=username, role="admin", active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print("Administrator created.")

    with app.app_context():
        db.create_all()
    return app
