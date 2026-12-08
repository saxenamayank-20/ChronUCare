# whole journeys through the real API and a real database (SQLite, plus Postgres when TEST_DATABASE_URL is set):
# sign up, diary, booking with consent, what the doctor can and can't see, documents, medicines, labs, fitness.
import io
from datetime import date

from reportlab.pdfgen import canvas

from backend.db import get_conn
from backend.services.auth import hash_password
from scripts.seed_demo import DOCTOR_PASSWORD, DOCTORS, PATIENT_PASSWORD, doctor_username


# small helpers so the tests below stay short
def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _register(client, username: str) -> dict:
    r = client.post(
        "/auth/patient/register",
        json={"name": "Test Patient", "username": username, "password": "longpassword1"},
    )
    assert r.status_code == 200, r.text
    return _auth(r.json()["token"])


# logs in as one of the seeded demo doctors, n picks which one
def _doctor(client, n: int = 0) -> tuple[dict, int]:
    r = client.post(
        "/auth/doctor/login", json={"username": doctor_username(DOCTORS[n][0]), "password": DOCTOR_PASSWORD}
    )
    assert r.status_code == 200, r.text
    return _auth(r.json()["token"]), r.json()["user"]["id"]


# a tiny real pdf with one line of text, good enough for the upload checks
def _pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


# the demo patient should already have about a month of diary on a fresh db
def test_demo_data_was_seeded(client):
    r = client.post("/auth/patient/login", json={"username": "aarav", "password": PATIENT_PASSWORD})
    assert r.status_code == 200
    entries = client.get("/entries", params={"days": 30}, headers=_auth(r.json()["token"])).json()
    assert len(entries) >= 25


# basic account stuff: sign up, duplicate username, wrong password, and the token dying on logout
def test_register_login_logout(client):
    h = _register(client, "newpatient")
    assert client.get("/me/settings", headers=h).status_code == 200
    # same username again is refused, not a server error
    again = client.post(
        "/auth/patient/register", json={"name": "Someone", "username": "newpatient", "password": "longpassword2"}
    )
    assert again.status_code == 409
    # wrong password is a plain 401
    assert client.post("/auth/patient/login", json={"username": "newpatient", "password": "wrong"}).status_code == 401
    # after logout the old token shouldn't work anymore
    client.post("/auth/logout", headers=h)
    assert client.get("/me/settings", headers=h).status_code == 401


# saving the diary twice on one day should just overwrite that day
def test_diary_save_updates_same_day(client):
    h = _register(client, "diarypatient")
    today = date.today().isoformat()
    entry = {"date": today, "stool_count": 3, "blood": 0, "pain": 2, "urgency": 0, "fever": 0, "sleep_quality": 7}
    assert client.post("/entry/save", json=entry, headers=h).json()["saved"]
    entry |= {"stool_count": 7, "blood": 1, "extra": {"mucus": "yes"}}
    # 7 stools plus blood should trip the red flags
    flags = client.post("/entry/save", json=entry, headers=h).json()["flags"]
    assert flags["level"] in ("soon", "urgent")
    es = client.get("/entries", params={"days": 7}, headers=h).json()
    assert len(es) == 1 and es[0]["stool_count"] == 7 and es[0]["blood"] == 1  # updated, not duplicated

    # the free text box goes through the extractor and gets saved too
    r = client.post("/entry/save_text", json={"text": "went to the toilet 4 times, no blood, pain 3"}, headers=h)
    assert r.json()["saved"]
    assert client.get("/trends", headers=h).status_code == 200


