# plain-language notes shown under the charts in My Trends, for people who find graphs hard to read.
# returns (level, text key, values) so the page can show them in the chosen language.
# they only describe the numbers - never what they mean medically.
from datetime import date, timedelta


# average that skips blanks, None if nothing was logged
def _avg(vals):
    vals = [v for v in vals if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else None


# "2024-03-05" -> "05 Mar"
def _fmt(d: str) -> str:
    return date.fromisoformat(d).strftime("%d %b")


# compares this week (last 7 days) with the week before. each note is (level, key, values)
def symptom_notes(entries: list[dict], period_days: int, today: date | None = None) -> list[tuple]:
    today = today or date.today()
    if not entries:
        return []
    out = []

    # entries from b days ago up to a days ago, both ends included
    def wk(a, b):
        return [
            e
            for e in entries
            if (today - timedelta(days=b)).isoformat() <= e["date"] <= (today - timedelta(days=a)).isoformat()
        ]

    this_wk, last_wk = wk(0, 6), wk(7, 13)

    # toilet visits: this week vs last week, and the busiest day
    a, b = _avg([e["stool_count"] for e in last_wk]), _avg([e["stool_count"] for e in this_wk])
    if a is not None and b is not None:
        if b - a >= 1:
            out.append(("warn", "n_stool_up", {"a": a, "b": b}))
        elif a - b >= 1:
            out.append(("good", "n_stool_down", {"a": a, "b": b}))
        else:
            out.append(("info", "n_stool_same", {"b": b}))
    top = max(entries, key=lambda e: e["stool_count"] or 0)
    if (top["stool_count"] or 0) >= 4:
        out.append(("info", "n_stool_max", {"n": top["stool_count"], "date": _fmt(top["date"])}))

    # pain
    a, b = _avg([e["pain"] for e in last_wk]), _avg([e["pain"] for e in this_wk])
    if a is not None and b is not None and abs(b - a) >= 1.5:
        out.append(("warn" if b > a else "good", "n_pain_up" if b > a else "n_pain_down", {"a": a, "b": b}))
    worst = max(entries, key=lambda e: e["pain"] or 0)
    if (worst["pain"] or 0) >= 5:
        out.append(
            ("warn" if worst["pain"] >= 7 else "info", "n_pain_max", {"n": worst["pain"], "date": _fmt(worst["date"])})
        )

    # blood, fever, urgency
    blood = sum(e["blood"] == 1 for e in entries)
    recent_blood = sum(e["blood"] == 1 for e in this_wk)
    if recent_blood >= 2:
        out.append(("warn", "n_blood_recent", {"n": recent_blood}))
    elif blood:
        out.append(("warn", "n_blood", {"n": blood, "of": len(entries)}))
    else:
        out.append(("good", "n_no_blood", {}))
    fever = sum(e["fever"] == 1 for e in entries)
    if fever:
        out.append(("warn", "n_fever", {"n": fever}))
    urgency = sum(e["urgency"] == 1 for e in entries)
    if urgency:
        out.append(("info", "n_urgency", {"n": urgency}))

    # this week's sleep, or all entries if nothing was logged this week
    sleep = _avg([e["sleep_quality"] for e in this_wk or entries])
    if sleep is not None and sleep < 5:
        out.append(("info", "n_sleep_low", {"a": sleep}))

    # nudge if they logged less than ~70% of the days
    if len(entries) < period_days * 0.7:
        out.append(("info", "n_logged", {"n": len(entries), "of": period_days}))
    return out


def lab_notes(values: list[dict], tests: dict) -> list[tuple]:
    """one note per test: latest value vs the usual range, plus the change since the previous value"""
    out = []
    for key, meta in tests.items():
        # id breaks the tie when two results have the same date
        vs = sorted((v for v in values if v["test"] == key), key=lambda v: (v["date"], v["id"]))
        if not vs:
            continue
        last = vs[-1]
        base = {
            "test_key": key,
            "v": _num(last["value"]),
            "unit": meta["unit"],
            "date": _fmt(last["date"]),
            "low": _num(meta["low"]),
            "high": _num(meta["high"]),
        }
        if last["value"] > meta["high"]:
            level, k = "warn", "l_high"
        elif last["value"] < meta["low"]:
            level, k = "warn", "l_low"
        else:
            level, k = "good", "l_ok"
        # only mention a change if the value actually moved
        change = None
        if len(vs) > 1 and vs[-2]["value"] != last["value"]:
            prev = vs[-2]
            change = (
                "l_up" if last["value"] > prev["value"] else "l_down",
                {"p": _num(prev["value"]), "pdate": _fmt(prev["date"])},
            )
        out.append((level, k, base, change))
    return out


# 5.0 -> 5 so the text doesn't say "5.0 mg/L"
def _num(x: float):
    return int(x) if float(x).is_integer() else round(x, 1)
