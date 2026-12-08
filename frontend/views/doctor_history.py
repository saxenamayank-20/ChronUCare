# doctor's patient history: everyone seen in the last year, one row per patient
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from frontend.views.doctor_common import _load, _open


# ---------- history (past patients, last year) ----------
def render_history():
    st.header("Patient history")
    appts = _load()
    if appts is None:
        return
    # dates are iso strings, so plain string compare works for before/after
    today, year_ago = date.today().isoformat(), (date.today() - timedelta(days=365)).isoformat()
    # past visits only, plus today's ones if they're already marked completed
    past = [a for a in appts if year_ago <= a["date"] <= today and (a["date"] < today or a["status"] == "completed")]
    if not past:
        st.info("No patients seen in the last year.")
        return
    # group visits by patient, the "(demo patient)" tag is just noise here
    patients: dict[int, dict] = {}
    # sort DESC so visits[0] = most recent, visits[-1] = oldest for each patient
    for a in sorted(past, key=lambda a: (a["date"], a["time"]), reverse=True):
        p = patients.setdefault(
            a["patient_id"], {"name": a["patient_name"].replace(" (demo patient)", ""), "visits": []}
        )
        p["visits"].append(a)
    # plain substring match on the name, empty search matches everyone
    q = st.text_input("Search patient", placeholder="Name").strip().lower()
    # most recently seen patient at top
    found = sorted(
        (p for p in patients.values() if q in p["name"].lower()), key=lambda p: p["visits"][0]["date"], reverse=True
    )
    n = len(found)
    st.caption(
        f"{n} patient{'s' if n != 1 else ''} seen in the last year. Click a row to open their file (last visit)."
    )
    df = pd.DataFrame(
        [
            {
                "Patient": p["name"],
                "Last visit": f"{p['visits'][0]['date']} {p['visits'][0]['time']}",
                "Reason (last visit)": p["visits"][0]["reason"] or "—",
                "Visits in last year": len(p["visits"]),
                "First visit": p["visits"][-1]["date"],
                "Prescription": "Scanned" if p["visits"][0].get("has_prescription") else "Pending",
            }
            for p in found
        ]
    )
    # on_select="rerun": clicking a row reruns the script and the picked row shows up in ev.selection
    ev = st.dataframe(
        df, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="hist_table"
    )
    if ev.selection.rows:
        # always opens their most recent visit's file
        _open(found[ev.selection.rows[0]]["visits"][0]["id"], "history")


# app.py's page table calls render()
def render():
    render_history()
