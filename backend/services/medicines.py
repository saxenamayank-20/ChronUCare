# medicines: suggestions read from a prescription's text, the patient's confirmed schedule, a daily checklist,
# and a calendar file (.ics) so the phone reminds them every day even when the app is closed.
# suggestions are NEVER added on their own - the patient checks and confirms each one (OCR can misread names).
import json
import re
from datetime import UTC, date, datetime, timedelta

from backend.db import get_conn, one, rows

SLOTS = {"morning": "08:00", "afternoon": "14:00", "evening": "18:00", "night": "21:00"}
FORMS = r"(tab(?:let)?s?|cap(?:sule)?s?|syp|syrup|inj(?:ection)?|sachet|susp(?:ension)?|drops?|enema|supp(?:ository)?)"

_LINE = re.compile(r"^\s*(?:\d+\s*[.)]\s*)?" + FORMS + r"\.?\s+(.+)$", re.I)
_STRENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|g|gm|mcg|µg|ml|iu|units?)\b", re.I)


def _times(text: str) -> tuple[list[str], str]:
    """-> (slots, frequency 'daily'|'weekly')"""
    t = text.lower()
    m = re.search(r"\b([01])\s*-\s*([01])\s*-\s*([01])\b", t)  # 1-0-1 style (morning-afternoon-night)
    if m:
        return [s for s, on in zip(("morning", "afternoon", "night"), m.groups(), strict=False) if on == "1"] or [
            "morning"
        ], "daily"
    if re.search(r"once\s+(a|per)\s+week|weekly|every\s+week|hafte\s+me", t):
        return ["morning"], "weekly"
    if re.search(r"\b(thrice|three\s+times|tds|tid)\b", t):
        return ["morning", "afternoon", "night"], "daily"
    if re.search(r"\b(twice|two\s+times|bd|bid)\b", t):
        return ["morning", "night"], "daily"
    slots = [
        s
        for s, words in (
            ("morning", r"morning|subah|\bam\b|breakfast"),
            ("afternoon", r"afternoon|lunch|dopahar"),
            ("evening", r"evening|shaam"),
            ("night", r"night|bedtime|\bhs\b|raat|dinner"),
        )
        if re.search(words, t)
    ]
    return slots or ["morning"], "daily"


def _duration_days(text: str) -> int | None:
    m = re.search(r"(?:x|for|×)\s*(\d+)\s*(day|week|month)s?", text, re.I)
    if not m:
        return None
    return int(m.group(1)) * {"day": 1, "week": 7, "month": 30}[m.group(2).lower()]


def suggest(text: str) -> list[dict]:
    """medicine lines from prescription text, e.g. '1. Tab Mesalamine 1.2 g - once daily after food'"""
    out = []
    for line in (text or "").splitlines():
        m = _LINE.match(line)
        if not m:
            continue
        rest = m.group(2)
        s = _STRENGTH.search(rest)
        name = rest[: s.start()] if s else re.split(r"\s[-–:]\s|\s\d", rest)[0]
        name = re.sub(r"[^A-Za-z0-9 +/().-]", "", name).strip(" -.")
        if len(name) < 3:
            continue
        slots, freq = _times(rest)
        food = (
            "after"
            if re.search(r"after\s+(food|meal)|khane\s+ke\s+baad|\bpc\b", rest, re.I)
            else "before"
            if re.search(r"before\s+(food|meal)|empty\s+stomach|khane\s+se\s+pehle|\bac\b", rest, re.I)
            else ""
        )
        out.append(
            {
                "name": name.title() if name.islower() else name,
                "dose": s.group(0) if s else "",
                "form": m.group(1).lower().rstrip("s"),
                "slots": slots,
                "frequency": freq,
                "food": food,
                "days": _duration_days(rest),
                "line": line.strip(),
            }
        )
    return out


# ---------- the patient's schedule ----------
def _row(r):
    r = dict(r)
    r["slots"] = json.loads(r["slots"] or "[]")
    return r


