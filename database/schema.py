
from database.db_connection import get_connection


def create_tables():
    """Create all required database tables."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # 1. Parts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parts (
                part_id INTEGER PRIMARY KEY AUTOINCREMENT,
                part_name TEXT NOT NULL,
                part_number TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)

        # 2. Trolleys table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trolleys (
                trolley_id INTEGER PRIMARY KEY AUTOINCREMENT,
                part_id INTEGER NOT NULL,
                trolley_serial_no TEXT NOT NULL,
                responsibility TEXT,
                remark TEXT,
                frequency_months INTEGER NOT NULL DEFAULT 3,
                last_pm_done TEXT,
                next_pm_due TEXT,
                is_active INTEGER DEFAULT 1,

                FOREIGN KEY (part_id)
                    REFERENCES parts(part_id)
            )
        """)

        # 3. Maintenance history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                trolley_id INTEGER NOT NULL,
                previous_due_date TEXT,
                actual_completion_date TEXT NOT NULL,
                next_due_date TEXT NOT NULL,
                performed_by TEXT,
                remarks TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (trolley_id)
                    REFERENCES trolleys(trolley_id)
            )
        """)

        # 4. Email logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_logs (
                email_id INTEGER PRIMARY KEY AUTOINCREMENT,
                trolley_id INTEGER NOT NULL,
                pm_due_date TEXT NOT NULL,
                notification_date TEXT NOT NULL,
                recipient TEXT,
                status TEXT,
                error_message TEXT,

                FOREIGN KEY (trolley_id)
                    REFERENCES trolleys(trolley_id)
            )
        """)

        # Prevent duplicate reminders for the same trolley,
        # PM due date and notification date.
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_unique_daily_notification
            ON email_logs (
                trolley_id,
                pm_due_date,
                notification_date
            )
        """)

        conn.commit()
        print("All database tables created successfully!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
