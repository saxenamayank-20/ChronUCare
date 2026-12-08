# ChronUCare frontend
#   streamlit run frontend/app.py
# not logged in -> landing / role login page. logged in -> that role's dashboard and pages only.
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "frontend.x" imports work

import streamlit as st  # noqa: E402

from frontend import i18n  # noqa: E402
from frontend.components import helpbot  # noqa: E402
from frontend.components.layout import back_home, inject_css, top_bar  # noqa: E402
from frontend.components.ui import disclaimer  # noqa: E402
from frontend.services import api_client as api  # noqa: E402
from frontend.services.api_client import ApiError  # noqa: E402
from frontend.views import (
    ask,
    dashboard,
    diary,
    doctor_history,
    doctor_home,
    doctor_patient,
    doctor_upcoming,
    find_doctor,
    fitness,
    login,
    medicines,
    my_appointments,
    patient_home,
    receptionist_history,
    receptionist_home,
    receptionist_upcoming,
    receptionist_visit,  # noqa: E402
    reports,
)

# has to be the first streamlit call on the page
st.set_page_config(page_title="ChronUCare", page_icon="🩺", layout="wide", initial_sidebar_state="collapsed")
i18n.init()  # picks the language before anything is drawn

# each role has its own set of pages - a patient can never route to a doctor page and vice versa
PAGES: dict[str, dict[str, Callable[..., None]]] = {
    "patient": {
        "home": patient_home.render,
        "diary": diary.render,
        "trends": dashboard.render,
        "find_doctor": find_doctor.render,
        "appointments": my_appointments.render,
        "reports": reports.render,
        "fitness": fitness.render,
        "medicines": medicines.render,
    },
    "doctor": {
        "home": doctor_home.render,
        "appointments": doctor_upcoming.render,
        "history": doctor_history.render,
        "patient": doctor_patient.render,
        "ask": ask.render,
    },
    "receptionist": {
        "home": receptionist_home.render,
        "appointments": receptionist_upcoming.render,
        "history": receptionist_history.render,
        "visit": receptionist_visit.render,
    },
}


def medicine_reminders():
    # while the app is open: a pop-up once for each dose whose time has come and isn't ticked
    # (when the app is closed, the phone calendar file from My Medicines does the reminding)
    try:
        doses = api.get("/me/medicines/checklist")
    except ApiError:
        return
    # remembers what's already popped up this visit, so it doesn't nag on every rerun
    shown = st.session_state.setdefault("reminded", set())
    for d in doses:
        k = (d["medicine_id"], d["slot"], str(date.today()))  # date in the key so tomorrow's doses still remind
        if d["overdue"] and k not in shown:
            shown.add(k)
            st.toast(f"💊 {d['name']} {d['dose']} · {d['time']}", duration="long")


def logout():
    try:
        api.post("/auth/logout", {})
    except ApiError:
        pass  # server down or token already gone - log out on this side anyway
    role = st.session_state.auth["role"]
    lang = i18n.lang()
    # wipe everything except the chosen language
    st.session_state.clear()
    st.session_state.lang = lang
    st.query_params["role"] = role  # back to the same login page
    st.rerun()


# first thing: make sure the backend is awake (render free plan sleeps)
if not api.wake_up():
    st.error("The server isn't answering. Please refresh the page in a minute.")
    st.stop()

user = st.session_state.get("auth")
if not user:
    # ?role= in the url picks which login page (and colours) to show
    inject_css(st.query_params.get("role", "patient"))
    login.render()
    st.stop()

inject_css(user["role"])
# keep the role in the url so a refresh / logout lands on the right login page
st.query_params["role"] = user["role"]
pages = PAGES[user["role"]]
page = st.session_state.get("page") or "home"
if page not in pages:  # e.g. a page name left over from another role - just go home
    page = st.session_state.page = "home"

top_bar(user, logout)
helpbot.render(user["role"])
if user["role"] == "patient":
    medicine_reminders()
# home gets the user, every other page gets a back button and finds what it needs itself
try:
    if page == "home":
        pages["home"](user)
    else:
        back_home()
        pages[page]()
except ApiError as e:
    # the pages handle the errors they expect themselves - this catches any call they didn't wrap
    st.error(f"{i18n.t('page_error')} ({e})")
if page != "home":
    if user["role"] == "patient":  # doctor pages carry their own "patient-reported data" note
        st.divider()
        disclaimer()
