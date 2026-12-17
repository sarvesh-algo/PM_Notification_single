
from pathlib import Path
from datetime import datetime, date

from openpyxl import load_workbook

from database.db_connection import get_connection


# Excel workbook structure
SHEET_NAME = "Customer"

COL_PART_NAME = 5
COL_PART_NUMBER = 6
COL_TROLLEY_SERIAL = 8
COL_PM_DONE = 11
COL_PM_DUE = 12

FIRST_DATA_ROW = 6


def parse_excel_date(value):
    """
    Convert Excel dates or supported date strings
    into YYYY-MM-DD format.
    """

    if value is None or str(value).strip() == "":
        return None

    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    date_formats = [
        "%d.%m.%y",
        "%d.%m.%Y",
        "%d-%m-%Y",
        "%d-%b-%Y",
        "%d/%m/%Y",
    ]

    for fmt in date_formats:
        try:
            return datetime.strptime(
                str(value).strip(), fmt
            ).date().isoformat()
        except ValueError:
            continue

    raise ValueError(f"Unsupported date format: {value}")


def import_excel_data(file_path):
    """
    Import parent parts and child trolley records
    into SQLite.

    This is a one-time import. It refuses to import
    again if the database already contains records.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Excel file not found: {file_path}"
        )

    workbook = load_workbook(
        file_path,
        data_only=True,
        read_only=True
    )

    if SHEET_NAME not in workbook.sheetnames:
        workbook.close()
        raise ValueError(
            f"Worksheet '{SHEET_NAME}' not found."
        )

    sheet = workbook[SHEET_NAME]

    conn = get_connection()

    imported_parts = 0
    imported_trolleys = 0
    skipped_rows = 0

    current_part_name = None
    current_part_number = None
    part_id = None

    seen_trolleys = set()

    try:
        cursor = conn.cursor()

        # Prevent accidental duplicate imports
        existing_parts = cursor.execute(
            "SELECT COUNT(*) FROM parts"
        ).fetchone()[0]

        existing_trolleys = cursor.execute(
            "SELECT COUNT(*) FROM trolleys"
        ).fetchone()[0]

        if existing_parts or existing_trolleys:
            raise RuntimeError(
                "Database already contains part or trolley "
                "records. Import cancelled to prevent duplicates."
            )

        for row_number, row in enumerate(
            sheet.iter_rows(
                min_row=FIRST_DATA_ROW,
                max_col=12,
                values_only=True
            ),
            start=FIRST_DATA_ROW
        ):

            part_name = row[COL_PART_NAME - 1]
            part_number = row[COL_PART_NUMBER - 1]
            trolley_serial = row[COL_TROLLEY_SERIAL - 1]

            # Parent row: update current part information
            if (
                (part_name is not None and str(part_name).strip() != "")
                or
                (part_number is not None and str(part_number).strip() != "")
            ):

                current_part_name = (
                    str(part_name).strip()
                    if part_name is not None else None
                )

                current_part_number = (
                    str(part_number).strip()
                    if part_number is not None else None
                )

                if not current_part_name:
                    raise ValueError(
                        f"Missing Part Name at Excel row {row_number}"
                    )

                cursor.execute(
                    """
                    INSERT INTO parts (part_name, part_number)
                    VALUES (?, ?)
                    """,
                    (current_part_name, current_part_number)
                )

                part_id = cursor.lastrowid
                imported_parts += 1
                
                continue

            # Rows without trolley serial numbers are not trolley records
            if trolley_serial is None or str(trolley_serial).strip() == "":
                skipped_rows += 1
                continue

            if part_id is None:
                raise ValueError(
                    f"Trolley found without a parent part "
                    f"at Excel row {row_number}"
                )

            serial_no = str(trolley_serial).strip()

            # Detect duplicate trolley serials under the same part
            duplicate_key = (part_id, serial_no)

            if duplicate_key in seen_trolleys:
                raise ValueError(
                    f"Duplicate trolley serial '{serial_no}' "
                    f"under part '{current_part_name}' "
                    f"at Excel row {row_number}"
                )

            seen_trolleys.add(duplicate_key)

            pm_done = parse_excel_date(
                row[COL_PM_DONE - 1]
            )

            pm_due = parse_excel_date(
                row[COL_PM_DUE - 1]
            )

            cursor.execute(
                """
                INSERT INTO trolleys (
                    part_id,
                    trolley_serial_no,
                    frequency_months,
                    last_pm_done,
                    next_pm_due
                )
                VALUES (?, ?, 3, ?, ?)
                """,
                (
                    part_id,
                    serial_no,
                    pm_done,
                    pm_due
                )
            )

            imported_trolleys += 1

        if imported_trolleys == 0:
            raise ValueError(
                "No trolley records were found in the workbook."
            )

        conn.commit()

        return {
            "parts_imported": imported_parts,
            "trolleys_imported": imported_trolleys,
            "other_rows_skipped": skipped_rows
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
        workbook.close()


if __name__ == "__main__":

    # Change this path if your workbook is stored elsewhere
    excel_file = Path(__file__).resolve().parent.parent / "PM Plan vs Actual.xlsx"

    try:
        result = import_excel_data(excel_file)

        print("\nExcel import completed successfully!")
        print(f"Parts imported: {result['parts_imported']}")
        print(f"Trolleys imported: {result['trolleys_imported']}")
        print(f"Other rows skipped: {result['other_rows_skipped']}")

    except Exception as error:
        print("\nExcel import failed!")
        print(error)
