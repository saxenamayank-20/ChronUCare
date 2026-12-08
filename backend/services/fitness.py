# gentle, everyday exercise ideas - not physiotherapy. the plan adapts to how the last few diary days went:
# a bad patch -> rest and gentle movement, calm days -> regular moderate activity.
from datetime import date, timedelta
from typing import Any

from backend.db import get_conn, rows

WEEK_GOAL = {"flare": 30, "mild": 75, "calm": 150}  # minutes per week (150 = WHO general adult guidance)

# the heading and blurb shown on top of the plan for each level
LEVELS = {
    "flare": {
        "title": "Take it easy this week",
        "text": "Your recent diary shows a rough patch. Rest comes first. Gentle movement like breathing, "
        "stretching or a short slow walk is fine only if you feel up to it.",
    },
    "mild": {
        "title": "Light activity",
        "text": "You've had some symptoms lately. Keep moving gently: short walks, easy yoga and stretching. "
        "Skip anything that strains your tummy.",
    },
    "calm": {
        "title": "Keep active",
        "text": "Your recent days look calm. Regular moderate activity is a good habit. Aim for about "
        "30 minutes on most days.",
    },
    "unknown": {
        "title": "Start gently",
        "text": "Add a few diary entries and the plan will adjust to how you're feeling. Until then, "
        "start with gentle activities.",
    },
}

# "levels" says which plans an exercise shows up in - nothing hard during a flare
EXERCISES: list[dict[str, Any]] = [
    {
        "key": "breathing",
        "name": "Belly breathing",
        "icon": "🌬️",
        "minutes": 5,
        "levels": ["flare", "mild", "calm"],
        "why": "Calms the body and can ease stress and cramping.",
        "steps": [
            "Sit or lie down comfortably, one hand on your belly.",
            "Breathe in slowly through your nose for 4 counts and feel the belly rise.",
            "Breathe out through your mouth for 6 counts. Repeat for 5 minutes.",
        ],
    },
    {
        "key": "stretch",
        "name": "Gentle stretching",
        "icon": "🙆",
        "minutes": 10,
        "levels": ["flare", "mild", "calm"],
        "why": "Loosens stiff joints and back without strain.",
        "steps": [
            "Neck rolls and shoulder circles, 5 each way.",
            "Seated forward bend: reach toward your toes, hold 20 seconds, 3 times.",
            "Gentle side stretch with arms overhead, 3 times each side.",
        ],
    },
    {
        "key": "slow_walk",
        "name": "Short slow walk",
        "icon": "🚶",
        "minutes": 10,
        "levels": ["flare", "mild"],
        "why": "Keeps you moving without tiring you out.",
        "steps": [
            "Walk at an easy, talking pace, at home or close by.",
            "Stay near a toilet if you need to.",
            "Stop and rest whenever you want.",
        ],
    },
    {
        "key": "walk",
        "name": "Brisk walk",
        "icon": "🚶‍♀️",
        "minutes": 30,
        "levels": ["mild", "calm"],
        "why": "Easy, free and good for mood, energy and bones.",
        "steps": [
            "Start with 5 minutes at an easy pace.",
            "Walk briskly for 20 minutes. You can talk but not sing.",
            "Slow down for the last 5 minutes.",
        ],
    },
    {
        "key": "yoga",
        "name": "Easy yoga",
        "icon": "🧘",
        "minutes": 20,
        "levels": ["mild", "calm"],
        "why": "Helps flexibility, relaxation and sleep.",
        "steps": [
            "Try cat-cow, child's pose and seated twists. Move slowly.",
            "Avoid poses that press hard on your tummy.",
            "Finish with 5 minutes lying down and breathing slowly.",
        ],
    },
    {
        "key": "strength",
        "name": "Light strength",
        "icon": "💪",
        "minutes": 20,
        "levels": ["calm"],
        "why": "Keeps muscles and bones strong. Steroids and low vitamin D can weaken them.",
        "steps": [
            "Wall push-ups, sit-to-stand from a chair, and calf raises.",
            "2 rounds of 10 each, resting in between.",
            "Do this 2 times a week, not on back-to-back days.",
        ],
    },
    {
        "key": "cycle_swim",
        "name": "Cycling or swimming",
        "icon": "🚴",
        "minutes": 30,
        "levels": ["calm"],
        "why": "Gentle on the joints and good for stamina.",
        "steps": [
            "Keep a steady, comfortable pace.",
            "Build up slowly, starting with 15 minutes.",
            "Drink water before and after.",
        ],
    },
]

