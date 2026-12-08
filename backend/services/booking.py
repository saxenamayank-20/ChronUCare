# booking a slot - the UPDATE ... WHERE booked = 0 makes sure two people can't grab the same slot
from datetime import date

from backend.db import get_conn, one, rows


# the API turns this into a "pick another slot" message
class SlotTaken(Exception):
    pass


SYMPTOM_WINDOWS = (30, 90, 180, 365)  # days of diary a patient can share
DOC_WINDOWS = (0, 90, 180, 365, 730)  # days of reports & prescriptions (0 = don't share)


def book(
    patient_id: int, slot_id: int, consent_share: bool, symptoms_days: int = 90, docs_days: int = 0, reason: str = ""
) -> dict:
    # anything not in the allowed lists falls back to the default instead of erroring
    symptoms_days = symptoms_days if symptoms_days in SYMPTOM_WINDOWS else 90
    docs_days = docs_days if docs_days in DOC_WINDOWS else 0
    conn = get_conn()
    try:
        # rowcount 0 means someone else got there first (or the slot doesn't exist)
        cur = conn.execute("UPDATE slots SET booked = 1 WHERE id = ? AND booked = 0", (slot_id,))
        if cur.rowcount == 0:
            conn.rollback()
            raise SlotTaken("This slot was just booked. Please pick another one.")
        slot = conn.execute("SELECT * FROM slots WHERE id = ?", (slot_id,)).fetchone()
        assert slot is not None  # the UPDATE above just matched it
        appt_id = conn.insert(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, consent_share, status, share_symptoms_days, "
            "share_docs_days, reason) VALUES (?, ?, ?, ?, 'booked', ?, ?, ?)",
            (
                patient_id,
                slot["doctor_id"],
                slot_id,
                1 if consent_share else 0,
                symptoms_days,
                docs_days,
                (reason or "").strip()[:300],  # cap the reason so nobody pastes an essay
            ),
        )
        conn.commit()
    finally:
        conn.close()
    # read it back with the doctor/patient names joined in
    return get_appointment(appt_id)


# one appointment with everything the screens need. has_prescription is 1 if a prescription the patient
# shared is linked to this visit
def get_appointment(appt_id: int):
    return one(
        "SELECT a.id, a.patient_id, a.doctor_id, a.consent_share, a.status, s.date, s.time, "
        "a.share_symptoms_days, a.share_docs_days, a.reason, "
        "EXISTS (SELECT 1 FROM appointment_documents ad JOIN documents doc ON doc.id = ad.document_id "
        "WHERE ad.appointment_id = a.id AND doc.kind = 'prescription' AND doc.shared = 1) AS has_prescription, "
        "d.name AS doctor_name, d.clinic, d.area, d.specialty, p.name AS patient_name, p.phone AS patient_phone "
        "FROM appointments a JOIN slots s ON s.id = a.slot_id "
        "JOIN doctors d ON d.id = a.doctor_id JOIN patients p ON p.id = a.patient_id "
        "WHERE a.id = ?",
        (appt_id,),
    )


# all of a doctor's appointments, oldest first
def doctor_appointments(doctor_id: int):
    return rows(
        "SELECT a.id, a.patient_id, a.consent_share, a.status, s.date, s.time, p.name AS patient_name, "
        "a.share_symptoms_days, a.share_docs_days, a.reason, "
        "EXISTS (SELECT 1 FROM appointment_documents ad JOIN documents doc ON doc.id = ad.document_id "
        "WHERE ad.appointment_id = a.id AND doc.kind = 'prescription' AND doc.shared = 1) AS has_prescription "
        "FROM appointments a JOIN slots s ON s.id = a.slot_id JOIN patients p ON p.id = a.patient_id "
        "WHERE a.doctor_id = ? ORDER BY s.date, s.time",
        (doctor_id,),
    )


# front desk list for one doctor. history = done or already in the past, otherwise what's still coming up.
# here has_prescription doesn't check doc.shared - the desk only needs to know if one was written
def receptionist_appointments(doctor_id: int, history: bool = False):
    status_filter = "(a.status = 'completed' OR s.date < ?)" if history else "(a.status != 'completed' AND s.date >= ?)"
    return rows(
        "SELECT a.id, a.patient_id, a.doctor_id, a.status, s.date, s.time, p.name AS patient_name, "
        "p.phone AS patient_phone, d.name AS doctor_name, d.clinic, d.specialty, a.reason, "
        "EXISTS (SELECT 1 FROM appointment_documents ad JOIN documents doc ON doc.id = ad.document_id "
        "WHERE ad.appointment_id = a.id AND doc.kind = 'prescription') AS has_prescription "
        "FROM appointments a JOIN slots s ON s.id = a.slot_id JOIN patients p ON p.id = a.patient_id "
        "JOIN doctors d ON d.id = a.doctor_id WHERE a.doctor_id = ? AND " + status_filter + " ORDER BY s.date, s.time",
        (doctor_id, date.today().isoformat()),
    )


def patient_appointments(patient_id: int, since: str | None = None):
    # upcoming + past visits (the app shows the last 6 months of past ones)
    sql = (
        "SELECT a.id, a.consent_share, a.status, s.date, s.time, d.name AS doctor_name, d.specialty, "
        "a.share_symptoms_days, a.share_docs_days, a.reason, "
        "EXISTS (SELECT 1 FROM appointment_documents ad JOIN documents doc ON doc.id = ad.document_id "
        "WHERE ad.appointment_id = a.id AND doc.kind = 'prescription' AND doc.shared = 1) AS has_prescription, "
        "d.clinic, d.area FROM appointments a JOIN slots s ON s.id = a.slot_id "
        "JOIN doctors d ON d.id = a.doctor_id WHERE a.patient_id = ?"
    )
    args: list[object] = [patient_id]
    if since:
        sql, args = sql + " AND s.date >= ?", args + [since]
    return rows(sql + " ORDER BY s.date, s.time", tuple(args))
