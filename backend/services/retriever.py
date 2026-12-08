# "Ask ChronUCare" search - finds the closest passages in the research papers / guidelines (backend/data/kb)
# and picks the clearest matching sentences out of them. every sentence shown is copied from a paper, never written.
import pickle
import re
from pathlib import Path
from typing import Any

from sklearn.metrics.pairwise import cosine_similarity

INDEX_FILE = Path(__file__).resolve().parent.parent / "data" / "index" / "tfidf.pkl"
THRESHOLD = 0.12  # below this the passage match is too weak to trust

# the question has to be about health at all, otherwise we don't even search
HEALTH_WORDS = re.compile(
    r"\b(ibd|crohn|crohns|colitis|uc|flare|flares|gut|bowel|intestin\w*|stomach|pet|stool|motion|diarr\w*|"
    r"blood|bleeding|pain|dard|fever|symptom\w*|diet|food|foods|eat|eating|khana|milk|dairy|fibre|fiber|"
    r"vitamin|iron|anemia|anaemia|deficien\w*|sleep|stress|anxiety|mood|depress\w*|fatigue|tired\w*|"
    r"medicine|medication|drug|dose|steroid\w*|biologic\w*|tablet|dawai|treatment|remission|surgery|"
    r"liver|joint|joints|skin|eye|eyes|weight|nutrition|bile|sibo|bloating|gas|india|indian|disease|"
    r"inflammation|inflammatory|colonoscopy|test|tests|doctor|exercise|smoking|alcohol|pregnan\w*|"
    r"khoon|bukhar|neend|thakan|thakaan|doodh|dahi|kabz|dast|ulti|vajan|wajan|tanav|dawa|"
    r"child|children|kids|baby|calprotectin|endoscopy|scope|mri|ct|ultrasound|fistula|stricture|"
    r"ulcer\w*|probiotic\w*|microbio\w*|yogurt|curd|a2|gluten|wheat|spicy|vegetarian|protein|calcium|"
    r"mesalamine|mesalazine|azathioprine|infliximab|adalimumab|vedolizumab|ustekinumab|tofacitinib|"
    r"budesonide|prednisolone|methotrexate|cmv|infection|vaccine\w*|cancer|risk|cause\w*|cure)\b",
    re.I,
)

# Hinglish words -> English, so they can match the (English) papers
HINGLISH = {
    "khoon": "blood bleeding",
    "dard": "pain",
    "pet": "abdominal stomach",
    "khana": "food diet",
    "dawai": "medicine medication",
    "dawa": "medicine medication",
    "neend": "sleep",
    "bukhar": "fever",
    "thakan": "fatigue",
    "thakaan": "fatigue",
    "doodh": "milk dairy",
    "dahi": "yogurt dairy",
    "tanav": "stress",
    "tension": "stress anxiety",
    "ulti": "vomiting",
    "kabz": "constipation",
    "dast": "diarrhoea",
    "vajan": "weight",
    "wajan": "weight",
    "bacche": "children",
    "bachche": "children",
    # plain English -> the words papers use
    "eat": "diet dietary food nutrition",
    "eating": "diet dietary food nutrition",
    "food": "diet dietary nutrition",
    "foods": "diet dietary nutrition",
    "children": "paediatric pediatric children",
    "kids": "paediatric pediatric children",
    "child": "paediatric pediatric children",
    "baby": "paediatric pediatric infant",
    "tired": "fatigue",
    "tiredness": "fatigue",
    "sad": "depression mood",
    "worried": "anxiety",
    "trigger": "risk flare relapse",
    "triggers": "risk flare relapse",
    "cause": "risk",
    "causes": "risk",
    "safe": "safety risk",
    "poop": "stool bowel",
    "loose": "diarrhoea",
    "bleeding": "blood rectal bleeding",
}

_cache = None
_sent_cache: dict[int, list[str]] = {}


