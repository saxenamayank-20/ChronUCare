# nearby doctor list, sorted by straight-line distance
import math
from datetime import date, timedelta

from backend.db import get_conn, one, rows

BOOK_AHEAD_DAYS = 30  # patients can book up to a month ahead
SLOT_TIMES = ["10:00", "10:30", "11:00", "11:30", "17:00", "17:30"]


def haversine_km(lat1, lon1, lat2, lon2):
    # distance between two points on earth
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 1)


def list_doctors(patient_id: int, specialty: str | None = None):
    p = one("SELECT * FROM patients WHERE id = ?", (patient_id,))
    sql = "SELECT id, name, specialty, clinic, area, lat, lon, fee FROM doctors"
    args: tuple[str, ...] = ()
    if specialty:
        sql, args = sql + " WHERE specialty = ?", (specialty,)
    docs = rows(sql, args)
    for d in docs:
        coords = p and p["lat"] is not None and p["lon"] is not None and d["lat"] is not None and d["lon"] is not None
        d["distance_km"] = haversine_km(p["lat"], p["lon"], d["lat"], d["lon"]) if coords else None
    return sorted(docs, key=lambda d: (d["distance_km"] is None, d["distance_km"] or 0))


def specialties():
    return [r["specialty"] for r in rows("SELECT DISTINCT specialty FROM doctors ORDER BY specialty")]


def ensure_slots(doctor_id: int, from_date: str, days: int = BOOK_AHEAD_DAYS):
    # demo clinic hours: every day for the next month (Sundays off). made on demand so the calendar never runs out
    start = date.fromisoformat(from_date)
    have = {
        r["date"]
        for r in rows("SELECT DISTINCT date FROM slots WHERE doctor_id = ? AND date >= ?", (doctor_id, from_date))
    }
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
        "SELECT id, date, time FROM slots WHERE doctor_id = ? AND booked = 0 AND date <= ? "
        "AND (date > ? OR (date = ? AND time > ?)) ORDER BY date, time",
        (doctor_id, last, from_date, from_date, now_time),
    )
