# diary page, 3 tabs:
#   fill in yourself - the boxes (in the patient's language) + the doctor's usual questions -> save
#   write it         - own words -> Save fills every box on the server; Preview shows the boxes filled first, to check
#   my history       - past days with filters
import json
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from frontend.components.layout import go
from frontend.components.ui import flag_banner, page_tabs
from frontend.i18n import examples, t, window
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# doctor questions: key -> (question text key, [(answer value, label key)], multi-select?)
YES_NO = [("yes", "yes"), ("no", "no")]
DOCTOR_QUESTIONS = [
    ("night", "q_night", YES_NO, False),
    ("mucus", "q_mucus", YES_NO, False),
    (
        "stool_form",
        "q_stool_form",
        [("hard", "o_hard"), ("normal", "o_normal"), ("soft", "o_soft"), ("watery", "o_watery")],
        False,
    ),
    ("appetite", "q_appetite", [("normal", "o_app_normal"), ("less", "o_less"), ("very_poor", "o_very_poor")], False),
    ("nausea", "q_nausea", YES_NO, False),
    ("tired", "q_tired", YES_NO, False),
    ("missed_dose", "q_missed_dose", YES_NO + [("no_medicine", "o_no_medicine")], False),
    ("painkiller", "q_painkiller", YES_NO, False),
    ("outside_food", "q_outside_food", YES_NO, False),
    (
        "other_symptoms",
        "q_other",
        [("joints", "o_joints"), ("mouth_ulcers", "o_mouth_ulcers"), ("eyes", "o_eyes"), ("skin", "o_skin")],
        True,
    ),
]

# word scales shown to the patient; the 0-10 number underneath keeps the doctor's charts working
# (upper bound of the band, value saved, label key)
SCALES = {
    "pain": [
        (0, 0, "sv_none"),
        (3, 3, "sv_mild"),
        (6, 5, "sv_moderate"),
        (8, 8, "sv_severe"),
        (10, 10, "sv_unbearable"),
    ],
    "sleep_quality": [
        (2, 1, "sv_vpoor"),
        (4, 3, "sv_poor"),
        (6, 5, "sv_okay"),
        (8, 8, "sv_good"),
        (10, 10, "sv_vgood"),
    ],
    "mood": [(2, 1, "sv_vlow"), (4, 3, "sv_low"), (6, 5, "sv_okay"), (8, 8, "sv_good"), (10, 10, "sv_vgood")],
}


# which band a 0-10 number falls in, e.g. pain 4 -> the 'moderate' band
def _band(key, v):
    return next(b for b in SCALES[key] if v <= b[0])


# number -> word, for showing it back (history table, the 'saved as' list)
def level(key, v):
    return "" if v is None else t(_band(key, v)[2])


# slider that only offers the words. v goes in the key so each version of the form gets its own widgets
def _scale(key, label, v, start):
    labels = {val: t(lab) for _, val, lab in SCALES[key]}
    return st.select_slider(
        t(label), list(labels), value=_band(key, start)[1], format_func=labels.get, key=f"{key}_{v}"
    )


# order + labels for the 'saved as' list after Save in the write tab
FIELD_LABELS = [
    ("stool_count", "f_stool"),
    ("pain", "f_pain"),
    ("blood", "f_blood"),
    ("fever", "f_fever"),
    ("urgency", "f_urgency"),
    ("sleep_quality", "f_sleep"),
    ("mood", "f_mood"),
]


# warning banner after a save, plus a shortcut to book a gastro if it looks bad
def _flags(flags, key):
    flag_banner(flags)
    if flags["level"] in ("urgent", "soon"):
        if st.button(t("d_find_doctor"), key=f"fd_{key}"):
            st.session_state.specialty_pref = "Gastroenterologist"  # find_doctor opens on this
            go("find_doctor")


