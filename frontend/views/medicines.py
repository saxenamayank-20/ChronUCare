# My Medicines: today's checklist (tick each dose), the medicine list, and adding medicines from a prescription
# (read by OCR, checked by the patient) or by hand. phone reminders via a calendar file.
from datetime import date, timedelta
from html import escape

import streamlit as st

from frontend.components.ui import page_tabs
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# the order the checklist is shown in
SLOTS = ["morning", "afternoon", "evening", "night"]
# orange 'late' pill next to overdue doses + the slot headings
CSS = """
<style>
.cu-dose { display: flex; align-items: center; gap: 10px; }
.cu-late { font-size: 12px; font-weight: 600; color: #B45309; background: #FEF3E2; padding: 2px 8px;
  border-radius: 999px; }
.cu-slot-h { font-weight: 600; margin: 14px 0 2px; color: var(--accent); }
</style>
"""


# 'after'/'before' food -> words, empty if it doesn't matter
def _food(f):
    return {"after": t("md_food_after"), "before": t("md_food_before")}.get(f or "", "")


# on_change for a dose checkbox. runs before the page reruns, so an error gets parked in session_state
# and shown further down the page
def _tick(m_id, slot, key):
    try:
        api.post(
            "/me/medicines/taken",
            {"medicine_id": m_id, "slot": slot, "date": date.today().isoformat(), "taken": st.session_state[key]},
        )
    except ApiError as e:
        st.session_state.med_error = str(e)


def _today(data):
    try:
        doses = api.get("/me/medicines/checklist")
    except ApiError as e:
        st.error(str(e))
        return
    if not data["medicines"]:
        st.info(t("md_no_meds"))
        return
    if not doses:
        st.info(t("md_none_today"))
    else:
        # add up the taken flags = how many are ticked
        done = sum(d["taken"] for d in doses)
        st.progress(done / len(doses), text=t("md_progress", done=done, total=len(doses)))
        for slot in SLOTS:
            items = [d for d in doses if d["slot"] == slot]
            if not items:
                continue
            st.markdown(f'<div class="cu-slot-h">{escape(t("slot_" + slot))}</div>', unsafe_allow_html=True)
            for d in items:
                # today's date in the key so yesterday's ticks don't hang around on a new day
                key = f"tick_{d['medicine_id']}_{slot}_{date.today()}"
                label = f"{d['name']} {d['dose']}".strip() + (f" · {_food(d['food'])}" if d["food"] else "")
                c1, c2 = st.columns([6, 1], vertical_alignment="center")
                c1.checkbox(label, value=d["taken"], key=key, on_change=_tick, args=(d["medicine_id"], slot, key))
                if d["overdue"]:
                    c2.markdown(f'<span class="cu-late">{escape(t("md_overdue"))}</span>', unsafe_allow_html=True)
    if msg := st.session_state.pop("med_error", None):
        st.error(msg)
    # adherence numbers come from the backend, only shown once something has actually been due
    a = data["adherence"]
    if a["due"]:
        st.caption(t("md_adherence", taken=a["taken"], due=a["due"]))

    # .ics file the phone calendar can import, so reminders pop up even when the app is closed
    with st.container(border=True):
        st.markdown(f"**{t('md_reminders')}**")
        st.caption(t("md_reminders_sub"))
        try:
            ics = api.get_bytes("/me/medicines/calendar.ics")
            st.download_button(t("md_download_ics"), ics, "chronucare_medicines.ics", "text/calendar")
        except ApiError as e:
            st.error(str(e))
    st.caption(t("md_disclaimer"))


# one line like 'daily · morning, night · after food · until ...'
def _when(m):
    times = ", ".join(t("slot_" + s) for s in m["slots"])
    how = t("md_daily") if m["frequency"] == "daily" else f"{t('md_weekly')} ({t('wd_' + str(m['weekday']))})"
    extra = [x for x in (_food(m["food"]), t("md_until", d=m["end_date"]) if m["end_date"] else "") if x]
    return " · ".join([how, times] + extra)


# every medicine incl. stopped ones, with stop/restart and delete
def _list(data):
    if not data["medicines"]:
        st.info(t("md_no_meds"))
        return
    for m in data["medicines"]:
        with st.container(border=True):
            c1, c2, c3 = st.columns([5, 1.2, 1], vertical_alignment="center")
            name = f"**💊 {m['name']}** {m['dose']}" + ("" if m["active"] else f" · _{t('md_stopped')}_")
            c1.markdown(f"{name}  \n{_when(m)}")
            # stop just pauses it and it can be restarted later, delete gets rid of it
            if c2.button(t("md_stop") if m["active"] else t("md_restart"), key=f"act_{m['id']}", width="stretch"):
                if api.attempt(api.patch, f"/me/medicines/{m['id']}", {"active": not m["active"]}) is not None:
                    st.rerun()
            if c3.button(t("md_delete"), key=f"del_{m['id']}", type="tertiary"):
                if api.attempt(api.delete, f"/me/medicines/{m['id']}") is not None:
                    st.rerun()
    st.caption(t("md_disclaimer"))


