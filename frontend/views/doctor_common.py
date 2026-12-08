# bits the doctor pages share: opening a patient file, the "what did they share" text, loading appointments
import streamlit as st

from frontend.components.layout import go
from frontend.services import api_client as api
from frontend.services.api_client import ApiError


# open the patient file for one appointment. back = which list the back button returns to
def _open(appt_id, back):
    for k in ("up_table", "hist_table"):  # forget the clicked row, or coming back would reopen it
        st.session_state.pop(k, None)
    st.session_state.doctor_appt = appt_id
    st.session_state.doctor_back = back
    go("patient")


# short text for the Shared column, like "diary 14d, reports 30d"
def _shared(a) -> str:
    parts = ([f"diary {a['share_symptoms_days']}d"] if a["consent_share"] else []) + (
        [f"reports {a['share_docs_days']}d"] if a["share_docs_days"] else []
    )
    if a.get("has_prescription"):
        parts.append("clinic prescription")
    return ", ".join(parts) or "nothing"


# None means the call failed (error already shown), so the page just stops there
def _load():
    try:
        return api.get("/doctor/appointments")
    except ApiError as e:
        st.error(str(e))
        return None
