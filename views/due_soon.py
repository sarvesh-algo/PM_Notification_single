
from datetime import date

import pandas as pd
import streamlit as st

from services.trolley_service import get_due_soon_trolleys
from services.maintenance_service import complete_maintenance


def show_due_soon_page():
    st.title("Due Soon")
    st.caption("Trolleys with preventive maintenance due today or within the next 3 days.")

    records = get_due_soon_trolleys()

    if not records:
        st.success("No preventive maintenance is due within the next 3 days.")
        return

    df = pd.DataFrame([dict(record) for record in records])

    # Search
    search = st.text_input(
        "Search by trolley serial number, part name or part number",
        placeholder="Enter a search term..."
    )

    if search.strip():
        search_columns = [
            "trolley_serial_no",
            "part_name",
            "part_number"
        ]

        mask = pd.Series(False, index=df.index)

        for column in search_columns:
            mask |= df[column].fillna("").astype(str).str.contains(
                search.strip(),
                case=False,
                regex=False
            )

        df = df[mask]

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Matching Trolleys", len(df))

    with col2:
        st.metric(
            "Due Today",
            sum(df["next_pm_due"] == date.today().isoformat())
        )

    if df.empty:
        st.info("No matching trolley records found.")
        return

    # Display table
    display_columns = [
        "part_name",
        "part_number",
        "trolley_serial_no",
        "responsibility",
        "next_pm_due",
        "frequency_months"
    ]

    display_df = df[display_columns].rename(columns={
        "part_name": "Part Name",
        "part_number": "Part Number",
        "trolley_serial_no": "Trolley Serial No",
        "responsibility": "Responsibility",
        "next_pm_due": "PM Due Date",
        "frequency_months": "Frequency (Months)"
    })

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Mark PM as Completed")

    for record in records:
        with st.expander(
            f"{record['trolley_serial_no']} | "
            f"{record['part_name']} | Due: {record['next_pm_due']}"
        ):
            st.write(f"**Part Number:** {record['part_number']}")
            st.write(f"**Responsibility:** {record['responsibility'] or 'Not assigned'}")
            st.write(f"**Current PM Due:** {record['next_pm_due']}")

            with st.form(
                key=f"complete_pm_{record['trolley_id']}"
            ):
                actual_date = st.date_input(
                    "Actual PM Completion Date",
                    value=date.today(),
                    key=f"completion_date_{record['trolley_id']}"
                )

                performed_by = st.text_input(
                    "Performed By",
                    key=f"performed_by_{record['trolley_id']}"
                )

                remarks = st.text_area(
                    "Completion Remarks",
                    key=f"remarks_{record['trolley_id']}"
                )

                submitted = st.form_submit_button(
                    "Mark as Completed",
                    use_container_width=True
                )

                if submitted:
                    try:
                        result = complete_maintenance(
                            trolley_id=record["trolley_id"],
                            actual_completion_date=actual_date,
                            performed_by=performed_by.strip() or None,
                            remarks=remarks.strip() or None
                        )

                        st.success(
                            "Maintenance completed successfully! "
                            f"Next PM due: {result['next_due_date']}"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Could not complete maintenance: {error}")
