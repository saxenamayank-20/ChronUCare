# turns a free-text diary line into fields: english, hinglish, and the core words in
# hindi / marathi (devanagari), bengali, tamil and telugu script. plain rules, no AI, works offline.
# if a line isn't understood, the patient just fills the boxes themselves (shown in their language).
import re
from datetime import date, timedelta
from typing import Any

# number words in english, hinglish and hindi -> digits
NUM_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "ek": 1,
    "teen": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "panch": 5,
    "chhe": 6,
    "chah": 6,
    "saat": 7,
    "aath": 8,
    "nau": 9,
    "das": 10,
    "एक": 1,
    "दो": 2,
    "तीन": 3,
    "चार": 4,
    "पांच": 5,
    "पाँच": 5,
    "छह": 6,
    "छः": 6,
    "सात": 7,
    "आठ": 8,
    "नौ": 9,
    "दस": 10,
}
# a 1-2 digit number or any of the words above (the \b is only at the start)
NUM = r"\b(\d{1,2}|" + "|".join(NUM_WORDS) + r")"

# english/hinglish words, then hindi, marathi, bengali, tamil, telugu
STOOL_WORDS = [
    "toilet",
    "toilets",
    "loo",
    "washroom",
    "bathroom",
    "potty",
    "motion",
    "motions",
    "stool",
    "stools",
    "loose",
    "dast",
    "latrine",
    "poop",
    "gaya",  # "3 baar gaya" = went 3 times
    "gayi",
    "gya",
    "gyi",
    "शौच",
    "दस्त",
    "टॉयलेट",
    "टोइलेट",
    "पॉटी",
    "मोशन",
    "गया",
    "गई",
    "गयी",
    "जुलाब",
    "संडास",
    "गेलो",
    "गेले",
    "गेली",
    "পায়খানা",
    "পায়খানা",
    "টয়লেট",
    "পাতলা",
    "মল",
    "மலம்",
    "கழிவறை",
    "பேதி",
    "டாய்லெட்",
    "మలం",
    "టాయిలెట్",
    "విరేచన",
    "మోషన్",
]
BLOOD_WORDS = [
    "blood",
    "bloody",
    "blod",
    "khoon",
    "khun",
    "bleeding",
    "bleed",
    "खून",
    "ब्लड",
    "रक्त",
    "রক্ত",
    "ரத்தம்",
    "இரத்தம்",
    "రక్తం",
    "రక్త",
]
# fever and pain words, common typos included
FEVER_WORDS = ["fever", "feaver", "fevar", "bukhar", "bukhaar", "temperature", "बुखार", "ताप", "জ্বর", "காய்ச்சல்", "జ్వరం"]
PAIN_WORDS = ["pain", "dard", "cramp", "cramps", "ache", "aching", "दर्द", "दुख", "वेदना", "ব্যথা", "ব্যাথা", "வலி", "నొప్పి"]
# "times" in hindi, marathi, bengali, tamil and telugu, comes after the number
TIMES_WORDS = ["बार", "वेळा", "वेळ", "বার", "முறை", "தடவை", "సార్లు", "సారి"]
YESTERDAY = ["yesterday", "kal", "कल", "काल", "গতকাল", "কাল", "நேற்று", "నిన్న"]
# couldn't hold it in / had to rush
URGENCY_WORDS = [
    "urgency",
    "urgent",
    "rok nahi",
    "couldn't hold",
    "could not hold",
    "jaldi jaana",
    "accident",
    "hold nahi",
]
SLEEP_WORDS = ["sleep", "slept", "neend", "nind", "नींद", "नीन्द", "झोप", "ঘুম", "தூக்கம்", "நித்திரை", "నిద్ర"]
# words that flip a clause to "no" ("no blood", "khoon nahi")
NEG_WORDS = [
    "no",
    "not",
    "didn't",
    "didnt",
    "don't",
    "dont",
    "wasn't",
    "nahi",
    "nahin",
    "nhi",
    "without",
    "never",
    "bina",
    "none",
    "नहीं",
    "नही",
    "नहि",
    "बिना",
    "नाही",
    "না",
    "নেই",
    "নাই",
    "இல்லை",
    "లేదు",
    "లేవు",
]
# how the sleep was, bad then good
SLEEP_BAD = [
    "bad",
    "badly",
    "kharab",
    "poor",
    "nahi",
    "nhi",
    "not",
    "disturbed",
    "broken",
    "less",
    "kam",
    "खराब",
    "कम",
    "नहीं",
    "वाईट",
    "नाही",
    "খারাপ",
    "কম",
    "சரியில்லை",
    "இல்லை",
    "బాగాలేదు",
    "లేదు",
    "తక్కువ",
]
SLEEP_GOOD = [
    "good",
    "well",
    "achhi",
    "acchi",
    "achi",
    "badhiya",
    "theek",
    "fine",
    "अच्छी",
    "अच्छा",
    "ठीक",
    "चांगली",
    "चांगला",
    "ভালো",
    "ভাল",
    "நல்ல",
    "நன்றாக",
    "బాగా",
    "బాగుంది",
]

