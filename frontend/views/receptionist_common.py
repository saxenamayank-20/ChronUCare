# Shared receptionist appointment lookup and navigation.
import streamlit as st

from frontend.components.layout import go
from frontend.services import api_client as api
from frontend.services.api_client import ApiError


def appointments(history=False):
    try:
        return api.get("/receptionist/appointments", history=history)
    except ApiError as e:
        st.error(str(e))
        return None


def open_visit(appt_id, back):
    for key in ("reception_upcoming", "reception_history"):
        st.session_state.pop(key, None)
    st.session_state.reception_appt = appt_id
    st.session_state.reception_back = back
    go("visit")
