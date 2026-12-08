# the free text diary parser (english + hinglish) and the red flag levels
# run: pytest -q
from datetime import date

from backend.services.extractor import extract
from backend.services.red_flags import check

# fixed date so "kal" / yesterday always gives the same answer
TODAY = date(2026, 11, 22)


# just the parsed fields, skipping the rest of what extract returns
def f(text):
    return extract(text, TODAY)["fields"]


# a typical hinglish message with everything in it
def test_hinglish_full():
    r = f("aaj 5 baar gaya, thoda khoon tha, pet dard 6/10, neend kharab")
    assert r["stool_count"] == 5 and r["blood"] == 1 and r["pain"] == 6 and r["sleep_quality"] == 3


# mild pain and slept well become fixed numbers (3 and 8)
def test_english_no_blood():
    r = f("3 times toilet, no blood, mild pain, slept well")
    assert r["stool_count"] == 3 and r["blood"] == 0 and r["pain"] == 3 and r["sleep_quality"] == 8


# "kal" means yesterday, so the date should move back a day
def test_yesterday_and_fever():
    r = f("kal raat bukhar tha, 7 baar loose motion, blood aaya, bahut dard")
    assert r["date"] == "2026-11-21" and r["fever"] == 1 and r["stool_count"] == 7
    assert r["blood"] == 1 and r["pain"] == 8


# numbers written as words, english and hindi
def test_word_numbers():
    assert f("went to the washroom four times")["stool_count"] == 4
    assert f("paanch baar potty gaya")["stool_count"] == 5


def test_motions():
    assert f("6 loose motions today")["stool_count"] == 6


# "nahi" after khoon has to flip it to no blood, not yes
def test_khoon_nahi():
    assert f("4 baar gaya, khoon nahi tha")["blood"] == 0


def test_no_fever():
    assert f("no fever, 2 times toilet")["fever"] == 0


def test_pain_number_without_slash():
    assert f("dard 7 tha")["pain"] == 7


# pet dard nahi means zero pain
def test_no_pain():
    assert f("aaj pet dard nahi")["pain"] == 0


def test_urgency():
    assert f("urgency thi, rok nahi paaya")["urgency"] == 1


def test_mood():
    assert f("feeling low today")["mood"] == 3
    assert f("mood accha hai")["mood"] == 8


# pain is mentioned but with no number or strength, so we ask instead of guessing
def test_unclear_pain():
    r = extract("pet mein dard", TODAY)
    assert r["fields"]["pain"] is None and r["unclear"]


# nothing diary-like at all should come back as unclear
def test_nothing_found():
    assert extract("hello there", TODAY)["unclear"]


# blood + fever together is urgent
def test_flag_urgent():
    assert check({"blood": 1, "fever": 1, "pain": 3, "stool_count": 4})["level"] == "urgent"


# blood alone is "see a doctor soon", nothing bad is ok
def test_flag_soon_and_ok():
    assert check({"blood": 1, "pain": 2, "stool_count": 3})["level"] == "soon"
    assert check({"blood": 0, "pain": 1, "stool_count": 2})["level"] == "ok"