# pain strength words for when there's no number: unbearable 10, severe 8, moderate 5, mild 3
UNBEARABLE = [
    "unbearable",
    "worst",
    "can't bear",
    "cannot bear",
    "sahan nahi",
    "bardasht nahi",
    "asahniya",
    "असहनीय",
    "सहन नहीं",
    "बर्दाश्त नहीं",
    "असह्य",
    "অসহ্য",
    "தாங்க முடியாத",
    "భరించలేని",
]
SEVERE = [
    "severe",
    "bahut",
    "bohot",
    "bohut",
    "tez",
    "very bad",
    "बहुत",
    "तेज़",
    "तेज",
    "खूप",
    "খুব",
    "অনেক",
    "ரொம்ப",
    "அதிக",
    "கடுமையான",
    "చాలా",
    "తీవ్ర",
]
MODERATE = ["moderate", "medium"]
MILD = [
    "mild",
    "thoda",
    "thodi",
    "halka",
    "little",
    "slight",
    "light",
    "थोड़ा",
    "थोड़ी",
    "थोडा",
    "हल्का",
    "थोडे",
    "একটু",
    "হালকা",
    "கொஞ்சம்",
    "லேசான",
    "కొంచెం",
    "తేలికపాటి",
]

# mood words, english / hinglish only
LOW_MOOD = ["sad", "low", "udaas", "udas", "depressed", "anxious", "stressed", "tension", "dukhi", "upset", "irritated"]
GOOD_MOOD = ["happy", "khush", "great", "positive", "relaxed"]

