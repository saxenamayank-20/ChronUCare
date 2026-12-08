# Doctor's appointment-scoped patient details screen.
import json
from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from frontend.components.layout import go
from frontend.components.ui import lab_chart, page_tabs, trend_charts
from frontend.i18n import S
from frontend.notes import lab_notes, symptom_notes
from frontend.services import api_client as api
from frontend.services.api_client import ApiError
from frontend.views.doctor_common import _shared

KINDS = {
    "prescription": "💊 Prescription",
    "report": "🧪 Lab / test report",
    "scan": "🩻 Scan / imaging",
    "other": "📄 Other",
}
CSS = """
<style>
.cu-glance { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px; }
.cu-glance div { padding: 4px 0; border-bottom: 1px dashed var(--line); font-size: 14.5px; }
.cu-glance div:last-child { border-bottom: none; }
.cu-glance .warn { color: #9A3412; }
.cu-follow { background: var(--accent-soft); border-radius: 12px; padding: 12px 16px; font-size: 14.5px; }
</style>
"""
ICON = {"warn": "⚠️", "good": "✅", "info": "ℹ️"}
DOCTOR_WORDING = {"n_blood_recent": "Blood on {n} of the last 7 days."}


def en(key, **kw):
    return DOCTOR_WORDING.get(key, S[key][0]).format(**kw)


# ---------- patient file ----------
def _answers_text(raw) -> str:
    try:
        x = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        return ""
    return ", ".join(
        f"{k.replace('_', ' ')}: {', '.join(v) if isinstance(v, list) else v.replace('_', ' ')}" for k, v in x.items()
    )


def _days(n):
    return f"{n} day{'s' if n != 1 else ''}"


def _lab_lines(labs, skip_ok=False):
    out = []
    for lvl, k, v, change in lab_notes(labs.get("values", []), labs.get("tests", {})):
        if skip_ok and k == "l_ok":
            continue
        line = en(k, test=labs["tests"][v["test_key"]]["name"], **{x: y for x, y in v.items() if x != "test_key"})
        out.append((lvl, line + (" " + en(change[0], **change[1]) if change else "")))
    return out


def _glance(r) -> list[tuple[str, str]]:
    """the summary box: one line per thing worth knowing, from everything shared"""
    out = []
    if r.get("symptoms_shared"):
        days = r["appointment"]["share_symptoms_days"]
        for lvl, k, v in symptom_notes(r["entries"], days, date.fromisoformat(r["window_end"])):
            if k != "n_logged":
                out.append((lvl, en(k, **v)))
        for i in r["summary"]["extras"]["items"]:
            out.append(("info", f"{i['label']}: {_days(i['days'])}"))
        a7 = (r.get("medicines") or {}).get("adherence_7", {})
        if a7.get("due"):
            missed = a7["due"] - a7["taken"]
            out.append(
                (
                    "warn" if missed else "good",
                    f"Medicines: {a7['taken']} of {a7['due']} doses taken in the last 7 days"
                    + (f" ({missed} missed)." if missed else "."),
                )
            )
    if r.get("docs_shared"):
        out += _lab_lines(r.get("labs") or {}, skip_ok=True)
    return out


def _box(lines):
    if lines:
        body = "".join(f'<div class="{lvl}">{ICON[lvl]} {escape(text)}</div>' for lvl, text in lines)
        st.markdown(f'<div class="cu-glance">{body}</div>', unsafe_allow_html=True)