# the doctor's usual questions, two per row. only the ones actually answered end up in the dict
def _doctor_questions(v, start=None) -> dict:
    start = start or {}
    with st.container(border=True):
        st.markdown(f"**🩺 {t('dq_title')}**")
        st.caption(t("dq_sub"))
        answers: dict[str, str | list[str]] = {}
        cols = st.columns(2, gap="large")
        for n, (key, q, opts, multi) in enumerate(DOCTOR_QUESTIONS):
            labels = {val: t(lab) for val, lab in opts}
            # the multi-pick one (other symptoms) gets the full width
            with cols[n % 2] if not multi else st.container():
                if multi:
                    picked = st.pills(
                        t(q),
                        list(labels),
                        format_func=labels.__getitem__,
                        selection_mode="multi",
                        default=[x for x in start.get(key, []) if x in labels],
                        key=f"dq_{key}_{v}",
                    )
                    if picked:
                        answers[key] = picked
                else:
                    # index=None means nothing picked yet, so unanswered questions just get left out
                    keys = list(labels)
                    choice = st.radio(
                        t(q),
                        keys,
                        format_func=labels.__getitem__,
                        horizontal=True,
                        key=f"dq_{key}_{v}",
                        index=keys.index(start[key]) if start.get(key) in keys else None,
                    )
                    if choice:
                        answers[key] = choice
        return answers


# v gets glued onto every widget key. change it and streamlit treats them as brand new (empty) widgets
def _form(f: dict, v: str, raw_text: str = "", extra_start: dict | None = None):
    """the boxes, always labelled in the patient's language. f = values to start with (None = empty)"""
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        d = st.date_input(
            t("f_date"),
            value=date.fromisoformat(f["date"]) if f.get("date") else date.today(),
            max_value=date.today(),
            key=f"date_{v}",
        )
        stool = st.number_input(t("f_stool"), 0, 30, value=f.get("stool_count") or 0, key=f"stool_{v}")
        pain = _scale("pain", "f_pain", v, f.get("pain") or 0)
    with c2:
        blood = st.checkbox(t("f_blood"), value=bool(f.get("blood")), key=f"blood_{v}")
        fever = st.checkbox(t("f_fever"), value=bool(f.get("fever")), key=f"fever_{v}")
        urgency = st.checkbox(t("f_urgency"), value=bool(f.get("urgency")), key=f"urg_{v}")
    with c3:
        sleep = _scale("sleep_quality", "f_sleep", v, f["sleep_quality"] if f.get("sleep_quality") is not None else 5)
        mood = _scale("mood", "f_mood", v, f["mood"] if f.get("mood") is not None else 5)

    extra = _doctor_questions(v, extra_start)
    notes = st.text_input(t("f_notes"), key=f"notes_{v}")
    # gives back the flags from the backend if it saved, None otherwise
    if st.button(t("d_save"), type="primary", key=f"save_{v}"):
        entry = {
            "date": d.isoformat(),
            "raw_text": raw_text,
            "stool_count": int(stool),
            "blood": int(blood),
            "pain": int(pain),
            "urgency": int(urgency),
            "fever": int(fever),
            "sleep_quality": int(sleep),
            "mood": int(mood),
            "notes": notes,
            "extra": extra,
        }
        try:
            return api.post("/entry/save", entry)["flags"]
        except ApiError as e:
            st.error(str(e))
    return None


# fill in yourself tab
def _manual():
    st.caption(t("d_manual_sub"))
    v = f"m{st.session_state.get('manual_v', 0)}"
    flags = _form({}, v)
    # keep the flags in session_state, otherwise the rerun below wipes the banner
    if flags:
        st.session_state.manual_flags = flags
        st.session_state.manual_v = st.session_state.get("manual_v", 0) + 1  # empty boxes for the next entry
        st.rerun()
    if st.session_state.get("manual_flags"):
        _flags(st.session_state.manual_flags, "manual")