def _load():
    global _cache
    if _cache is None and INDEX_FILE.exists():
        try:
            with open(INDEX_FILE, "rb") as f:
                _cache = pickle.load(f)
        except Exception:
            return None  # broken / old index - rebuild with scripts/build_index.py
    return _cache


def reload():
    global _cache
    _cache = None
    _sent_cache.clear()
    return _load() is not None


def loaded():
    return _load()


def expand(text: str) -> str:
    extra = [HINGLISH[w] for w in re.findall(r"[a-z]+", text.lower()) if w in HINGLISH]
    return text + (" " + " ".join(extra) if extra else "")


def is_health(text: str) -> bool:
    return bool(HEALTH_WORDS.search(text))


def search(query: str, top_k: int = 4) -> list[dict]:
    idx = _load()
    if idx is None:
        return []
    q_vec = idx["vectorizer"].transform([expand(query)])
    scores = cosine_similarity(q_vec, idx["matrix"]).ravel()
    best = scores.argsort()[::-1][:top_k]
    return [
        {
            "i": int(i),
            "text": idx["chunks"][i]["text"],
            "source": idx["chunks"][i]["source"],
            "page": idx["chunks"][i]["page"],
            "score": round(float(scores[i]), 3),
        }
        for i in best
        if scores[i] >= THRESHOLD
    ]


# ---------- picking readable sentences ----------
_BAD = re.compile(
    r"et al|doi|https?:|www\.|©|\bfig(ure)?\b|\btable\b|supplementar|\bp\s*[<=>]|95%|\bci\b|"
    r"\b(or|hr|rr|aor)\s*[=:]?\s*\d|\bn\s*=|copyright|licen[cs]e|journal|abstract|keywords|"
    r"correspond|received|accepted|university|department|grant|funding|\bvol\b|issn",
    re.I,
)


def _clean(s: str) -> str:
    s = re.sub(r"\[[\d,\s–-]+\]", "", s)  # [12], [3-5]
    s = re.sub(r"\((?:[^()]*\d{4}[a-z]?;?)+\)", "", s)  # (Smith 2019; Lee 2020)
    s = re.sub(r"(?<=[a-z.,])\d{1,3}(?:[,–-]\d{1,3})*(?=\s|$)", "", s)  # superscript refs: flares.12
    s = re.sub(r"(\w)- (\w)", r"\1\2", s)  # hyphenation from line breaks
    s = re.sub(r"^(Page\s+\d+\s+)", "", s)  # page labels glued to the sentence
    return re.sub(r"\s+", " ", s).strip()


# a real finding has a verb; reference-list titles ("Effect of smoking on Crohn's disease.") don't
_VERB = re.compile(
    r"\b(is|are|was|were|be|been|can|may|might|could|should|must|will|would|has|have|had|does|do|did|"
    r"seems?|appears?|remains?|shows?|showed|suggests?|suggested|increases?|increased|reduces?|"
    r"reduced|improves?|improved|causes?|caused|helps?|affects?|affected|leads?|led|includes?|"
    r"included|occurs?|occurred|needs?|found|influences?|depends?|contains?|requires?|develops?)\b",
    re.I,
)


def _readable(s: str) -> bool:
    if not _VERB.search(s):
        return False
    words = s.split()
    if not 6 <= len(words) <= 34 or not s[0].isupper() or s[-1] not in ".!?" or _BAD.search(s):
        return False
    digits = sum(any(ch.isdigit() for ch in w) for w in words)
    caps = sum(w.isupper() and len(w) > 1 for w in words)
    lower_start = sum(w[0].islower() for w in words)
    return digits / len(words) < 0.12 and caps / len(words) < 0.2 and lower_start / len(words) > 0.5


_case = None


