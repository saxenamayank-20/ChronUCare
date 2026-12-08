# nearby doctor list, sorted by straight-line distance, plus the free slots each doctor has
import math
from datetime import date, timedelta

from backend.db import get_conn, one, rows

BOOK_AHEAD_DAYS = 30  # patients can book up to a month ahead
# half-hour slots, 4 in the morning and 2 in the evening
SLOT_TIMES = ["10:00", "10:30", "11:00", "11:30", "17:00", "17:30"]


def haversine_km(lat1, lon1, lat2, lon2):
    # distance between two points on earth (as the crow flies, not by road)
    r = 6371  # earth's radius in km
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def list_doctors(patient_id: int, specialty: str | None = None):
    p = one("SELECT * FROM patients WHERE id = ?", (patient_id,))
    sql = "SELECT id, name, specialty, clinic, area, lat, lon, fee FROM doctors"
    args: tuple[str, ...] = ()
    # optional filter, e.g. only gastroenterologists
    if specialty:
        sql, args = sql + " WHERE specialty = ?", (specialty,)
    docs = rows(sql, args)
    # distance only when both the patient and the doctor have a location saved
    for d in docs:
        if p and None not in (p["lat"], p["lon"], d["lat"], d["lon"]):
            d["distance_km"] = haversine_km(p["lat"], p["lon"], d["lat"], d["lon"])
        else:
            d["distance_km"] = None
    # nearest first, the ones with no distance go to the bottom
    return sorted(docs, key=lambda d: (d["distance_km"] is None, d["distance_km"] or 0))


# for the specialty dropdown
def specialties():
    return [r["specialty"] for r in rows("SELECT DISTINCT specialty FROM doctors ORDER BY specialty")]


def ensure_slots(doctor_id: int, from_date: str, days: int = BOOK_AHEAD_DAYS):
    # demo clinic hours: every day for the next month (Sundays off). made on demand so the calendar never runs out
    start = date.fromisoformat(from_date)
    # days that already have slots are left alone, so booked ones don't get doubled
    have = {
        r["date"]
        for r in rows("SELECT DISTINCT date FROM slots WHERE doctor_id = ? AND date >= ?", (doctor_id, from_date))
    }
    # weekday() == 6 is sunday
    new = [
        (doctor_id, d.isoformat(), t)
        for d in (start + timedelta(days=i) for i in range(days))
        if d.weekday() != 6 and d.isoformat() not in have
        for t in SLOT_TIMES
    ]
    if new:
        conn = get_conn()
        conn.executemany("INSERT INTO slots (doctor_id, date, time) VALUES (?, ?, ?)", new)
        conn.commit()
        conn.close()


def free_slots(doctor_id: int, from_date: str, now_time: str = "00:00"):
    # today's slots that already passed are skipped; nothing beyond a month ahead
    ensure_slots(doctor_id, from_date)
    last = (date.fromisoformat(from_date) + timedelta(days=BOOK_AHEAD_DAYS - 1)).isoformat()
    return rows(
        # times are "HH:MM" strings so comparing them as text works
        "SELECT id, date, time FROM slots WHERE doctor_id = ? AND booked = 0 AND date <= ? "
        "AND (date > ? OR (date = ? AND time > ?)) ORDER BY date, time",
        (doctor_id, last, from_date, from_date, now_time),
    )
