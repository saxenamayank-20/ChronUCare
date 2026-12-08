# My Trends: symptom trends, then report (lab) trends - each with plain-language notes underneath
# so someone who can't read a graph still knows what's high or changing.
from datetime import date
from html import escape

import streamlit as st

from frontend.components.layout import go
from frontend.components.ui import lab_chart, page_tabs, trend_charts
from frontend.i18n import t, window
from frontend.notes import lab_notes, symptom_notes
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# backend status -> (text key, which st box colour to use)
STATUS = {
    "worse": ("status_worse", st.warning),
    "improving": ("status_improving", st.success),
    "about the same": ("status_same", st.info),
    "no comparison": ("status_nocompare", st.info),
    "no data": ("status_nodata", st.info),
}
ICON = {"warn": "⚠️", "good": "✅", "info": "ℹ️"}
# the notes box under the charts
CSS = """
<style>
.cu-notes { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px; }
.cu-notes h5 { margin: 0 0 6px; padding: 0; font-size: 15px; }
.cu-note { padding: 5px 0; line-height: 1.5; font-size: 14.5px; border-bottom: 1px dashed var(--line); }
.cu-note:last-child { border-bottom: none; }
.cu-note.warn { color: #9A3412; }
</style>
"""


# lines = (level, text) pairs, the level picks the icon and colour
def _notes_box(lines: list[tuple[str, str]]):
    if not lines:
        return
    body = "".join(f'<div class="cu-note {lvl}">{ICON[lvl]} {escape(text)}</div>' for lvl, text in lines)
    st.markdown(f'<div class="cu-notes"><h5>📝 {escape(t("t_notes"))}</h5>{body}</div>', unsafe_allow_html=True)


def _symptoms():
    # segmented_control gives None if you click the selected one again, hence the 'or 30'
    days = (
        st.segmented_control(t("t_period"), [7, 30, 90, 180, 365], default=30, format_func=window, key="trend_days")
        or 30
    )
    try:
        entries = api.get("/entries", days=days)
        tr = api.get("/trends")
    except ApiError as e:
        st.error(str(e))
        return

    # this week vs last week. delta_color inverse since going up is bad for all three
    key, box = STATUS[tr["status"]]
    box(f"{t('week_label')} {t(key)}")
    a, b = tr["this_week"], tr["last_week"]
    c1, c2, c3 = st.columns(3)
    c1.metric(t("m_stool"), a["avg_stool"], round(a["avg_stool"] - b["avg_stool"], 1), delta_color="inverse")
    c2.metric(t("m_pain"), a["avg_pain"], round(a["avg_pain"] - b["avg_pain"], 1), delta_color="inverse")
    c3.metric(t("m_blood"), a["blood_days"], a["blood_days"] - b["blood_days"], delta_color="inverse")
    st.caption(t("m_caption"))

    trend_charts(entries, "patient")
    # notes come from frontend/notes.py as (level, text key, values), worked out from the same entries
    _notes_box([(lvl, t(k, **v)) for lvl, k, v in symptom_notes(entries, days)])

    # getting worse -> offer to find a gastro
    if tr["status"] == "worse" and st.button(t("d_find_doctor")):
        st.session_state.specialty_pref = "Gastroenterologist"
        go("find_doctor")


def _reports():
    st.caption(t("t_reports_sub"))
    try:
        data = api.get("/me/labs")
    except ApiError as e:
        st.error(str(e))
        return
    tests, values = data["tests"], data["values"]
    if not values:
        st.info(t("t_no_labs"))
    else:
        # one chart per test that actually has values, two per row
        present = [k for k in tests if any(v["test"] == k for v in values)]
        cols = st.columns(2, gap="medium")
        for n, k in enumerate(present):
            with cols[n % 2]:
                lab_chart([v for v in values if v["test"] == k], tests[k], t(f"lab_{k}"), k)
        lines = []
        # each note is a text key + values, plus sometimes an extra bit about how it changed
        for lvl, k, v, change in lab_notes(values, tests):
            text = t(k, test=t(f"lab_{v['test_key']}"), **{x: y for x, y in v.items() if x != "test_key"})
            if change:
                text += " " + t(change[0], **change[1])
            lines.append((lvl, text))
        _notes_box(lines)
        st.caption(t("t_notes_disclaimer"))

        with st.expander(t("t_all_values")):
            for v in sorted(values, key=lambda v: v["date"], reverse=True):
                c1, c2 = st.columns([5, 1], vertical_alignment="center")
                # ocr = read off an uploaded report, otherwise the patient typed it in
                src = t("t_from_report") if v["source"] == "ocr" else t("t_typed")
                c1.write(
                    f"{v['date']} · {t('lab_' + v['test'])}: **{v['value']:g} {tests[v['test']]['unit']}** · {src}"
                )
                if c2.button(t("t_remove"), key=f"rmlab_{v['id']}", type="tertiary"):
                    if api.attempt(api.delete, f"/me/labs/{v['id']}") is not None:
                        st.rerun()

    # adding a value by hand, e.g. from a report that never got uploaded
    with st.expander(t("t_add_value")):
        with st.form("add_lab", clear_on_submit=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            test = c1.selectbox(t("t_test"), list(tests), format_func=lambda k: f"{t('lab_' + k)} ({tests[k]['unit']})")
            value = c2.number_input(t("t_value"), min_value=0.0, step=0.1, format="%.1f")
            when = c3.date_input(t("f_date"), value=date.today(), max_value=date.today())
            if st.form_submit_button(t("t_add"), type="primary"):
                try:
                    api.post("/me/labs", {"test": test, "value": value, "date": when.isoformat()})
                    st.rerun()
                except ApiError as e:
                    st.error(str(e))


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    st.header(t("t_title"))
    sym, rep = page_tabs([t("tt_symptoms"), t("tt_reports")], "tt_tab")
    with sym:
        _symptoms()
    with rep:
        _reports()