# shown under every plan, whatever the level
SAFETY = [
    "Stop and rest if you get tummy pain, dizziness or feel very tired.",
    "Drink water before and after exercise, especially if you've had loose motions.",
    "If you see blood, have fever, or feel very unwell, rest and contact your doctor.",
    "Had surgery, a stoma, a fistula, or are on high-dose steroids? Ask your doctor before heavy lifting or "
    "tummy exercises.",
]

# copied word for word from the research papers in the knowledge base
RESEARCH = [
    {
        "text": "In a prospective cohort study of 1857 patients with IBD, Jones and colleagues observed that higher "
        "level of exercise was independently associated with 24–32% lower risk of symptomatic relapse over "
        "6 months among patients in remission.",
        "source": "Effect of Lifestyle on IBD.pdf",
        "page": 2,
    },
    {
        "text": "Physical activity and exercise may be associated with decreased risk of developing IBD, particularly "
        "Crohn’s disease (CD).",
        "source": "Effect of Lifestyle on IBD.pdf",
        "page": 2,
    },
    {
        "text": "However, the development of IBD, particularly presence of active symptoms, impairs patients’ ability "
        "to exercise and participation in sports activities.",
        "source": "Effect of Lifestyle on IBD.pdf",
        "page": 2,
    },
]


# how the last few days went, from the diary. worst day wins: one bad day is enough to call it a flare
def level(patient_id: int, today: date | None = None) -> str:
    today = today or date.today()
    since = (today - timedelta(days=3)).isoformat()
    es = rows("SELECT * FROM entries WHERE patient_id = ? AND date >= ? ORDER BY date", (patient_id, since))
    if not es:  # no recent entries, so no idea
        return "unknown"
    # `or 0` because a field left blank in the diary comes back as None
    if any(e["blood"] or e["fever"] or (e["stool_count"] or 0) >= 6 or (e["pain"] or 0) >= 7 for e in es):
        return "flare"
    if any((e["stool_count"] or 0) >= 4 or (e["pain"] or 0) >= 4 for e in es):
        return "mild"
    return "calm"


def week_start(today: date) -> date:
    return today - timedelta(days=today.weekday())  # Monday


def plan(patient_id: int, today: date | None = None) -> dict:
    today = today or date.today()
    lv = level(patient_id, today)
    goal_key = "mild" if lv == "unknown" else lv  # no diary yet -> show the light plan
    # this week's log only, so the minutes start from 0 every monday
    start = week_start(today).isoformat()
    log = rows(
        "SELECT id, date, activity, minutes FROM activities WHERE patient_id = ? AND date >= ? "
        "ORDER BY date DESC, id DESC",
        (patient_id, start),
    )
    return {
        "level": lv,
        **LEVELS[lv],
        "exercises": [e for e in EXERCISES if goal_key in e["levels"]],
        "week_goal": WEEK_GOAL[goal_key],
        "week_minutes": sum(a["minutes"] for a in log),
        "log": log,
        # every exercise, not just this level's: the log can hold ones from when the level was different
        "exercise_keys": {e["name"]: e["key"] for e in EXERCISES},
        "safety": SAFETY,
        "research": RESEARCH,
    }


def log_activity(patient_id: int, activity: str, minutes: int, day: str) -> dict:
    names = {e["key"]: e["name"] for e in EXERCISES}
    # one of ours -> its proper name, otherwise whatever the patient typed
    name = names.get(activity, activity.strip()[:60] or "Activity")
    minutes = max(1, min(int(minutes), 300))  # keep it between 1 minute and 5 hours
    conn = get_conn()
    conn.execute(
        "INSERT INTO activities (patient_id, date, activity, minutes) VALUES (?, ?, ?, ?)",
        (patient_id, day, name, minutes),
    )
    conn.commit()
    conn.close()
    return {"ok": True}


def delete_activity(patient_id: int, activity_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM activities WHERE id = ? AND patient_id = ?", (activity_id, patient_id))
    conn.commit()
    conn.close()