# prefix keeps the widget keys apart - one set per suggestion plus the by-hand form
def _edit_fields(prefix: str, m: dict):
    """editable copy of one medicine; returns the values as typed"""
    c1, c2 = st.columns([2, 1])
    name = c1.text_input(t("md_name"), m.get("name", ""), key=f"{prefix}_name")
    dose = c2.text_input(t("md_dose"), m.get("dose", ""), key=f"{prefix}_dose")
    slots = st.pills(
        t("md_times"),
        SLOTS,
        default=m.get("slots") or ["morning"],
        selection_mode="multi",
        format_func=lambda s: t("slot_" + s),
        key=f"{prefix}_slots",
    )
    c1, c2, c3 = st.columns(3)
    freq = c1.radio(
        t("md_freq"),
        ["daily", "weekly"],
        index=0 if m.get("frequency", "daily") == "daily" else 1,
        format_func=lambda f: t("md_" + f),
        key=f"{prefix}_freq",
    )
    # only matters for weekly ones, so it's greyed out for daily
    weekday = c2.selectbox(
        t("md_weekday"),
        range(7),
        index=date.today().weekday(),
        format_func=lambda d: t(f"wd_{d}"),
        key=f"{prefix}_wd",
        disabled=freq == "daily",
    )
    food = c3.radio(
        t("md_food"),
        ["after", "before", ""],
        index=["after", "before", ""].index(m.get("food", "")),
        format_func=lambda f: _food(f) or t("md_food_any"),
        key=f"{prefix}_food",
    )
    c1, c2 = st.columns(2)
    start = c1.date_input(t("md_start"), date.today(), key=f"{prefix}_start")
    # 0 days = no end date, just keeps going
    days = c2.number_input(t("md_days"), 0, 365, int(m.get("days") or 0), key=f"{prefix}_days")
    # end_date is the last day it's taken, hence the -1
    return {
        "name": name,
        "dose": dose,
        "slots": slots or ["morning"],
        "frequency": freq,
        "weekday": weekday,
        "food": food,
        "start_date": start.isoformat(),
        "end_date": (start + timedelta(days=days - 1)).isoformat() if days else None,
        "document_id": m.get("document_id"),
    }


# add tab: pick an uploaded prescription and tick the medicines read from it, or type one in by hand
def _add():
    st.markdown(f"**{t('md_from_rx')}**")
    try:
        rx = api.get("/me/documents", kind="prescription")
    except ApiError as e:
        st.error(str(e))
        return
    if not rx:
        st.info(t("md_no_rx"))
    else:
        ids = [d["id"] for d in rx]
        pre = st.session_state.pop("med_doc", None)  # set by the button on the reports page
        doc_id = st.selectbox(
            t("md_pick_rx"),
            ids,
            index=ids.index(pre) if pre in ids else 0,
            format_func=lambda i: next(f"{d['title']} · {d['doc_date']}" for d in rx if d["id"] == i),
        )
        # backend guesses medicines from the OCR text line by line. the patient checks each one before saving
        res = api.attempt(api.get, f"/me/medicines/suggest/{doc_id}")
        if res is None:
            return
        found = res["suggestions"]
        if not found:
            st.info(t("md_none_found"))
        else:
            st.warning(t("md_found"))
            picked = []
            for n, m in enumerate(found):
                with st.container(border=True):
                    st.caption(t("md_from_line", line=m["line"]))
                    # doc_id in the keys so switching prescription gives fresh boxes
                    use = st.checkbox(t("md_include"), value=True, key=f"sg_{doc_id}_{n}_use")
                    vals = _edit_fields(f"sg_{doc_id}_{n}", {**m, "document_id": doc_id})
                    if use:
                        picked.append(vals)
            if st.button(t("md_add_selected"), type="primary", disabled=not picked):
                _save(picked)

    with st.expander(t("md_by_hand")):
        vals = _edit_fields("hand", {})
        if st.button(t("md_add"), type="primary", key="hand_add"):
            _save([vals])


# saves them one by one. the success message goes via session_state so it survives the rerun
def _save(meds):
    try:
        for m in meds:
            api.post("/me/medicines", m)
        st.session_state.med_flash = t("md_added", n=len(meds))
        st.rerun()
    except ApiError as e:
        st.error(str(e))


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    st.header(t("md_title"))
    if msg := st.session_state.pop("med_flash", None):  # left by _save before the rerun
        st.success(msg)
    # load once here and hand it to the tabs
    try:
        data = api.get("/me/medicines")
    except ApiError as e:
        st.error(str(e))
        return
    tabs = [t("md_tab_today"), t("md_tab_list"), t("md_tab_add")]
    today_tab, list_tab, add_tab = page_tabs(tabs, "md_tab")
    with today_tab:
        _today(data)
    with list_tab:
        _list(data)
    with add_tab:
        _add()
