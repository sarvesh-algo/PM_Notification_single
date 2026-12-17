
import os
import smtplib
import ssl

from dotenv import load_dotenv
from email.mime.text import MIMEText

load_dotenv()

sender = os.getenv("GMAIL_ADDRESS")
password = os.getenv("GMAIL_APP_PASSWORD")
receiver = os.getenv("RECEIVER_EMAIL")

print("Sender:", sender)
print("Receiver:", receiver)
print("Password loaded:", bool(password))

message = MIMEText("Testing Gmail SMTP connection.")
message["Subject"] = "PM Notification Test"
message["From"] = sender
message["To"] = receiver

try:
    print("\nSTEP 1: Connecting to Gmail...")

    server = smtplib.SMTP(
        "smtp.gmail.com",
        587,
        timeout=30
    )

    server.set_debuglevel(1)

    print("\nSTEP 2: Sending EHLO...")
    server.ehlo()

    print("\nSTEP 3: Starting TLS...")
    server.starttls(context=ssl.create_default_context())

    print("\nSTEP 4: TLS established")
    server.ehlo()

    print("\nSTEP 5: Gmail authentication...")

    server.login(
        sender,
        password.replace(" ", "")
    )

    print("\nSTEP 6: Authentication successful!")

    print("\nSTEP 7: Sending test email...")

    server.send_message(message)

    print("\nSUCCESS: Email sent!")

    server.quit()

except Exception as error:

    print("\nFAILED!")
    print("Error type:", type(error).__name__)
    print("Error details:", repr(error))
