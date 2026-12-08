# reading medicines out of prescription text, course dates, which days a dose is due, and the calendar file
# run: python -m pytest -q
from datetime import date

from backend.services import medicines

# a made up prescription written the way indian doctors usually do it
RX = """Dr.A. Mehta (Demo) -Gut Health Clinic
Patient: Aarav Date: 22/11/2026
Rx
1. Tab Mesalamine 1.2 g - once daily after food
2. Cap Budesonide 9 mg - morning x 8 weeks
3. Tab Folic acid 5 mg - once a week
4. Tab Pantoprazole 40mg 1-0-1 before food
5. Syp Lactulose 15 ml at night for 5 days
Review after 4 weeks with CBC, CRP, faecal calprotectin"""


# each line should give name, dose, times of day, how often, food timing and course length
def test_prescription_lines():
    got = {m["name"]: (m["dose"], m["slots"], m["frequency"], m["food"], m["days"]) for m in medicines.suggest(RX)}
    assert got == {
        "Mesalamine": ("1.2 g", ["morning"], "daily", "after", None),
        "Budesonide": ("9 mg", ["morning"], "daily", "", 56),
        # x 8 weeks becomes 56 days
        "Folic acid": ("5 mg", ["morning"], "weekly", "", None),
        # 1-0-1 means morning and night
        "Pantoprazole": ("40mg", ["morning", "night"], "daily", "before", None),
        "Lactulose": ("15 ml", ["night"], "daily", "", 5),
    }


# patient name, review note and test names aren't medicines
def test_non_medicine_lines_ignored():
    assert medicines.suggest("Patient: Aarav\nReview after 4 weeks\nCBC, CRP") == []


# start date + 56 days should give the right end date across the new year
def test_course_end_date():
    c = medicines.clean({"name": "Budesonide", "slots": ["morning"], "start_date": "2026-11-22", "days": 56})
    assert c["end_date"] == "2027-01-16"


# a basic daily medicine, tests override whatever they need
def _m(**kw):
    base = {"active": 1, "start_date": "2026-11-01", "end_date": None, "frequency": "daily", "weekday": 0}
    return {**base, **kw}


# when a dose shows up in the checklist - inactive, finished or not started yet means not due
def test_due_on():
    sunday, monday = date(2026, 11, 22), date(2026, 11, 23)
    assert medicines.due_on(_m(), sunday)
    assert not medicines.due_on(_m(active=0), sunday)
    assert not medicines.due_on(_m(end_date="2026-11-21"), sunday)
    assert not medicines.due_on(_m(start_date="2026-11-23"), sunday)
    # weekly ones only on their weekday (0 is monday, like python's weekday())
    assert medicines.due_on(_m(frequency="weekly", weekday=0), monday)
    assert not medicines.due_on(_m(frequency="weekly", weekday=0), sunday)


# fake the db lookup so we can check the .ics text on its own
def test_calendar_has_daily_alarm(monkeypatch):
    monkeypatch.setattr(
        medicines,
        "list_for",
        lambda pid, active_only=False: [
            {
                "id": 7,
                "name": "Mesalamine",
                "dose": "1.2 g",
                "slots": ["morning", "night"],
                "frequency": "daily",
                "weekday": 0,
                "food": "after",
                "start_date": "2026-11-22",
                "end_date": None,
            }
        ],
    )
    ics = medicines.calendar_ics(1)
    # one repeating event per time of day, each with a reminder
    assert ics.count("BEGIN:VEVENT") == 2 and "RRULE:FREQ=DAILY" in ics and "BEGIN:VALARM" in ics
    # morning at 8am, night at 9pm
    assert "DTSTART:20261122T080000" in ics and "DTSTART:20261122T210000" in ics
