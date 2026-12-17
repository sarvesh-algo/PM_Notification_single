
import os
import html
import smtplib

from datetime import date, datetime
from email.message import EmailMessage

from dotenv import load_dotenv
from openpyxl import load_workbook


# ---------------- CONFIGURATION ----------------

load_dotenv()

EXCEL_FILE = "PM Plan vs Actual.xlsx"
SHEET_NAME = "Customer"

SENDER_EMAIL = os.getenv("GMAIL_ADDRESS")
APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")

DAYS_THRESHOLD = 3
FREQUENCY = "3 Months"

# Set to True to send emails.
SEND_EMAIL = True


# ---------------- DATE PARSING ----------------

def parse_date(value):

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):

        value = value.strip()

        formats = [
            "%d.%m.%y",
            "%d.%m.%Y",
            "%d-%m-%Y",
            "%d-%b-%Y",
            "%d/%m/%Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue

    return None


# ---------------- READ EXCEL DATA ----------------

def read_excel_data():

    if not os.path.exists(EXCEL_FILE):
        raise FileNotFoundError(
            f"Excel file not found: {EXCEL_FILE}"
        )

    workbook = load_workbook(
        EXCEL_FILE,
        data_only=True,
        read_only=True
    )

    if SHEET_NAME not in workbook.sheetnames:
        raise ValueError(
            f"Sheet '{SHEET_NAME}' not found."
        )

    sheet = workbook[SHEET_NAME]

    records = []

    current_part_name = None
    current_part_number = None

    today = date.today()

    # Data starts from row 6.
    for row in sheet.iter_rows(
        min_row=6,
        values_only=True
    ):

        # Excel columns:
        # E = Part Name       -> index 4
        # F = Part Number     -> index 5
        # H = Trolley Serial  -> index 7
        # L = PM Due          -> index 11

        part_name = row[4]
        part_number = row[5]
        trolley_serial = row[7]
        pm_due_value = row[11]

        # Parent row: update current part details.
        if part_name:
            current_part_name = part_name

        if part_number is not None:
            current_part_number = part_number

        # Skip rows without a trolley serial number.
        if trolley_serial is None:
            continue

        pm_due_date = parse_date(pm_due_value)

        if pm_due_date is None:
            continue

        days_left = (pm_due_date - today).days

        # Include due dates from today through
        # the next three days.
        if 0 <= days_left <= DAYS_THRESHOLD:

            records.append({
                "machine_name": current_part_name,
                "machine_no": trolley_serial,
                "part_number": current_part_number,
                "responsibility": "Not specified",
                "remark": "Not specified",
                "next_due_date": pm_due_date.strftime(
                    "%d-%m-%Y"
                ),
                "frequency": FREQUENCY,
                "days_left": days_left
            })

    workbook.close()

    return records


# ---------------- GENERATE EMAIL ----------------

def generate_email(records):

    today = date.today().strftime("%d-%m-%Y")

    rows = ""

    for record in records:

        rows += f"""
        <tr>
            <td>{html.escape(str(record['machine_name'] or ''))}</td>
            <td>{html.escape(str(record['machine_no']))}</td>
            <td>{html.escape(str(record['part_number'] or ''))}</td>
            <td>{html.escape(record['responsibility'])}</td>
            <td>{html.escape(record['remark'])}</td>
            <td>{record['next_due_date']}</td>
            <td>{record['frequency']}</td>
            <td>{record['days_left']}</td>
        </tr>
        """

    subject = (
        f"PM Maintenance Reminder - "
        f"{len(records)} Trolley(s) Due"
    )

    body = f"""
    <html>
    <body>

        <h2>Preventive Maintenance Reminder</h2>

        <p>Hello,</p>

        <p>
            The following trolley(s) have preventive
            maintenance due within the next
            {DAYS_THRESHOLD} days.
        </p>

        <p><b>Report Date:</b> {today}</p>

        <table border="1" cellpadding="8"
               cellspacing="0"
               style="border-collapse: collapse;">

            <tr style="background-color: #eeeeee;">
                <th>Machine Name</th>
                <th>Machine No (Trolley Serial No)</th>
                <th>Part Number</th>
                <th>Responsibility</th>
                <th>Remark</th>
                <th>Next Due Date</th>
                <th>Frequency</th>
                <th>Days Left</th>
            </tr>

            {rows}

        </table>

        <p>
            Please ensure that the preventive
            maintenance is completed on time.
        </p>

        <p>Regards,<br>PM Notification System</p>

    </body>
    </html>
    """

    return subject, body


# ---------------- SEND EMAIL ----------------

def send_email(subject, body):

    if not all([
        SENDER_EMAIL,
        APP_PASSWORD,
        RECEIVER_EMAIL
    ]):
        raise ValueError(
            "Email configuration missing. "
            "Check your .env file."
        )

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = SENDER_EMAIL
    message["To"] = RECEIVER_EMAIL

    message.set_content(
        "Your email client does not support HTML."
    )

    message.add_alternative(body, subtype="html")

    with smtplib.SMTP(
        "smtp.gmail.com",
        587,
        timeout=30
    ) as server:

        server.starttls()

        server.login(
            SENDER_EMAIL,
            APP_PASSWORD.replace(" ", "")
        )

        server.send_message(message)

    print("Email sent successfully!")


# ---------------- MAIN FUNCTION ----------------

def main():

    print("\nStarting PM Notification System...")

    records = read_excel_data()

    print(f"\nTrolleys due within {DAYS_THRESHOLD} days: "
          f"{len(records)}")

    if not records:
        print("No upcoming PM due dates found.")
        return

    for record in records:
        print(
            f"{record['machine_name']} | "
            f"Trolley: {record['machine_no']} | "
            f"Due: {record['next_due_date']} | "
            f"Days left: {record['days_left']}"
        )

    subject, body = generate_email(records)

    if SEND_EMAIL:
        send_email(subject, body)
    else:
        print("\nEmail sending is disabled.")


if __name__ == "__main__":
    main()