def _case_counts():
    # how often each word appears lowercase vs Capitalised across all papers
    global _case
    if _case is None:
        low: dict[str, float] = {}
        cap: dict[str, float] = {}
        for c in _load()["chunks"]:
            words = c["text"].split()
            for prev, w in zip(words, words[1:], strict=False):
                w = re.sub(r"[^A-Za-z]", "", w)
                if len(w) < 2:
                    continue
                k = w.lower()
                if w.islower():
                    low[k] = low.get(k, 0) + 1
                elif w[0].isupper() and not w.isupper() and prev[-1].islower():
                    cap[k] = cap.get(k, 0) + 1  # only Capitalised words in the MIDDLE of a sentence
        _case = (low, cap)
    return _case


def _spliced(s: str) -> bool:
    """two-column PDFs get their lines mixed up: 'with partial enteral We aimed to...'.
    a normally-lowercase word suddenly Capitalised mid-sentence (no full stop before it) gives it away."""
    low, cap = _case_counts()
    words = s.split()
    if re.search(r"[a-z][A-Z]{2,}", s):  # glued words like "labMATERIALS"
        return True
    for prev, w in zip(words, words[1:], strict=False):
        if prev[-1] in ".:;?!)" or not w[0].isupper() or w.isupper() or not prev[-1].islower():
            continue
        k = re.sub(r"[^a-z]", "", w.lower())
        if k and low.get(k, 0) > 5 * cap.get(k, 0) + 5:
            return True
    return False


def _sentences(chunk_i: int) -> list[str]:
    if chunk_i not in _sent_cache:
        text = _load()["chunks"][chunk_i]["text"]
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
        _sent_cache[chunk_i] = [c for c in (_clean(p) for p in parts[1:]) if c and _readable(c) and not _spliced(c)]
        # parts[0] is skipped: a chunk usually starts mid-sentence
    return _sent_cache[chunk_i]


def _overlap(a: str, b: str) -> float:
    x, y = set(a.lower().split()), set(b.lower().split())
    return len(x & y) / max(1, min(len(x), len(y)))


# study-method / case-report sentences are hard to read for patients - rank them down
_METHOD = re.compile(
    r"\b(we|our|us)\b|\bstud(y|ies)\b|cohort|analys[ie]s|participants|randomi[sz]ed|baseline|"
    r"sensitivity|enrolled|year-old|gentleman|\bcase\b|presented|threshold|\bscore|odds|hazard|"
    r"regression|statistic|endpoint|placebo|trial|outcome measure|questionnaire",
    re.I,
)
# practical sentences (what helps, what to avoid, what raises risk) - rank them up
_ADVICE = re.compile(
    r"\b(should|recommend\w*|help\w*|avoid\w*|important|can|may|risk|improv\w*|reduc\w*|"
    r"increas\w*|linked|associated|benefit\w*|common|often)\b",
    re.I,
)


def _style(s: str) -> float:
    # shorter = easier to read and less likely to be a mixed-up line from a two-column PDF
    return 0.08 * bool(_ADVICE.search(s)) - 0.12 * len(_METHOD.findall(s)) - 0.004 * len(s.split())


def key_points(query: str, passages: list[dict], n: int = 3) -> list[dict]:
    """best n sentences across the matched passages, each with its source"""
    idx = _load()
    cands = [(s, p) for p in passages for s in _sentences(p["i"])]
    if not cands:
        return []
    vec = idx["vectorizer"]
    sims = cosine_similarity(vec.transform([expand(query)]), vec.transform([s for s, _ in cands])).ravel()
    # sentence relevance, nudged by how good its passage was
    ranked = sorted(
        range(len(cands)), key=lambda k: sims[k] + 0.5 * cands[k][1]["score"] + _style(cands[k][0]), reverse=True
    )
    out: list[dict[str, Any]] = []
    for k in ranked:
        s, p = cands[k]
        if sims[k] < 0.08 or any(_overlap(s, o["text"]) > 0.6 for o in out):
            continue
        out.append({"text": s, "source": p["source"], "page": p["page"]})
        if len(out) == n:
            break
    return out
