# every table in one place. alembic compares this with the real database to write migrations
# (backend/migrations). change a table here, then: uv run alembic revision --autogenerate -m "what changed"
# dates are ISO text ("2026-12-08") and yes/no values are 0/1 ints, so it's the same on SQLite and Postgres.
from sqlalchemy import (
    Column,
    Float,
    Integer,
    LargeBinary,
    MetaData,
    PrimaryKeyConstraint,
    Table,
    Text,
    UniqueConstraint,
    text,
)

metadata = MetaData()

# let the database fill in created_at itself
NOW = text("CURRENT_TIMESTAMP")


# a new Column every time - sqlalchemy won't let one Column object sit in two tables
def _id() -> Column:
    return Column("id", Integer, primary_key=True, autoincrement=True)


patients = Table(
    "patients",
    metadata,
    _id(),
    Column("name", Text),
    Column("phone", Text),
    Column("email", Text),
    Column("area", Text),
    Column("lat", Float),
    Column("lon", Float),  # lat/lon so doctors can be sorted by distance
    Column("username", Text, unique=True),
    Column("password_hash", Text),
    # how much history is shared with a doctor unless the patient changes it per booking
    Column("default_symptoms_days", Integer, server_default=text("90")),
    Column("default_docs_days", Integer, server_default=text("180")),
)

entries = Table(
    "entries",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("date", Text),
    Column("raw_text", Text),  # what they actually typed, kept as is
    Column("stool_count", Integer),
    Column("blood", Integer),
    Column("pain", Integer),
    Column("urgency", Integer),
    Column("fever", Integer),
    Column("sleep_quality", Integer),
    Column("mood", Integer),
    Column("notes", Text),
    Column("flags", Text),  # red flag level saved with the entry: ok / soon / urgent
    Column("source", Text),  # where the entry came from, e.g. "rules" or "demo"
    Column("confirmed", Integer, server_default=text("1")),
    Column("extra", Text),  # json of the optional doctor-question answers (services/diary_questions.py)
    UniqueConstraint("patient_id", "date"),  # one entry per day - saving again updates it
)

doctors = Table(
    "doctors",
    metadata,
    _id(),
    Column("name", Text),
    Column("specialty", Text),
    Column("clinic", Text),
    Column("area", Text),
    Column("lat", Float),
    Column("lon", Float),
    Column("phone", Text),
    Column("fee", Integer),
    Column("username", Text, unique=True),
    Column("password_hash", Text),
)

receptionists = Table(
    "receptionists",
    metadata,
    _id(),
    Column("name", Text),
    Column("username", Text, unique=True),
    Column("password_hash", Text),
    Column("doctor_id", Integer),  # the one doctor this receptionist works for
)

slots = Table(
    "slots",
    metadata,
    _id(),
    Column("doctor_id", Integer),
    Column("date", Text),
    Column("time", Text),  # "HH:MM" text, so comparing times as strings works
    Column("booked", Integer, server_default=text("0")),
)

appointments = Table(
    "appointments",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("doctor_id", Integer),
    Column("slot_id", Integer),
    Column("consent_share", Integer),  # 1 = the doctor can see the symptom diary
    Column("status", Text),
    Column("created_at", Text, server_default=NOW),
    Column("share_symptoms_days", Integer, server_default=text("90")),
    Column("share_docs_days", Integer, server_default=text("0")),
    Column("reason", Text),
)

documents = Table(
    "documents",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("kind", Text),
    Column("title", Text),
    Column("doc_date", Text),
    Column("filename", Text),
    Column("stored_name", Text),  # random name the file is actually stored under (see storage.py)
    Column("mime", Text),
    Column("size", Integer),
    Column("ocr_text", Text),
    Column("ocr_status", Text),
    Column("shared", Integer, server_default=text("0")),  # patient ticked "doctors can see this"
    Column("created_at", Text, server_default=NOW),
)

# which prescription belongs to which visit
appointment_documents = Table(
    "appointment_documents",
    metadata,
    Column("appointment_id", Integer, nullable=False),
    Column("document_id", Integer, nullable=False, unique=True),  # a document goes with one visit at most
    PrimaryKeyConstraint("appointment_id", "document_id"),
)

lab_values = Table(
    "lab_values",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("document_id", Integer),
    Column("test", Text),
    Column("value", Float),
    Column("date", Text),
    Column("source", Text),  # "manual" or "ocr" (read from an uploaded report)
    Column("created_at", Text, server_default=NOW),
)

medicines = Table(
    "medicines",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("document_id", Integer),
    Column("name", Text),
    Column("dose", Text),
    Column("slots", Text),  # json list like ["morning", "night"]
    Column("frequency", Text),
    Column("weekday", Integer),  # only used for weekly ones
    Column("food", Text),
    Column("start_date", Text),
    Column("end_date", Text),
    Column("active", Integer, server_default=text("1")),
    Column("created_at", Text, server_default=NOW),
)

# one row per dose ticked off - unticking deletes the row
med_logs = Table(
    "med_logs",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("medicine_id", Integer),
    Column("slot", Text),
    Column("date", Text),
    Column("created_at", Text, server_default=NOW),
)

activities = Table(
    "activities",
    metadata,
    _id(),
    Column("patient_id", Integer),
    Column("date", Text),
    Column("activity", Text),
    Column("minutes", Integer),
    Column("created_at", Text, server_default=NOW),
)

# only a sha256 of each login token is kept, never the token itself - someone who gets a copy of this table
# still can't log in as anyone (see auth.py)
sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", Text, primary_key=True),
    Column("role", Text),
    Column("user_id", Integer),
    Column("expires_at", Float),  # unix time, from time.time()
)

# wrong passwords per account, so guessing gets locked out after a few tries (auth.py).
# key is "<role>:<username>" - usernames that don't exist get counted too, so the lock-out can't be used to
# find out which ones do
login_attempts = Table(
    "login_attempts",
    metadata,
    Column("key", Text, primary_key=True),
    Column("failures", Integer, nullable=False),
    Column("last_failure", Float, nullable=False),
    Column("locked_until", Float),
)

# every time a doctor, receptionist or an emailed link looks at a patient's data - the patient can see this list
access_log = Table(
    "access_log",
    metadata,
    _id(),
    Column("patient_id", Integer, nullable=False, index=True),
    Column("viewer_role", Text),  # doctor / receptionist / link
    Column("viewer_id", Integer),
    Column("viewer_name", Text),  # kept as it was at the time, even if the account changes later
    Column("action", Text),
    Column("detail", Text),
    Column("at", Text),  # UTC, "2026-12-08 10:15:00"
)

# links to a summary that got emailed. like sessions, only the hash of the link's secret is stored
share_links = Table(
    "share_links",
    metadata,
    Column("token_hash", Text, primary_key=True),
    Column("patient_id", Integer, nullable=False, index=True),
    Column("appointment_id", Integer),
    Column("sent_to", Text),
    Column("created_at", Float, nullable=False),
    Column("expires_at", Float, nullable=False),
)

# uploaded reports/prescriptions when the database is Postgres and no R2 bucket is set up (see storage.py).
# key is "<patient id>/<random name>" - the same key the documents table points to.
files = Table(
    "files",
    metadata,
    Column("key", Text, primary_key=True),
    Column("mime", Text),
    Column("data", LargeBinary, nullable=False),
)
