# gentle exercise ideas that adapt to how the patient's recent diary days went, plus a simple weekly log
from datetime import date
from html import escape

import streamlit as st

from frontend.components.layout import stat_tiles
from frontend.components.ui import page_tabs
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

CSS = """
<style>
.cu-plan { background: var(--card); border: 1px solid var(--line); border-left: 4px solid var(--accent);
  border-radius: 12px; padding: 14px 18px; margin-bottom: 12px; }
.cu-plan.flare { border-left-color: #C2410C; }
.cu-plan h4 { margin: 0 0 4px; padding: 0; font-size: 17px; }
.cu-plan p { margin: 0; color: var(--muted); }
.cu-bar { height: 10px; border-radius: 99px; background: #ECEAE5; overflow: hidden; margin: 8px 0 4px; }
.cu-bar > div { height: 100%; background: var(--accent); border-radius: 99px; }
.cu-ex-why { color: var(--muted); font-size: 13.5px; margin: -4px 0 6px; }
.cu-quote { border-left: 3px solid var(--line); padding: 2px 0 2px 12px; margin: 8px 0; font-size: 14px; }
.cu-quote span { display: block; font-size: 12px; color: var(--muted); margin-top: 2px; }
</style>
"""


# used as a button on_click, so the message goes in session_state and shows as a toast after the rerun
def _log(activity: str, minutes: int):
    try:
        api.post("/me/activities", {"activity": activity, "minutes": minutes})
        st.session_state.fit_flash = t("fi_added", n=minutes)
    except ApiError as e:
        st.session_state.fit_flash = str(e)


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    st.header(t("fi_title"))
    try:
        p = api.get("/me/fitness")
    except ApiError as e:
        st.error(str(e))
        return
    if msg := st.session_state.pop("fit_flash", None):
        st.toast(msg)

    # level comes from the backend based on recent diary days. 'flare' gets the orange border
    lv = p["level"]
    st.markdown(
        f'<div class="cu-plan {lv}"><h4>{escape(t(f"lv_{lv}_t"))}</h4><p>{escape(t(f"lv_{lv}"))}</p></div>',
        unsafe_allow_html=True,
    )

    sugg_tab, week_tab, safe_tab = page_tabs(
        [f"🏃 {t('fi_suggested')}", f"📅 {t('fi_week')}", f"🛡️ {t('fi_safe')}"], "fi_tab"
    )
    with sugg_tab:
        cols = st.columns(2, gap="medium")
        # k gets reused as the exercise key inside, but the column is already picked by then
        for k, ex in enumerate(p["exercises"]):
            with cols[k % 2], st.container(border=True):
                k = ex["key"]
                st.markdown(f"**{ex['icon']} {t('ex_' + k)}** · {t('fi_about', n=ex['minutes'])}")
                st.markdown(f'<div class="cu-ex-why">{escape(t(f"ex_{k}_why"))}</div>', unsafe_allow_html=True)
                # each exercise has 3 steps in the translations (ex_<key>_1..3)
                for n in (1, 2, 3):
                    st.markdown(f"{n}. {t(f'ex_{k}_{n}')}")
                st.button(
                    t("fi_did", n=ex["minutes"]),
                    key=f"did_{ex['key']}",
                    on_click=_log,
                    args=(ex["key"], ex["minutes"]),
                    width="stretch",
                )

    with week_tab:
        # progress bar width, capped at 100 and no divide by zero if there's no goal
        pct = min(100, round(100 * p["week_minutes"] / p["week_goal"])) if p["week_goal"] else 0
        stat_tiles(
            [
                (t("fi_active"), t("fi_min", n=p["week_minutes"])),
                (t("fi_goal"), t("fi_min", n=p["week_goal"])),
                (t("fi_sessions"), len(p["log"])),
            ]
        )
        st.markdown(f'<div class="cu-bar"><div style="width:{pct}%"></div></div>', unsafe_allow_html=True)
        st.caption(t("fi_goal_note"))

        # log something that isn't one of the suggestions
        with st.expander(t("fi_other")):
            with st.form("log_other", clear_on_submit=True):
                c1, c2 = st.columns([2, 1])
                what = c1.text_input(t("fi_what"), placeholder=t("fi_what_ph"))
                mins = c2.number_input(t("fi_minutes"), 1, 300, 15)
                if st.form_submit_button(t("t_add")) and what.strip():
                    _log(what, int(mins))
                    st.rerun()

        if p["log"]:
            # the log stores the english name for suggested exercises, so map it back to the translated one
            names = {name: t("ex_" + key) for name, key in p["exercise_keys"].items()}
            for a in p["log"]:
                c1, c2 = st.columns([5, 1], vertical_alignment="center")
                c1.write(f"{a['date']} · {names.get(a['activity'], a['activity'])} · {t('fi_min', n=a['minutes'])}")
                if c2.button(t("t_remove"), key=f"rm_{a['id']}", type="tertiary"):
                    try:
                        api.delete(f"/me/activities/{a['id']}")
                    except ApiError as e:
                        st.error(str(e))
                    st.rerun()

    with safe_tab:
        for n in (1, 2, 3, 4):
            st.markdown(f"- {t(f'fi_s{n}')}")

        with st.expander(t("fi_research")):
            st.caption(t("fi_research_note"))
            for q in p["research"]:
                st.markdown(
                    f'<div class="cu-quote">{escape(q["text"])}<span>📄 {escape(q["source"].removesuffix(".pdf"))}'
                    f", page {q['page']}</span></div>",
                    unsafe_allow_html=True,
                )
    st.caption(f"{t('fi_disclaimer')} {date.today():%d %b %Y}")