# booking with consent - the right doctor sees the diary, nobody else does
def test_booking_and_what_the_doctor_sees(client):
    h = _register(client, "bookingpatient")
    client.post("/entry/save", json={"date": date.today().isoformat(), "stool_count": 5, "pain": 4}, headers=h)
    dr_h, dr_id = _doctor(client)
    slot = client.get(f"/doctors/{dr_id}/slots", headers=h).json()[0]

    booked = client.post(
        "/appointments",
        json={"slot_id": slot["id"], "consent_share": True, "share_symptoms_days": 30, "reason": "Check-up"},
        headers=h,
    )
    assert booked.status_code == 200, booked.text
    appt_id = booked.json()["id"]

    # the same slot can't be booked twice
    other = _register(client, "secondpatient")
    assert client.post("/appointments", json={"slot_id": slot["id"]}, headers=other).status_code == 409

    # the booked doctor sees the shared diary...
    detail = client.get(f"/doctor/appointments/{appt_id}", headers=dr_h)
    assert detail.status_code == 200
    assert detail.json()["symptoms_shared"] and len(detail.json()["entries"]) == 1
    assert any(a["id"] == appt_id for a in client.get("/doctor/appointments", headers=dr_h).json())
    # ...another doctor gets a 404, and so does a patient token on a doctor endpoint
    other_dr, _ = _doctor(client, 1)
    assert client.get(f"/doctor/appointments/{appt_id}", headers=other_dr).status_code == 404
    assert client.get(f"/doctor/appointments/{appt_id}", headers=h).status_code in (401, 403)


# patient said no to sharing, so the doctor gets the booking but no diary at all
def test_no_consent_means_no_diary_for_doctor(client):
    h = _register(client, "privatepatient")
    client.post("/entry/save", json={"date": date.today().isoformat(), "stool_count": 2}, headers=h)
    dr_h, dr_id = _doctor(client, 2)
    slot = client.get(f"/doctors/{dr_id}/slots", headers=h).json()[0]
    booked = client.post("/appointments", json={"slot_id": slot["id"], "consent_share": False}, headers=h).json()
    appt_id = booked["id"]
    detail = client.get(f"/doctor/appointments/{appt_id}", headers=dr_h).json()
    assert not detail["symptoms_shared"] and "entries" not in detail


# upload a report, view it, share it, then delete it
def test_documents_upload_share_delete(client):
    h = _register(client, "docpatient")
    files = {"file": ("cbc.pdf", _pdf("Haemoglobin 11.2 g/dL  CRP 14 mg/L"), "application/pdf")}
    d = client.post("/me/documents", files=files, data={"kind": "report", "title": "Blood test"}, headers=h)
    assert d.status_code == 200, d.text
    doc = d.json()
    # new uploads start off not shared
    assert doc["title"] == "Blood test" and doc["shared"] == 0
    assert client.get(f"/me/documents/{doc['id']}/file", headers=h).content.startswith(b"%PDF")
    assert client.patch(f"/me/documents/{doc['id']}", json={"shared": True}, headers=h).json()["shared"] == 1
    assert [x["id"] for x in client.get("/me/documents", params={"kind": "report"}, headers=h).json()] == [doc["id"]]
    # another patient can't read it
    stranger = _register(client, "strangerpatient")
    assert client.get(f"/me/documents/{doc['id']}/file", headers=stranger).status_code == 404
    assert client.delete(f"/me/documents/{doc['id']}", headers=h).json()["deleted"]
    assert client.get("/me/documents", headers=h).json() == []


# quick smoke test of the smaller patient pages - just checking each one works end to end
def test_medicines_labs_fitness_settings(client):
    h = _register(client, "medpatient")
    med = client.post("/me/medicines", json={"name": "Mesalamine", "dose": "400 mg", "slots": ["morning"]}, headers=h)
    assert med.status_code == 200, med.text
    mid = med.json()["id"]
    today = date.today().isoformat()
    taken = client.post(
        "/me/medicines/taken", json={"medicine_id": mid, "slot": "morning", "date": today, "taken": True}, headers=h
    )
    assert taken.status_code == 200
    assert client.get("/me/medicines/checklist", headers=h).status_code == 200
    assert client.delete(f"/me/medicines/{mid}", headers=h).status_code == 200

    assert client.post("/me/labs", json={"test": "crp", "value": 12.5, "date": today}, headers=h).status_code == 200
    values = client.get("/me/labs", headers=h).json()["values"]
    assert len(values) == 1
    assert client.delete(f"/me/labs/{values[0]['id']}", headers=h).status_code == 200

    assert client.post("/me/activities", json={"activity": "walk", "minutes": 20}, headers=h).status_code == 200
    # the 20 min walk should show up in this week's total
    assert client.get("/me/fitness", headers=h).json()["week_minutes"] == 20

    r = client.put("/me/settings", json={"default_symptoms_days": 30, "default_docs_days": 90}, headers=h)
    assert r.json()["default_symptoms_days"] == 30


