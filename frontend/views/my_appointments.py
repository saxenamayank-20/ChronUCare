# patient's bookings: upcoming, the last 6 months of past visits (with the reason), and sharing defaults
from datetime import date

import streamlit as st

from frontend.components.layout import go
from frontend.components.ui import page_tabs
from frontend.i18n import t, window
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# the specialties we have translations for, anything else shows as the backend sends it
SPECIALTIES = ("Gastroenterologist", "General Physician", "Dietitian")


# what the booking form pre-selects for sharing, so the patient doesn't have to pick it every time
def _defaults():
    try:
        s = api.get("/me/settings")
    except ApiError as e:
        st.error(str(e))
        return
    st.markdown(f"**{t('ap_defaults')}**")
    st.caption(t("ap_defaults_sub"))
    with st.form("share_defaults", border=False):
        c1, c2 = st.columns(2)
        sym = c1.selectbox(
            t("ap_def_sym"),
            s["symptom_windows"],
            format_func=window,
            index=s["symptom_windows"].index(s["default_symptoms_days"]),
        )
        docs = c2.selectbox(
            t("ap_def_docs"), s["doc_windows"], format_func=window, index=s["doc_windows"].index(s["default_docs_days"])
        )
        if st.form_submit_button(t("ap_save"), type="primary"):
            try:
                api.put("/me/settings", {"default_symptoms_days": sym, "default_docs_days": docs})
                st.toast(t("ap_saved"))
            except ApiError as e:
                st.error(str(e))


# past visits just say visited, upcoming ones show what the doctor can see
def _card(a, past: bool):
    with st.container(border=True):
        c1, c2 = st.columns([3, 2])
        sp = t(f"sp_{a['specialty']}") if a["specialty"] in SPECIALTIES else a["specialty"]
        reason = t("ap_reason", r=a["reason"]) if a.get("reason") else t("ap_no_reason")
        c1.markdown(f"**{a['doctor_name']}** · {sp}  \n{a['clinic']}, {a['area']}  \n📝 {reason}")
        when = t("ap_when", date=a["date"], time=a["time"])
        if past:
            rx = "  \nPrescription added by the clinic." if a.get("has_prescription") else ""
            c2.markdown(f"**{when}**  \n{t('ap_visited')}{rx}")
        else:
            sym = t("ap_sym", p=window(a["share_symptoms_days"])) if a["consent_share"] else t("ap_sym_no")
            docs = t("ap_docs", p=window(a["share_docs_days"])) if a["share_docs_days"] else t("ap_docs_no")
            rx = "  \nPrescription added by the clinic." if a.get("has_prescription") else ""
            c2.markdown(f"**{when}**  \n{sym}  \n{docs}{rx}")


def render():
    st.header(t("ap_title"))
    try:
        appts = api.get("/me/appointments", history_days=180)
    except ApiError as e:
        st.error(str(e))
        return
    today = date.today().isoformat()
    # dates are iso strings so comparing them as text works. a completed visit counts as past even if it's today
    upcoming = [a for a in appts if a["date"] >= today and a["status"] != "completed"]
    past = sorted(
        (a for a in appts if a["date"] < today or a["status"] == "completed"),
        key=lambda a: (a["date"], a["time"]),
        reverse=True,
    )

    up_tab, past_tab, set_tab = page_tabs(
        [f"{t('ap_upcoming')} ({len(upcoming)})", f"{t('ap_past')} ({len(past)})", t("ap_settings")], "ap_tab"
    )
    with up_tab:
        if not upcoming:
            st.info(t("ap_none_upcoming"))
            if st.button(t("d_find_doctor"), type="primary"):
                go("find_doctor")
        for a in upcoming:
            _card(a, past=False)
    with past_tab:
        if not past:
            st.info(t("ap_none_past"))
        for a in past:
            _card(a, past=True)
    with set_tab:
        _defaults()
