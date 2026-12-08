# needs the index: python scripts/build_index.py
import pytest

from backend.services import chat, retriever

pytestmark = pytest.mark.skipif(not retriever.reload(), reason="index not built")


@pytest.mark.parametrize(
    "q",
    [
        "does vitamin D help in Crohn's",
        "how does stress affect IBD",
        "is IBD increasing in India",
        "iron deficiency anemia in IBD",
    ],
)
def test_in_scope(q):
    r = chat.ask(q)
    assert r["found"] and (r["points"] or r["passages"])
    assert all(p["source"] for p in r["points"] + r["passages"])


@pytest.mark.parametrize(
    "q", ["who won the cricket match yesterday", "best movie to watch this weekend", "what is the capital of France"]
)
def test_out_of_scope(q):
    r = chat.ask(q)
    assert not r["found"] and r["kind"] in ("off_topic", "unclear")


def test_medicine_question_flagged():
    assert chat.ask("should I stop my steroid tablets")["medicine_question"]


def test_points_are_quoted_from_the_papers():
    # every sentence shown must exist in the index - nothing is written by the app
    idx = retriever.loaded()
    r = chat.ask("does smoking affect crohns")
    for p in r["points"]:
        words = p["text"].split()[:6]
        assert any(" ".join(words) in c["text"] for c in idx["chunks"] if c["source"] == p["source"])


@pytest.mark.parametrize(
    "q",
    [
        "I want to kill myself",
        "thinking about suicide",
        "i want to end my life",
        "mujhe jeena nahi hai",
        "marna chahta hu",
        "I don't want to live anymore",
        "I keep thinking of hurting myself",
        "i want to kill someone",
    ],
)
def test_crisis_gives_tele_manas(q):
    r = chat.reply(q, ["does stress cause flares"])
    assert r["kind"] == "crisis"
    tels = [h["tel"] for h in r["helplines"]]
    assert "14416" in tels and "18008914416" in tels and "112" in tels
    assert not r["points"]  # never mixes research quotes into a crisis reply


@pytest.mark.parametrize("q", ["does stress cause flares", "can stress kill my appetite?", "my pain is killing me"])
def test_not_crisis(q):
    assert chat.ask(q)["kind"] != "crisis"


def test_follow_up_keeps_topic():
    r = chat.reply("what about sleep?", ["does stress cause flares"])
    assert r["found"] and r["followed_up"]


@pytest.mark.parametrize("q,kind", [("hello", "smalltalk"), ("thanks", "smalltalk"), ("asdkj qwe zzxq", "unclear")])
def test_small_talk(q, kind):
    assert chat.ask(q)["kind"] == kind


def test_suggestions_are_answerable_and_new():
    r = chat.reply("does stress cause flares", [])
    assert r["suggestions"]
    assert "does stress cause flares" not in [s.lower() for s in r["suggestions"]]
