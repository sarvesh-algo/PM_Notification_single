
from database.db_connection import get_connection


def create_part(part_name, part_number=""):
    part_name = part_name.strip()

    if not part_name:
        raise ValueError("Part name is required.")

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO parts (part_name, part_number)
            VALUES (?, ?)
            """,
            (part_name, part_number.strip())
        )

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def create_trolley(
    part_id,
    trolley_serial_no,
    responsibility="",
    remark="",
    frequency_months=3,
    last_pm_done=None,
    next_pm_due=None
):
    trolley_serial_no = trolley_serial_no.strip()

    if not trolley_serial_no:
        raise ValueError("Trolley serial number is required.")

    if frequency_months < 1:
        raise ValueError("Frequency must be at least one month.")

    conn = get_connection()

    try:
        part = conn.execute(
            "SELECT part_id FROM parts WHERE part_id=? AND is_active=1",
            (part_id,)
        ).fetchone()

        if not part:
            raise ValueError("Selected part does not exist or is inactive.")

        duplicate = conn.execute(
            """
            SELECT trolley_id
            FROM trolleys
            WHERE part_id=? AND trolley_serial_no=?
            """,
            (part_id, trolley_serial_no)
        ).fetchone()

        if duplicate:
            raise ValueError(
                "This trolley serial number already exists under this part."
            )

        cursor = conn.execute(
            """
            INSERT INTO trolleys (
                part_id,
                trolley_serial_no,
                responsibility,
                remark,
                frequency_months,
                last_pm_done,
                next_pm_due
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                part_id,
                trolley_serial_no,
                responsibility,
                remark,
                frequency_months,
                last_pm_done.isoformat() if last_pm_done else None,
                next_pm_due.isoformat() if next_pm_due else None
            )
        )

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def update_trolley(
    trolley_id,
    responsibility,
    remark,
    frequency_months
):
    if frequency_months < 1:
        raise ValueError("Frequency must be at least one month.")

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            UPDATE trolleys
            SET responsibility=?,
                remark=?,
                frequency_months=?
            WHERE trolley_id=?
            """,
            (
                responsibility,
                remark,
                frequency_months,
                trolley_id
            )
        )

        if cursor.rowcount == 0:
            raise ValueError("Trolley not found.")

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def deactivate_trolley(trolley_id):
    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            UPDATE trolleys
            SET is_active=0
            WHERE trolley_id=?
            """,
            (trolley_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError("Trolley not found.")

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
