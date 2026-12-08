# find a nearby doctor -> pick a slot -> choose what they can see (and how far back) -> book -> share the summary
from datetime import date, timedelta

import streamlit as st

from frontend.i18n import S, t, window
from frontend.services import api_client as api
from frontend.services.api_client import ApiError


# step 3, after booking: what the doctor will see, then ways to send them the summary
def _share(appt):
    st.success(t("fd_booked", name=appt["doctor_name"], date=appt["date"], time=appt["time"]))
    if appt["consent_share"]:
        st.write(t("fd_sees_sym", p=window(appt["share_symptoms_days"])))
    if appt["share_docs_days"]:
        st.write(t("fd_sees_docs", p=window(appt["share_docs_days"])))
    if not appt["consent_share"] and not appt["share_docs_days"]:
        st.write(t("fd_sees_none"))

    # summary for this appointment, as text (for whatsapp) and as a pdf
    try:
        s = api.get("/summary", appointment_id=appt["id"])
        pdf = api.get_bytes("/summary.pdf", appointment_id=appt["id"])
    except ApiError as e:
        st.error(str(e))
        return

    st.text_area(t("fd_summary"), s["text"], height=190, disabled=True)
    st.caption(t("fd_summary_note"))
    c1, c2 = st.columns(2)
    c1.link_button(t("fd_whatsapp"), s["whatsapp_url"], width="stretch")
    c2.download_button(t("fd_pdf"), pdf, "chronucare_summary.pdf", "application/pdf", width="stretch")

    # email goes from the server if it's set up, otherwise we fall back to a mailto link
    with st.form("email_form"):
        to = st.text_input(t("fd_email_to"))
        if st.form_submit_button(t("fd_email")) and to:
            try:
                r = api.post("/share/email", {"appointment_id": appt["id"], "to": to})
                if r["sent"]:
                    st.success(t("fd_email_sent"))
                else:
                    st.info(r["reason"])
                    st.link_button(t("fd_open_mail"), r["mailto"])
            except ApiError as e:
                st.error(str(e))

    # clear both so the page goes back to the doctor list
    if st.button(t("fd_another")):
        st.session_state.booked = None
        st.session_state.chosen_doctor = None
        st.rerun()


# quick reason pills, the patient can also just type one
REASONS = ["rs_flare", "rs_followup", "rs_reports", "rs_medicine", "rs_new"]


# step 1: pick a specialty, then a doctor
def _list():
    try:
        specs = api.get("/specialties")
    except ApiError as e:
        st.error(str(e))
        return
    # specialty_pref can be set from other pages (the diary/trends warnings send people to a gastro)
    pref = st.session_state.get("specialty_pref", "Gastroenterologist")
    # specialty names get translated if we have a word for them, otherwise shown as is
    spec = st.selectbox(
        t("fd_specialty"),
        specs,
        index=specs.index(pref) if pref in specs else 0,
        format_func=lambda s: t(f"sp_{s}") if f"sp_{s}" in S else s,
    )
    st.session_state.specialty_pref = spec
    docs = api.attempt(api.get, "/doctors", specialty=spec)
    if docs is None:
        return
    st.caption(t("fd_demo"))
    for d in docs:
        with st.container(border=True):
            c1, c2 = st.columns([4, 1], vertical_alignment="center")
            distance = (
                t("fd_km", km=d["distance_km"], fee=d["fee"])
                if d["distance_km"] is not None
                else t("fd_no_distance", fee=d["fee"])
            )
            c1.markdown(f"**{d['name']}**  \n{d['clinic']}, {d['area']}  \n" + distance)
            # remember the doctor in session_state, render() then shows the booking screen instead
            if c2.button(t("fd_choose"), key=f"doc_{d['id']}", width="stretch"):
                st.session_state.chosen_doctor = d
                st.rerun()


