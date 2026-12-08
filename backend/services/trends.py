# this week vs last week, plain averages
from datetime import date, timedelta


# blanks are skipped, not counted as 0
def _avg(vals):
    vals = [v for v in vals if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else 0.0


# dates are "YYYY-MM-DD" strings so a plain string compare works
def _window(entries, start, end):
    return [e for e in entries if start <= e["date"] <= end]


def compute(entries: list[dict], today: date | None = None) -> dict:
    today = today or date.today()

    # the date n days ago, as a string like in the db
    def d(n):
        return (today - timedelta(days=n)).isoformat()

    # last 7 days counting today, and the 7 days before that
    this_wk = _window(entries, d(6), d(0))
    last_wk = _window(entries, d(13), d(7))

    def stats(es):
        return {
            "avg_stool": _avg([e["stool_count"] for e in es]),
            "avg_pain": _avg([e["pain"] for e in es]),
            "blood_days": sum(1 for e in es if e["blood"] == 1),
            "days_logged": len(es),
        }

    a, b = stats(this_wk), stats(last_wk)
    # cut-offs picked by hand: 1 more toilet visit a day, 1.5 more pain, or more blood days
    worse = (
        (a["avg_stool"] - b["avg_stool"] >= 1)
        or (a["avg_pain"] - b["avg_pain"] >= 1.5)
        or (a["blood_days"] > b["blood_days"])
    )
    # blood isn't used for "better", only stool and pain
    better = (b["avg_stool"] - a["avg_stool"] >= 1) or (b["avg_pain"] - a["avg_pain"] >= 1.5)

    # worse is checked before better, so if both are true it says worse.
    # nothing logged last week means its averages are all 0, so comparing would make any week look "worse"
    if not this_wk:
        status = "no data"
    elif not last_wk:
        status = "no comparison"
    elif worse:
        status = "worse"
    elif better:
        status = "improving"
    else:
        status = "about the same"

    return {"this_week": a, "last_week": b, "status": status}
