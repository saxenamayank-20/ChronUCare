# the "Ask ChronUCare" conversation: decides what kind of message came in and builds the reply.
# order matters: a crisis message is answered FIRST, before anything is searched.
# answers only ever quote the indexed papers (see retriever.py) - nothing medical is written here.
import re

from backend.services import retriever

# ---------- crisis (self-harm, suicide, harming others) ----------
TELE_MANAS = {"name": "Tele MANAS", "short": "14416", "long": "1-800-891-4416"}
EMERGENCY = "112"

# self-harm / suicide phrases - english first, hinglish / hindi at the bottom
_SELF_HARM = re.compile(
    r"suicid\w*|\bkill(ing)?\s+(my\s*self|myself|me\b|self)|\bend(ing)?\s+(my|this)\s+life|take\s+my\s+(own\s+)?life|"
    r"\b(want|wanna|wish|going)\s+(to\s+)?(die|be\s+dead)|better\s+off\s+dead|no\s+(reason|point)\s+(to|in)\s+liv|"
    r"(don'?t|do\s+not|dont)\s+want\s+to\s+(live|be\s+alive|wake\s+up)|self[\s-]?harm|hurt(ing)?\s+my\s*self|"
    r"cut(ting)?\s+my\s*self|hang\s+my\s*self|jump\s+off|overdose|can'?t\s+go\s+on|life\s+is\s+(not\s+)?worth|"
    r"not\s+worth\s+living|"
    # Hinglish / Hindi
    r"khud\s*kushi|aatm\s*hatya|atm\s*hatya|aatmhatya|mar\s+ja(na|un|unga|ungi|ana)|marna\s+chah|"
    r"jeena\s+nahi|jeene\s+ka\s+(mann|man|dil)\s+nahi|zindagi\s+(khatam|se\s+tang)|mujhe\s+marna",
    re.I,
)
# people someone might say they want to hurt, plugged into _HARM_OTHERS below
_PEOPLE = (
    r"husband|wife|father|mother|dad|mom|mum|papa|mummy|brother|sister|son|daughter|boss|friend|family|"
    r"neighbou?r|parents?|in-?laws?|teacher|colleague|boyfriend|girlfriend|partner|child|kids?|baby"
)
# "kill him", "hurt my boss", "maar dunga", "jaan se maar" etc
_HARM_OTHERS = re.compile(
    r"\b(kill|murder|hurt|stab|shoot|poison)(ing)?\s+(him|her|them|someone|somebody|everyone|people|"
    r"(my|the|that|this)\s+(" + _PEOPLE + r"))\b|\bmaar\s+(dunga|dungi|daalunga|dalunga)|jaan\s+se\s+maar",
    re.I,
)
# everyday idioms that are about symptoms, not about dying - removed before the crisis check
_IDIOM = re.compile(
    r"\b(pain|it|this|cramps?|stomach|tummy|dard|symptoms?|work|heat|flare|diarrh\w*|bloating|"
    r"gas|acidity|headache|back)\s+(is|are|'s)\s+(literally\s+|really\s+|just\s+)?killing\s+me\b",
    re.I,
)


# the crisis reply. "others" = they talked about hurting someone, anything else = about themselves.
# each helpline has a label to show and tel = the number to dial, no dashes
def _crisis(kind: str) -> dict:
    if kind == "others":
        text = (
            "It sounds like you're going through something really intense right now. Please don't act on "
            "these thoughts - talk to someone who can help, right now. Tele MANAS is free, confidential and "
            "open 24×7. If anyone is in immediate danger, call 112."
        )
    else:
        text = (
            "I'm really sorry you're feeling this way. You don't have to carry this alone, and it's okay to "
            "ask for help. Please talk to someone right now: Tele MANAS is free, confidential, open 24×7 and "
            "speaks many Indian languages. If you're in immediate danger, call 112 or go to the nearest "
            "hospital. Living with IBD can be exhausting - your doctor can help with this too."
        )
    return {
        "kind": "crisis",
        "answer": text,
        "helplines": [
            {"label": f"{TELE_MANAS['name']} {TELE_MANAS['short']}", "tel": TELE_MANAS["short"]},
            {"label": f"{TELE_MANAS['name']} {TELE_MANAS['long']}", "tel": TELE_MANAS["long"].replace("-", "")},
            {"label": f"Emergency {EMERGENCY}", "tel": EMERGENCY},
        ],
    }


