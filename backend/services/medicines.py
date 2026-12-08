# medicines: suggestions read from a prescription's text, the patient's confirmed schedule, a daily checklist,
# and a calendar file (.ics) so the phone reminds them every day even when the app is closed.
# suggestions are NEVER added on their own - the patient checks and confirms each one (OCR can misread names).
import json
import re
from datetime import UTC, date, datetime, timedelta

from backend.db import get_conn, one, rows

# the clock time each slot means, for the checklist and the phone alarms
SLOTS = {"morning": "08:00", "afternoon": "14:00", "evening": "18:00", "night": "21:00"}
# how a prescription line usually starts: tab, cap, syrup, inj and so on
FORMS = r"(tab(?:let)?s?|cap(?:sule)?s?|syp|syrup|inj(?:ection)?|sachet|susp(?:ension)?|drops?|enema|supp(?:ository)?)"

# optional "1." or "1)" in front, then the form, then everything else on the line
_LINE = re.compile(r"^\s*(?:\d+\s*[.)]\s*)?" + FORMS + r"\.?\s+(.+)$", re.I)
# the dose, e.g. "400 mg" or "1.2 g"
_STRENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|g|gm|mcg|µg|ml|iu|units?)\b", re.I)


def _times(text: str) -> tuple[list[str], str]:
    """-> (slots, frequency 'daily'|'weekly')"""
    t = text.lower()
    m = re.search(r"\b([01])\s*-\s*([01])\s*-\s*([01])\b", t)  # 1-0-1 style (morning-afternoon-night)
    if m:
        return [s for s, on in zip(("morning", "afternoon", "night"), m.groups(), strict=False) if on == "1"] or [
            "morning"
        ], "daily"
    # prescriptions here often mix in hindi, so "hafte me", "subah", "raat" etc are in the patterns too
    if re.search(r"once\s+(a|per)\s+week|weekly|every\s+week|hafte\s+me", t):
        return ["morning"], "weekly"
    if re.search(r"\b(thrice|three\s+times|tds|tid)\b", t):
        return ["morning", "afternoon", "night"], "daily"
    if re.search(r"\b(twice|two\s+times|bd|bid)\b", t):
        return ["morning", "night"], "daily"
    # no count words -> look for time-of-day words instead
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
    return slots or ["morning"], "daily"  # nothing found at all -> morning, the patient can change it


# "x 5 days", "for 2 weeks" -> number of days. a month is just taken as 30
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
        rest = m.group(2)  # the line after the form word
        s = _STRENGTH.search(rest)
        # the name is whatever comes before the strength, or before the first dash / number if there's none
        name = rest[: s.start()] if s else re.split(r"\s[-–:]\s|\s\d", rest)[0]
        name = re.sub(r"[^A-Za-z0-9 +/().-]", "", name).strip(" -.")
        if len(name) < 3:  # too short to be a real name, likely OCR junk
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
                "name": name.title() if name.islower() else name,  # leave "5-ASA" style names as written
                "dose": s.group(0) if s else "",
                "form": m.group(1).lower().rstrip("s"),
                "slots": slots,
                "frequency": freq,
                "food": food,
                "days": _duration_days(rest),
                "line": line.strip(),  # shown next to the suggestion so the patient can check it
            }
        )
    return out


# ---------- the patient's schedule ----------
# slots are saved as a json list in one column, turn them back into a list
def _row(r):
    r = dict(r)
    r["slots"] = json.loads(r["slots"] or "[]")
    return r


def list_for(patient_id: int, active_only: bool = False) -> list[dict]:
    sql = "SELECT * FROM medicines WHERE patient_id = ?" + (" AND active = 1" if active_only else "")
    return [_row(r) for r in rows(sql + " ORDER BY active DESC, name", (patient_id,))]


