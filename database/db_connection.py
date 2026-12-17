
import sqlite3
from config import DATABASE_PATH


def get_connection():
    """
    Create and return a connection to the SQLite database.
    """

    # Ensure the database directory exists
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Connect to SQLite
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection
