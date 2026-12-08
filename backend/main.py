# ChronUCare API - the frontend only talks to these endpoints
#   uvicorn backend.main:app --reload
import json
import os
import re
import secrets
import smtplib
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from backend.db import get_conn, init_db, is_postgres, one, rows
from backend.guard import Guard
from backend.services import (
    access_log,
    auth,
    booking,
    chat,
    diary_questions,
    doctors,
    documents,
    extractor,
    fitness,
    labs,
    medicines,
    red_flags,
    retriever,
    summary,
    trends,
)

# picks up .env when running locally (SMTP stuff, DATABASE_URL, SEED_DEMO...)
load_dotenv()


def should_seed_demo() -> bool:
    """demo patients/doctors on an empty database: always on a local SQLite file, and on a server
    (Postgres) only when SEED_DEMO=true - a real deployment must never get accounts with known passwords"""
    setting = os.getenv("SEED_DEMO", "").strip().lower()
    if setting:
        return setting in ("1", "true", "yes")
    return not is_postgres()


def api_docs_enabled() -> bool:
    """the /docs page lists every endpoint - handy on my laptop, a free map for attackers on a server.
    on locally (SQLite), off on Postgres unless SHOW_API_DOCS=true"""
    setting = os.getenv("SHOW_API_DOCS", "").strip().lower()
    if setting:
        return setting in ("1", "true", "yes")
    return not is_postgres()


# runs once when the server starts up, before it takes any requests
@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()  # runs any pending Alembic migrations
    if should_seed_demo() and not one("SELECT id FROM patients LIMIT 1"):
        from scripts.seed_demo import main as seed  # first run on an empty database: fill demo data

        seed()
    yield


_docs = api_docs_enabled()
app = FastAPI(
    title="ChronUCare API",
    lifespan=lifespan,
    docs_url="/docs" if _docs else None,
    redoc_url="/redoc" if _docs else None,
    openapi_url="/openapi.json" if _docs else None,
)
app.add_middleware(Guard)  # size limit + security headers on everything (backend/guard.py)


# ---------- models ----------
# request bodies - fastapi checks the json against these and sends back a 422 if it doesn't fit
class TextIn(BaseModel):
    text: str


class EntryIn(BaseModel):
    date: str
    raw_text: str = ""
    stool_count: int | None = None
    blood: int | None = None
    pain: int | None = None
    urgency: int | None = None
    fever: int | None = None
    sleep_quality: int | None = None
    mood: int | None = None
    notes: str = ""
    extra: dict = {}  # answers to the optional doctor questions (see services/diary_questions.py)


class BookIn(BaseModel):
    slot_id: int
    consent_share: bool = False  # share the symptom diary
    share_symptoms_days: int = 90  # how far back (default 3 months)
    share_docs_days: int = 0  # reports & prescriptions, 0 = don't share (default offered: 6 months)
    reason: str = ""  # why the patient is going


class SettingsIn(BaseModel):
    default_symptoms_days: int
    default_docs_days: int


# all optional so the same model works for adding and for editing (edit only changes what was sent)
class MedicineIn(BaseModel):
    name: str | None = None
    dose: str | None = None
    slots: list[str] | None = None  # morning / afternoon / evening / night
    frequency: str | None = None  # daily / weekly
    weekday: int | None = None
    food: str | None = None  # before / after / ""
    start_date: str | None = None
    end_date: str | None = None
    days: int | None = None  # course length, used if no end date
    document_id: int | None = None
    active: bool | None = None


class TakenIn(BaseModel):
    medicine_id: int
    slot: str
    date: str
    taken: bool


class LabIn(BaseModel):
    test: str
    value: float
    date: str


class LoginIn(BaseModel):
    username: str
    password: str


class PatientRegistrationIn(BaseModel):
    name: str
    username: str
    password: str
    phone: str = ""
    email: str = ""
    area: str = ""


class EmailIn(BaseModel):
    appointment_id: int
    to: str


# same idea - only the fields that were sent get changed
class DocUpdate(BaseModel):
    title: str | None = None
    kind: str | None = None
    doc_date: str | None = None
    ocr_text: str | None = None
    shared: bool | None = None


class ActivityIn(BaseModel):
    activity: str
    minutes: int
    date: str | None = None


class AskIn(BaseModel):
    question: str
    history: list[str] = []  # the user's earlier questions in this chat, oldest first


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str


# receptionists also type their doctor's id when logging in, as an extra check
class ReceptionistLoginIn(BaseModel):
    username: str
    password: str
    doctor_id: int


