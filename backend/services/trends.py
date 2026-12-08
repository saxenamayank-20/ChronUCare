# this week vs last week, plain averages
from datetime import date, timedelta


def _avg(vals):
    vals = [v for v in vals if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else 0.0


def _window(entries, start, end):
    return [e for e in entries if start <= e["date"] <= end]


def compute(entries: list[dict], today: date | None = None) -> dict:
    today = today or date.today()

    def d(n):
        return (today - timedelta(days=n)).isoformat()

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
    worse = (
        (a["avg_stool"] - b["avg_stool"] >= 1)
        or (a["avg_pain"] - b["avg_pain"] >= 1.5)
        or (a["blood_days"] > b["blood_days"])
    )
    better = (b["avg_stool"] - a["avg_stool"] >= 1) or (b["avg_pain"] - a["avg_pain"] >= 1.5)

    if not this_wk:
        status = "no data"
    elif worse:
        status = "worse"
    elif better:
        status = "improving"
    else:
        status = "about the same"

    return {"this_week": a, "last_week": b, "status": status}