def list_for(patient_id: int, active_only: bool = False) -> list[dict]:
    sql = "SELECT * FROM medicines WHERE patient_id = ?" + (" AND active = 1" if active_only else "")
    return [_row(r) for r in rows(sql + " ORDER BY active DESC, name", (patient_id,))]


def clean(m: dict) -> dict:
    slots = [s for s in (m.get("slots") or []) if s in SLOTS] or ["morning"]
    freq = m.get("frequency") if m.get("frequency") in ("daily", "weekly") else "daily"
    start = m.get("start_date") or date.today().isoformat()
    end = m.get("end_date") or None
    if not end and m.get("days"):
        end = (date.fromisoformat(start) + timedelta(days=int(m["days"]) - 1)).isoformat()
    name = (m.get("name") or "").strip()[:80]
    if not name:
        raise ValueError("Please write the medicine name.")
    return {
        "name": name,
        "dose": (m.get("dose") or "").strip()[:40],
        "slots": slots,
        "frequency": freq,
        "weekday": int(m["weekday"] if m.get("weekday") is not None else date.fromisoformat(start).weekday()) % 7,
        "food": m.get("food") if m.get("food") in ("before", "after") else "",
        "start_date": start,
        "end_date": end,
        "document_id": m.get("document_id"),
    }


def add(patient_id: int, m: dict) -> dict:
    c = clean(m)
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO medicines (patient_id, document_id, name, dose, slots, frequency, weekday, food, start_date, "
        "end_date, active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
        (
            patient_id,
            c["document_id"],
            c["name"],
            c["dose"],
            json.dumps(c["slots"]),
            c["frequency"],
            c["weekday"],
            c["food"],
            c["start_date"],
            c["end_date"],
        ),
    )
    conn.commit()
    mid = cur.lastrowid
    conn.close()
    return _row(one("SELECT * FROM medicines WHERE id = ?", (mid,)))


def update(patient_id: int, med_id: int, changes: dict):
    cur = one("SELECT * FROM medicines WHERE id = ? AND patient_id = ?", (med_id, patient_id))
    if not cur:
        return None
    merged = {**_row(cur), **{k: v for k, v in changes.items() if v is not None}}
    c = clean(merged)
    active = 1 if merged.get("active", 1) else 0
    conn = get_conn()
    conn.execute(
        "UPDATE medicines SET name=?, dose=?, slots=?, frequency=?, weekday=?, food=?, start_date=?, "
        "end_date=?, active=? WHERE id = ? AND patient_id = ?",
        (
            c["name"],
            c["dose"],
            json.dumps(c["slots"]),
            c["frequency"],
            c["weekday"],
            c["food"],
            c["start_date"],
            c["end_date"],
            active,
            med_id,
            patient_id,
        ),
    )
    conn.commit()
    conn.close()
    return _row(one("SELECT * FROM medicines WHERE id = ?", (med_id,)))


