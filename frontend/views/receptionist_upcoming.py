# receptionist's upcoming queue: not completed yet, today onwards
import pandas as pd
import streamlit as st

from frontend.views.receptionist_common import appointments, open_visit


def render():
    st.header("Upcoming patients")
    appts = appointments()
    if appts is None:
        return
    if not appts:
        st.info("No upcoming appointments.")
        return
    st.caption("Select a patient to check in, complete the appointment and attach a prescription scan.")
    df = pd.DataFrame(
        [
            {
                "Date": a["date"],
                "Time": a["time"],
                "Patient": a["patient_name"].replace(" (demo patient)", ""),
                "Doctor": a["doctor_name"].replace(" (Demo)", ""),
                "Reason": a["reason"] or "—",
                "Prescription": "Scanned" if a["has_prescription"] else "Not scanned",
            }
            for a in appts
        ]
    )
    # clicking a row reruns the page and the row index comes back in event.selection
    event = st.dataframe(
        df, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="reception_upcoming"
    )
    if event.selection.rows:
        open_visit(appts[event.selection.rows[0]]["id"], "reception_upcoming")
