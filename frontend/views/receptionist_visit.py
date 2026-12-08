# one visit for the receptionist: mark it complete, then attach the prescription scan
import streamlit as st

from frontend.components.layout import go
from frontend.services import api_client as api
from frontend.services.api_client import ApiError
from frontend.views.receptionist_common import appointments


def render():
    # set by open_visit in receptionist_common
    appt_id = st.session_state.get("reception_appt")
    back = st.session_state.get("reception_back", "reception_upcoming")
    # back to whichever list we came from
    if st.button("← Back to patient list", type="tertiary"):
        go("history" if back == "reception_history" else "appointments")
    if not appt_id:
        st.info("Choose an appointment from the list first.")
        return
    try:
        a = api.get(f"/receptionist/appointments/{appt_id}")
    except ApiError as e:
        st.error(str(e))
        return
    st.header(a["patient_name"].replace(" (demo patient)", ""))
    c1, c2, c3 = st.columns(3)
    c1.metric("Appointment", f"{a['date']} · {a['time']}")
    c2.metric("Doctor", a["doctor_name"].replace(" (Demo)", ""))
    c3.metric("Status", "Completed" if a["status"] == "completed" else "Upcoming")
    st.write(f"**Phone:** {a.get('patient_phone') or 'Not provided'}")
    st.write(f"**Reason:** {a.get('reason') or '—'}")
    # the scan upload only opens up once the visit is marked complete
    if a["status"] != "completed":
        if st.button("Mark appointment complete", type="primary"):
            try:
                api.patch(f"/receptionist/appointments/{appt_id}/complete", {})
                # a completed visit lives in history now, so back should go there
                st.session_state.reception_back = "reception_history"
                st.rerun()
            except ApiError as e:
                st.error(str(e))
        st.info("Mark the consultation complete to add its prescription scan.")
        return

    st.subheader("Prescription scan")
    st.caption("The scan will appear in the patient's Reports & Prescriptions and in this appointment's doctor file.")
    # clear_on_submit resets the uploader once it's been sent
    with st.form("reception_prescription", clear_on_submit=True):
        f = st.file_uploader("Prescription PDF or image", type=["pdf", "jpg", "jpeg", "png", "webp"])
        title = st.text_input("Document name", value="Prescription")
        upload = st.form_submit_button("Upload prescription", type="primary")
    if upload:
        if not f:
            st.warning("Choose a PDF or image first.")
        else:
            # backend saves the file and reads the text out of it (ocr), can take a bit
            with st.spinner("Saving prescription and reading its text…"):
                try:
                    doc = api.post_file(
                        f"/receptionist/appointments/{appt_id}/prescription",
                        f.name,
                        f.getvalue(),
                        f.type or "application/octet-stream",
                        {"title": title},
                    )
                    st.success("Prescription saved to the patient record and attached to this appointment.")
                    if doc.get("ocr_text"):
                        with st.expander("Text read from the prescription"):
                            st.write(doc["ocr_text"])
                    else:
                        st.info(
                            "The file is saved, but no text could be read automatically. "
                            "The original is available to the patient and doctor."
                        )
                except ApiError as e:
                    st.error(str(e))

    # refetch the history list to see if this visit has a scan now (catches one uploaded just above too)
    linked = next((x for x in appointments(history=True) or [] if x["id"] == appt_id), None)
    if linked and linked["has_prescription"]:
        st.success("A prescription scan is attached to this appointment.")