# ---------- who is calling ----------
# every route below health/login needs "Authorization: Bearer <token>"
# the token is what login hands back; the sessions table says whose it is and when it runs out
def _session(authorization: str | None = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please log in.")
    token = authorization.removeprefix("Bearer ")
    s = auth.get_session(token)
    if not s:
        raise HTTPException(401, "Your session has ended. Please log in again.")
    return {**s, "token": token}  # the token rides along for change-password, which keeps this login alive


# these go in Depends() on each route - wrong kind of account gets a 403, otherwise you get their id
def current_patient(s: dict = Depends(_session)) -> int:
    if s["role"] != "patient":
        raise HTTPException(403, "This is only available to patients.")
    return s["user_id"]


def current_doctor(s: dict = Depends(_session)) -> int:
    if s["role"] != "doctor":
        raise HTTPException(403, "This is only available to doctors.")
    return s["user_id"]


def current_receptionist(s: dict = Depends(_session)) -> dict:
    if s["role"] != "receptionist":
        raise HTTPException(403, "This is only available to receptionists.")
    # a receptionist with no doctor can't see anything useful, so stop them here with a clear message
    r = one("SELECT id, doctor_id FROM receptionists WHERE id = ?", (s["user_id"],))
    if not r or not r["doctor_id"]:
        raise HTTPException(
            403,
            "This receptionist account is not assigned to a doctor yet. "
            "Ask your clinic admin to run scripts/add_receptionist.py and assign a doctor.",
        )
    return r


# ---------- helpers ----------
# the few days before this date, oldest first - red_flags needs them to spot things getting worse over days
def _recent(patient_id: int, before_date: str, n: int = 6):
    es = rows(
        "SELECT * FROM entries WHERE patient_id = ? AND date < ? ORDER BY date DESC LIMIT ?",
        (patient_id, before_date, n),
    )
    return list(reversed(es))


# ---------- health ----------
# quick check that the server is up, and whether the search index for /ask got loaded
@app.get("/health")
def health():
    return {"ok": True, "guides_loaded": retriever.loaded() is not None}


# ---------- login ----------
# same message for wrong username and wrong password so nobody can find out which usernames exist
def _login(role: str, body: LoginIn):
    try:
        r = auth.login(role, body.username, body.password)
    except auth.LockedOut as ex:  # too many wrong tries
        raise HTTPException(429, str(ex)) from ex
    if not r:
        raise HTTPException(401, "Wrong username or password.")
    return r


@app.post("/auth/patient/login")
def patient_login(body: LoginIn):
    return _login("patient", body)


@app.post("/auth/doctor/login")
def doctor_login(body: LoginIn):
    return _login("doctor", body)


@app.post("/auth/receptionist/login")
def receptionist_login(body: ReceptionistLoginIn):
    # the doctor id they typed must be the doctor they work for - a wrong one counts as a wrong try too
    def right_doctor(rec_id: int) -> bool:
        rec = one("SELECT doctor_id FROM receptionists WHERE id = ?", (rec_id,))
        return rec is not None and rec["doctor_id"] == body.doctor_id

    try:
        r = auth.login("receptionist", body.username, body.password, also_check=right_doctor)
    except auth.LockedOut as ex:
        raise HTTPException(429, str(ex)) from ex
    if not r:
        raise HTTPException(401, "Wrong username, password, or Doctor ID.")  # same error whichever was wrong
    return r


@app.post("/auth/patient/register")
def patient_register(body: PatientRegistrationIn):
    # username lowercased so Aarav and aarav can't both sign up
    name, username, password = body.name.strip(), body.username.strip().lower(), body.password
    if len(name) < 2:
        raise HTTPException(400, "Please enter your full name.")
    # letters/numbers plus . - _ only
    if (
        not username
        or len(username) < 3
        or len(username) > 40
        or not username.replace("_", "").replace(".", "").replace("-", "").isalnum()
    ):
        raise HTTPException(
            400, "Username must be 3–40 characters and use letters, numbers, dots, dashes or underscores."
        )
    problem = auth.password_problem(password, username)  # too short, too common, or has the username in it
    if problem:
        raise HTTPException(400, problem)
    result = auth.register_patient(name, username, password, body.phone, body.email, body.area)  # None = username taken
    if not result:
        raise HTTPException(409, "That username is already in use. Please choose another.")
    return result


# no Depends here on purpose - logging out with an expired token should still just say ok
@app.post("/auth/logout")
def logout(authorization: str | None = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        auth.logout(authorization.removeprefix("Bearer "))
    return {"ok": True}


# ---------- diary ----------
# reads what they typed and shows it back with any warnings - nothing gets saved here
@app.post("/entry/preview")
def preview(body: TextIn, pid: int = Depends(current_patient)):
    if not body.text.strip():
        raise HTTPException(400, "Write a line about your day first.")
    res = extractor.extract(body.text)
    res["flags"] = red_flags.check(res["fields"], _recent(pid, res["fields"]["date"]))
    return res


@app.post("/entry/save")
def save(e: EntryIn, pid: int = Depends(current_patient)):
    fields = e.model_dump()
    extra = json.dumps(diary_questions.clean(e.extra), ensure_ascii=False)  # throw away unknown answers
    flag = red_flags.check(fields, _recent(pid, e.date))  # warning level gets saved with the entry
    conn = get_conn()
    # one entry per day - saving again updates that day
    conn.execute(
        "INSERT INTO entries (patient_id, date, raw_text, stool_count, blood, pain, urgency, fever, "
        "sleep_quality, mood, notes, flags, source, confirmed, extra) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'rules', 1, ?) "
        "ON CONFLICT(patient_id, date) DO UPDATE SET raw_text=excluded.raw_text, "
        "stool_count=excluded.stool_count, blood=excluded.blood, pain=excluded.pain, "
        "urgency=excluded.urgency, fever=excluded.fever, sleep_quality=excluded.sleep_quality, "
        "mood=excluded.mood, notes=excluded.notes, flags=excluded.flags, extra=excluded.extra",
        (
            pid,
            e.date,
            e.raw_text,
            e.stool_count,
            e.blood,
            e.pain,
            e.urgency,
            e.fever,
            e.sleep_quality,
            e.mood,
            e.notes,
            flag["level"],
            extra,
        ),
    )
    conn.commit()
    conn.close()
    return {"saved": True, "flags": flag}


@app.post("/entry/save_text")
def save_text(body: TextIn, pid: int = Depends(current_patient)):
    # write-and-save: read the patient's own words and save straight away (preview is optional)
    if not body.text.strip():
        raise HTTPException(400, "Write a line about your day first.")
    res = extractor.extract(body.text)
    # couldn't pick out anything at all from the text - don't save an empty day, let them try again
    if "nothing" in res["unclear"]:
        return {"saved": False, "unclear": res["unclear"], "fields": res["fields"]}
    f = res["fields"]
    entry = EntryIn(
        date=f["date"],
        raw_text=body.text,
        stool_count=f["stool_count"],
        blood=f["blood"],
        pain=f["pain"],
        urgency=f["urgency"],
        fever=f["fever"],
        sleep_quality=f["sleep_quality"],
        mood=f["mood"],
        extra=res["extra"],
    )
    out = save(entry, pid)  # just calling the other route as a normal function
    return {**out, "fields": f, "extra": res["extra"], "unclear": res["unclear"]}


@app.get("/entries")
def entries(days: int = 30, pid: int = Depends(current_patient)):
    # the last `days` calendar days (max 2 years)
    since = (date.today() - timedelta(days=min(max(days, 1), 730) - 1)).isoformat()
    es = rows("SELECT * FROM entries WHERE patient_id = ? AND date >= ? ORDER BY date", (pid, since))
    return es


@app.get("/trends")
def get_trends(pid: int = Depends(current_patient)):
    # whole history, trends.compute works out better/worse from it
    es = rows("SELECT * FROM entries WHERE patient_id = ? ORDER BY date", (pid,))
    return trends.compute(es)


# ---------- doctors + booking ----------
@app.get("/specialties")
def get_specialties(pid: int = Depends(current_patient)):
    return doctors.specialties()


@app.get("/doctors")
def get_doctors(specialty: str | None = None, pid: int = Depends(current_patient)):
    return doctors.list_doctors(pid, specialty)


@app.get("/doctors/{doctor_id}/slots")
def get_slots(doctor_id: int, pid: int = Depends(current_patient)):
    # pass the time too so slots from earlier today don't show up
    return doctors.free_slots(doctor_id, date.today().isoformat(), datetime.now().strftime("%H:%M"))


@app.post("/appointments")
def make_appointment(body: BookIn, pid: int = Depends(current_patient)):
    try:
        return booking.book(
            pid, body.slot_id, body.consent_share, body.share_symptoms_days, body.share_docs_days, body.reason
        )
    # someone grabbed the slot first - 409 so the frontend can ask them to pick another
    except booking.SlotTaken as ex:
        raise HTTPException(409, str(ex)) from ex


@app.get("/me/appointments")
def my_appointments(history_days: int = 180, pid: int = Depends(current_patient)):
    since = (date.today() - timedelta(days=min(max(history_days, 0), 730))).isoformat()  # 0 to 2 years back
    return booking.patient_appointments(pid, since)


@app.get("/me/settings")
def my_settings(pid: int = Depends(current_patient)):
    s = one("SELECT default_symptoms_days, default_docs_days FROM patients WHERE id = ?", (pid,))
    if s is None:
        raise HTTPException(404, "Account not found.")
    return {**s, "symptom_windows": booking.SYMPTOM_WINDOWS, "doc_windows": booking.DOC_WINDOWS}


@app.put("/me/settings")
def save_settings(body: SettingsIn, pid: int = Depends(current_patient)):
    # only the preset periods the settings page offers
    if body.default_symptoms_days not in booking.SYMPTOM_WINDOWS or body.default_docs_days not in booking.DOC_WINDOWS:
        raise HTTPException(400, "Please pick one of the listed periods.")
    conn = get_conn()
    conn.execute(
        "UPDATE patients SET default_symptoms_days = ?, default_docs_days = ? WHERE id = ?",
        (body.default_symptoms_days, body.default_docs_days, pid),
    )
    conn.commit()
    conn.close()
    return my_settings(pid)  # send back the same thing GET gives


# ---------- lab values (for My Trends) ----------
@app.get("/me/labs")
def my_labs(pid: int = Depends(current_patient)):
    return {"tests": labs.meta(), "values": labs.values(pid)}


@app.post("/me/labs")
def add_lab(body: LabIn, pid: int = Depends(current_patient)):
    try:
        # ValueError = unknown test or a value that can't be right
        labs.add_manual(pid, body.test, body.value, body.date)
    except ValueError as ex:
        raise HTTPException(400, str(ex)) from ex
    return {"ok": True}


@app.delete("/me/labs/{value_id}")
def remove_lab(value_id: int, pid: int = Depends(current_patient)):
    labs.delete(pid, value_id)
    return {"deleted": True}


# ---------- medicines + daily checklist ----------
@app.get("/me/medicines")
def my_medicines(pid: int = Depends(current_patient)):
    return {"medicines": medicines.list_for(pid), "slots": medicines.SLOTS, "adherence": medicines.adherence(pid)}


# pulls medicine lines out of a prescription's ocr text so the patient can add them without typing
@app.get("/me/medicines/suggest/{doc_id}")
def suggest_medicines(doc_id: int, pid: int = Depends(current_patient)):
    d = documents.get(pid, doc_id)
    if not d:
        raise HTTPException(404, "Document not found.")
    return {
        "document": {"id": d["id"], "title": d["title"], "doc_date": d["doc_date"]},
        "suggestions": medicines.suggest(d["ocr_text"]),
    }


@app.post("/me/medicines")
def add_medicine(body: MedicineIn, pid: int = Depends(current_patient)):
    try:
        return medicines.add(pid, body.model_dump())
    except ValueError as ex:
        raise HTTPException(400, str(ex)) from ex


@app.patch("/me/medicines/{med_id}")
def edit_medicine(med_id: int, body: MedicineIn, pid: int = Depends(current_patient)):
    try:
        m = medicines.update(pid, med_id, body.model_dump(exclude_unset=True))  # only what was sent
    except ValueError as ex:
        raise HTTPException(400, str(ex)) from ex
    if not m:
        raise HTTPException(404, "Medicine not found.")
    return m


@app.delete("/me/medicines/{med_id}")
def remove_medicine(med_id: int, pid: int = Depends(current_patient)):
    medicines.delete(pid, med_id)
    return {"deleted": True}


@app.get("/me/medicines/checklist")
def medicine_checklist(day: str | None = None, pid: int = Depends(current_patient)):
    d = date.fromisoformat(day) if day else date.today()
    return medicines.checklist(pid, d)


@app.post("/me/medicines/taken")
def medicine_taken(body: TakenIn, pid: int = Depends(current_patient)):
    try:
        # raises ValueError if the medicine isn't theirs or the slot is wrong
        medicines.set_taken(pid, body.medicine_id, body.slot, body.date, body.taken)
    except ValueError as ex:
        raise HTTPException(404, str(ex)) from ex
    return {"ok": True}


# an .ics file they can import into their phone calendar for reminders
@app.get("/me/medicines/calendar.ics")
def medicine_calendar(pid: int = Depends(current_patient)):
    return Response(
        medicines.calendar_ics(pid),
        media_type="text/calendar",
        headers={"Content-Disposition": "attachment; filename=chronucare_medicines.ics"},
    )


# ---------- reports & prescriptions ----------
# upload a report/prescription. reads one byte past the size limit so documents.save can tell it's too big
# without reading a huge file into memory
@app.post("/me/documents")
async def upload_document(
    file: UploadFile = File(...),
    kind: str = Form("report"),
    title: str = Form(""),
    doc_date: str = Form(""),
    shared: bool = Form(False),
    pid: int = Depends(current_patient),
):
    data = await file.read(documents.MAX_BYTES + 1)
    try:
        return documents.save(pid, data, file.filename, kind, title, doc_date or date.today().isoformat(), shared)
    except documents.BadFile as ex:
        raise HTTPException(400, str(ex)) from ex


@app.get("/me/documents")
def my_documents(kind: str | None = None, pid: int = Depends(current_patient)):
    return documents.list_for(pid, kind)


# inline = the browser shows it instead of downloading. quote() the name so odd characters don't break the header
@app.get("/me/documents/{doc_id}/file")
def my_document_file(doc_id: int, pid: int = Depends(current_patient)):
    f = documents.file_bytes(pid, doc_id)
    if not f:
        raise HTTPException(404, "Document not found.")
    data, mime, name = f
    return Response(data, media_type=mime, headers={"Content-Disposition": f'inline; filename="{quote(name)}"'})


@app.patch("/me/documents/{doc_id}")
def edit_document(doc_id: int, body: DocUpdate, pid: int = Depends(current_patient)):
    d = documents.update(pid, doc_id, body.model_dump())
    if not d:
        raise HTTPException(404, "Document not found.")
    return d


@app.delete("/me/documents/{doc_id}")
def remove_document(doc_id: int, pid: int = Depends(current_patient)):
    if not documents.delete(pid, doc_id):
        raise HTTPException(404, "Document not found.")
    return {"deleted": True}


# ---------- fitness ----------
# gentle exercise plan + what they've logged
@app.get("/me/fitness")
def my_fitness(pid: int = Depends(current_patient)):
    return fitness.plan(pid)


@app.post("/me/activities")
def add_activity(body: ActivityIn, pid: int = Depends(current_patient)):
    return fitness.log_activity(pid, body.activity, body.minutes, body.date or date.today().isoformat())


@app.delete("/me/activities/{activity_id}")
def remove_activity(activity_id: int, pid: int = Depends(current_patient)):
    fitness.delete_activity(pid, activity_id)
    return {"deleted": True}


# ---------- summary + sharing ----------
# used by the doctor routes too, they check doctor_id themselves after
def _appt_or_404(appt_id):
    a = booking.get_appointment(appt_id)
    if not a:
        raise HTTPException(404, "Appointment not found.")
    return a


def _own_appt(appt_id, pid):
    # a patient can only touch their own appointments (same 404 as missing, so ids can't be probed)
    a = _appt_or_404(appt_id)
    if a["patient_id"] != pid:
        raise HTTPException(404, "Appointment not found.")
    return a


@app.get("/summary")
def get_summary(appointment_id: int | None = None, pid: int = Depends(current_patient)):
    a = _own_appt(appointment_id, pid) if appointment_id else None
    # for a booking, use the window they picked when booking; otherwise just the last 30 days
    s = summary.build(pid, days=a["share_symptoms_days"] if a else 30)
    text = summary.to_text(s, a)
    # wa.me with no number lets the patient pick who to send it to
    return {"summary": s, "text": text, "whatsapp_url": "https://wa.me/?text=" + quote(text)}


@app.get("/summary.pdf")
def get_pdf(appointment_id: int | None = None, pid: int = Depends(current_patient)):
    a = _own_appt(appointment_id, pid) if appointment_id else None
    pdf = summary.to_pdf(summary.build(pid, days=a["share_symptoms_days"] if a else 30), a)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=chronucare_summary.pdf"},
    )


# emailing the summary: the mail has a link that works for LINK_DAYS, not the PDF itself - an attachment sits
# in mailboxes forever, a link just stops working. and at most EMAILS_PER_DAY a day per patient, so nobody can
# use our mail account to spam people
LINK_DAYS = 7
EMAILS_PER_DAY = 5
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def _public_url(request: Request) -> str:
    # where the API can be reached from outside. Render sets RENDER_EXTERNAL_URL itself; locally it's whatever
    # address the request came in on
    url = os.getenv("PUBLIC_API_URL") or os.getenv("RENDER_EXTERNAL_URL") or str(request.base_url)
    return url.rstrip("/")


@app.post("/share/email")
def share_email(body: EmailIn, request: Request, pid: int = Depends(current_patient)):
    a = _own_appt(body.appointment_id, pid)
    to = body.to.strip()
    if len(to) > 254 or not EMAIL_RE.fullmatch(to):
        raise HTTPException(400, "That doesn't look like an email address.")
    sent_today = one(
        "SELECT COUNT(*) AS n FROM share_links WHERE patient_id = ? AND created_at > ?", (pid, time.time() - 86400)
    )
    if sent_today and sent_today["n"] >= EMAILS_PER_DAY:
        raise HTTPException(429, f"You can email the summary {EMAILS_PER_DAY} times a day. Please try again tomorrow.")

    token = secrets.token_urlsafe(32)
    now = time.time()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO share_links (token_hash, patient_id, appointment_id, sent_to, created_at, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (auth.hash_token(token), pid, a["id"], to, now, now + LINK_DAYS * 86400),
        )
        conn.commit()
    link = f"{_public_url(request)}/s/{token}"
    until = date.fromtimestamp(now + LINK_DAYS * 86400).strftime("%d %b %Y")
    text = (
        f"Hello,\n\nHere is my ChronUCare health summary for my visit on {a['date']} at {a['time']}:\n\n{link}\n\n"
        f"The link opens a PDF and works until {until}.\n"
    )
    host, user, pwd = os.getenv("SMTP_HOST"), os.getenv("SMTP_USER"), os.getenv("SMTP_PASS")
    # no smtp settings -> fall back to a mailto link that opens their own mail app (with the same link in it)
    mailto = f"mailto:{quote(to)}?subject={quote('ChronUCare summary')}&body={quote(text)}"
    if not (host and user and pwd):
        return {"sent": False, "mailto": mailto, "reason": "Email isn't set up, opening your mail app instead."}
    try:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = "ChronUCare summary", user, to
        msg.set_content(text)
        with smtplib.SMTP_SSL(host, int(os.getenv("SMTP_PORT", "465")), timeout=10) as smtp:  # 465 = ssl straight away
            smtp.login(user, pwd)
            smtp.send_message(msg)
        return {"sent": True, "days": LINK_DAYS}
    except Exception as ex:  # never crash the demo over email
        return {
            "sent": False,
            "mailto": mailto,
            "reason": f"Email failed ({type(ex).__name__}), opening your mail app instead.",
        }


# the link from the email. no login - the long random token in the url is the key - but it runs out after
# LINK_DAYS, and every open shows up in the patient's access list
@app.get("/s/{token}")
def open_share_link(token: str):
    link = one(
        "SELECT patient_id, appointment_id, sent_to, expires_at FROM share_links WHERE token_hash = ?",
        (auth.hash_token(token),),
    )
    if not link or link["expires_at"] < time.time():
        return HTMLResponse(
            "<h3>This link has expired or doesn't exist.</h3>"
            "<p>Please ask the patient to send their summary again.</p>",
            status_code=404,
        )
    a = booking.get_appointment(link["appointment_id"])
    if not a or a["patient_id"] != link["patient_id"]:  # the appointment was deleted since
        return HTMLResponse("<h3>This summary is no longer available.</h3>", status_code=404)
    access_log.record(link["patient_id"], "link", None, "Opened the emailed summary", f"sent to {link['sent_to']}")
    pdf = summary.to_pdf(summary.build(link["patient_id"], days=a["share_symptoms_days"]), a)
    return Response(
        pdf, media_type="application/pdf", headers={"Content-Disposition": "inline; filename=chronucare_summary.pdf"}
    )


@app.get("/me/access-log")
def my_access_log(pid: int = Depends(current_patient)):
    return access_log.for_patient(pid)


# ---------- doctor side ----------
@app.get("/doctor/me")
def doctor_me(did: int = Depends(current_doctor)):
    return one("SELECT id, name, specialty, clinic, area FROM doctors WHERE id = ?", (did,))


def _attention(pid: int, until: str) -> list[str]:
    # quick flags for the doctor's table, from the 7 diary days before the visit (only when the diary is shared)
    since = (date.fromisoformat(until) - timedelta(days=6)).isoformat()
    es = rows("SELECT * FROM entries WHERE patient_id = ? AND date BETWEEN ? AND ? ORDER BY date", (pid, since, until))
    out = []
    # same better/worse logic the patient sees on their trends page
    if trends.compute(es, date.fromisoformat(until))["status"] == "worse":
        out.append("worse this week")
    blood = sum(e["blood"] == 1 for e in es)
    if blood:
        out.append(f"blood {blood}d")
    if any(e["fever"] == 1 for e in es):
        out.append("fever")
    if any(e["flags"] == "urgent" for e in es):
        out.append("urgent warning")
    return out


@app.get("/doctor/appointments")
def doctor_appts(did: int = Depends(current_doctor)):
    appts = booking.doctor_appointments(did)
    # appts come back sorted by date+time, so prev[-1] below is the most recent earlier one
    today = date.today().isoformat()
    for a in appts:
        # the last earlier visit of the same patient with this doctor - for follow-up
        prev = [
            b
            for b in appts
            if b["patient_id"] == a["patient_id"]
            and (b["date"], b["time"]) < (a["date"], a["time"])
            and b["date"] < today
        ]
        a["last_visit"] = {"date": prev[-1]["date"], "reason": prev[-1]["reason"]} if prev else None
        # only if they shared the diary. for a future visit count back from today, there's no diary for days
        # that haven't happened yet
        a["attention"] = _attention(a["patient_id"], min(a["date"], today)) if a["consent_share"] else []
    return appts


# receptionists only see their own doctor's appointments, anything else is a 404
@app.get("/receptionist/appointments")
def receptionist_appts(history: bool = False, rec: dict = Depends(current_receptionist)):
    return booking.receptionist_appointments(rec["doctor_id"], history)


@app.get("/receptionist/appointments/{appt_id}")
def receptionist_appt_detail(appt_id: int, rec: dict = Depends(current_receptionist)):
    appt = booking.get_appointment(appt_id)
    if not appt or appt["doctor_id"] != rec["doctor_id"]:
        raise HTTPException(404, "Appointment not found.")
    access_log.record(appt["patient_id"], "receptionist", rec["id"], "Opened your appointment", appt["date"])
    return appt


# receptionist marks the visit done after the patient's been seen
@app.patch("/receptionist/appointments/{appt_id}/complete")
def receptionist_complete_appointment(appt_id: int, rec: dict = Depends(current_receptionist)):
    appt = booking.get_appointment(appt_id)
    if not appt or appt["doctor_id"] != rec["doctor_id"]:
        raise HTTPException(404, "Appointment not found.")
    conn = get_conn()
    conn.execute("UPDATE appointments SET status = 'completed' WHERE id = ?", (appt_id,))
    conn.commit()
    conn.close()
    return {"completed": True}


@app.post("/receptionist/appointments/{appt_id}/prescription")
async def receptionist_upload_prescription(
    appt_id: int,
    file: UploadFile = File(...),
    title: str = Form("Prescription"),
    rec: dict = Depends(current_receptionist),
):
    appt = booking.get_appointment(appt_id)
    if not appt or appt["doctor_id"] != rec["doctor_id"]:
        raise HTTPException(404, "Appointment not found.")
    # prescription only after the visit is marked done
    if appt["status"] != "completed":
        raise HTTPException(409, "Mark the appointment completed before adding its prescription.")
    data = await file.read(documents.MAX_BYTES + 1)
    try:
        # shared=True so the doctor can open it, and it gets linked to the appointment just below
        saved = documents.save(
            appt["patient_id"], data, file.filename, "prescription", title, date.today().isoformat(), True
        )
    except documents.BadFile as ex:
        raise HTTPException(400, str(ex)) from ex
    access_log.record(appt["patient_id"], "receptionist", rec["id"], "Added a prescription", saved["title"])
    conn = get_conn()
    conn.execute(
        "INSERT INTO appointment_documents (appointment_id, document_id) VALUES (?, ?)", (appt_id, saved["id"])
    )
    conn.commit()
    conn.close()
    return saved


@app.get("/doctor/appointments/{appt_id}")
def doctor_appt_detail(appt_id: int, did: int = Depends(current_doctor)):
    a = _appt_or_404(appt_id)
    if a["doctor_id"] != did:
        raise HTTPException(404, "Appointment not found.")
    # only what the patient chose for THIS appointment: diary for N days, reports for M days, counted back from
    # the visit date (for a past visit the doctor sees what was shared then, not anything added afterwards)
    pid = a["patient_id"]
    end = min(date.fromisoformat(a["date"]), date.today())
    # all this patient's other visits with this doctor, for the history list
    visits = [v for v in booking.doctor_appointments(did) if v["patient_id"] == pid and v["id"] != a["id"]]
    # just the ones before this visit that have already happened, for the 'last visit' bit
    earlier = [
        v for v in visits if (v["date"], v["time"]) < (a["date"], a["time"]) and v["date"] < date.today().isoformat()
    ]
    out = {
        "appointment": a,
        "shared": bool(a["consent_share"] or a["share_docs_days"]),
        "symptoms_shared": bool(a["consent_share"]),
        "docs_shared": bool(a["share_docs_days"]),
        "window_end": end.isoformat(),
        "visits": [{k: v[k] for k in ("id", "date", "time", "reason", "status")} for v in reversed(visits)],
        "last_visit": {k: earlier[-1][k] for k in ("date", "time", "reason")} if earlier else None,
    }
    if a["consent_share"]:
        days = a["share_symptoms_days"] or 90
        since = (end - timedelta(days=days - 1)).isoformat()
        # diary + summary + medicines, all cut to the shared window
        out["summary"] = summary.build(pid, days=days, today=end)
        out["entries"] = rows(
            "SELECT * FROM entries WHERE patient_id = ? AND date BETWEEN ? AND ? ORDER BY date",
            (pid, since, end.isoformat()),
        )
        # any medicine that overlapped the window at all
        meds = [
            m
            for m in medicines.list_for(pid)
            if m["start_date"] <= end.isoformat() and (not m["end_date"] or m["end_date"] >= since)
        ]
        out["medicines"] = {
            "list": meds,
            "adherence_7": medicines.adherence(pid, 7, end),
            "adherence_30": medicines.adherence(pid, 30, end),
            "missed": medicines.missed(pid, 14, end),
        }
    # reports + lab values, only the ones the patient marked shared and inside the docs window
    if a["share_docs_days"]:
        since = (end - timedelta(days=a["share_docs_days"] - 1)).isoformat()
        out["documents"] = [
            d for d in documents.list_for(pid, shared_only=True, since=since) if d["doc_date"] <= end.isoformat()
        ]
        out["labs"] = {
            "tests": labs.meta(),
            "values": [v for v in labs.values(pid, since=since, shared_docs_only=True) if v["date"] <= end.isoformat()],
        }
    # prescriptions uploaded for this visit always show up, even if they didn't share reports
    linked_ids = rows(
        "SELECT d.id FROM appointment_documents ad JOIN documents d ON d.id = ad.document_id "
        "WHERE ad.appointment_id = ? AND d.kind = 'prescription' AND d.shared = 1 ORDER BY d.id",
        (appt_id,),
    )
    # documents.get gives None for deleted ones, so they just drop out
    out["appointment_prescriptions"] = [d for ref in linked_ids if (d := documents.get(pid, ref["id"]))]
    out["shared"] = bool(out["shared"] or out["appointment_prescriptions"])
    if out["shared"]:  # only logged when there was something of theirs to see
        access_log.record(pid, "doctor", did, "Opened your shared diary and reports", a["date"])
    return out


# same as the receptionist one, minus the 'completed' check - the doctor can add it any time
@app.post("/doctor/appointments/{appt_id}/prescription")
async def doctor_upload_prescription(
    appt_id: int, file: UploadFile = File(...), title: str = Form("Prescription"), did: int = Depends(current_doctor)
):
    a = _appt_or_404(appt_id)
    if a["doctor_id"] != did:
        raise HTTPException(404, "Appointment not found.")
    data = await file.read(documents.MAX_BYTES + 1)
    try:
        saved = documents.save(
            a["patient_id"], data, file.filename, "prescription", title, date.today().isoformat(), True
        )
    except documents.BadFile as ex:
        raise HTTPException(400, str(ex)) from ex
    access_log.record(a["patient_id"], "doctor", did, "Added a prescription", saved["title"])
    conn = get_conn()
    conn.execute(
        "INSERT INTO appointment_documents (appointment_id, document_id) VALUES (?, ?)", (appt_id, saved["id"])
    )
    conn.commit()
    conn.close()
    return saved


@app.get("/doctor/appointments/{appt_id}/documents/{doc_id}/file")
def doctor_document_file(appt_id: int, doc_id: int, did: int = Depends(current_doctor)):
    # only for this doctor's appointment, only if the patient agreed to share, only documents marked shared
    a = _appt_or_404(appt_id)
    linked = one(
        "SELECT 1 FROM appointment_documents ad JOIN documents d ON d.id = ad.document_id "
        "WHERE ad.appointment_id = ? AND ad.document_id = ? AND d.kind = 'prescription' AND d.shared = 1",
        (appt_id, doc_id),
    )
    if a["doctor_id"] != did or (not a["share_docs_days"] and not linked):
        raise HTTPException(404, "Document not found.")
    # two ways a file is allowed: it's a prescription linked to this visit, or it's a shared doc inside
    # the docs window. with share_docs_days = 0 the window is empty, so only linked ones get through
    d = documents.get(a["patient_id"], doc_id)
    end = min(date.fromisoformat(a["date"]), date.today())
    since = (end - timedelta(days=a["share_docs_days"] - 1)).isoformat()
    in_shared_window = d and d["shared"] and since <= d["doc_date"] <= end.isoformat()
    f = documents.file_bytes(a["patient_id"], doc_id) if d and d["shared"] and (linked or in_shared_window) else None
    if not f:
        raise HTTPException(404, "Document not found.")
    data, mime, name = f
    access_log.record(a["patient_id"], "doctor", did, "Opened a file", d["title"] if d else "")
    return Response(data, media_type=mime, headers={"Content-Disposition": f'inline; filename="{quote(name)}"'})


# ---------- ask ----------
# any logged in user can ask. cut everything to 1000 chars and the last 3 questions so a huge paste
# can't slow things down
@app.post("/ask")
def ask(body: AskIn, s: dict = Depends(_session)):
    return chat.reply(body.question[:1000], [h[:1000] for h in body.history[-3:]])


# ---------- account ----------
@app.post("/auth/change-password")
def change_password(body: ChangePasswordIn, s: dict = Depends(_session)):
    # same rules as sign up; every other login of this account gets logged out
    try:
        problem = auth.change_password(
            s["role"], s["user_id"], body.current_password, body.new_password, keep_token=s["token"]
        )
    except auth.LockedOut as ex:
        raise HTTPException(429, str(ex)) from ex
    if problem:
        raise HTTPException(400, problem)
    return {"ok": True}
