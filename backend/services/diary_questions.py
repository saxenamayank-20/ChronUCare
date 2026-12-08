# extra questions doctors often ask at an IBD visit. all optional; answers are stored with the diary entry
# (entries.extra, json) and counted in the 30-day summary the doctor sees.
# the patient-facing wording (in 6 languages) lives in frontend/i18n.py - here are just keys and allowed answers.
import json

# question key -> the answers we accept for it
QUESTIONS = {
    "night": ["yes", "no"],  # woke up at night to pass stool
    "mucus": ["yes", "no"],  # mucus / slimy discharge in stool
    "stool_form": ["hard", "normal", "soft", "watery"],
    "appetite": ["normal", "less", "very_poor"],
    "nausea": ["yes", "no"],  # vomiting or feeling like vomiting
    "tired": ["yes", "no"],  # very tired / weak
    "missed_dose": ["yes", "no", "no_medicine"],
    "painkiller": ["yes", "no"],  # NSAIDs like ibuprofen / diclofenac
    "outside_food": ["yes", "no"],  # outside or new food
    "other_symptoms": ["joints", "mouth_ulcers", "eyes", "skin"],  # multi-select; empty = none
}

# what the doctor reads (english), "<n> days" is added in the summary
DOCTOR_LABELS = {
    "night": "Woke at night to pass stool",
    "mucus": "Mucus in stool",
    "watery": "Mostly watery stool",
    "appetite_low": "Poor appetite",
    "nausea": "Nausea / vomiting",
    "tired": "Very tired / weak",
    "missed_dose": "Missed an IBD medicine dose",
    "painkiller": "Took painkillers (NSAIDs)",
    "outside_food": "Ate outside / new food",
    "joints": "Joint pain",
    "mouth_ulcers": "Mouth ulcers",
    "eyes": "Red or painful eyes",
    "skin": "Skin rash / painful bumps",
}


def clean(extra: dict | None) -> dict:
    """keep only known questions with allowed answers"""
    out = {}
    for k, v in (extra or {}).items():
        allowed = QUESTIONS.get(k)
        if not allowed:
            continue
        # other_symptoms is a tick-several list, the rest are single answers
        if k == "other_symptoms":
            vals = [x for x in (v or []) if x in allowed]
            out[k] = sorted(set(vals))  # no duplicates, same order every time
        elif v in allowed:
            out[k] = v
    return out


# extra is saved as a json string - empty or broken json just means no answers
def load(raw) -> dict:
    try:
        return json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        return {}


def counts(entries: list[dict]) -> dict:
    """how many days each answer of note came up, plus how many days had any answers"""
    c = {k: 0 for k in DOCTOR_LABELS}
    answered = 0
    for e in entries:
        x = load(e.get("extra"))
        if not x:
            continue
        answered += 1
        for k in ("night", "mucus", "nausea", "tired", "missed_dose", "painkiller", "outside_food"):
            c[k] += x.get(k) == "yes"  # True adds as 1
        # these two aren't yes/no so they get their own check
        c["watery"] += x.get("stool_form") == "watery"
        c["appetite_low"] += x.get("appetite") in ("less", "very_poor")
        for s in x.get("other_symptoms", []):
            if s in c:  # skip anything that isn't a known option (e.g. from an older version)
                c[s] += 1
    return {
        "answered_days": answered,
        # only things that actually came up go to the doctor
        "items": [{"key": k, "label": DOCTOR_LABELS[k], "days": n} for k, n in c.items() if n],
    }