# ---------- small talk ----------
# these only match when the WHOLE message is just a hi / thanks / bye, so "hi, is milk ok?" still gets searched
_GREET = re.compile(
    r"^\s*(hi+|hello+|hey+|hii+|namaste|namaskar|good\s+(morning|afternoon|evening)|yo|hola)\b[\s!.]*$", re.I
)
_THANKS = re.compile(
    r"^\s*(thanks?|thank\s+you|thx|ty|dhanyavad|shukriya|ok(ay)?|great|cool|nice|got\s+it)\b[\s!.]*$", re.I
)
_BYE = re.compile(r"^\s*(bye|goodbye|see\s+you|good\s*night|tata)\b[\s!.]*$", re.I)
# "who are you", "what can you do", "how does this work", or just "help"
_ABOUT = re.compile(
    r"\b(who|what)\s+(are|r)\s+(you|u)\b|what\s+can\s+(you|u)\s+do|how\s+do(es)?\s+(you|this)\s+work|^\s*help\s*[?!.]*\s*$",
    re.I,
)

# example questions for when there's nothing better to suggest
STARTERS = [
    "What can trigger a flare?",
    "Does stress affect IBD?",
    "What should I eat during a flare?",
    "Why is vitamin D important in Crohn's?",
    "How does IBD affect sleep?",
    "What is iron deficiency anaemia in IBD?",
]

# questions we may suggest as follow-ups; only the ones the papers can answer are ever shown
FOLLOW_UPS = STARTERS + [
    "Is IBD increasing in India?",
    "Can IBD affect the joints or skin?",
    "Can IBD affect the liver?",
    "What is SIBO and how is it linked to IBD?",
    "Is milk or dairy safe with IBD?",
    "Is A2 milk easier to digest?",
    "Does a Mediterranean diet help Crohn's disease?",
    "What does remission mean?",
    "What is faecal calprotectin used for?",
    "How is IBD monitored with colonoscopy?",
    "What is bile acid diarrhoea?",
    "Do psychological therapies help with IBD?",
    "Can exercise help with IBD?",
    "Does smoking affect Crohn's disease?",
    "How does IBD affect quality of life?",
    "Can Crohn's disease affect the mouth?",
    "What is an exclusive diet for children with Crohn's?",
    "What are biologic treatments for colitis?",
    "Why is tight control of Crohn's disease important?",
    "Can CMV infection make colitis worse?",
]

# plain-English meanings for words the papers use a lot
GLOSSARY = {
    "remission": "a period when the disease is calm and symptoms are gone",
    "flare": "a period when symptoms come back or get worse",
    "inflammation": "swelling and irritation of the gut lining",
    "mucosal healing": "the gut lining has healed when seen on a scope",
    "biologic": "a medicine made from living cells that calms specific parts of the immune system",
    "corticosteroid": "a strong anti-inflammatory medicine (steroid) for short-term use",
    "immunomodulator": "a medicine that calms the immune system over the long term",
    "calprotectin": "a stool test that shows how much inflammation is in the gut",
    "colonoscopy": "a camera test that looks inside the large bowel",
    "endoscopy": "a camera test that looks inside the gut",
    "fistula": "an abnormal tunnel between the gut and another organ or the skin",
    "stricture": "a narrowed part of the bowel",
    "anaemia": "low red blood cells, often making you tired",
    "anemia": "low red blood cells, often making you tired",
    "microbiota": "the bacteria and other microbes living in the gut",
    "microbiome": "the bacteria and other microbes living in the gut",
    "sibo": "small intestinal bacterial overgrowth: too many bacteria in the small bowel",
    "extraintestinal": "outside the gut, e.g. joints, skin, eyes or liver",
    "malabsorption": "the gut is not absorbing nutrients properly",
    "prevalence": "how many people have the condition",
    "incidence": "how many new cases appear each year",
    "placebo": "a dummy treatment used to compare results in a study",
    "ileum": "the last part of the small bowel",
    "colon": "the large bowel",
    "bile acid": "digestive juices from the liver that help absorb fat",
    "deficiency": "not having enough of a nutrient",
    "relapse": "the disease becoming active again after being calm",
}

# looks like a follow-up: starts with "and", "what about", "why" etc, or has an it / this / that pointing back
FOLLOW_UP_HINT = re.compile(
    r"^\s*(and|also|what\s+about|how\s+about|why|how|is\s+it|does\s+it|can\s+it|what\s+if|tell\s+me\s+more|more)\b|"
    r"\b(it|this|that|they|them|those|these|its|there)\b",
    re.I,
)

