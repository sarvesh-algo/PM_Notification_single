
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from config import LOGS_DIR, TIMEZONE
from services.notification_service import process_due_notifications


def setup_logging():
    """Configure scheduler logging."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=LOGS_DIR / "pm_scheduler.log",
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


def run_daily_check():
    """Execute the daily PM notification process."""

    today = datetime.now(ZoneInfo(TIMEZONE)).date()

    logging.info("Starting PM notification check for %s", today)

    try:
        result = process_due_notifications(
            reference_date=today
        )

        logging.info(
            "Notification check completed. "
            "Candidates: %s, Sent: %s, Failed: %s, Skipped: %s",
            result["candidates"],
            result["sent"],
            result["failed"],
            result["skipped"]
        )

        print("PM notification check completed.")
        print(result)

        return result

    except Exception:
        logging.exception("PM notification check failed.")
        raise


if __name__ == "__main__":
    setup_logging()
    run_daily_check()
