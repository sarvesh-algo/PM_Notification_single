
from datetime import date, timedelta

from database.db_connection import get_connection



def get_all_trolleys(include_inactive=False):
    conn = get_connection()

    try:
        where = ""

        if not include_inactive:
            where = "WHERE t.is_active=1 AND p.is_active=1"

        rows = conn.execute(f"""
            SELECT
                t.*,
                p.part_name,
                p.part_number
            FROM trolleys t
            JOIN parts p ON p.part_id = t.part_id
            {where}
            ORDER BY p.part_name, t.trolley_serial_no
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def get_trolley_by_id(trolley_id):
    """
    Retrieve one trolley using its internal trolley ID.
    """

    conn = get_connection()

    try:
        return conn.execute(
            """
            SELECT
                t.*,
                p.part_name,
                p.part_number
            FROM trolleys t
            JOIN parts p ON t.part_id = p.part_id
            WHERE t.trolley_id = ?
            """,
            (trolley_id,)
        ).fetchone()

    finally:
        conn.close()


def get_all_parts(include_inactive=False):
    """
    Retrieve parent part records.
    """

    conn = get_connection()

    try:
        query = """
            SELECT
                part_id,
                part_name,
                part_number,
                is_active
            FROM parts
        """

        if not include_inactive:
            query += " WHERE is_active = 1"

        query += " ORDER BY part_name"

        return conn.execute(query).fetchall()

    finally:
        conn.close()


def get_dashboard_summary(reference_date=None):
    """
    Calculate the main dashboard KPI values.

    Due soon:
        Today through the next 3 days, inclusive.

    Overdue:
        Due date earlier than today.

    Completed this month:
        Maintenance history records completed during
        the current calendar month.
    """

    if reference_date is None:
        reference_date = date.today()

    today = reference_date.isoformat()
    due_soon_end = (
        reference_date + timedelta(days=3)
    ).isoformat()

    month_start = reference_date.replace(day=1).isoformat()

    conn = get_connection()

    try:
        total_active = conn.execute(
            """
            SELECT COUNT(*)
            FROM trolleys
            WHERE is_active = 1
            """
        ).fetchone()[0]

        due_soon = conn.execute(
            """
            SELECT COUNT(*)
            FROM trolleys
            WHERE is_active = 1
              AND next_pm_due >= ?
              AND next_pm_due <= ?
            """,
            (today, due_soon_end)
        ).fetchone()[0]

        overdue = conn.execute(
            """
            SELECT COUNT(*)
            FROM trolleys
            WHERE is_active = 1
              AND next_pm_due < ?
            """,
            (today,)
        ).fetchone()[0]

        completed_this_month = conn.execute(
            """
            SELECT COUNT(*)
            FROM maintenance_history
            WHERE actual_completion_date >= ?
              AND actual_completion_date <= ?
            """,
            (month_start, today)
        ).fetchone()[0]

        return {
            "total_active_trolleys": total_active,
            "due_soon": due_soon,
            "overdue": overdue,
            "completed_this_month": completed_this_month
        }

    finally:
        conn.close()


def get_due_soon_trolleys(reference_date=None):
    """
    Retrieve active trolleys due today or within 3 days.
    """

    if reference_date is None:
        reference_date = date.today()

    today = reference_date.isoformat()
    due_soon_end = (
        reference_date + timedelta(days=3)
    ).isoformat()

    conn = get_connection()

    try:
        return conn.execute(
            """
            SELECT
                t.*,
                p.part_name,
                p.part_number
            FROM trolleys t
            JOIN parts p ON t.part_id = p.part_id
            WHERE t.is_active = 1
              AND t.next_pm_due >= ?
              AND t.next_pm_due <= ?
            ORDER BY t.next_pm_due
            """,
            (today, due_soon_end)
        ).fetchall()

    finally:
        conn.close()


def get_overdue_trolleys(reference_date=None):
    """
    Retrieve active trolleys whose PM due dates have passed.
    """

    if reference_date is None:
        reference_date = date.today()

    today = reference_date.isoformat()

    conn = get_connection()

    try:
        return conn.execute(
            """
            SELECT
                t.*,
                p.part_name,
                p.part_number
            FROM trolleys t
            JOIN parts p ON t.part_id = p.part_id
            WHERE t.is_active = 1
              AND t.next_pm_due < ?
            ORDER BY t.next_pm_due
            """,
            (today,)
        ).fetchall()

    finally:
        conn.close()