def _booking(doc):
    # step 2, on its own screen: date (up to a month), time, reason, what the doctor can see
    if st.button(t("fd_back"), type="tertiary"):
        st.session_state.chosen_doctor = None
        st.rerun()
    st.subheader(t("fd_book_with", name=doc["name"]))
    distance = (
        t("fd_km", km=doc["distance_km"], fee=doc["fee"])
        if doc["distance_km"] is not None
        else t("fd_no_distance", fee=doc["fee"])
    )
    st.caption(f"{doc['clinic']}, {doc['area']} · " + distance)
    st.write(t("fd_step"))
    try:
        slots = api.get(f"/doctors/{doc['id']}/slots")
        settings = api.get("/me/settings")
    except ApiError as e:
        st.error(str(e))
        return
    if not slots:
        st.info(t("fd_no_slots"))
        return

    # group the free slots by day so the date picker can show that day's times
    by_day: dict[str, list[dict]] = {}
    for s in slots:
        by_day.setdefault(s["date"], []).append(s)
    # date picker starts on the first day with a free slot and goes up to a month ahead
    # (stretched if the clinic has slots further out, so the picker never refuses its own starting day)
    first = max(date.fromisoformat(min(by_day)), date.today())
    last = max(date.today() + timedelta(days=29), date.fromisoformat(max(by_day)))
    c1, c2 = st.columns([1, 2], gap="large")
    day = c1.date_input(t("fd_pick_date"), value=first, min_value=date.today(), max_value=last, key="book_day")
    with c2:
        times = by_day.get(day.isoformat(), [])
        if times:
            slot = st.radio(t("fd_time"), times, format_func=lambda s: s["time"], horizontal=True, key="book_time")
        else:
            slot = None
            # sunday = clinic closed, any other day just has nothing free
            st.info(t("fd_closed") if day.weekday() == 6 else t("fd_no_slots_day"))

    reason_text = st.text_input(t("fd_reason"), placeholder=t("fd_reason_ph"), key="book_reason")
    picked = st.pills(t("fd_reason_quick"), REASONS, format_func=t, key="book_reason_pick")

    with st.container(border=True):
        st.markdown(f"**🔐 {t('fd_share_head')}**")
        share_sym = st.checkbox(t("fd_share_sym"), value=True)
        c1, c2 = st.columns(2)
        # the choices and defaults come from the patient's settings (set on My appointments)
        sym_opts, doc_opts = settings["symptom_windows"], settings["doc_windows"]
        sym_days = c1.selectbox(
            t("fd_sym_period"),
            sym_opts,
            format_func=window,
            disabled=not share_sym,
            index=sym_opts.index(settings["default_symptoms_days"]),
        )
        docs_days = c2.selectbox(
            t("fd_docs_period"), doc_opts, format_func=window, index=doc_opts.index(settings["default_docs_days"])
        )
        st.caption(t("fd_share_note"))

    if st.button(t("fd_book"), type="primary", disabled=slot is None) and slot is not None:
        # the doctor reads English, so a picked reason is stored in English; typed reasons are kept as written
        reason = reason_text.strip() or (S[picked][0] if picked else "")
        if not reason:
            st.warning(t("fd_reason_needed"))
            return
        try:
            st.session_state.booked = api.post(
                "/appointments",
                {
                    "slot_id": slot["id"],
                    "consent_share": share_sym,
                    "share_symptoms_days": sym_days,
                    "share_docs_days": docs_days,
                    "reason": reason,
                },
            )
            st.session_state.chosen_doctor = None  # render() shows the booked screen now anyway
            st.rerun()
        except ApiError as e:
            st.error(str(e))


# which step we're on lives in session_state: booked > doctor picked > list
def render():
    st.header(t("fd_title"))
    if st.session_state.get("booked"):
        _share(st.session_state.booked)
    elif st.session_state.get("chosen_doctor"):
        _booking(st.session_state.chosen_doctor)
    else:
        _list()