# words for the "questions your doctor often asks" part of the diary
NIGHT_WORDS = ["night", "raat", "rat ko", "रात", "रात्री", "রাতে", "இரவு", "రాత్రి"]
MUCUS_WORDS = [
    "mucus",
    "mucous",
    "mucas",
    "mucos",
    "slime",
    "slimy",
    "aanv",
    "aav",
    "aao",
    "chikna",
    "आँव",
    "आंव",
    "आव",
    "चिकना",
    "আম",
    "சளி",
    "జిగట",
    "బంక",
]
# watery / loose stool, lots of spellings
WATERY_WORDS = [
    "watery",
    "watry",
    "water like",
    "liquid",
    "loose",
    "lose motion",
    "lose motions",
    "diarrhoea",
    "diarrea",
    "diarrhea",
    "diarhea",
    "dysentery",
    "diarrhea",
    "diarrhoea",
    "paani jaisa",
    "patla",
    "patli",
    "पानी जैसा",
    "पतला",
    "पतली",
    "पातळ",
    "পাতলা",
    "জলের মতো",
    "தண்ணீர்",
    "பேதி",
    "నీళ్ల",
    "విరేచన",
]
# constipation / hard stool
HARD_WORDS = [
    "hard stool",
    "constipation",
    "constipated",
    "kabj",
    "kabz",
    "qabz",
    "कब्ज",
    "कब्ज़",
    "सख्त",
    "सख़्त",
    "बद्धकोष्ठ",
    "কোষ্ঠকাঠিন্য",
    "மலச்சிக்கல்",
    "మలబద్ధకం",
]
APPETITE_WORDS = [
    "appetite",
    "apetite",
    "appetit",
    "bhookh",
    "bhook",
    "bhukh",
    "bhuk",
    "hunger",
    "hungry",
    "भूख",
    "भूक",
    "খিদে",
    "ক্ষুধা",
    "பசி",
    "ఆకలి",
]
# "didn't eat" type phrases count as very poor appetite even without the word appetite
NO_EAT = [
    "didn't eat",
    "did not eat",
    "couldn't eat",
    "could not eat",
    "khana nahi",
    "kuch nahi khaya",
    "खाना नहीं",
    "कुछ नहीं खाया",
    "खाल्ले नाही",
]
# "not at all" words -> very poor, "less" words -> less
VERY_POOR = ["at all", "bilkul", "hardly", "zara bhi", "बिल्कुल", "ज़रा भी", "अजिबात"]
LESS = ["less", "kam", "low", "poor", "kum", "कम", "कमी", "কম", "குறைவு", "తక్కువ"]
NAUSEA_WORDS = [
    "nausea",
    "nauseous",
    "nausia",
    "vomit",
    "vomiting",
    "vomited",
    "vomitting",
    "vomitted",
    "vometing",
    "vomting",
    "vomits",
    "puking",
    "throwing up",
    "threw up",
    "ultiyan",
    "ultiya",
    "ulti",
    "ultee",
    "ji machla",
    "jee machla",
    "उल्टी",
    "उलटी",
    "जी मिचला",
    "मितली",
    "मळमळ",
    "বমি",
    "வாந்தி",
    "குமட்டல்",
    "వాంతి",
    "వికారం",
]
TIRED_WORDS = [
    "tired",
    "tierd",
    "tiered",
    "weak",
    "weekness",
    "low energy",
    "weakness",
    "fatigue",
    "exhausted",
    "thakan",
    "thakaan",
    "thaka",
    "kamzori",
    "kamjori",
    "थकान",
    "थका",
    "थकी",
    "कमज़ोरी",
    "कमजोरी",
    "थकवा",
    "अशक्त",
    "ক্লান্ত",
    "দুর্বল",
    "சோர்வு",
    "பலவீனம்",
    "అలసట",
    "బలహీనం",
]
# a medicine word + a missed word in the same clause = missed dose
MED_WORDS = [
    "medicine",
    "medicines",
    "dose",
    "tablet",
    "tablets",
    "pill",
    "pills",
    "dawa",
    "dawai",
    "davai",
    "goli",
    "दवा",
    "दवाई",
    "गोली",
    "औषध",
    "ওষুধ",
    "மருந்து",
    "మందు",
]
MISSED_WORDS = [
    "missed",
    "miss",
    "forgot",
    "skipped",
    "skip",
    "bhool",
    "bhul",
    "chhoot",
    "chhut",
    "भूल",
    "भूली",
    "छूट",
    "छूटी",
    "चुकला",
    "चुकले",
    "বাদ",
    "ভুলে",
    "தவற",
    "మిస్",
    "మర్చి",
]
# NSAIDs, including the common indian brand names (brufen, combiflam, voveran)
PAINKILLER_WORDS = [
    "painkiller",
    "painkillers",
    "pain killer",
    "pain killers",
    "ibuprofen",
    "brufen",
    "combiflam",
    "diclofenac",
    "voveran",
    "nsaid",
    "nimesulide",
    "dard ki goli",
    "dard ki dawa",
    "दर्द की गोली",
    "दर्द की दवा",
    "वेदनाशामक",
    "ব্যথার ওষুধ",
    "வலி நிவாரணி",
    "నొప్పి మందు",
]
# ate out / junk / spicy food
OUTSIDE_FOOD_WORDS = [
    "outside food",
    "street food",
    "junk",
    "restaurant",
    "hotel food",
    "party",
    "pizza",
    "burger",
    "fast food",
    "bahar ka",
    "bahar khana",
    "bahar khaya",
    "spicy",
    "masaledar",
    "tikha",
    "बाहर का",
    "बाहर खाना",
    "बाहर खाया",
    "मसालेदार",
    "तीखा",
    "बाहेरचे",
    "বাইরের খাবার",
    "வெளி உணவு",
    "హోటల్",
    "బయటి ఆహారం",
]
# symptoms outside the gut that doctors ask about: joints, mouth ulcers, eyes, skin
OTHER_SYMPTOMS = {
    "joints": [
        "joint",
        "joints",
        "knee",
        "jodon",
        "jodo",
        "ghutna",
        "ghutne",
        "जोड़",
        "जोड़ों",
        "जोड़ो",
        "घुटन",
        "घुटने",
        "सांधे",
        "গাঁটে",
        "மூட்டு",
        "కీళ్ల",
        "మోకాలి",
    ],
    "mouth_ulcers": [
        "mouth ulcer",
        "mouth ulcers",
        "mouth sore",
        "mouth sores",
        "chhale",
        "chale",
        "chhala",
        "छाले",
        "छाला",
        "व्रण",
        "মুখে ঘা",
        "வாய்ப்புண்",
        "నోటి పూత",
    ],
    "eyes": ["eye", "eyes", "aankh", "aankhen", "ankh", "आँख", "आंख", "आँखें", "डोळे", "চোখ", "கண்", "కళ్లు", "కన్ను"],
    "skin": [
        "rash",
        "rashes",
        "skin",
        "dane",
        "daane",
        "khujli",
        "दाने",
        "त्वचा",
        "चकत्ते",
        "पुरळ",
        "র‍্যাশ",
        "ত্বক",
        "தோல்",
        "தடிப்பு",
        "దద్దుర్లు",
        "చర్మం",
    ],
}