# tidies whatever the frontend sent into something safe to save. bad values fall back to defaults
def clean(m: dict) -> dict:
    slots = [s for s in (m.get("slots") or []) if s in SLOTS] or ["morning"]
    freq = m.get("frequency") if m.get("frequency") in ("daily", "weekly") else "daily"
    start = m.get("start_date") or date.today().isoformat()
    end = m.get("end_date") or None
    # "for 5 days" from a suggestion becomes an end date, counting the start day as day 1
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
        # for weekly ones: the day it's taken on, defaults to the start date's weekday (0 = monday)
        "weekday": int(m["weekday"] if m.get("weekday") is not None else date.fromisoformat(start).weekday()) % 7,
        "food": m.get("food") if m.get("food") in ("before", "after") else "",
        "start_date": start,
        "end_date": end,
        "document_id": m.get("document_id"),
    }


def add(patient_id: int, m: dict) -> dict:
    c = clean(m)
    conn = get_conn()
    mid = conn.insert(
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
    conn.close()
    return _row(one("SELECT * FROM medicines WHERE id = ?", (mid,)))


def update(patient_id: int, med_id: int, changes: dict):
    cur = one("SELECT * FROM medicines WHERE id = ? AND patient_id = ?", (med_id, patient_id))
    if not cur:
        return None
    # start from what's saved and lay the changes on top, then clean it all like a new one
    # null is ignored, except for end_date where it means "no end date any more"
    merged = {**_row(cur), **{k: v for k, v in changes.items() if v is not None or k == "end_date"}}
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
    # its ticks go too, otherwise they'd be left pointing at nothing
    conn.execute("DELETE FROM med_logs WHERE medicine_id = ? AND patient_id = ?", (med_id, patient_id))
    conn.execute("DELETE FROM medicines WHERE id = ? AND patient_id = ?", (med_id, patient_id))
    conn.commit()
    conn.close()


# ---------- daily checklist ----------
# dates are "YYYY-MM-DD" text, so comparing them as strings works fine
def due_on(m: dict, day: date) -> bool:
    if not m["active"] or day.isoformat() < m["start_date"] or (m["end_date"] and day.isoformat() > m["end_date"]):
        return False
    return m["frequency"] == "daily" or day.weekday() == m["weekday"]


# one row per medicine per slot for that day, with ticked / overdue flags
def checklist(patient_id: int, day: date, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now()
    # what's already been ticked that day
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
            # overdue only makes sense for today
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


# tick / untick. delete first then insert, so ticking twice never leaves two rows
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
        if d > now.date():  # future days have nothing due yet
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
            # RRULE makes the event repeat, so one event covers the whole course
            rule = "FREQ=DAILY" if m["frequency"] == "daily" else f"FREQ=WEEKLY;BYDAY={days[m['weekday']]}"
            if m["end_date"]:
                rule += f";UNTIL={m['end_date'].replace('-', '')}T235959"
            title = f"💊 {m['name']} {m['dose']}".strip()
            food = {"after": " (after food)", "before": " (before food)"}.get(m["food"], "")
            lines += [
                "BEGIN:VEVENT",
                f"UID:chronucare-med-{m['id']}-{s}@chronucare",  # same id every time, so re-importing doesn't double up
                f"DTSTAMP:{stamp}",
                f"DTSTART:{start:%Y%m%dT%H%M%S}",
                "DURATION:PT10M",
                f"RRULE:{rule}",
                f"SUMMARY:{_ics_text(title + food)}",
                "DESCRIPTION:Tick it off in ChronUCare > My Medicines",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{_ics_text(title)}",
                "TRIGGER:PT0M",  # alarm right at the dose time
                "END:VALARM",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"  # the ics format wants windows-style line endings


# commas, semicolons and backslashes mean something in ics, so a name like "Tab A, B" has to be escaped
def _ics_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


# lines over 75 bytes get split, each extra piece starting with a space (strict calendar apps reject long ones)
def _fold(line: str) -> str:
    out: list[str] = []
    cur = b""
    for ch in line:
        b = ch.encode()
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode())
            cur = b""
        cur += b
    out.append(cur.decode())
    return "\r\n ".join(out)
