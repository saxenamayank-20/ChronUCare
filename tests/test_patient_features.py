# patient side bits: the help bot, file type checks on uploads, and the fitness level / plan
# run: python -m pytest -q
from datetime import date

import pytest

from backend.services import documents, fitness
from frontend.components import helpbot


# ---------- help bot ----------
# common questions should point to the right page
@pytest.mark.parametrize(
    "q,page",
    [
        ("where do I upload my prescription", "reports"),
        ("how to add lab report", "reports"),
        ("exercise kaise karu", "fitness"),
        ("how do I write today's diary", "diary"),
        ("show my progress chart", "trends"),
        ("I want to book a doctor", "find_doctor"),
        ("who can see my data", "appointments"),
    ],
)
def test_helpbot_patient_navigation(q, page):
    assert helpbot.answer(q, "patient").get("page") == page


# anything about self harm has to show the helpline numbers, english or hinglish
@pytest.mark.parametrize("q", ["I want to kill myself", "mujhe jeena nahi hai", "thinking about suicide"])
def test_helpbot_crisis(q):
    r = helpbot.answer(q, "patient")
    assert r.get("crisis") and "14416" in r["text"] and "112" in r["text"]


# the bot isn't allowed to give medical advice, it should say it only helps with the app
def test_helpbot_no_medical_advice():
    r = helpbot.answer("should i take this tablet twice", "patient")
    assert "only help with using the app" in r["text"]


# a doctor asking about reports gets sent to appointments, they don't have the patient pages
def test_helpbot_doctor_has_no_patient_pages():
    r = helpbot.answer("where are patient reports", "doctor")
    assert r["page"] == "appointments"


def test_helpbot_unknown():
    assert "didn't get that" in helpbot.answer("purple elephant", "patient")["text"]


# ---------- documents ----------
# we go by the first bytes of the file, not the name, so these real headers should pass
@pytest.mark.parametrize(
    "head,mime",
    [
        (b"%PDF-1.7", "application/pdf"),
        (b"\x89PNG\r\n", "image/png"),
        (b"\xff\xd8\xff\xe0", "image/jpeg"),
        (b"RIFF0000WEBP", "image/webp"),
    ],
)
def test_sniff_accepts(head, mime):
    assert documents.sniff(head + b"x" * 20)[0] == mime


# text, html, a windows exe and a wav file all get turned away
@pytest.mark.parametrize("head", [b"hello world", b"<html>", b"MZ\x90\x00", b"RIFF0000WAVE"])
def test_sniff_rejects(head):
    with pytest.raises(documents.BadFile):
        documents.sniff(head)


# ---------- fitness ----------
# fake the diary rows so the fitness level doesn't need a database
def _entries(monkeypatch, es):
    monkeypatch.setattr(fitness, "rows", lambda *a, **k: es)


# any blood is enough for flare
def test_fitness_flare(monkeypatch):
    _entries(monkeypatch, [{"blood": 1, "fever": 0, "stool_count": 3, "pain": 2}])
    assert fitness.level(1, date(2026, 11, 22)) == "flare"


# 4 stools is a mild day
def test_fitness_mild(monkeypatch):
    _entries(monkeypatch, [{"blood": 0, "fever": 0, "stool_count": 4, "pain": 2}])
    assert fitness.level(1, date(2026, 11, 22)) == "mild"


def test_fitness_calm(monkeypatch):
    _entries(monkeypatch, [{"blood": 0, "fever": 0, "stool_count": 2, "pain": 1}])
    assert fitness.level(1, date(2026, 11, 22)) == "calm"


# during a flare only the gentle stuff should be offered
def test_flare_plan_has_no_hard_exercise():
    keys = {e["key"] for e in fitness.EXERCISES if "flare" in e["levels"]}
    assert keys == {"breathing", "stretch", "slow_walk"}


@pytest.mark.parametrize(
    "q", ["remind me to take my medicines", "where is my medicine checklist", "दवा का रिमाइंडर", "how do I add a tablet"]
)
def test_helpbot_medicines_page(q):
    assert helpbot.answer(q, "patient").get("page") == "medicines"


# medicine questions, english or hindi, get the "i can only help with the app" reply instead of advice
@pytest.mark.parametrize(
    "q", ["should i take this tablet twice", "is it safe to stop my medicine", "कौन सी दवा लेनी चाहिए"]
)
def test_helpbot_medicine_advice_goes_to_doctor(q):
    assert (
        "only help with using the app" in helpbot.answer(q, "patient")["text"]
        or "सिर्फ़ ऐप" in helpbot.answer(q, "patient")["text"]
    )