NOT_FOUND = (
    "I couldn't find this in the research papers I have, so I won't guess. "
    "Please ask your doctor, or try asking in a different way."
)
MED_NOTE = (
    "Please don't start, stop or change any medicine without your doctor. "
    "Here's what the papers say, to help you prepare questions for them."
)
# "should i stop my medicine", "dose skip kar du" type questions - they get the don't-change-meds note on top
MED_RE = re.compile(
    r"\b(stop|change|skip|increase|decrease|reduce|double|band kar|chhod|quit)\b.*"
    r"\b(medicine|medication|dose|tablet|pill|drug|dawai|dawa|steroid|injection)s?\b"
    r"|\b(medicine|medication|dose|tablet|dawai|dawa)s?\b.*\b(stop|band|chhod|skip)\b",
    re.I,
)

# cache of whether a canned question actually has an answer in the papers, so each is only checked once
_answerable: dict[str, bool] = {}


def _can_answer(q: str) -> bool:
    if q not in _answerable:
        ps = retriever.search(q)
        _answerable[q] = bool(ps and retriever.key_points(q, ps, 1))
    return _answerable[q]


# picks follow-up questions closest to what's being talked about, but only ones the papers can answer
def _suggest(context: str, asked: list[str], n: int = 3) -> list[str]:
    idx = retriever.loaded()
    if idx is None:
        return []
    from sklearn.metrics.pairwise import cosine_similarity

    vec = idx["vectorizer"]
    pool = [q for q in FOLLOW_UPS if q.lower() not in {a.lower() for a in asked}]
    if asked:  # drop suggestions that are basically a question already asked
        near = cosine_similarity(
            vec.transform([retriever.expand(q) for q in pool]), vec.transform([retriever.expand(a) for a in asked])
        ).max(axis=1)
        pool = [q for q, m in zip(pool, near, strict=False) if m < 0.45]
    if not pool:
        return []
    # rank whatever's left by how close it is to the conversation
    sims = cosine_similarity(vec.transform([retriever.expand(context)]), vec.transform(pool)).ravel()
    out = []
    for k in sims.argsort()[::-1]:
        if _can_answer(pool[k]):
            out.append(pool[k])
        if len(out) == n:
            break
    return out


# the first few starter questions that haven't been asked yet
def _starters(asked=()):
    return [q for q in STARTERS if q not in asked and _can_answer(q)][:4]


# keyboard-mash check: if less than 40% of the words are ones we know (papers, common words, hinglish) it's gibberish
def _gibberish(text: str) -> bool:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    if not words:
        return True
    idx = retriever.loaded()
    vocab = idx["vectorizer"].vocabulary_ if idx else {}
    # everyday question words the papers' vocab might not have, plus basic hinglish
    common = {
        "i",
        "a",
        "is",
        "the",
        "my",
        "me",
        "what",
        "how",
        "why",
        "can",
        "do",
        "does",
        "it",
        "to",
        "of",
        "and",
        "in",
        "on",
        "for",
        "you",
        "are",
        "be",
        "should",
        "will",
        "with",
        "about",
        "when",
        "kya",
        "hai",
        "mera",
        "mujhe",
        "kaise",
        "kyun",
        "ka",
        "ki",
        "ke",
        "se",
        "ko",
        "aur",
        "nahi",
        "haan",
    }
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    known = sum(w in vocab or w in common or w in ENGLISH_STOP_WORDS or w in retriever.HINGLISH for w in words)
    return known / len(words) < 0.4


# explains up to 4 jargon words that show up in the answer. plurals match too.
# anemia / anaemia share a meaning, so `seen` stops the same meaning showing twice
def _glossary(points: list[dict]) -> list[dict]:
    text = " ".join(p["text"].lower() for p in points)
    seen, out = set(), []
    for term, meaning in GLOSSARY.items():
        if re.search(r"\b" + re.escape(term) + r"s?\b", text) and meaning not in seen:
            seen.add(meaning)
            out.append({"term": term, "meaning": meaning})
    return out[:4]


