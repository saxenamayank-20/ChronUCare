# simple if/else safety rules. never names a disease, only says when to contact a doctor
from typing import Any

# the two messages the patient sees, depending on how bad it is
URGENT_MSG = "Please contact your doctor today. If it feels severe, go to the nearest hospital."
SOON_MSG = "Please contact your doctor soon and mention this."


def check(today: dict, recent: list[dict] | None = None) -> dict:
    """today = fields of the entry being saved, recent = earlier entries (oldest first)"""
    recent = recent or []
    urgent, soon = [], []
    codes: list[dict[str, Any]] = []  # same reasons as {code, n} so the patient app can show them in any language

    # blank fields count as no / 0 here
    blood = today.get("blood") == 1
    fever = today.get("fever") == 1
    pain = today.get("pain") or 0
    stool = today.get("stool_count") or 0

    # urgent ones first
    if blood and fever:
        urgent.append("Blood in stool together with fever")
        codes.append({"code": "blood_fever"})
    if pain >= 8:
        urgent.append(f"Severe pain ({pain}/10)")
        codes.append({"code": "severe_pain", "n": pain})
    if stool >= 8:
        urgent.append(f"Very frequent toilet visits ({stool} today)")
        codes.append({"code": "very_frequent", "n": stool})

    # contact soon
    if blood and not fever:
        soon.append("Blood in stool reported")
        codes.append({"code": "blood"})
    if fever and not blood:
        soon.append("Fever reported")
        codes.append({"code": "fever"})
    if 6 <= stool < 8:
        soon.append(f"More frequent toilet visits than usual ({stool} today)")
        codes.append({"code": "frequent", "n": stool})

    # blood on 3 or more of the last 7 logged entries (today included)
    last7 = (recent + [today])[-7:]
    blood_days = sum(1 for e in last7 if e.get("blood") == 1)
    if blood_days >= 3:
        soon.append(f"Blood reported on {blood_days} of the last {len(last7)} days")
        codes.append({"code": "blood_days", "n": blood_days, "of": len(last7)})

    # getting worse 3 days in a row
    last3 = (recent + [today])[-3:]
    if len(last3) == 3:
        s = [e.get("stool_count") or 0 for e in last3]
        p = [e.get("pain") or 0 for e in last3]
        # has to go up every day, flat days break the streak
        if s[0] < s[1] < s[2] or p[0] < p[1] < p[2]:
            soon.append("Symptoms getting worse 3 days in a row")
            codes.append({"code": "worse_3"})

    # worst level wins
    if urgent:
        level, msg = "urgent", URGENT_MSG
    elif soon:
        level, msg = "soon", SOON_MSG
    else:
        level, msg = "ok", "Logged. Nothing worrying in today's entry."

    return {"level": level, "message": msg, "reasons": urgent + soon, "codes": codes}