# how one field reads in the 'saved as' list. None = the text didn't mention it
def _shown(key, val):
    if val is None:
        return t("d_not_mentioned")
    if key in ("blood", "fever", "urgency"):
        return t("yes") if val else t("no")
    return level(key, val) if key in SCALES else str(val)


# write it tab: the patient types a line in their own words and the backend fills the boxes
def _write():
    st.caption(t("d_write_sub"))
    with st.expander(t("d_examples")):
        for ex in examples():
            st.code(ex, language=None)
    text = st.text_area(t("d_entry"), key="diary_text", height=110, placeholder=examples()[0])

    # Save = read the text and save straight away. Preview = read it, nothing saved yet, show the boxes to check
    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button(t("d_save_direct"), type="primary", width="stretch"):
        if not text.strip():
            st.warning(t("d_need_text"))
        else:
            try:
                st.session_state.write_result = api.post("/entry/save_text", {"text": text})
                st.session_state.preview = None  # only one of the two results shows at a time
            except ApiError as e:
                st.error(str(e))
    if c2.button(t("d_preview"), width="stretch"):
        if not text.strip():
            st.warning(t("d_need_text"))
        else:
            try:
                st.session_state.preview = api.post("/entry/preview", {"text": text})
                st.session_state.write_result = None
                st.session_state.preview_flags = None
                # new widget keys so the boxes refill from this preview
                st.session_state.write_v = st.session_state.get("write_v", 0) + 1
            except ApiError as e:
                st.error(str(e))

    # result of a direct save: what the backend understood + any warning
    r = st.session_state.get("write_result")
    if r:
        if not r.get("saved"):
            st.warning(t("d_not_saved"))
        else:
            f = r["fields"]
            st.success(t("d_saved_as"))
            # split(' (') drops the bracket bit from the label so the list stays short
            st.markdown(
                "  \n".join(f"- {t(lab).split(' (')[0]}: **{_shown(k, f[k])}**" for k, lab in FIELD_LABELS)
                + f"  \n- {t('f_date')}: **{f['date']}**"
            )
            if r.get("extra"):
                st.markdown(f"**🩺 {t('dq_title')}:** {_answers_text(r['extra'])}")
            # bits of the text it couldn't work out
            for code in r.get("unclear", []):
                st.info(t("u_" + code))
            st.caption(t("d_edit_hint"))
            _flags(r["flags"], "write")

    # preview: same boxes as the manual tab but filled from the text. patient fixes anything wrong, then saves
    p = st.session_state.get("preview")
    if p:
        st.subheader(t("d_understood"))
        st.caption(t("d_check"))
        for code in p["unclear"]:
            st.info(t("u_" + code))
        flags = _form(p["fields"], f"w{st.session_state.get('write_v', 0)}", raw_text=text, extra_start=p.get("extra"))
        if flags:
            st.session_state.preview_flags = flags
        if st.session_state.get("preview_flags"):
            _flags(st.session_state.preview_flags, "preview")


# page_tabs keeps whichever tab was open across reruns
def render():
    st.header(t("d_title"))
    manual_tab, write_tab, history_tab = page_tabs([t("d_tab_manual"), t("d_tab_write"), t("d_tab_history")], "d_tab")
    with manual_tab:
        _manual()
    with write_tab:
        _write()
    with history_tab:
        _history()


def _answers_text(raw) -> str:
    # stored answers -> short text in the patient's language: "रात में उठना: हाँ, जोड़ों में दर्द"
    if isinstance(raw, dict):  # fresh from the api
        x = raw
    else:  # json text as stored in the db
        try:
            x = json.loads(raw) if raw else {}
        except (TypeError, ValueError):
            return ""
    parts = []
    for key, q, opts, multi in DOCTOR_QUESTIONS:
        if key not in x:
            continue
        labels = dict(opts)
        if multi:
            parts += [t(labels[v]) for v in x[key] if v in labels]
        elif x[key] in labels:
            parts.append(f"{t(q).rstrip('?')}: {t(labels[x[key]])}")
    return " · ".join(parts)


