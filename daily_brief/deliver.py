"""Stage 10: optional delivery of the PDF by email (free, e.g. Gmail) or Telegram."""

from __future__ import annotations

import json
import smtplib
import ssl
from email.message import EmailMessage
import mimetypes
import urllib.request
import uuid
from pathlib import Path


def send_telegram(pdf: Path, token: str, chat_id: str, caption: str) -> None:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in (("chat_id", chat_id), ("caption", caption[:1000])):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    mime = mimetypes.guess_type(pdf.name)[0] or "application/pdf"
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{pdf.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode() + pdf.read_bytes() + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendDocument", data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        result = json.loads(r.read())
    if not result.get("ok"):
        raise RuntimeError(f"Telegram refused the file: {result.get('description')}")


REQUIRED = {
    "telegram": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "email": ("EMAIL_ADDRESS", "EMAIL_APP_PASSWORD"),
    "local": (),
}


def send_email(pdf: Path, secrets: dict, subject: str) -> None:
    """Send the PDF as an email attachment through SMTP (Gmail by default).

    Gmail needs an *app password* (Google Account → Security → 2-Step Verification
    → App passwords), not your normal password.
    """
    sender = secrets["EMAIL_ADDRESS"]
    password = secrets["EMAIL_APP_PASSWORD"].replace(" ", "")
    recipients = [a.strip() for a in secrets.get("EMAIL_TO", sender).split(",") if a.strip()]
    host = secrets.get("SMTP_HOST", "smtp.gmail.com")
    port = int(secrets.get("SMTP_PORT", "465"))

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(f"{subject}\n\nToday's newspaper is attached. Print it double-sided (flip on long edge).")
    msg.add_attachment(pdf.read_bytes(), maintype="application", subtype="pdf", filename=pdf.name)

    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=60) as server:
            server.login(sender, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=60) as server:
            server.starttls(context=context)
            server.login(sender, password)
            server.send_message(msg)


def deliver(pdf: Path, method: str, secrets: dict, subject: str) -> str:
    """Send the PDF using the configured method. Returns a short description."""
    if method == "telegram":
        send_telegram(pdf, secrets["TELEGRAM_BOT_TOKEN"], secrets["TELEGRAM_CHAT_ID"], subject)
        return "Telegram"
    if method == "email":
        send_email(pdf, secrets, subject)
        return "email to " + secrets.get("EMAIL_TO", secrets["EMAIL_ADDRESS"])
    return "nowhere (local only)"
