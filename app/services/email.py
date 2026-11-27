import smtplib
from email.message import EmailMessage
from html import escape

from flask import current_app


def send_bill_statement(bill):
    """Email a plain-text and HTML copy of a newly generated bill statement."""
    recipient = (bill.consumer.email or "").strip()
    if not recipient:
        return False, "the consumer has no email address on file"

    host = current_app.config.get("SMTP_HOST")
    sender = current_app.config.get("SMTP_FROM")
    if not host or not sender:
        return False, "email delivery is not configured"

    consumer = bill.consumer
    amount = f"₱{bill.total_amount:.2f}"
    balance = f"₱{bill.balance:.2f}"
    due = bill.due_date.strftime("%B %d, %Y")
    community = current_app.config["COMMUNITY_NAME"]
    subject = f"{community}: {bill.billing_period} water bill {bill.bill_number}"
    text = (
        f"Hello {consumer.full_name},\n\n"
        f"Your water billing statement for {bill.billing_period} is ready.\n\n"
        f"Bill number: {bill.bill_number}\n"
        f"Meter number: {consumer.meter_number}\n"
        f"Previous reading: {bill.reading.previous_reading} m³\n"
        f"Current reading: {bill.reading.current_reading} m³\n"
        f"Consumption: {bill.consumption} m³\n"
        f"Basic charge: ₱{bill.basic_charge:.2f}\n"
        f"Consumption charge: ₱{bill.consumption_charge:.2f}\n"
        f"Additional fees: ₱{bill.additional_fees:.2f}\n"
        f"Previous balance: ₱{bill.previous_balance:.2f}\n"
        f"Total amount due: {amount}\n"
        f"Due date: {due}\n"
        f"Payment status: {bill.status}\n"
        f"Remaining balance: {balance}\n\n"
        "Please contact the water service office if you have questions."
    )
    html = f"""<!doctype html><html><body style="font-family:Arial,sans-serif;color:#183343;line-height:1.5">
    <h2 style="color:#176b87">{escape(community)}</h2>
    <p>Hello {escape(consumer.full_name)}, your {escape(bill.billing_period)} water billing statement is ready.</p>
    <table style="border-collapse:collapse;width:100%;max-width:600px">
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Bill number</td><td style="padding:7px;border-bottom:1px solid #ddd">{escape(bill.bill_number)}</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Meter number</td><td style="padding:7px;border-bottom:1px solid #ddd">{escape(consumer.meter_number)}</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Previous reading</td><td style="padding:7px;border-bottom:1px solid #ddd">{bill.reading.previous_reading} m³</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Current reading</td><td style="padding:7px;border-bottom:1px solid #ddd">{bill.reading.current_reading} m³</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Consumption</td><td style="padding:7px;border-bottom:1px solid #ddd">{bill.consumption} m³</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Basic charge</td><td style="padding:7px;border-bottom:1px solid #ddd">₱{bill.basic_charge:.2f}</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Consumption charge</td><td style="padding:7px;border-bottom:1px solid #ddd">₱{bill.consumption_charge:.2f}</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Additional fees</td><td style="padding:7px;border-bottom:1px solid #ddd">₱{bill.additional_fees:.2f}</td></tr>
    <tr><td style="padding:7px;border-bottom:1px solid #ddd">Previous balance</td><td style="padding:7px;border-bottom:1px solid #ddd">₱{bill.previous_balance:.2f}</td></tr>
    <tr><td style="padding:9px;font-weight:bold">Total amount due</td><td style="padding:9px;font-weight:bold">{amount}</td></tr>
    <tr><td style="padding:7px">Due date</td><td style="padding:7px">{due}</td></tr>
    <tr><td style="padding:7px">Payment status</td><td style="padding:7px">{escape(bill.status)} · Balance {balance}</td></tr>
    </table><p>Please contact the water service office if you have questions.</p></body></html>"""

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    port = int(current_app.config.get("SMTP_PORT", 587))
    username = current_app.config.get("SMTP_USERNAME")
    password = current_app.config.get("SMTP_PASSWORD")
    timeout = 15
    if current_app.config.get("SMTP_USE_SSL", False):
        with smtplib.SMTP_SSL(host, port, timeout=timeout) as server:
            if username:
                server.login(username, password or "")
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=timeout) as server:
            server.ehlo()
            if current_app.config.get("SMTP_USE_TLS", True):
                server.starttls()
                server.ehlo()
            if username:
                server.login(username, password or "")
            server.send_message(message)
    return True, None
