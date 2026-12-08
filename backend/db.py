# sqlite setup - one local file, no server needed
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "chronucare.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT,
    area TEXT, lat REAL, lon REAL,
    username TEXT UNIQUE, password_hash TEXT
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY, patient_id INTEGER, date TEXT, raw_text TEXT,
    stool_count INTEGER, blood INTEGER, pain INTEGER, urgency INTEGER,
    fever INTEGER, sleep_quality INTEGER, mood INTEGER, notes TEXT,
    flags TEXT, source TEXT, confirmed INTEGER DEFAULT 1, extra TEXT,
    UNIQUE(patient_id, date)
);
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY, name TEXT, specialty TEXT, clinic TEXT,
    area TEXT, lat REAL, lon REAL, phone TEXT, fee INTEGER,
    username TEXT UNIQUE, password_hash TEXT
);
CREATE TABLE IF NOT EXISTS receptionists (
    id INTEGER PRIMARY KEY, name TEXT, username TEXT UNIQUE, password_hash TEXT
);
CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY, doctor_id INTEGER, date TEXT, time TEXT,
    booked INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY, patient_id INTEGER, doctor_id INTEGER,
    slot_id INTEGER, consent_share INTEGER, status TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, patient_id INTEGER, kind TEXT, title TEXT, doc_date TEXT,
    filename TEXT, stored_name TEXT, mime TEXT, size INTEGER, ocr_text TEXT, ocr_status TEXT,
    shared INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS appointment_documents (
    appointment_id INTEGER NOT NULL, document_id INTEGER NOT NULL UNIQUE,
    PRIMARY KEY (appointment_id, document_id)
);
CREATE TABLE IF NOT EXISTS lab_values (
    id INTEGER PRIMARY KEY, patient_id INTEGER, document_id INTEGER, test TEXT, value REAL, date TEXT,
    source TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS medicines (
    id INTEGER PRIMARY KEY, patient_id INTEGER, document_id INTEGER, name TEXT, dose TEXT, slots TEXT,
    frequency TEXT, weekday INTEGER, food TEXT, start_date TEXT, end_date TEXT, active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS med_logs (
    id INTEGER PRIMARY KEY, patient_id INTEGER, medicine_id INTEGER, slot TEXT, date TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY, patient_id INTEGER, date TEXT, activity TEXT, minutes INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, role TEXT, user_id INTEGER, expires_at REAL
);
"""


# how much history is shared with a doctor: symptoms 3 months, reports 6 months unless the patient changes it
LATER_COLUMNS = [
    ("entries", "extra", "TEXT"),
    ("appointments", "share_symptoms_days", "INTEGER DEFAULT 90"),
    ("appointments", "share_docs_days", "INTEGER DEFAULT 0"),
    ("patients", "default_symptoms_days", "INTEGER DEFAULT 90"),
    ("patients", "default_docs_days", "INTEGER DEFAULT 180"),
    ("appointments", "reason", "TEXT"),
    ("receptionists", "doctor_id", "INTEGER"),
]


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    # columns added after the first release - add them to older databases
    for table, col, decl in LATER_COLUMNS:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
    conn.commit()
    conn.close()


def rows(sql, args=()):
    conn = get_conn()
    out = [dict(r) for r in conn.execute(sql, args).fetchall()]
    conn.close()
    return out


def one(sql, args=()):
    conn = get_conn()
    r = conn.execute(sql, args).fetchone()
    conn.close()
    return dict(r) if r else None


def has_login_columns() -> bool:
    # databases made before logins existed need a re-seed
    conn = get_conn()
    cols = {r["name"] for t in ("patients", "doctors") for r in conn.execute(f"PRAGMA table_info({t})")}
    conn.close()
    return "password_hash" in cols
