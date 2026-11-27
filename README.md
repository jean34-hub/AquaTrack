# AquaTrack

A Flask application for community water account management, meter readings, automatic billing, payment recording, consumer statements, and reporting.

## Requirements

- Python 3.10 or newer
- SQLite for local development, or MySQL 8+

## Local setup (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace `SECRET_KEY` with a long random value. For MySQL, create a database and set `DATABASE_URL`, for example:

```text
DATABASE_URL=mysql+pymysql://aquatrack:YOUR_PASSWORD@localhost/aquatrack?charset=utf8mb4
```

Initialize tables and create the first administrator:

```powershell
flask --app run.py init-db
flask --app run.py create-admin
flask --app run.py run
```

Open <http://127.0.0.1:5000>. The first rate schedule is a setup placeholder (₱100 basic plus ₱20/m³). Configure the actual community rate before recording readings. No demo users, consumer records, bills, or dashboard figures are seeded.

## Main workflows

1. Consumers can submit the public registration form at `/register`. An administrator must activate each account before it can sign in. Administrators can also register or activate accounts from the consumer directory. Passwords must be at least 12 characters.
2. Configure the actual water rate and effective date under **Water rates**.
3. Record one meter reading per consumer per billing period. The first reading bills only the recorded meter usage multiplied by the rate per m³; later readings bill the difference from the previous reading and apply the configured basic and minimum charges. Consumption and the bill are generated together in one database transaction.
4. Record payments against outstanding bills. The bill balance/status updates and a printable receipt is provided.
5. Consumers sign in to see only their own statements, payment history, notifications, and community announcements. A floating alert panel highlights unread notices, recent announcements, and bills due within seven days.
6. Configure **Payment setup** with the administrator's receiving account and its official provider-issued QR image. Consumers can scan the QR, but an administrator must verify and record payments in AquaTrack; no payment API is connected.

## Email bill statements

To email each newly generated statement, add SMTP credentials to `.env` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM`). Keep `SMTP_USE_TLS=true` for common port 587 setups, or set `SMTP_USE_SSL=true` and `SMTP_USE_TLS=false` for providers using implicit TLS on port 465. Consumers need an email address on their account. If SMTP is not configured or delivery fails, the bill is still saved and the administrator sees a warning.

## Project structure

```text
app/
  admin.py, auth.py, main.py, portal.py   Flask routes and access control
  models.py                               SQLAlchemy relational data model
  services/billing.py                     Reading validation and bill calculations
  templates/                              Server-rendered responsive screens
  static/style.css                        Responsive interface styles
run.py                                    Application entry point
schema.sql                                Complete MySQL / MariaDB schema setup script
```

All POST forms use CSRF protection. Passwords are Werkzeug hashed, SQLAlchemy parameterizes database operations, and sensitive administrative actions are written to the audit log. Payment providers are not integrated; e-wallet transfers can be manually recorded with their reference number.

## Notes

- Database tables are created on startup for convenience. Back up the database before production use.
- Set `FLASK_DEBUG=0` and a strong `SECRET_KEY` in production; run behind a production WSGI server and HTTPS reverse proxy.
- The account portal supports dashboard notices and statements. Email/SMS delivery and password reset require configured delivery services and are not enabled by default.
- `schema.sql` is the complete MySQL/MariaDB table script; select your existing database before running it in phpMyAdmin. SQLAlchemy models are the source of truth for application behavior.
