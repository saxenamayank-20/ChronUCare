# run: python -m pytest -q
from datetime import date, timedelta

import pytest

from backend.services import booking, labs
from frontend import i18n, notes
from frontend.components import helpbot

TODAY = date(2026, 11, 22)


def test_lab_values_from_report_text():
    text = (
        "Haemoglobin (Hb)      10.2   g/dL     13.0 - 17.0\nTotal Leucocyte Count  11500  /cumm\n"
        "Platelet Count        2.8 lakhs/cumm\nESR\n42 mm/hr\nC-Reactive Protein (CRP)  24.6 mg/L   < 5\n"
        "25-OH Vitamin D       14.2 ng/mL\nSerum Ferritin\n18 ng/mL\nFaecal Calprotectin : 640 ug/g\n"
        "Serum Albumin 3.1 g/dL\nVitamin B12 245 pg/mL"
    )
    assert labs.extract(text) == {
        "hb": 10.2,
        "wbc": 11.5,
        "platelets": 280.0,
        "esr": 42.0,
        "crp": 24.6,
        "vitd": 14.2,
        "ferritin": 18.0,
        "calprotectin": 640.0,
        "albumin": 3.1,
        "b12": 245.0,
    }


def test_lab_garbage_is_ignored():
    assert labs.extract("Patient: Aarav\nAge\n34 Yrs\nHb\nnot done\nCRP 9999") == {}


def _e(days_ago, stool=2, pain=1, blood=0, fever=0, urgency=0, sleep=7):
    return {
        "date": (TODAY - timedelta(days=days_ago)).isoformat(),
        "stool_count": stool,
        "pain": pain,
        "blood": blood,
        "fever": fever,
        "urgency": urgency,
        "sleep_quality": sleep,
    }


def test_symptom_notes_flag_rising_symptoms():
    es = [_e(d) for d in range(13, 6, -1)] + [_e(d, stool=6, pain=7, blood=1) for d in range(6, -1, -1)]
    keys = [k for _, k, _ in notes.symptom_notes(es, 14, TODAY)]
    assert "n_stool_up" in keys and "n_pain_up" in keys and "n_blood_recent" in keys and "n_pain_max" in keys


def test_symptom_notes_calm():
    es = [_e(d) for d in range(13, -1, -1)]
    keys = [k for _, k, _ in notes.symptom_notes(es, 14, TODAY)]
    assert "n_no_blood" in keys and "n_stool_same" in keys and not any(k.endswith("_up") for k in keys)


def test_lab_notes_high_low_and_change():
    tests = labs.meta()
    vals = [
        {"id": 1, "test": "crp", "value": 8, "date": "2026-09-01"},
        {"id": 2, "test": "crp", "value": 24.6, "date": "2026-11-10"},
        {"id": 3, "test": "hb", "value": 10.2, "date": "2026-11-10"},
        {"id": 4, "test": "esr", "value": 12, "date": "2026-11-10"},
    ]
    got = {base["test_key"]: (k, change[0] if change else None) for _, k, base, change in notes.lab_notes(vals, tests)}
    assert got == {"crp": ("l_high", "l_up"), "hb": ("l_low", None), "esr": ("l_ok", None)}


def test_every_note_key_is_translated():
    for k in [
        "n_stool_up",
        "n_stool_down",
        "n_stool_same",
        "n_stool_max",
        "n_pain_up",
        "n_pain_down",
        "n_pain_max",
        "n_blood",
        "n_blood_recent",
        "n_no_blood",
        "n_fever",
        "n_urgency",
        "n_sleep_low",
        "n_logged",
        "l_high",
        "l_low",
        "l_ok",
        "l_up",
        "l_down",
    ] + [f"lab_{t}" for t in labs.TESTS]:
        assert k in i18n.S, k


def test_sharing_windows_have_labels():
    for d in set(booking.SYMPTOM_WINDOWS) | set(booking.DOC_WINDOWS) | {7}:
        assert f"w_{d}" in i18n.S


@pytest.mark.parametrize(
    "q,page",
    [
        ("रिपोर्ट कहाँ अपलोड करूँ", "reports"),
        ("व्यायाम", "fitness"),
        ("मेरे लक्षणों का इतिहास", "diary"),
        ("डॉक्टर बुक करना है", "find_doctor"),
        ("मेरी प्रगति का ग्राफ", "trends"),
    ],
)
def test_helpbot_hindi(q, page):
    assert helpbot.answer(q, "patient").get("page") == page


def test_helpbot_upload_question_is_not_medical():
    assert helpbot.answer("can i upload my report?", "patient")["page"] == "reports"
