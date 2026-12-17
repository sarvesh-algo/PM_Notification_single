
import calendar
from datetime import date, datetime

from database.db_connection import get_connection


def add_months(input_date, months):
    """
    Add calendar months to a date.

    If the target month has fewer days, use its last day.
    Example: 31 January + 3 months = 30 April.
    """

    if isinstance(input_date, str):
        input_date = date.fromisoformat(input_date)

    month_index = input_date.month - 1 + months

    year = input_date.year + month_index // 12
    month = month_index % 12 + 1

    last_day = calendar.monthrange(year, month)[1]
    day = min(input_date.day, last_day)

    return date(year, month, day)


def complete_maintenance(
    trolley_id,
    actual_completion_date,
    performed_by=None,
    remarks=None
):
    """
    Mark maintenance as completed.

    This operation:
    1. Retrieves the trolley's current PM due date and frequency.
    2. Calculates the next PM due date.
    3. Inserts a maintenance history record.
    4. Updates the trolley's PM dates.

    Both database changes happen in one transaction.
    """

    if isinstance(actual_completion_date, datetime):
        actual_completion_date = actual_completion_date.date()

    if isinstance(actual_completion_date, str):
        actual_completion_date = date.fromisoformat(
            actual_completion_date
        )

    if not isinstance(actual_completion_date, date):
        raise ValueError("Invalid maintenance completion date.")

    conn = get_connection()

    try:
        cursor = conn.cursor()

        trolley = cursor.execute(
            """
            SELECT
                trolley_id,
                frequency_months,
                next_pm_due,
                is_active
            FROM trolleys
            WHERE trolley_id = ?
            """,
            (trolley_id,)
        ).fetchone()

        if trolley is None:
            raise ValueError("Trolley not found.")

        if not trolley["is_active"]:
            raise ValueError("Cannot update an inactive trolley.")

        previous_due_date = trolley["next_pm_due"]
        frequency_months = trolley["frequency_months"]

        next_due_date = add_months(
            actual_completion_date,
            frequency_months
        )

        cursor.execute(
            """
            INSERT INTO maintenance_history (
                trolley_id,
                previous_due_date,
                actual_completion_date,
                next_due_date,
                performed_by,
                remarks
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                trolley_id,
                previous_due_date,
                actual_completion_date.isoformat(),
                next_due_date.isoformat(),
                performed_by,
                remarks
            )
        )

        cursor.execute(
            """
            UPDATE trolleys
            SET
                last_pm_done = ?,
                next_pm_due = ?
            WHERE trolley_id = ?
            """,
            (
                actual_completion_date.isoformat(),
                next_due_date.isoformat(),
                trolley_id
            )
        )

        conn.commit()

        return {
            "trolley_id": trolley_id,
            "previous_due_date": previous_due_date,
            "actual_completion_date": actual_completion_date.isoformat(),
            "next_due_date": next_due_date.isoformat()
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_maintenance_history(trolley_id=None):
    """
    Retrieve maintenance history.

    If trolley_id is provided, return history for that trolley.
    Otherwise, return history for all trolleys.
    """

    conn = get_connection()

    try:
        query = """
            SELECT
                h.history_id,
                h.trolley_id,
                t.trolley_serial_no,
                p.part_name,
                p.part_number,
                h.previous_due_date,
                h.actual_completion_date,
                h.next_due_date,
                h.performed_by,
                h.remarks,
                h.created_at
            FROM maintenance_history h
            JOIN trolleys t
                ON h.trolley_id = t.trolley_id
            JOIN parts p
                ON t.part_id = p.part_id
        """

        params = ()

        if trolley_id is not None:
            query += " WHERE h.trolley_id = ?"
            params = (trolley_id,)

        query += " ORDER BY h.actual_completion_date DESC, h.history_id DESC"

        return conn.execute(query, params).fetchall()

    finally:
        conn.close()