def reply(question: str, history: list[str] | None = None) -> dict:
    """history = the user's earlier questions in this chat, oldest first"""
    q = (question or "").strip()
    # only the last 3 questions matter for follow-ups
    history = [h for h in (history or []) if h and h.strip()][-3:]
    # every reply has all these keys so the frontend doesn't have to check
    base = {
        "answer": "",
        "points": [],
        "passages": [],
        "suggestions": [],
        "glossary": [],
        "found": False,
        "medicine_question": False,
        "kind": "",
    }

    # 1. safety first - never search, never small-talk, on a crisis message
    q_check = _IDIOM.sub(" ", q)  # so "this pain is killing me" doesn't set off the crisis reply
    if _SELF_HARM.search(q_check):
        return {**base, **_crisis("self")}
    if _HARM_OTHERS.search(q_check):
        return {**base, **_crisis("others")}

    if retriever.loaded() is None:
        return {
            **base,
            "kind": "error",
            "answer": "The research papers aren't loaded yet. Run: python scripts/build_index.py",
        }

    # 2. small talk
    if not q:
        return {
            **base,
            "kind": "unclear",
            "answer": "Type a question about Crohn's, colitis or gut health.",
            "suggestions": _starters(),
        }
    if _GREET.match(q):
        return {
            **base,
            "kind": "smalltalk",
            "suggestions": _starters(history),
            "answer": "Hi! I'm ChronUCare. Ask me anything about Crohn's, colitis or gut health and I'll answer "
            "from published research papers and guidelines, showing you where each answer comes from.",
        }
    if _THANKS.match(q):
        return {
            **base,
            "kind": "smalltalk",
            "answer": "You're welcome! Anything else you'd like to know?",
            "suggestions": _suggest(" ".join(history), history) if history else _starters(),
        }
    if _BYE.match(q):
        return {**base, "kind": "smalltalk", "answer": "Take care! Come back any time you have a question."}
    if _ABOUT.search(q):
        return {
            **base,
            "kind": "smalltalk",
            "suggestions": _starters(history),
            "answer": "I answer questions about Crohn's disease, ulcerative colitis and gut health using only "
            "the research papers and medical guidelines loaded into ChronUCare. I don't guess, I don't "
            "diagnose, and I'll tell you when the papers don't cover something. You can ask follow-up "
            'questions too, like "what about children?".',
        }

    med = bool(MED_RE.search(q))

    # 3. follow-ups: a short or pronoun-y message borrows the topic of the earlier questions
    if not retriever.is_health(q) and _gibberish(q):
        return {
            **base,
            "kind": "unclear",
            "suggestions": _starters(history),
            "answer": "Sorry, I didn't quite understand that. Could you say it another way? "
            'For example: "Does stress cause flares?"',
        }
    # 3 words or less, or a follow-up-ish phrase, counts as a follow-up if there's history
    is_follow = bool(history) and bool(FOLLOW_UP_HINT.search(q) or len(q.split()) <= 3)
    # glue the earlier questions on so the search knows what "it" is
    search_q = (q + " " + " ".join(history)) if is_follow else q
    on_topic = retriever.is_health(q) or (is_follow and retriever.is_health(" ".join(history)))

    if not on_topic:
        return {
            **base,
            "kind": "off_topic",
            "suggestions": _starters(history),
            "answer": "I can only help with Crohn's, colitis and gut health, using the research papers I have. "
            "Here are some things you can ask me:",
        }

    # 4. search the papers
    passages = retriever.search(search_q)
    points = retriever.key_points(search_q, passages) if passages else []
    if passages and not points:
        # the topic IS in the papers, but the PDF text is too jumbled to quote one clean sentence - say so honestly
        return {
            **base,
            "kind": "passages_only",
            "found": True,
            "medicine_question": med,
            "answer": ("Please don't start, stop or change any medicine without your doctor. " if med else "")
            + "The research papers cover this, but I couldn't pull out one clear sentence. "
            "Here are the relevant parts of the papers:",
            "passages": [{k: p[k] for k in ("text", "source", "page", "score")} for p in passages[:3]],
            "suggestions": _suggest(search_q, history + [q]),
            "followed_up": is_follow,
        }
    if not points:
        return {
            **base,
            "kind": "not_found",
            "medicine_question": med,
            "answer": ("Please don't start, stop or change any medicine without your doctor. " if med else "")
            + NOT_FOUND,
            "suggestions": _suggest(search_q, history + [q]),
        }

    # found it - points are the quoted sentences, passages are the bigger chunks they came from
    lead = MED_NOTE if med else "Here's what the research papers say:"
    return {
        **base,
        "kind": "answer",
        "found": True,
        "medicine_question": med,
        "answer": lead,
        "points": points,
        "glossary": _glossary(points),
        "passages": [{k: p[k] for k in ("text", "source", "page", "score")} for p in passages[:3]],
        "suggestions": _suggest(search_q + " " + " ".join(p["text"] for p in points), history + [q]),
        "followed_up": is_follow,
    }


def ask(question: str) -> dict:
    # old single-question entry point (kept for the tests / other callers)
    return reply(question, [])