# "5" or "paanch" -> 5
def _num(tok):
    return int(tok) if tok.isdigit() else NUM_WORDS.get(tok)


# indian scripts use combining vowel signs that python's \b doesn't treat as word characters,
# so for them a word must START a token (suffixes like रक्तस्राव / ரத்தம்தான் are fine)
# _EDGE = nothing but a space / punctuation / start of text right before, _END = same right after
_EDGE = r"(?<![^\s,.;:!?।()/-])"
_END = r"(?![^\s,.;:!?।()/-])"


# ascii words get the normal \b, indian script words use the edges above.
# exact=True also makes the word end there, not just start
def _pat(w, exact=False):
    if w.isascii():
        return r"\b" + re.escape(w) + r"\b"
    return _EDGE + re.escape(w) + (_END if exact else "")


def _has(text, words, exact=False):
    return any(re.search(_pat(w, exact), text) for w in words)


# exact so a short one like না doesn't match the start of a longer word
def _negated(clause):
    return _has(clause, NEG_WORDS, exact=True)


def _clauses(text):
    # split into small pieces so "no fever, blood yes" doesn't get mixed up
    # splits on punctuation (incl. the hindi full stop) and joining words: and / nd / n / & / then / also /
    # aur / but / lekin, plus "and" in hindi, marathi, bengali, tamil and telugu
    parts = re.split(
        r"[,.;\n!।]|\band\b|\bnd\b|\bn\b|&|\bthen\b|\balso\b|\baur\b|\bbut\b|\blekin\b|\sऔर\s|\sआणि\s|\sএবং\s|\sமற்றும்\s|\sమరియు\s",
        text,
    )
    return [p.strip() for p in parts if p.strip()]


def extract(text: str, today: date | None = None) -> dict:
    today = today or date.today()
    # curly apostrophe from phone keyboards -> normal one, so "didn't" still matches
    t = (text or "").lower().replace("’", "'")
    out: dict[str, Any] = {
        "date": today.isoformat(),
        "stool_count": None,
        "blood": None,
        "pain": None,
        "urgency": None,
        "fever": None,
        "sleep_quality": None,
        "mood": None,
    }
    unclear = []  # codes for the bits we couldn't work out
    extra: dict[str, Any] = {}  # answers to the doctor's extra questions (see diary_questions.py)

    # "kal" in a diary almost always means yesterday
    if _has(t, YESTERDAY, exact=True):
        out["date"] = (today - timedelta(days=1)).isoformat()

    for c in _clauses(t):
        # stool count: "5 baar", "6 times", "4 motions", "loose motion 3 times"
        m = (
            re.search(NUM + r"\s*(?:baar|bar|times?|x)\b", c)
            or re.search(NUM + r"\s*(?:loose\s+)?(?:motions?|stools?)\b", c)
            # number (digits or hindi number words) followed by "times" in an indian language
            or re.search(
                r"(\d{1,2}|"
                + "|".join(w for w in NUM_WORDS if not w.isascii())
                + r")\s*(?:"
                + "|".join(TIMES_WORDS)
                + ")",
                c,
            )
        )
        # only if stool is mentioned somewhere in the text, and not in a pain clause ("pain 3 times" isn't stool)
        if m and _has(t, STOOL_WORDS) and not _has(c, PAIN_WORDS):
            out["stool_count"] = _num(m.group(1))

        # mentioned = yes, unless the same clause has a no / nahi in it
        if _has(c, BLOOD_WORDS):
            out["blood"] = 0 if _negated(c) else 1

        if _has(c, FEVER_WORDS):
            out["fever"] = 0 if _negated(c) else 1

        if _has(c, URGENCY_WORDS):
            # "rok nahi" / "hold nahi" have nahi in them but mean yes, couldn't hold it
            out["urgency"] = 0 if (_negated(c) and not _has(c, ["rok nahi", "hold nahi"])) else 1

        _doctor_answers(c, extra)

        # pain: "6/10", "pain 6", "dard 7", or words like severe / thoda
        # "joint pain", "eye pain" and "painkiller" are not tummy pain
        not_tummy = _has(c, PAINKILLER_WORDS) or any(_has(c, w) for w in OTHER_SYMPTOMS.values())
        if _has(c, PAIN_WORDS) and not not_tummy:
            pain_re = "|".join(re.escape(w) for w in PAIN_WORDS)
            # "6/10", or a number a few chars after a pain word ("dard me 7"), or just before one ("7 pain")
            m = (
                re.search(r"(\d{1,2})\s*/\s*10", c)
                or re.search(r"(?:" + pain_re + r")\D{0,8}?(\d{1,2})(?!\d)", c)
                or re.search(r"(?<!\d)(\d{1,2})\D{0,6}(?:" + pain_re + ")", c)
            )
            # over 10 isn't a pain score, so it falls through to the words.
            # no number: "no pain" -> 0 (unless it also says unbearable), then strength words, else ask
            if m and int(m.group(1)) <= 10:
                out["pain"] = int(m.group(1))
            elif _negated(c) and not _has(c, UNBEARABLE):
                out["pain"] = 0
            elif _has(c, UNBEARABLE):
                out["pain"] = 10
            elif _has(c, SEVERE):
                out["pain"] = 8
            elif _has(c, MODERATE):
                out["pain"] = 5
            elif _has(c, MILD):
                out["pain"] = 3
            else:
                unclear.append("pain_level")

        # sleep: bad 3, good 8, just mentioned 5
        if _has(c, SLEEP_WORDS):
            if _has(c, SLEEP_BAD):
                out["sleep_quality"] = 3
            elif _has(c, SLEEP_GOOD):
                out["sleep_quality"] = 8
            else:
                out["sleep_quality"] = 5
        else:
            # mood - skipped in the sleep clause so "neend achhi" isn't counted as mood
            # low mood is ignored if the clause is about pain
            if _has(c, LOW_MOOD) and not _has(c, PAIN_WORDS):
                out["mood"] = 3
            elif _has(c, GOOD_MOOD) or (
                _has(c, ["mood", "feeling", "feel", "mann"])
                and _has(c, ["good", "accha", "achha", "theek", "fine", "better"])
            ):
                out["mood"] = 8

    # codes, so the app can show the message in the patient's language
    if out["stool_count"] is None and _has(t, STOOL_WORDS):
        unclear.append("stool_count")
    if all(v is None for k, v in out.items() if k != "date") and not extra:
        unclear.append("nothing")
    # the same symptom can get added from more than one clause
    if extra.get("other_symptoms"):
        extra["other_symptoms"] = sorted(set(extra["other_symptoms"]))

    return {"fields": out, "extra": extra, "unclear": unclear}


