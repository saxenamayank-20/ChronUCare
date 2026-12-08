# resets the database with FAKE demo data
#   python scripts/seed_demo.py
# change CITY / the doctor list below to match where you're demoing
import random
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.db import get_conn, reset_db  # noqa: E402
from backend.services import documents  # noqa: E402
from backend.services.auth import hash_password  # noqa: E402

CITY = "Jabalpur"
# name, phone, email, area, lat, lon, username, flare (True = flare building over the last week)
PATIENTS = [
    ("Aarav (demo patient)", "9000000000", "demo@example.com", "Napier Town", 23.1680, 79.9330, "aarav", True),
    ("Priya (demo patient)", "9000000001", "priya@example.com", "Vijay Nagar", 23.1940, 79.9070, "priya", False),
]
PATIENT_PASSWORD = "patient123"

# all fake. name, specialty, clinic, area, lat, lon, fee
DOCTORS = [
    ("Dr. A. Mehta (Demo)", "Gastroenterologist", "Gut Health Clinic", "Wright Town", 23.1720, 79.9310, 800),
    ("Dr. S. Khanna (Demo)", "Gastroenterologist", "City Digestive Centre", "Civil Lines", 23.1650, 79.9480, 1000),
    ("Dr. R. Iyer (Demo)", "Gastroenterologist", "Narmada GI Care", "Vijay Nagar", 23.1950, 79.9050, 700),
    ("Dr. P. Das (Demo)", "Gastroenterologist", "Sunrise Hospital", "Madan Mahal", 23.1530, 79.9220, 900),
    ("Dr. K. Rao (Demo)", "Gastroenterologist", "Lifeline Multispeciality", "Adhartal", 23.2080, 79.9520, 600),
    ("Dr. N. Gupta (Demo)", "General Physician", "Family Care Clinic", "Napier Town", 23.1690, 79.9350, 300),
    ("Dr. M. Singh (Demo)", "General Physician", "Health First", "Gorakhpur", 23.1600, 79.9150, 250),
    ("Dr. T. Joshi (Demo)", "General Physician", "Apna Clinic", "Ranjhi", 23.1850, 79.9900, 200),
    ("Dr. V. Nair (Demo)", "Dietitian", "Nourish IBD Nutrition", "Wright Town", 23.1740, 79.9290, 500),
    ("Dr. L. Bose (Demo)", "Dietitian", "Balanced Plate", "Civil Lines", 23.1640, 79.9460, 400),
]
DOCTOR_PASSWORD = "doctor123"
# past visits for the "My Appointments" history: (patient id, days ago, doctor id, time, reason)
PAST_VISITS = [
    (1, 150, 1, "10:30", "Diagnosis follow-up after colonoscopy"),
    (1, 95, 9, "17:00", "Diet advice for Crohn's"),
    (1, 40, 1, "11:00", "Routine review, blood test results"),
    (2, 170, 6, "10:00", "Stomach pain and loose motions for 2 weeks"),
    (2, 120, 3, "11:30", "Referred for IBD check-up"),
    (2, 60, 3, "17:30", "Medicine review, mild flare"),
]


def doctor_username(name):
    # "Dr. A. Mehta (Demo)" -> "dr.mehta"
    return "dr." + name.replace("(Demo)", "").split()[-1].lower()


def fake_entries(today, flare=True, seed=7):
    # 23 calm days, then (if flare) a flare slowly building over the last 7
    # stops at yesterday so today's entry is the one you type live
    random.seed(seed)
    out = []
    for back in range(30, 0, -1):
        d = today - timedelta(days=back)
        if back >= 8 or not flare:
            stool, pain, blood, fever = random.randint(1, 3), random.randint(0, 3), 0, 0
        else:
            step = 8 - back  # 1..7
            stool = 3 + step // 2 + random.randint(0, 1)
            pain = min(2 + step // 2 + random.randint(0, 1), 7)
            blood = 1 if step in (4, 6, 7) else 0
            fever = 0
        out.append(
            {
                "date": d.isoformat(),
                "stool_count": stool,
                "pain": pain,
                "blood": blood,
                "fever": fever,
                "urgency": 1 if stool >= 5 else 0,
                "sleep_quality": 7 if back >= 8 else 4,
                "mood": 7 if back >= 8 else 4,
                "raw_text": "(demo data)",
                "flags": "ok" if (back >= 8 and not blood) else ("soon" if blood or stool >= 6 else "ok"),
            }
        )
    return out


def add_past_visits(conn, today):
    for pid, ago, doc, time, reason in PAST_VISITS:
        d = (today - timedelta(days=ago)).isoformat()
        slot_id = conn.insert("INSERT INTO slots (doctor_id, date, time, booked) VALUES (?, ?, ?, 1)", (doc, d, time))
        conn.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, consent_share, status, "
            "share_symptoms_days, share_docs_days, reason) VALUES (?, ?, ?, 1, 'completed', 90, 180, ?)",
            (pid, doc, slot_id, reason),
        )


def main():
    reset_db()  # every table emptied and rebuilt from the migrations
    shutil.rmtree(documents.UPLOAD_DIR, ignore_errors=True)  # uploaded reports belong to the old data
    today = date.today()
    conn = get_conn()
    for i, (name, phone, email, area, lat, lon, username, flare) in enumerate(PATIENTS, start=1):
        pid = conn.insert(
            "INSERT INTO patients (name, phone, email, area, lat, lon, username, password_hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (name, phone, email, area, lat, lon, username, hash_password(PATIENT_PASSWORD)),
        )
        assert pid == i, "demo patients must be ids 1..N (PAST_VISITS refers to them)"
        for e in fake_entries(today, flare, seed=7 + i):
            conn.execute(
                "INSERT INTO entries (patient_id, date, raw_text, stool_count, blood, pain, urgency, fever, "
                "sleep_quality, mood, notes, flags, source, confirmed) "
                "VALUES (:pid, :date, :raw_text, :stool_count, :blood, :pain, :urgency, :fever, "
                ":sleep_quality, :mood, '', :flags, 'demo', 1)",
                {**e, "pid": pid},
            )
    for doc in DOCTORS:
        name, spec, clinic, area, lat, lon, fee = doc
        conn.execute(
            "INSERT INTO doctors (name, specialty, clinic, area, lat, lon, phone, fee, username, password_hash) "
            "VALUES (?, ?, ?, ?, ?, ?, '', ?, ?, ?)",
            (name, spec, clinic, area, lat, lon, fee, doctor_username(name), hash_password(DOCTOR_PASSWORD)),
        )
        # future slots are created on demand for the next month (backend/services/doctors.py)
    add_past_visits(conn, today)
    conn.commit()
    conn.close()
    print(
        f"Demo data ready: {len(PATIENTS)} patients, 30 days of entries each, "
        f"{len(DOCTORS)} doctors in {CITY}, past visits for the appointment history."
    )
    print(f"Patient logins: {', '.join(p[6] for p in PATIENTS)}  (password: {PATIENT_PASSWORD})")
    print(f"Doctor logins: {', '.join(doctor_username(d[0]) for d in DOCTORS)}  (password: {DOCTOR_PASSWORD})")


if __name__ == "__main__":
    main()