def delete(patient_id: int, med_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM med_logs WHERE medicine_id = ? AND patient_id = ?", (med_id, patient_id))
    conn.execute("DELETE FROM medicines WHERE id = ? AND patient_id = ?", (med_id, patient_id))
    conn.commit()
    conn.close()


# ---------- daily checklist ----------
def due_on(m: dict, day: date) -> bool:
    if not m["active"] or day.isoformat() < m["start_date"] or (m["end_date"] and day.isoformat() > m["end_date"]):
        return False
    return m["frequency"] == "daily" or day.weekday() == m["weekday"]


def checklist(patient_id: int, day: date, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now()
    taken = {
        (r["medicine_id"], r["slot"])
        for r in rows(
            "SELECT medicine_id, slot FROM med_logs WHERE patient_id = ? AND date = ?", (patient_id, day.isoformat())
        )
    }
    out = []
    for m in list_for(patient_id, active_only=True):
        if not due_on(m, day):
            continue
        for s in m["slots"]:
            at = SLOTS[s]
            done = (m["id"], s) in taken
            late = not done and day == now.date() and at < now.strftime("%H:%M")
            out.append(
                {
                    "medicine_id": m["id"],
                    "name": m["name"],
                    "dose": m["dose"],
                    "food": m["food"],
                    "slot": s,
                    "time": at,
                    "taken": done,
                    "overdue": late,
                }
            )
    return sorted(out, key=lambda x: (x["time"], x["name"]))


def set_taken(patient_id: int, med_id: int, slot: str, day: str, taken: bool):
    if not one("SELECT id FROM medicines WHERE id = ? AND patient_id = ?", (med_id, patient_id)) or slot not in SLOTS:
        raise ValueError("Medicine not found.")
    conn = get_conn()
    conn.execute(
        "DELETE FROM med_logs WHERE patient_id = ? AND medicine_id = ? AND slot = ? AND date = ?",
        (patient_id, med_id, slot, day),
    )
    if taken:
        conn.execute(
            "INSERT INTO med_logs (patient_id, medicine_id, slot, date) VALUES (?, ?, ?, ?)",
            (patient_id, med_id, slot, day),
        )
    conn.commit()
    conn.close()


def _doses(patient_id: int, days: int, end: date, now: datetime | None = None):
    """every dose whose time has come in the `days` days up to `end` (later doses today don't count yet)"""
    now = now or datetime.now()
    for i in range(days):
        d = end - timedelta(days=i)
        if d > now.date():
            continue
        cutoff = now if d == now.date() else datetime.combine(d, datetime.max.time())
        for x in checklist(patient_id, d, cutoff):
            if d < now.date() or x["time"] <= now.strftime("%H:%M"):
                yield d, x


def adherence(patient_id: int, days: int = 7, today: date | None = None, now: datetime | None = None) -> dict:
    """doses taken vs due over the last `days` days (today included, only doses whose time has come)"""
    doses = list(_doses(patient_id, days, today or date.today(), now))
    return {"due": len(doses), "taken": sum(x["taken"] for _, x in doses), "days": days}


def missed(patient_id: int, days: int = 14, end: date | None = None, now: datetime | None = None) -> list[dict]:
    """doses not ticked, newest first - for the doctor"""
    return [
        {"date": d.isoformat(), "name": x["name"], "dose": x["dose"], "slot": x["slot"], "time": x["time"]}
        for d, x in _doses(patient_id, days, end or date.today(), now)
        if not x["taken"]
    ]


# ---------- phone reminders ----------
def calendar_ics(patient_id: int) -> str:
    """one repeating event per medicine and time, with an alarm - import once, the phone reminds every day"""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ChronUCare//Medicines//EN", "CALSCALE:GREGORIAN"]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    days = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    for m in list_for(patient_id, active_only=True):
        for s in m["slots"]:
            start = datetime.fromisoformat(f"{m['start_date']}T{SLOTS[s]}")
            rule = "FREQ=DAILY" if m["frequency"] == "daily" else f"FREQ=WEEKLY;BYDAY={days[m['weekday']]}"
            if m["end_date"]:
                rule += f";UNTIL={m['end_date'].replace('-', '')}T235959"
            title = f"💊 {m['name']} {m['dose']}".strip()
            food = {"after": " (after food)", "before": " (before food)"}.get(m["food"], "")
            lines += [
                "BEGIN:VEVENT",
                f"UID:chronucare-med-{m['id']}-{s}@chronucare",
                f"DTSTAMP:{stamp}",
                f"DTSTART:{start:%Y%m%dT%H%M%S}",
                "DURATION:PT10M",
                f"RRULE:{rule}",
                f"SUMMARY:{title}{food}",
                "DESCRIPTION:Tick it off in ChronUCare > My Medicines",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{title}",
                "TRIGGER:PT0M",
                "END:VALARM",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
