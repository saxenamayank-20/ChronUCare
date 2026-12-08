# the logic bugs found while commenting the code - each test is one of them, so they can't creep back in
import io
from datetime import date, timedelta

import pdfplumber

from backend.services import diary_questions, medicines, red_flags, summary, trends

TODAY = date(2026, 12, 8)


def _d(n: int) -> str:
    return (TODAY - timedelta(days=n)).isoformat()


# nothing logged last week used to mean "worse" for any normal week, since last week averaged 0
def test_trend_without_last_week_is_not_worse():
    es = [{"date": _d(1), "stool_count": 3, "pain": 2, "blood": 0}]
    assert trends.compute(es, TODAY)["status"] == "no comparison"
    es.append({"date": _d(8), "stool_count": 3, "pain": 2, "blood": 0})
    assert trends.compute(es, TODAY)["status"] == "about the same"
    assert trends.compute([], TODAY)["status"] == "no data"


# "3 days in a row" has to mean 3 calendar days, not the last 3 entries that might be weeks apart
def test_worse_three_days_needs_consecutive_days():
    today = {"date": _d(0), "stool_count": 5, "pain": 1}
    in_a_row = [{"date": _d(2), "stool_count": 1}, {"date": _d(1), "stool_count": 3}]
    gap = [{"date": _d(20), "stool_count": 1}, {"date": _d(10), "stool_count": 3}]
    codes = lambda recent: {c["code"] for c in red_flags.check(today, recent)["codes"]}  # noqa: E731
    assert "worse_3" in codes(in_a_row)
    assert "worse_3" not in codes(gap)


# blood on 3 of the last 7 calendar days - old entries outside the week don't count
def test_blood_days_uses_the_last_week_only():
    today = {"date": _d(0), "blood": 1}
    this_week = [{"date": _d(5), "blood": 1}, {"date": _d(3), "blood": 1}]
    long_ago = [{"date": _d(30), "blood": 1}, {"date": _d(25), "blood": 1}]
    codes = lambda recent: {c["code"] for c in red_flags.check(today, recent)["codes"]}  # noqa: E731
    assert "blood_days" in codes(this_week)
    assert "blood_days" not in codes(long_ago)


# an unknown symptom value saved by an older version shouldn't crash the doctor's summary
def test_counts_skip_unknown_symptoms():
    c = diary_questions.counts([{"extra": '{"other_symptoms": ["joint_pain", "something_old"]}'}])
    assert c["answered_days"] == 1


# the pdf heading follows the shared window, and a long summary goes onto a second page instead of off the end
def test_pdf_heading_and_page_break():
    s = {
        "patient": "A",
        "days": 90,
        "from": _d(89),
        "to": _d(0),
        "days_logged": 0,
        "avg_stool": 0,
        "avg_pain": 0,
        "blood_days": 0,
        "fever_days": 0,
        "flag_days": 0,
        "worst_days": [],
        "trend": "no data",
        "this_week": {"avg_stool": 0, "avg_pain": 0, "blood_days": 0},
        "last_week": {"avg_stool": 0, "avg_pain": 0, "blood_days": 0},
        "extras": {"answered_days": 0, "items": []},
        "questions": [f"question {i}" for i in range(60)],
    }
    pdf = summary.to_pdf(s)
    with pdfplumber.open(io.BytesIO(pdf)) as doc:
        assert len(doc.pages) >= 2
        assert "Last 90 days" in doc.pages[0].extract_text()
        assert "question 59" in doc.pages[-1].extract_text()  # nothing fell off the end


# calendar lines: commas/semicolons escaped, nothing over 75 bytes
def test_ics_escape_and_fold():
    assert medicines._ics_text("Tab A, B; C") == r"Tab A\, B\; C"
    long = "SUMMARY:" + "💊 Mesalamine 1.2 g delayed-release " * 4
    folded = medicines._fold(long)
    assert all(len(part.encode()) <= 75 for part in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == long
