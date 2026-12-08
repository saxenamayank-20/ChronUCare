# receptionist's history: completed visits, plus past ones nobody marked as done
import pandas as pd
import streamlit as st

from frontend.views.receptionist_common import appointments, open_visit


def render():
    st.header("Patient history")
    appts = appointments(history=True)
    if appts is None:
        return
    if not appts:
        st.info("No completed visits yet.")
        return
    # search by name or phone number
    query = st.text_input("Search patient", placeholder="Name or phone").strip().lower()
    visible = [a for a in appts if query in (a["patient_name"] + " " + (a["patient_phone"] or "")).lower()]
    st.caption("Completed appointments and past appointments. Select a visit to view its status or add a scan.")
    df = pd.DataFrame(
        [
            {
                "Date": a["date"],
                "Time": a["time"],
                "Patient": a["patient_name"].replace(" (demo patient)", ""),
                "Doctor": a["doctor_name"].replace(" (Demo)", ""),
                # past but not completed = someone forgot to close it out
                "Status": "Completed" if a["status"] == "completed" else "Needs completion",
                "Prescription": "Scanned" if a["has_prescription"] else "Not scanned",
            }
            for a in visible
        ]
    )
    # clicking a row reruns the page and the row index comes back in event.selection
    event = st.dataframe(
        df, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="reception_history"
    )
    if event.selection.rows:
        open_visit(visible[event.selection.rows[0]]["id"], "reception_history")
