
from datetime import date

import pandas as pd
import streamlit as st

from services.trolley_service import get_overdue_trolleys
from services.maintenance_service import complete_maintenance


def show_overdue_page():

    st.title("Overdue Maintenance")
    st.caption(
        "Monitor trolleys whose preventive maintenance due dates have passed."
    )

    records = get_overdue_trolleys()

    if not records:
        st.success("Excellent! There are no overdue maintenance records.")
        return

    df = pd.DataFrame([dict(record) for record in records])

    # Search
    search = st.text_input(
        "Search trolley, part name or part number",
        placeholder="Enter search term..."
    )

    # Part filter
    part_options = sorted(
        df["part_name"].dropna().unique().tolist()
    )

    selected_part = st.selectbox(
        "Filter by Part Name",
        ["All Parts"] + part_options
    )

    filtered_df = df.copy()

    if search.strip():
        search_columns = [
            "trolley_serial_no",
            "part_name",
            "part_number"
        ]

        mask = pd.Series(False, index=filtered_df.index)

        for column in search_columns:
            mask |= filtered_df[column].fillna("").astype(str).str.contains(
                search.strip(),
                case=False,
                regex=False
            )

        filtered_df = filtered_df[mask]

    if selected_part != "All Parts":
        filtered_df = filtered_df[
            filtered_df["part_name"] == selected_part
        ]

    # Calculate overdue days
    today = date.today()

    filtered_df["Overdue Days"] = filtered_df[
        "next_pm_due"
    ].apply(
        lambda value: (
            today - date.fromisoformat(value)
        ).days
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Overdue Trolleys", len(records))

    with col2:
        st.metric("Matching Records", len(filtered_df))

    if filtered_df.empty:
        st.info("No matching overdue trolley records found.")
        return

    # Display records
    display_df = filtered_df[
        [
            "part_name",
            "part_number",
            "trolley_serial_no",
            "responsibility",
            "next_pm_due",
            "Overdue Days"
        ]
    ].rename(columns={
        "part_name": "Part Name",
        "part_number": "Part Number",
        "trolley_serial_no": "Trolley Serial No",
        "responsibility": "Responsibility",
        "next_pm_due": "PM Due Date"
    })

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Record Maintenance Completion")

    # Only show records matching the current filters
    for _, record in filtered_df.iterrows():

        with st.expander(
            f"{record['trolley_serial_no']} | "
            f"{record['part_name']} | "
            f"{record['Overdue Days']} days overdue"
        ):

            st.write(f"**Part Number:** {record['part_number']}")
            st.write(f"**Current PM Due:** {record['next_pm_due']}")
            st.write(
                f"**Responsibility:** "
                f"{record['responsibility'] or 'Not assigned'}"
            )

            with st.form(
                key=f"overdue_complete_{record['trolley_id']}"
            ):

                actual_date = st.date_input(
                    "Actual PM Completion Date",
                    value=date.today(),
                    key=f"overdue_date_{record['trolley_id']}"
                )

                performed_by = st.text_input(
                    "Performed By",
                    key=f"overdue_performed_{record['trolley_id']}"
                )

                remarks = st.text_area(
                    "Completion Remarks",
                    key=f"overdue_remarks_{record['trolley_id']}"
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
                        st.error(
                            f"Could not complete maintenance: {error}"
                        )