def _summary_tab(r):
    a = r["appointment"]
    lv = r.get("last_visit")
    follow = (
        f"<b>Last visit with you:</b> {lv['date']} {lv['time']}: {escape(lv['reason'] or 'no reason given')}. "
        "Follow up on this today."
        if lv
        else "<b>First visit with you.</b>"
    )
    st.markdown(f'<div class="cu-follow">{follow}</div>', unsafe_allow_html=True)
    st.write("")
    if r.get("symptoms_shared"):
        s = r["summary"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(f"Toilet visits / day ({a['share_symptoms_days']}d)", s["avg_stool"])
        c2.metric(f"Avg pain ({a['share_symptoms_days']}d)", s["avg_pain"])
        c3.metric("Days with blood", s["blood_days"])
        c4.metric("Days with fever", s["fever_days"])
    st.markdown("**At a glance**")
    lines = _glance(r)
    if lines:
        _box(lines)
    else:
        st.caption("Nothing of note in what was shared.")
    if r.get("symptoms_shared"):
        st.markdown("**Questions the patient may ask**")
        for q in r["summary"]["questions"]:
            st.write(f"- {q}")


def _symptoms_tab(r, appt_id):
    if not r.get("symptoms_shared"):
        st.info("The patient did not share their symptom diary for this visit.")
        return
    s, days = r["summary"], r["appointment"]["share_symptoms_days"]
    tw, lw = s["this_week"], s["last_week"]
    if s["trend"] == "worse":
        st.warning(f"Symptoms getting worse this week. Blood on {tw['blood_days']} of the last 7 days.")
    st.caption(
        f"Diary from {s['from']} to {s['to']} ({days} days shared). This week: {tw['avg_stool']} visits/day, "
        f"pain {tw['avg_pain']}. Last week: {lw['avg_stool']} visits/day, pain {lw['avg_pain']}."
    )
    trend_charts(r["entries"], f"doc_{appt_id}")
    ex = s.get("extras") or {}
    if ex.get("items"):
        st.markdown(f"**Answers to your usual questions** (answered on {ex['answered_days']} days)")
        st.markdown("  \n".join(f"- {i['label']}: **{_days(i['days'])}**" for i in ex["items"]))
    with st.expander("Diary entries"):
        df = pd.DataFrame(r["entries"])
        if not df.empty:
            df["answers"] = df["extra"].apply(_answers_text) if "extra" in df else ""
            df = df[
                [
                    "date",
                    "raw_text",
                    "stool_count",
                    "pain",
                    "blood",
                    "fever",
                    "urgency",
                    "sleep_quality",
                    "mood",
                    "answers",
                    "flags",
                ]
            ]
            st.dataframe(df.iloc[::-1], hide_index=True, width="stretch")


def _documents(appt_id, docs):
    st.markdown("**Reports & prescriptions**")
    if not docs:
        st.caption("No documents shared.")
        return
    for d in docs:
        with st.expander(f"{KINDS.get(d['kind'], KINDS['other'])} · {d['title']} · {d['doc_date']}"):
            left, right = st.columns([1, 1.3], gap="medium")
            try:
                data = api.get_bytes(f"/doctor/appointments/{appt_id}/documents/{d['id']}/file")
            except ApiError as e:
                st.error(str(e))
                data = None
            with left:
                if data and d["mime"].startswith("image/"):
                    st.image(data, width="stretch")
                if data:
                    st.download_button("Download original", data, d["filename"], d["mime"], key=f"ddl_{d['id']}")
            with right:
                st.markdown("**Text read from the document**")
                st.markdown(
                    f'<div class="cu-ocr">{escape(d["ocr_text"] or "(no text could be read)")}</div>',
                    unsafe_allow_html=True,
                )
                st.caption("Read automatically by OCR; check against the original.")


def _reports_tab(r, appt_id):
    linked = r.get("appointment_prescriptions", [])
    regular = r.get("documents", [])
    by_id = {d["id"]: d for d in [*regular, *linked]}
    docs = list(by_id.values())
    shared_tab, add_tab = page_tabs(
        [f"📁 Shared documents ({len(docs)})", "📤 Add prescription scan"], f"dr_rep_{appt_id}"
    )
    with shared_tab:
        if not r.get("docs_shared") and not linked and not docs:
            st.info("The patient did not share reports or prescriptions for this visit.")
        if r.get("docs_shared"):
            st.caption(
                f"Reports & prescriptions from the last {r['appointment']['share_docs_days']} days before the visit."
            )
        if linked:
            st.caption("Prescription added by the clinic after this appointment.")
        labs = r.get("labs") or {"values": [], "tests": {}}
        values, tests = labs["values"], labs["tests"]
        if values:
            present = [k for k in tests if any(v["test"] == k for v in values)]
            cols = st.columns(2, gap="medium")
            for n, k in enumerate(present):
                with cols[n % 2]:
                    lab_chart([v for v in values if v["test"] == k], tests[k], tests[k]["name"], f"d{appt_id}_{k}")
            _box(_lab_lines(labs))
        elif r.get("docs_shared"):
            st.caption("No lab values found in the shared reports.")
        _documents(appt_id, docs)

    with add_tab:
        st.caption("Upload a prescription for this visit — it will appear in the patient's Reports & Prescriptions.")
        with st.form(f"doc_rx_{appt_id}", clear_on_submit=True):
            f = st.file_uploader("Prescription PDF or image", type=["pdf", "jpg", "jpeg", "png", "webp"])
            title = st.text_input("Document name", value="Prescription")
            upload = st.form_submit_button("Upload prescription", type="primary")
        if upload:
            if not f:
                st.warning("Choose a file first.")
            else:
                with st.spinner("Saving prescription and reading its text…"):
                    try:
                        doc = api.post_file(
                            f"/doctor/appointments/{appt_id}/prescription",
                            f.name,
                            f.getvalue(),
                            f.type or "application/octet-stream",
                            {"title": title},
                        )
                        st.success("Prescription saved to the patient record.")
                        if doc.get("ocr_text"):
                            with st.expander("Text read from the prescription"):
                                st.write(doc["ocr_text"])
                        else:
                            st.info(
                                "Saved. No text could be read automatically — the original is available to the patient."
                            )
                    except ApiError as e:
                        st.error(str(e))


SLOT_NAMES = {
    "morning": "Morning 8:00",
    "afternoon": "Afternoon 14:00",
    "evening": "Evening 18:00",
    "night": "Night 21:00",
}


def _medicines_tab(r):
    if not r.get("symptoms_shared"):
        st.info("Medicines are shared together with the symptom diary, which the patient did not share.")
        return
    m = r.get("medicines") or {}
    if not m.get("list"):
        st.info("The patient hasn't added any medicines in ChronUCare.")
        return
    a7, a30 = m["adherence_7"], m["adherence_30"]
    c1, c2 = st.columns(2)
    c1.metric("Doses taken, last 7 days", f"{a7['taken']} / {a7['due']}" if a7["due"] else "—")
    c2.metric("Doses taken, last 30 days", f"{a30['taken']} / {a30['due']}" if a30["due"] else "—")
    st.caption("From the patient's daily checklist ticks. Patient-reported.")
    st.markdown("**Medicines**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Medicine": x["name"],
                    "Dose": x["dose"],
                    "When": ", ".join(SLOT_NAMES[s] for s in x["slots"]),
                    "How often": "Daily" if x["frequency"] == "daily" else "Weekly",
                    "Food": {"after": "After food", "before": "Before food"}.get(x["food"], ""),
                    "From": x["start_date"],
                    "Until": x["end_date"] or "",
                    "Status": "Taking" if x["active"] else "Stopped",
                }
                for x in m["list"]
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    st.markdown("**Missed doses (last 14 days)**")
    if m["missed"]:
        st.dataframe(
            pd.DataFrame(
                [
                    {"Date": x["date"], "Medicine": f"{x['name']} {x['dose']}".strip(), "Time": SLOT_NAMES[x["slot"]]}
                    for x in m["missed"]
                ]
            ),
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("No missed doses.")


def _visits_tab(r):
    if not r["visits"]:
        st.caption("No other visits with you.")
        return
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Date": v["date"],
                    "Time": v["time"],
                    "Reason": v["reason"] or "—",
                    "When": "Upcoming" if v["date"] >= date.today().isoformat() else "Past",
                }
                for v in r["visits"]
            ]
        ),
        hide_index=True,
        width="stretch",
    )


