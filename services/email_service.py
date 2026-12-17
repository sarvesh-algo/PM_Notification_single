
import smtplib
from email.message import EmailMessage

from config import (
    SMTP_SERVER,
    SMTP_PORT,
    SENDER_EMAIL,
    SENDER_PASSWORD,
)


def send_email(recipient, subject, body, html_body=None):
    """
    Send an email using the configured SMTP account.

    Supports plain-text and HTML email content.
    """

    if not SENDER_EMAIL or not SENDER_PASSWORD:
        raise ValueError(
            "Email credentials are missing. Check your .env file."
        )

    if not recipient:
        raise ValueError("Recipient email address is required.")

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = SENDER_EMAIL
    message["To"] = recipient

    message.set_content(body)

    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()

            server.login(SENDER_EMAIL, SENDER_PASSWORD)

            server.send_message(message)

        return True

    except Exception as error:
        raise RuntimeError(
            f"Failed to send email: {error}"
        ) from error
