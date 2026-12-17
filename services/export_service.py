
from io import BytesIO
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from database.db_connection import get_connection


def style_worksheet(ws):
    """Apply formatting to an Excel worksheet."""

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    for cell in ws[1]:
        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for column_cells in ws.columns:
        max_length = 0
        column_letter = get_column_letter(
            column_cells[0].column
        )

        for cell in column_cells:
            if cell.value is not None:
                max_length = max(
                    max_length,
                    len(str(cell.value))
                )

        ws.column_dimensions[column_letter].width = min(
            max_length + 3,
            35
        )

    ws.row_dimensions[1].height = 25


def create_excel_export():
    """
    Generate an Excel workbook containing:
    1. Trolley Register
    2. Parts Register
    3. Maintenance History

    Returns an in-memory Excel file.
    """

    conn = get_connection()

    try:
        trolley_records = conn.execute(
            """
            SELECT
                t.trolley_id,
                p.part_name,
                p.part_number,
                t.trolley_serial_no,
                t.responsibility,
                t.remark,
                t.frequency_months,
                t.last_pm_done,
                t.next_pm_due,
                t.is_active
            FROM trolleys t
            JOIN parts p ON t.part_id = p.part_id
            ORDER BY p.part_name, t.trolley_serial_no
            """
        ).fetchall()

        part_records = conn.execute(
            """
            SELECT
                part_id,
                part_name,
                part_number,
                created_at,
                is_active
            FROM parts
            ORDER BY part_name
            """
        ).fetchall()

        history_records = conn.execute(
            """
            SELECT
                h.history_id,
                p.part_name,
                p.part_number,
                t.trolley_serial_no,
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
            ORDER BY h.actual_completion_date DESC
            """
        ).fetchall()

    finally:
        conn.close()

    workbook = Workbook()

    # Sheet 1: Trolley Register
    ws = workbook.active
    ws.title = "Trolley Register"

    ws.append([
        "Trolley ID",
        "Part Name",
        "Part Number",
        "Trolley Serial No",
        "Responsibility",
        "Remark",
        "Frequency (Months)",
        "Last PM Done",
        "Next PM Due",
        "PM Status",
        "Active Status"
    ])

    today = date.today()

    for record in trolley_records:
        due_date = record["next_pm_due"]

        if not record["is_active"]:
            pm_status = "Inactive"
        elif not due_date:
            pm_status = "Date Not Set"
        else:
            due_date_obj = date.fromisoformat(due_date)

            if due_date_obj < today:
                pm_status = "Overdue"
            elif (due_date_obj - today).days <= 3:
                pm_status = "Due Soon"
            else:
                pm_status = "Scheduled"

        ws.append([
            record["trolley_id"],
            record["part_name"],
            record["part_number"],
            record["trolley_serial_no"],
            record["responsibility"],
            record["remark"],
            record["frequency_months"],
            record["last_pm_done"],
            due_date,
            pm_status,
            "Active" if record["is_active"] else "Inactive"
        ])

    style_worksheet(ws)

    # Sheet 2: Parts Register
    ws = workbook.create_sheet("Parts Register")

    ws.append([
        "Part ID",
        "Part Name",
        "Part Number",
        "Created At",
        "Status"
    ])

    for record in part_records:
        ws.append([
            record["part_id"],
            record["part_name"],
            record["part_number"],
            record["created_at"],
            "Active" if record["is_active"] else "Inactive"
        ])

    style_worksheet(ws)

    # Sheet 3: Maintenance History
    ws = workbook.create_sheet("Maintenance History")

    ws.append([
        "History ID",
        "Part Name",
        "Part Number",
        "Trolley Serial No",
        "Previous Due Date",
        "Actual Completion Date",
        "Next Due Date",
        "Performed By",
        "Remarks",
        "Recorded At"
    ])

    for record in history_records:
        ws.append([
            record["history_id"],
            record["part_name"],
            record["part_number"],
            record["trolley_serial_no"],
            record["previous_due_date"],
            record["actual_completion_date"],
            record["next_due_date"],
            record["performed_by"],
            record["remarks"],
            record["created_at"]
        ])

    style_worksheet(ws)

    # Save workbook in memory
    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output