# the receptionist marks the visit done and uploads the prescription for the patient
def test_receptionist_completes_visit(client):
    h = _register(client, "visitpatient")
    _, dr_id = _doctor(client, 3)
    slot = client.get(f"/doctors/{dr_id}/slots", headers=h).json()[0]
    booked = client.post("/appointments", json={"slot_id": slot["id"]}, headers=h).json()
    appt_id = booked["id"]
    # no endpoint to make receptionists, so put one straight in the db
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO receptionists (name, username, password_hash, doctor_id) VALUES (?, ?, ?, ?)",
            ("Desk", "desk", hash_password("deskpassword"), dr_id),
        )
        conn.commit()
    r = client.post(
        "/auth/receptionist/login", json={"username": "desk", "password": "deskpassword", "doctor_id": dr_id}
    )
    assert r.status_code == 200, r.text
    rh = _auth(r.json()["token"])
    assert client.patch(f"/receptionist/appointments/{appt_id}/complete", headers=rh).json()["completed"]
    files = {"file": ("rx.pdf", _pdf("Tab Mesalamine 400 mg twice daily"), "application/pdf")}
    up = client.post(f"/receptionist/appointments/{appt_id}/prescription", files=files, headers=rh)
    assert up.status_code == 200, up.text
    # the prescription should land in the patient's own documents
    assert any(d["kind"] == "prescription" for d in client.get("/me/documents", headers=h).json())


# an end date can be taken off again (null used to be ignored), other fields still ignore null
def test_medicine_end_date_can_be_cleared(client):
    h = _register(client, "enddatepatient")
    m = client.post(
        "/me/medicines",
        json={"name": "Budesonide", "dose": "9 mg", "slots": ["morning"], "end_date": "2099-01-31"},
        headers=h,
    ).json()
    assert m["end_date"] == "2099-01-31"
    cleared = client.patch(f"/me/medicines/{m['id']}", json={"end_date": None, "dose": None}, headers=h).json()
    assert cleared["end_date"] is None and cleared["dose"] == "9 mg"


# removing a patient takes all their data with it, frees their upcoming slot, and leaves everyone else alone
def test_remove_patient_script(client):
    from scripts.remove_patient import remove

    h = _register(client, "leavingpatient")
    client.post("/entry/save", json={"date": date.today().isoformat(), "stool_count": 2}, headers=h)
    client.post("/me/medicines", json={"name": "Mesalamine", "dose": "400 mg", "slots": ["morning"]}, headers=h)
    files = {"file": ("cbc.pdf", _pdf("Haemoglobin 11.2 g/dL"), "application/pdf")}
    doc = client.post("/me/documents", files=files, data={"kind": "report", "title": "CBC"}, headers=h).json()
    _, dr_id = _doctor(client, 4)
    slot = client.get(f"/doctors/{dr_id}/slots", headers=h).json()[0]
    client.post("/appointments", json={"slot_id": slot["id"], "consent_share": True}, headers=h)

    assert remove("leavingpatient", really=False)  # preview only
    assert client.get("/me/settings", headers=h).status_code == 200
    assert remove("leavingpatient", really=True)

    assert client.get("/me/settings", headers=h).status_code == 401  # their login is gone too
    with get_conn() as conn:
        pid_rows = conn.execute("SELECT id FROM patients WHERE username = 'leavingpatient'").fetchall()
        free = conn.execute("SELECT booked FROM slots WHERE id = ?", (slot["id"],)).fetchone()
        orphans = conn.execute("SELECT COUNT(*) AS n FROM documents WHERE id = ?", (doc["id"],)).fetchone()
    assert pid_rows == [] and free is not None and free["booked"] == 0 and orphans is not None and orphans["n"] == 0
    # the demo patient is untouched
    r = client.post("/auth/patient/login", json={"username": "aarav", "password": PATIENT_PASSWORD})
    assert r.status_code == 200
    assert not remove("nobody-by-this-name", really=True)