# quick filter pills on the history tab
FILTERS = {
    "blood": "h_f_blood",
    "fever": "h_f_fever",
    "pain": "h_f_pain",
    "urgency": "h_f_urgency",
    "warning": "h_f_warning",
}


# history tab: pick a period, filter, search, then a table + csv download
def _history():
    c1, c2 = st.columns([2, 3])
    choice = c1.selectbox(
        t("h_period"),
        [7, 30, 90, 180, 365, 0],
        index=2,
        format_func=lambda d: t("h_custom") if d == 0 else window(d),
        key="h_period",
    )
    # 0 in the list above means custom dates
    if choice == 0:
        # the api goes back 2 years at most, so the picker does too (older dates would just show nothing)
        rng = c2.date_input(
            t("h_dates"),
            value=(date.today() - timedelta(days=29), date.today()),
            min_value=date.today() - timedelta(days=729),
            max_value=date.today(),
            key="h_range",
        )
        if isinstance(rng, (tuple, list)) and len(rng) == 2:
            start, end = rng
        else:  # only the first date picked so far
            start = end = rng[0] if rng else date.today()
    else:
        start, end = date.today() - timedelta(days=choice - 1), date.today()
    only = st.pills(
        t("h_only"), list(FILTERS), format_func=lambda k: t(FILTERS[k]), selection_mode="multi", key="h_only"
    )
    search = st.text_input(t("h_search"), key="h_search").strip().lower()

    # the api only takes 'days back' (max 730), so fetch enough and trim to the exact range below
    try:
        days_back = (date.today() - start).days + 1
        es = api.get("/entries", days=min(max(days_back, 1), 730))
    except ApiError as e:
        st.error(str(e))
        return
    es = [e for e in es if start.isoformat() <= e["date"] <= end.isoformat()]
    # pain counts from 'moderate' up (5 on the hidden 0-10)
    rules = {
        "blood": lambda e: e["blood"] == 1,
        "fever": lambda e: e["fever"] == 1,
        "pain": lambda e: (e["pain"] or 0) >= 5,
        "urgency": lambda e: e["urgency"] == 1,
        "warning": lambda e: e["flags"] in ("soon", "urgent"),
    }
    for f in only or []:
        es = [e for e in es if rules[f](e)]
    if search:
        es = [e for e in es if search in (e["raw_text"] or "").lower() or search in (e["notes"] or "").lower()]

    if not es:
        st.info(t("h_none"))
        return
    st.caption(t("h_count", n=len(es)))

    def tick(v):
        return "✔" if v == 1 else ""

    warn = {"soon": t("h_w_soon"), "urgent": t("h_w_urgent")}
    # newest first. seeded demo rows have '(demo data)' as their text, so hide that
    df = pd.DataFrame(
        [
            {
                t("h_c_date"): e["date"],
                t("h_c_stool"): e["stool_count"],
                t("h_c_pain"): level("pain", e["pain"]),
                t("h_c_blood"): tick(e["blood"]),
                t("h_c_fever"): tick(e["fever"]),
                t("h_c_urgency"): tick(e["urgency"]),
                t("h_c_sleep"): level("sleep_quality", e["sleep_quality"]),
                t("h_c_mood"): level("mood", e["mood"]),
                t("h_c_warning"): warn.get(e["flags"], ""),
                t("h_c_written"): " ".join(x for x in (e["raw_text"], e["notes"]) if x and x != "(demo data)"),
                t("h_c_answers"): _answers_text(e.get("extra")),
            }
            for e in reversed(es)
        ]
    )
    st.dataframe(df, hide_index=True, width="stretch")
    # utf-8-sig so excel opens the hindi text properly
    st.download_button(
        t("h_download"), df.to_csv(index=False).encode("utf-8-sig"), f"chronucare_diary_{start}_{end}.csv", "text/csv"
    )
