# builds the doctor-visit summary: short text for whatsapp + a pdf (one page, more if it runs long)
import io
from datetime import date, timedelta

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from backend.db import one, rows
from backend.services import diary_questions, trends

DISCLAIMER = "Patient-reported data from ChronUCare, not a clinical record. ChronUCare does not diagnose."


# "1 day" vs "3 days"
def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def _questions(s):
    # template questions based on what showed up - no AI
    q = []
    if s["blood_days"]:
        q.append(f"I noticed blood on {s['blood_days']} days. Do I need any tests?")
    if s["avg_stool"] >= 5:
        q.append("My toilet visits went up. Should my treatment plan be reviewed?")
    if s["avg_pain"] >= 5:
        q.append("What should I do when the pain gets worse?")
    if s["fever_days"]:
        q.append("I had fever on some days. Is that linked to my gut?")
    # this one is always there
    q.append("Which symptoms mean I should come in before my next visit?")
    return q


def build(patient_id: int, days: int = 30, today: date | None = None) -> dict:
    today = today or date.today()
    # window is the last `days` days including today
    start = (today - timedelta(days=days - 1)).isoformat()
    p = one("SELECT name FROM patients WHERE id = ?", (patient_id,))
    es = rows("SELECT * FROM entries WHERE patient_id = ? AND date >= ? ORDER BY date", (patient_id, start))

    def avg(k):
        v = [e[k] for e in es if e[k] is not None]
        return round(sum(v) / len(v), 1) if v else 0.0

    # "worst" = stool count + pain added together, top 3 days
    worst = sorted(es, key=lambda e: (e["stool_count"] or 0) + (e["pain"] or 0), reverse=True)[:3]
    tr = trends.compute(es, today)
    # flags holds the red flag level saved with the entry, anything but "ok" counts
    flagged = [e for e in es if e["flags"] and e["flags"] != "ok"]

    s = {
        "patient": p["name"] if p else "Patient",  # fallback if the patient row is gone
        "days": days,
        "from": start,
        "to": today.isoformat(),
        "days_logged": len(es),
        "avg_stool": avg("stool_count"),
        "avg_pain": avg("pain"),
        "blood_days": sum(1 for e in es if e["blood"] == 1),
        "fever_days": sum(1 for e in es if e["fever"] == 1),
        "worst_days": [
            {"date": e["date"], "stool": e["stool_count"], "pain": e["pain"], "blood": e["blood"]} for e in worst
        ],
        "trend": tr["status"],
        "this_week": tr["this_week"],
        "last_week": tr["last_week"],
        "flag_days": len(flagged),
        "extras": diary_questions.counts(es),
    }
    # questions are built off the numbers above, so this goes last
    s["questions"] = _questions(s)
    return s


# plain text so it can be pasted straight into whatsapp
def to_text(s: dict, appt: dict | None = None) -> str:
    lines = [f"ChronUCare summary for {s['patient']} ({s['from']} to {s['to']})"]
    if appt:
        lines.append(f"Appointment: {appt['doctor_name']}, {appt['date']} at {appt['time']}")
    lines += [
        f"Days logged: {s['days_logged']}",
        f"Avg toilet visits/day: {s['avg_stool']} | Avg pain: {s['avg_pain']}/10",
        f"Blood seen on {s['blood_days']} days | Fever on {s['fever_days']} days",
        f"This week vs last week: {s['trend']}",
        # one line per doctor question that came up, e.g. "Mucus in stool: 4 days"
        *[f"{i['label']}: {_days(i['days'])}" for i in s["extras"]["items"]],
        "",
        DISCLAIMER,
    ]
    return "\n".join(lines)


# A4 drawn by hand with reportlab. y starts at the top and moves down after every line
def to_pdf(s: dict, appt: dict | None = None) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 20 * mm

    # write one line at the left margin, then step down by `gap` mm
    def line(text, size=10, bold=False, gap=6):
        nonlocal y
        if y < 20 * mm:  # out of room - carry on at the top of a new page
            c.showPage()
            y = h - 20 * mm
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(20 * mm, y, text)
        y -= gap * mm

    line("ChronUCare - doctor visit summary", 16, True, 9)
    line(f"Patient: {s['patient']}    Period: {s['from']} to {s['to']}    Days logged: {s['days_logged']}")
    if appt:
        line(f"Appointment: {appt['doctor_name']} ({appt['clinic']}), {appt['date']} {appt['time']}")
    y -= 3 * mm  # small gap before each section
    line(f"Last {_days(s['days'])}", 12, True, 7)
    line(f"Average toilet visits per day: {s['avg_stool']}")
    line(f"Average pain score: {s['avg_pain']} / 10")
    line(f"Days with blood: {s['blood_days']}      Days with fever: {s['fever_days']}")
    line(f"Days with a warning flag: {s['flag_days']}")
    y -= 3 * mm
    line("Trend", 12, True, 7)
    tw, lw = s["this_week"], s["last_week"]
    line(f"This week: {tw['avg_stool']} visits/day, pain {tw['avg_pain']}, blood days {tw['blood_days']}")
    line(f"Last week: {lw['avg_stool']} visits/day, pain {lw['avg_pain']}, blood days {lw['blood_days']}")
    line(f"Overall: {s['trend']}")
    # only show this section if the patient answered any of the extra questions
    if s["extras"]["items"]:
        y -= 3 * mm
        line(f"Doctor questions (answered on {s['extras']['answered_days']} days)", 12, True, 7)
        for i in s["extras"]["items"]:
            line(f"{i['label']}: {_days(i['days'])}")
    y -= 3 * mm
    line("Worst days", 12, True, 7)
    for d in s["worst_days"]:
        line(f"{d['date']}: {d['stool']} visits, pain {d['pain']}, blood {'yes' if d['blood'] else 'no'}")
    y -= 3 * mm
    line("Questions to ask the doctor", 12, True, 7)
    for q in s["questions"]:
        line(f"- {q}")
    y -= 5 * mm
    line(DISCLAIMER, 8)
    c.save()
    return buf.getvalue()
