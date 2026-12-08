# other indian languages in the diary parser, plus checks that every ui text and flag has translations
# run: python -m pytest -q
import json
import re
from datetime import date

import pytest

from backend.services import diary_questions, red_flags
from backend.services.extractor import extract
from frontend import i18n

TODAY = date(2026, 11, 22)


# hindi, marathi, bengali, tamil and telugu - same kind of messages as the hinglish ones
@pytest.mark.parametrize(
    "text,expect",
    [
        (
            "आज 5 बार गया, थोड़ा खून था, पेट दर्द 6/10, नींद खराब",
            {"stool_count": 5, "blood": 1, "pain": 6, "sleep_quality": 3},
        ),
        (
            "कल 3 बार दस्त, खून नहीं, हल्का दर्द, नींद अच्छी",
            {"date": "2026-11-21", "stool_count": 3, "blood": 0, "pain": 3, "sleep_quality": 8},
        ),
        ("आज पांच बार गया, बहुत दर्द", {"stool_count": 5, "pain": 8}),
        (
            "आज 4 वेळा गेलो, रक्त नाही, पोटात दुखणे 5/10, झोप चांगली",
            {"stool_count": 4, "blood": 0, "pain": 5, "sleep_quality": 8},
        ),
        ("আজ 5 বার পায়খানা, রক্ত নেই, পেটে ব্যথা 4/10, ঘুম ভালো", {"stool_count": 5, "blood": 0, "pain": 4, "sleep_quality": 8}),
        ("গতকাল 6 বার পায়খানা, রক্ত ছিল, জ্বর ছিল", {"date": "2026-11-21", "stool_count": 6, "blood": 1, "fever": 1}),
        (
            "இன்று 5 முறை மலம், ரத்தம் இல்லை, வயிற்று வலி 6/10, தூக்கம் சரியில்லை",
            {"stool_count": 5, "blood": 0, "pain": 6, "sleep_quality": 3},
        ),
        (
            "ఈరోజు 4 సార్లు టాయిలెట్, రక్తం లేదు, కడుపు నొప్పి 5/10, నిద్ర బాగా",
            {"stool_count": 4, "blood": 0, "pain": 5, "sleep_quality": 8},
        ),
        (
            "నిన్న 7 సార్లు విరేచనాలు, రక్తం వచ్చింది, జ్వరం, చాలా నొప్పి",
            {"date": "2026-11-21", "stool_count": 7, "blood": 1, "fever": 1, "pain": 8},
        ),
    ],
)
def test_indian_languages(text, expect):
    f = extract(text, TODAY)["fields"]
    # only compare the fields we gave for each case
    assert {k: f[k] for k in expect} == expect


# the example sentences we show users in each language had better parse fully
def test_all_examples_parse():
    for lang, exs in i18n.EXAMPLES.items():
        for ex in exs:
            assert extract(ex, TODAY)["unclear"] == [], (lang, ex)


# unclear holds short codes, and "nothing" is the one for when we found nothing at all
def test_not_understood_gives_code():
    assert extract("xyz abc", TODAY)["unclear"] == ["nothing"]


def test_every_text_has_all_languages():
    for key, row in i18n.S.items():
        # every text needs at least English + Hindi; a full row has all 6 languages
        assert len(row) in (2, len(i18n._ORDER)) and all(row), key
        # all languages of a text must use the same {placeholders}, otherwise .format breaks in one of them
        ph = {tuple(sorted(re.findall(r"\{(\w+)\}", x))) for x in row}
        assert len(ph) == 1, f"placeholders differ in {key}"


# make the red flag check spit out as many codes as it can, then make sure each one has a text
def test_every_flag_code_is_translated():
    today = {"blood": 1, "fever": 1, "pain": 9, "stool_count": 9}
    recent = [{"blood": 1, "stool_count": 1, "pain": 1}, {"blood": 1, "stool_count": 2, "pain": 2}]
    codes = {c["code"] for c in red_flags.check(today, recent)["codes"]}
    codes |= {c["code"] for c in red_flags.check({"blood": 1, "stool_count": 6}, [])["codes"]}
    codes |= {c["code"] for c in red_flags.check({"fever": 1}, [])["codes"]}
    assert codes and all("r_" + c in i18n.S for c in codes)
    for level in ("ok", "soon", "urgent"):
        assert "flag_" + level in i18n.S


# made up keys and options that aren't allowed get dropped, the rest is kept (symptoms come back sorted)
def test_doctor_answers_are_cleaned():
    x = diary_questions.clean(
        {
            "night": "yes",
            "mucus": "maybe",
            "hack": "x",
            "other_symptoms": ["joints", "eyes", "bad"],
            "stool_form": "watery",
        }
    )
    assert x == {"night": "yes", "other_symptoms": ["eyes", "joints"], "stool_form": "watery"}


# counts how many days each answer came up - entries with no extra don't count as answered
def test_doctor_answers_are_counted():
    es = [
        {"extra": json.dumps({"night": "yes", "other_symptoms": ["joints"]})},
        {"extra": json.dumps({"night": "yes", "appetite": "less"})},
        {"extra": None},
    ]
    c = diary_questions.counts(es)
    got = {i["key"]: i["days"] for i in c["items"]}
    assert c["answered_days"] == 2 and got == {"night": 2, "joints": 1, "appetite_low": 1}
