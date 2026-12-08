# helpers the receptionist pages share: loading the lists and opening one visit
import streamlit as st

from frontend.components.layout import go
from frontend.services import api_client as api
from frontend.services.api_client import ApiError


# history=True gives completed + past visits, otherwise the upcoming queue. None if the call failed
def appointments(history=False):
    try:
        return api.get("/receptionist/appointments", history=history)
    except ApiError as e:
        st.error(str(e))
        return None


def open_visit(appt_id, back):
    # forget the clicked table rows, otherwise going back would reopen the same visit straight away
    for key in ("reception_upcoming", "reception_history"):
        st.session_state.pop(key, None)
    st.session_state.reception_appt = appt_id
    st.session_state.reception_back = back  # remember which list we came from
    go("visit")
