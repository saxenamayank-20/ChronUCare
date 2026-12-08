# doctor's upcoming appointments as a table, click a row to open the patient file
from datetime import date

import pandas as pd
import streamlit as st

from frontend.views.doctor_common import _load, _open, _shared


# ---------- upcoming ----------
def render_upcoming():
    c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
    c1.header("Upcoming appointments")
    # a rerun refetches from the api, handy if someone booked while the page was open
    if c2.button("Refresh", width="stretch"):
        st.rerun()
    appts = _load()
    if appts is None:
        return
    today = date.today().isoformat()
    # anything today or later that isn't done yet
    up = sorted(
        [a for a in appts if a["date"] >= today and a["status"] != "completed"], key=lambda a: (a["date"], a["time"])
    )  # soonest appointment at top
    if not up:
        st.info("No upcoming appointments.")
        return
    st.caption("Click a row to open the patient's file. Patients needing attention are marked ⚠️.")
    df = pd.DataFrame(
        [
            {
                "Date": a["date"],
                "Time": a["time"],
                "Patient": a["patient_name"].replace(" (demo patient)", ""),
                "Reason": a["reason"] or "—",
                # last_visit is worked out by the backend: their previous visit with this same doctor
                "Last visit with you": (
                    f"{a['last_visit']['date']}: {a['last_visit']['reason'] or '—'}"
                    if a["last_visit"]
                    else "First visit"
                ),
                "Attention": ("⚠️ " + ", ".join(a["attention"])) if a["attention"] else "",
                "Shared": _shared(a),
                "Prescription": "Scanned" if a.get("has_prescription") else "Pending",
            }
            for a in up
        ]
    )
    # the key matters: _open pops "up_table" so the row isn't still selected when coming back
    ev = st.dataframe(
        df, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="up_table"
    )
    if ev.selection.rows:
        _open(up[ev.selection.rows[0]]["id"], "appointments")


def render():
    render_upcoming()