# mentioned = yes, with a negative word = no
def _yes_no(c):
    return "no" if _negated(c) else "yes"


def _doctor_answers(c, extra):
    """fills the answers to the doctor's usual questions from one clause"""
    # night only counts with a stool word or "woke up", otherwise "slept well at night" would count
    if _has(c, NIGHT_WORDS) and (_has(c, STOOL_WORDS) or _has(c, ["woke", "wake", "utha", "uthna", "उठ"])):
        extra["night"] = _yes_no(c)
    if _has(c, MUCUS_WORDS):
        extra["mucus"] = _yes_no(c)
    # only one stool form per clause: hard, then watery, then normal
    if _has(c, HARD_WORDS):
        extra["stool_form"] = "hard"
    elif _has(c, WATERY_WORDS) and not _negated(c):
        extra["stool_form"] = "watery"
    elif _has(c, STOOL_WORDS) and _has(c, ["normal", "theek", "सामान्य", "ठीक"]):
        extra["stool_form"] = "normal"
    if _has(c, APPETITE_WORDS) or _has(c, NO_EAT):
        if _has(c, VERY_POOR) or _has(c, NO_EAT):
            extra["appetite"] = "very_poor"
        elif _has(c, LESS) or _negated(c):
            extra["appetite"] = "less"
        elif _has(c, ["good", "normal", "fine", "theek", "achhi", "accha", "ठीक", "अच्छी", "सामान्य"]):
            extra["appetite"] = "normal"
    if _has(c, NAUSEA_WORDS):
        extra["nausea"] = _yes_no(c)
    if _has(c, TIRED_WORDS):
        extra["tired"] = _yes_no(c)
    if _has(c, PAINKILLER_WORDS):
        extra["painkiller"] = _yes_no(c)
    # a painkiller clause isn't checked for missed dose - "missed painkiller" isn't the IBD medicine
    elif _has(c, MED_WORDS) and _has(c, MISSED_WORDS):
        extra["missed_dose"] = _yes_no(c)
    if _has(c, OUTSIDE_FOOD_WORDS):
        extra["outside_food"] = _yes_no(c)
    for key, words in OTHER_SYMPTOMS.items():
        if _has(c, words) and not _negated(c):
            extra.setdefault("other_symptoms", []).append(key)
