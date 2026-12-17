
from datetime import date, datetime
from zoneinfo import ZoneInfo

from config import RECIPIENT_EMAIL, TIMEZONE
from database.db_connection import get_connection
from services.email_service import send_email


def get_notification_type(days_remaining):
    """Determine which reminder should be sent."""

    if days_remaining == 3:
        return "PM Due in 3 Days"

    if days_remaining == 2:
        return "PM Due in 2 Days"

    if days_remaining == 1:
        return "PM Due Tomorrow"

    if days_remaining == 0:
        return "PM Due Today"

    if days_remaining < 0:
        return "PM Overdue"

    return None


def get_notification_email(trolley, notification_type):
    """Build the subject and body for a PM reminder."""

    subject = f"{notification_type}: {trolley['trolley_serial_no']}"

    body = f"""
Dear Team,

This is an automated Preventive Maintenance reminder.

PM Details:

Part Name: {trolley['part_name']}
Part Number: {trolley['part_number']}
Trolley Serial Number: {trolley['trolley_serial_no']}
PM Due Date: {trolley['next_pm_due']}
Frequency: {trolley['frequency_months']} months
Responsibility: {trolley['responsibility'] or 'Not assigned'}
Remarks: {trolley['remark'] or 'None'}

Status: {notification_type}

Please take the necessary action.

Regards,
PM Management Dashboard
"""

    return subject, body


def process_due_notifications(reference_date=None, dry_run=False):
    """
    Find trolleys requiring reminders and send notifications.

    dry_run=True:
        Only identifies notification candidates.
        Does not send emails or modify email logs.

    Normal execution:
        Sends reminders and records their delivery status.
        Successful reminders are not sent twice on the same day.
        Failed reminders can be retried on the next run.
    """

    if reference_date is None:
        reference_date = datetime.now(
            ZoneInfo(TIMEZONE)
        ).date()

    if isinstance(reference_date, datetime):
        reference_date = reference_date.date()

    if not isinstance(reference_date, date):
        raise ValueError("Invalid reference date.")

    today = reference_date.isoformat()

    if not dry_run and not RECIPIENT_EMAIL:
        raise ValueError("RECIPIENT_EMAIL is missing in .env.")

    conn = get_connection()

    results = {
        "candidates": 0,
        "sent": 0,
        "failed": 0,
        "skipped": 0,
        "details": []
    }

    try:
        trolleys = conn.execute(
            """
            SELECT
                t.trolley_id,
                t.trolley_serial_no,
                t.frequency_months,
                t.next_pm_due,
                t.responsibility,
                t.remark,
                p.part_name,
                p.part_number
            FROM trolleys t
            JOIN parts p ON t.part_id = p.part_id
            WHERE t.is_active = 1
              AND t.next_pm_due IS NOT NULL
              AND t.next_pm_due <= ?
            ORDER BY t.next_pm_due
            """,
            (today,)
        ).fetchall()

        for trolley in trolleys:
            due_date = date.fromisoformat(trolley["next_pm_due"])
            days_remaining = (due_date - reference_date).days

            notification_type = get_notification_type(
                days_remaining
            )

            if notification_type is None:
                continue

            results["candidates"] += 1

            detail = {
                "trolley_id": trolley["trolley_id"],
                "serial_number": trolley["trolley_serial_no"],
                "due_date": trolley["next_pm_due"],
                "notification": notification_type
            }

            if dry_run:
                results["details"].append(detail)
                continue

            # Reserve today's notification record.
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO email_logs (
                    trolley_id,
                    pm_due_date,
                    notification_date,
                    recipient,
                    status
                )
                VALUES (?, ?, ?, ?, 'PENDING')
                """,
                (
                    trolley["trolley_id"],
                    trolley["next_pm_due"],
                    today,
                    RECIPIENT_EMAIL
                )
            )

            if cursor.rowcount == 0:
                existing = conn.execute(
                    """
                    SELECT email_id, status
                    FROM email_logs
                    WHERE trolley_id = ?
                      AND pm_due_date = ?
                      AND notification_date = ?
                    """,
                    (
                        trolley["trolley_id"],
                        trolley["next_pm_due"],
                        today
                    )
                ).fetchone()

                if existing is None or existing["status"] != "FAILED":
                    results["skipped"] += 1
                    continue

                # Retry a previously failed notification.
                email_id = existing["email_id"]

                conn.execute(
                    """
                    UPDATE email_logs
                    SET status = 'PENDING',
                        error_message = NULL,
                        recipient = ?
                    WHERE email_id = ?
                    """,
                    (RECIPIENT_EMAIL, email_id)
                )

            else:
                email_id = cursor.lastrowid

            # Commit the reservation before attempting delivery.
            conn.commit()

            subject, body = get_notification_email(
                trolley,
                notification_type
            )

            try:
                send_email(
                    RECIPIENT_EMAIL,
                    subject,
                    body
                )

                conn.execute(
                    """
                    UPDATE email_logs
                    SET status = 'SENT',
                        error_message = NULL
                    WHERE email_id = ?
                    """,
                    (email_id,)
                )

                conn.commit()

                results["sent"] += 1
                detail["status"] = "SENT"

            except Exception as error:
                conn.execute(
                    """
                    UPDATE email_logs
                    SET status = 'FAILED',
                        error_message = ?
                    WHERE email_id = ?
                    """,
                    (str(error)[:1000], email_id)
                )

                conn.commit()

                results["failed"] += 1
                detail["status"] = "FAILED"
                detail["error"] = str(error)

            results["details"].append(detail)

        return results

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