def render_patient():
    st.markdown(CSS, unsafe_allow_html=True)
    appt_id = st.session_state.get("doctor_appt")
    back = st.session_state.get("doctor_back", "appointments")
    if st.button(
        "← Back to " + ("upcoming appointments" if back == "appointments" else "patient history"), type="tertiary"
    ):
        go(back)
    if not appt_id:
        st.info("Pick a patient from the list first.")
        return
    try:
        r = api.get(f"/doctor/appointments/{appt_id}")
    except ApiError as e:
        st.error(str(e))
        return
    a = r["appointment"]
    st.header(a["patient_name"].replace(" (demo patient)", ""))
    st.markdown(
        f"**Visit:** {a['date']} at {a['time']}  ·  **Reason:** {a.get('reason') or '—'}  ·  **Shared:** {_shared(a)}"
    )
    if not r["shared"]:
        st.info("The patient did not share their diary or reports for this visit.")
        _visits_tab(r)
        return
    tabs = page_tabs(["📋 Summary", "📈 Symptoms", "🧪 Reports", "💊 Medicines", "🕘 Visits"], f"dr_tab_{appt_id}")
    with tabs[0]:
        _summary_tab(r)
    with tabs[1]:
        _symptoms_tab(r, appt_id)
    with tabs[2]:
        _reports_tab(r, appt_id)
    with tabs[3]:
        _medicines_tab(r)
    with tabs[4]:
        _visits_tab(r)
    st.caption("Patient-reported data, not a clinical record.")


def render():
    render_patient()
