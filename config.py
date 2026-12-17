from pathlib import Path
import os
from dotenv import load_dotenv

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")

# Directory paths
DATABASE_DIR = BASE_DIR / "database"
LOGS_DIR = BASE_DIR / "logs"
BACKUPS_DIR = BASE_DIR / "backups"
TEMPLATES_DIR = BASE_DIR / "templates"

# Database
DATABASE_PATH = DATABASE_DIR / "pm_management.db"

# Default PM settings
DEFAULT_FREQUENCY_MONTHS = 3
DUE_SOON_DAYS = 3

# Email settings
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "")

# Application settings
APP_NAME = "PM Management Dashboard"
TIMEZONE = "Asia/Kolkata"